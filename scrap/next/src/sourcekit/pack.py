"""Build ordinary tar archives from reviewed, hash-pinned input files. Never run a recipe."""
from collections import defaultdict
from pathlib import Path, PurePosixPath
import csv
import hashlib
import re
import tarfile

HERE = Path(__file__).resolve().parent


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def table(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def require(ok, description):
    if not ok:
        raise ValueError(description)


def plan():
    rows = table(HERE / 'inputs.tsv')
    pins = table(HERE / 'pins.tsv')
    recipes = {p['origin']: p for p in pins}
    require(len(pins) == len(recipes) and rows, 'duplicate or missing pins')
    for key in ('path', 'sha256'):
        require(len({r[key] for r in rows}) == len(rows), 'duplicate ' + key)
    owners = defaultdict(set)
    for r in rows:
        path = PurePosixPath(r['path'])
        require(not path.is_absolute() and '..' not in path.parts and str(path) == r['path'], path)
        require(re.fullmatch(r'[a-z0-9-]+\.tar', r['bundle']) and r['bundle'] != 'scrap.tar', path)
        require(re.fullmatch('[0-9a-f]{64}', r['sha256']), path)
        for owner in r['owners'].split(','):
            require(owner in recipes, owner)
            owners[owner].add(r['sha256'])
    for name, pin in recipes.items():
        require((','.join(sorted(owners[name])) or '-') == pin['inputs'], 'input mismatch ' + name)
    return rows, recipes


def add(tar, name, src):
    # Do not carry build-host paths, accounts, timestamps, or extended attributes.
    entry = tarfile.TarInfo(name)
    if src.is_symlink():
        require(src.resolve(strict=True).parent == src.parent.resolve(), 'unsafe link ' + name)
        entry.type = tarfile.SYMTYPE
        entry.linkname = src.readlink().name
        tar.addfile(entry)
        return
    entry.size = src.stat().st_size
    entry.mode = 0o755 if src.stat().st_mode & 0o111 else 0o644
    with src.open('rb') as f:
        tar.addfile(entry, f)


def pack_inputs(cache, dest, rows):
    for bundle in sorted({r['bundle'] for r in rows}):
        tmp = dest / (bundle + '.part')
        with tarfile.open(tmp, 'w', format=tarfile.GNU_FORMAT) as tar:
            for r in sorted(rows, key=lambda r: r['path']):
                if r['bundle'] != bundle:
                    continue
                src = cache / r['sha256']
                require(not src.is_symlink() and sha(src) == r['sha256'], 'bad input ' + r['path'])
                add(tar, r['path'], src)
        tmp.replace(dest / bundle)
        print(bundle, sha(dest / bundle), flush=True)


def pack_tree(tree, dest):
    with tarfile.open(dest / 'scrap.tar', 'w', format=tarfile.GNU_FORMAT) as tar:
        for src in sorted(tree.rglob('*')):
            if src.is_file() or src.is_symlink():
                add(tar, 'scrap/' + src.relative_to(tree).as_posix(), src)


def checksums(folder):
    paths = sorted(p for p in folder.iterdir() if p.name != 'SHA256SUMS')
    require(all(p.is_file() and not p.is_symlink() for p in paths), 'unexpected source entry')
    return ''.join(sha(p) + '  ' + p.name + '\n' for p in paths)
