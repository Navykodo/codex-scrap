"""Run before ISO generation, or with --check at seal time."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import os
import shutil
from collect import collect
from check import verify_folder, verify_image
from fetch import fetch, import_media
from pack import HERE, checksums, pack_inputs, pack_tree, plan, require, sha

ROOT = HERE.parents[1]


def stage(release, db, cache, folder, check=False):
    rows, _ = plan()
    require(folder.name == 'sources' and not folder.is_symlink(), folder)
    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder.parent.parent, prefix='source-work-') as tmp:
        tree = Path(tmp) / 'scrap'
        collect(release, db, tree)
        out = Path(tmp) / 'sources'
        out.mkdir()
        pack_tree(tree, out)
        shutil.copyfile(HERE / 'README.md', out / 'README.md')
        if check:
            for item in out.iterdir():
                require(sha(item) == sha(folder / item.name), 'stale ' + item.name)
            verify_folder(folder)
            return
        # Refuse stale caches when locally built vendor trees have changed.
        for row in rows:
            if row['url'].startswith('archive:'):
                f = release / 'sources' / row['path']
                require(not f.is_symlink() and sha(f) == row['sha256'], 'review ' + row['path'])
        if 'SCRAP_SOURCE_MEDIA' in os.environ:
            import_media(Path(os.environ['SCRAP_SOURCE_MEDIA']), cache, rows)
        locked = {r['sha256'] for r in rows}
        for src in (release / 'sources/cports-distfiles').glob('*/*'):
            h = src.name[:64]
            require(sha(src) == h and h in locked, src)
            cache.mkdir(parents=True, exist_ok=True)
            if not (cache / h).exists():
                shutil.copyfile(src, cache / h)
        fetch(cache, rows, release / 'sources')
        pack_inputs(cache, out, rows)
        (out / 'SHA256SUMS').write_text(checksums(out))
        # Rock Ridge preserves permissions. The ISO itself remains private.
        out.chmod(0o755)
        for item in out.iterdir():
            item.chmod(0o644)
        verify_folder(out)
        if folder.exists():
            shutil.rmtree(folder)
        out.rename(folder)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    build, release = ROOT / 'build', ROOT / 'release'
    folder = build / 'iso/sources'
    cache = Path(os.environ.get('SCRAP_SOURCE_CACHE', build / 'source/cache')).resolve()
    stage(release, build / 'source/cports.git', cache, folder, args.check)
    if args.check:
        image, = release.glob('*.iso')
        verify_image(image, folder)
