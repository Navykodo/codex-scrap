"""Select source, never the image, user profile, signing material or APK cache."""
import csv
import io
from pathlib import Path
import re
import shutil
import subprocess as sp
import tarfile
from pack import HERE, plan, require, sha, table

AUDIT = ('packages.tsv dependencies.tsv world world-without-addons firmware-licenses.tsv '
         'firmware.tsv fw-urls modules.txt live-modules.txt codex-crates.json mihomo-modules.tsv')
BLOCK = {'desktop.pub', 'auth.json', 'config.yaml', 'config.toml', 'provider-env', 'models.json',
         'authorized_keys', 'host', 'host.pub', 'Country.mmdb', 'geosite.dat', '.env', '.API_KEY'}
SECRET = re.compile(rb'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|ssh-ed25519 [A]{4}|'
                    rb'(?<![a-zA-Z0-9])(?:sk-|ghp_|github_pat_)[a-zA-Z0-9_-]{30,}')


def write_table(dest, fields, rows):
    with dest.open('w', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fields.split(), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def copy_public(src, dest):
    require(not src.is_symlink(), src)
    if src.is_dir():
        dest.mkdir(parents=True, exist_ok=True)
        for child in sorted(src.iterdir()):
            if child.name not in ('.git', '__pycache__'):
                copy_public(child, dest / child.name)
        return
    require(src.is_file() and src.name not in BLOCK and src.suffix not in
            ('.rsa', '.key', '.p12', '.pem', '.iso', '.apk', '.pyc'), src)
    require(not SECRET.search(src.read_bytes()), 'unexpected private data in ' + str(src))
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    dest.chmod(0o755 if src.stat().st_mode & 0o111 else 0o644)


def anonymize(tree):
    account = (tree / 'src/live/account').read_text()
    user = re.search(r's\|/home/([\w-]+)/\|/home/', account)[1]
    remote = (tree / 'src/ports/user/scrap-remote/files/g15-remote').read_text()
    client = re.search(r'^client=(\d+\.\d+\.\d+\.\d+)$', remote, re.M)[1]
    network = client.rsplit('.', 1)[0] + '.'
    for p in tree.rglob('*'):
        if p.is_file() and not p.is_symlink() and p.relative_to(tree).parts[0] not in ('upstream', 'bootstrap'):
            data = p.read_bytes()
            clean = data.replace(f'/home/{user}/'.encode(), b'/home/builder/')
            clean = clean.replace(('用户名取 ' + user).encode(), '用户名取 builder'.encode())
            clean = clean.replace(client.encode(), b'192.0.2.10')
            clean = clean.replace(network.encode(), b'192.0.2.')
            if clean != data:
                p.write_bytes(clean)


def checkout(db, commit, base, dest):
    require(re.fullmatch('[0-9a-f]{40}', commit) and
            re.fullmatch(r'(main|user|contrib|core)/[\w+.\-]+', base), base)
    data = sp.check_output(['git', '--git-dir', db, 'archive', commit + ':' + base])
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for m in tar:
            require(m.isreg() or m.isdir() or (m.issym() and re.fullmatch(r'[\w.+-]+', m.linkname)
                    and m.linkname not in ('.', '..')), m.name)
        tar.extractall(dest, filter='data')
    for p in dest.rglob('*'):
        if p.is_symlink():
            require(p.resolve(strict=True).parent == p.parent.resolve(), p)


def bootstrap(release, db, tree, already, seen):
    archive, = (release / 'sources/upstream').glob('*-bootstrap.tar.gz')
    with tarfile.open(archive) as tar:
        db_text = tar.extractfile('./usr/lib/apk/db/installed').read().decode()
    rows = []
    for entry in db_text.strip().split('\n\n'):
        meta = {l[0]: l[2:] for l in entry.splitlines() if l and l[0] in 'PVoc'}
        origin, rev = meta['o'], meta['c']
        require(re.fullmatch(r'[\w+.\-]+', origin) and origin not in ('.', '..'), origin)
        owner = origin
        path = 'upstream/' + origin
        if already.get(origin) != rev:
            owner = 'live-' + origin
            path = 'bootstrap/' + origin
            if owner not in seen:
                checkout(db, rev, 'main/' + origin, tree / path)
                seen[owner] = sha(tree / path / 'template.py')
        rows.append(dict(package=meta['P'], version=meta['V'], origin=owner, commit=rev, recipe_path=path+'/template.py'))
    write_table(tree / 'audit/bootstrap.tsv', 'package version origin commit recipe_path', rows)


def collect(release, db, tree, updates=None):
    inputs, pins = plan()
    recipes, audit = release / 'recipes', release / 'audit'
    tree.mkdir()
    for path in ['src', 'overlay', 'baseline/modules-loaded.txt', 'urls', 'plain-urls', 'fw-urls']:
        copy_public(recipes / path, tree / path)
    copy_public(release / 'SCRAP.md', tree / 'SCRAP.md')
    for file in AUDIT.split() + [p.name for p in audit.glob('config-*-g15')]:
        copy_public(audit / file, tree / 'audit' / file)
    if updates:
        for pkg in ('scrap-session-20261213-r5', 'scrap-codex-20261213-r4', 'codex-code-mode-host-0.177.3-r0'):
            copy_public(updates / pkg / 'user', tree / 'updates' / pkg / 'user')
    anonymize(tree)
    base = pins['cports']['recipe']
    require(re.fullmatch('[a-f0-9]{40}', base), 'cports baseline')
    (tree / 'CPORTS-LICENSE.md').write_bytes(sp.check_output(['git', '--git-dir', db, 'show', base + ':COPYING.md']))
    rows = table(audit / 'source-index.tsv')
    packages = table(audit / 'packages.tsv')
    require(sorted((r['package'], r['origin']) for r in packages) ==
            sorted((p, r['origin']) for r in rows for p in r['packages'].split(',')), 'package coverage')
    seen = {}
    commits = {}
    for r in rows:
        o, rev = r['origin'], r['commit']
        require(o not in seen and re.fullmatch(r'[\w+.\-]+', o) and o not in ('.','..'), o)
        original = Path(r['recipe_path'])
        rel = original.relative_to(recipes)
        require('..' not in rel.parts and sha(original) == r['recipe_sha256'], o)
        if rev != 'local':
            basepath = r['cports_recipe'].split(rev + '/')[1].rsplit('/',1)[0]
            require(rel == Path('upstream') / o / 'template.py' and basepath.endswith('/'+o), o)
            checkout(db, rev, basepath, tree / rel.parent)
            commits[o] = rev
        seen[o] = sha(tree / rel)
        require(seen[o] == r['recipe_sha256'], 'recipe changed ' + o)
        r['recipe_path'] = rel.as_posix()
    bootstrap(release, db, tree, commits, seen)
    require(set(pins) == set(seen) | {'live-grub', 'cports'}, 'review added or removed recipes')
    for o, digest in seen.items():
        require(digest == pins[o]['recipe'], 'review source lock for ' + o)
    version = sp.check_output(['dpkg-query', '-W', '-f=${Version}', 'grub-efi-amd64-bin'], text=True)
    require(version == pins['live-grub']['recipe'], 'review EFI GRUB sources for ' + version)
    write_table(tree / 'audit/source-index.tsv', 'origin packages project recipe_path recipe_sha256 cports_recipe commit', rows)
    for name in ('pins.tsv', 'inputs.tsv'):
        shutil.copyfile(HERE / name, tree / 'audit' / name)
    print(len(packages), 'packages,', len(rows), 'origins,', len(inputs), 'unique files', flush=True)
