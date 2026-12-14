"""Fetch only public, fixed inputs. Content is accepted solely by its SHA-256."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tarfile
import re
import shutil
import subprocess
import tempfile
import time

from pack import plan, sha, require


def urls(r):
    url = r['url']
    if not url.startswith('https://'):
        return
    alt = {'https://www.x.org/releases/': 'https://xorg.freedesktop.org/releases/',
           'https://ftp.mozilla.org/': 'https://archive.mozilla.org/',
           'https://www.kernel.org/': 'https://cdn.kernel.org/'}
    for prefix, mirror in alt.items():
        if url.startswith(prefix):
            yield mirror + url[len(prefix):]
    m = re.fullmatch(r'https://github.com/([^/]+/[^/]+)/archive/(.*)\.tar\.gz', url)
    if m:
        yield f'https://codeload.github.com/{m[1]}/tar.gz/{m[2]}'
    yield url


def fetch(cache, rows, archives=None):
    cache.mkdir(parents=True, exist_ok=True)

    def one(row):
        h = row['sha256']
        dest = cache / h
        if dest.exists():
            require(not dest.is_symlink() and sha(dest) == h, 'wrong cache file ' + h)
            return
        with tempfile.TemporaryDirectory(dir=cache) as tmp:
            path = Path(tmp) / h
            if row['url'].startswith('archive:') and archives:
                require(row['url'] == 'archive:' + row['path'], 'archive path')
                local = archives / row['path']
                require(not local.is_symlink() and sha(local) == h, 'review vendor ' + row['path'])
                shutil.copyfile(local, path)
                path.replace(dest)
                return
            for attempt in range(3):
                for url in urls(row):
                    result = subprocess.run(['curl','-q','-fsL','--proto','=https','--connect-timeout','12',
                                             '--max-time','480','-o',path,'--',url])
                    if result.returncode == 0 and sha(path) == h:
                        path.chmod(0o644)
                        path.replace(dest)
                        return
                if not row['url'].startswith('https://'):
                    break
                time.sleep(2 + attempt)
        print('Missing source', row['path'], h, flush=True)
        return h

    with ThreadPoolExecutor(max_workers=10) as pool:
        missing = [h for h in pool.map(one, rows) if h]
    require(not missing, 'missing inputs ' + ' '.join(missing))


def import_media(folder, cache, rows):
    """Use an older source disc as an offline cache, without extracting paths."""
    cache.mkdir(parents=True, exist_ok=True)
    count = 0
    for name in sorted({r['bundle'] for r in rows}):
        src = folder / name
        if not src.is_file():
            continue
        hashes = {r['path']: r['sha256'] for r in rows if r['bundle'] == name}
        with tarfile.open(src, 'r:') as data:
            for member in data:
                h = hashes.get(member.name)
                if not h or not member.isfile() or (cache / h).exists():
                    continue
                with tempfile.TemporaryDirectory(dir=cache) as tmp:
                    dst = Path(tmp) / 'source'
                    with dst.open('wb') as out:
                        shutil.copyfileobj(data.extractfile(member), out, 1024**2)
                    if sha(dst) == h:
                        dst.replace(cache / h)
                        count += 1
    print('Verified source inputs restored from media', count, flush=True)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('cache', type=Path)
    parser.add_argument('--media', type=Path)
    args = parser.parse_args()
    rows = plan()[0]
    if args.media:
        import_media(args.media, args.cache, rows)
    fetch(args.cache, rows)
