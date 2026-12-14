#!/usr/bin/env python3
"""Look up a SCRAP 0.3 package, or save the complete checked source release."""
from pathlib import Path
import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent / 'scrap'
TREE = ROOT / '0.3'
RELEASE = 'https://github.com/Navykodo/codex-scrap/releases/download/scrap-0.3-sources/'
SUMS = ROOT / 'archives/SHA256SUMS'


def table(name):
    with (TREE / 'audit' / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def lookup(name):
    origin = next((p['origin'] for p in table('packages.tsv') if p['package'] == name), name)
    if name == 'codex-code-mode-host':
        origin = 'codex-cli'
    for p in sorted((TREE / 'updates').glob('*/user/*/template.py')):
        if p.parent.name == name:
            print('硬盘修订版', p)
    rows = table('source-index.tsv') + table('bootstrap.tsv')
    paths = {TREE / r['recipe_path'] for r in rows if origin == r['origin']}
    for path in sorted(paths):
        print('配方', path)
    items = [r for r in table('inputs.tsv') if origin in r['owners'].split(',')]
    if not items and not paths:
        raise SystemExit('未找到该包，请核对 APK 包名。')
    if not items:
        print('此包的内容由配方和所附文件提供。')
    for row in items:
        print(row['bundle'], row['path'], row['kind'])
    return items


def save(path, checksum, source, byte_range=None):
    if path.exists() or path.is_symlink():
        if path.is_symlink() or not path.is_file() or digest(path) != checksum:
            raise SystemExit('已有文件与原摘要不同，已保留原文件。请另选输出目录 ' + str(path))
        print('已校验', path, flush=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        part = Path(tmp) / 'download'
        if isinstance(source, Path):
            with source.open('rb') as f, part.open('wb') as out:
                if byte_range is None:
                    shutil.copyfileobj(f, out, 1024**2)
                else:
                    offset, size = byte_range
                    f.seek(offset)
                    while size:
                        block = f.read(min(size, 1024**2))
                        if not block:
                            raise SystemExit('源码分包不完整 ' + str(source))
                        out.write(block)
                        size -= len(block)
        else:
            cmd = ['curl','-q','-fsSL','--proto','=https','--retry','3','--connect-timeout','15']
            if byte_range:
                start, size = byte_range
                cmd.extend(['--range', f'{start}-{start+size-1}', '--max-filesize', str(size)])
            if subprocess.run([*cmd, '-o', part, '--', source]).returncode:
                raise SystemExit('下载未完成。请检查网络，或用 --media 指定已下载的源码目录。')
        if digest(part) != checksum:
            raise SystemExit('校验失败，未保存 ' + path.name)
        os.link(part, path)
    print('已保存并校验', path, flush=True)


def main():
    parser = argparse.ArgumentParser(description='查看 SCRAP 0.3 包的配方，按需取回已校验的源码。')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('package', nargs='?', help='包名，例如 dwl、linux-g15 或 scrap-session')
    mode.add_argument('--all', action='store_true', help='保存整套分包和校验文件')
    parser.add_argument('--list', action='store_true', help='仅查询，不下载')
    parser.add_argument('--media', type=Path, help='直接使用 ISO 内的 sources 目录或下载好的分包')
    parser.add_argument('--output', type=Path, default=Path.home() / 'SCRAP-sources/0.3')
    args = parser.parse_args()
    dest = args.output.resolve()

    def source(name):
        return args.media.resolve() / name if args.media else RELEASE + name

    if args.all:
        for line in SUMS.read_text().splitlines():
            h, name = line.split('  ', 1)
            if args.list:
                print(name, h)
            else:
                save(dest / name, h, source(name))
        if not args.list:
            save(dest / SUMS.name, digest(SUMS), SUMS)
        return
    items = lookup(args.package)
    if args.list:
        return
    with (ROOT / 'archives/ranges.tsv').open() as f:
        offsets = {h: (int(offset), int(n)) for h, offset, n in csv.reader(f, delimiter='\t')}
    for r in items:
        h = r['sha256']
        target = dest / 'files' / r['path']
        if not target.resolve().is_relative_to(dest):
            raise SystemExit('目标超出源码目录')
        local = dest / r['bundle']
        src = local if local.is_file() else source(r['bundle'])
        save(target, h, src, offsets[h])


if __name__ == '__main__':
    main()
