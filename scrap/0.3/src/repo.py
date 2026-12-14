"""Resolve the single workstation world against signed, frozen indexes, then cut an offline repo."""
from pathlib import Path
import os, re, shutil, subprocess as sp, sys
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parents[1]
os.chdir(root/'build')
plain='--plain' in sys.argv
prefix='plain-' if plain else ''
payload=Path(prefix+'payload')
keys=(payload/'keys').absolute()
arch=payload/'repo/x86_64'
keydir=Path('desktop/etc/keys')
key,=keydir.glob('*.rsa')
official=Path('bootstrap/etc/apk/keys').absolute()
world=(root/'src/world').read_text().split()
optional={'codex-cli','mihomo','openssh','scrap-codex','scrap-proxy','scrap-remote',
          'scrap-proxy-dinit','scrap-remote-dinit'}
if plain:
    world=[p for p in world if p.split('=')[0] not in optional]
    world += ['!codex-cli','!mihomo','!openssh']
assert len(world)==len(set(world))
if payload.is_symlink():raise ValueError('invalid payload directory')
if payload.exists():shutil.rmtree(payload)
arch.mkdir(parents=True)
keys.mkdir()
for d in [official,keydir]:
    for p in d.glob('*.pub'):shutil.copyfile(p,keys/p.name)
(payload/'world').write_text(''.join(x+'\n' for x in world))
def apk(*args,trust=keys):
    return sp.check_output(['bin/apk','--no-network','--no-cache','--no-logfile','--keys-dir',trust,*args],text=True)
def reindex():
    apk('mkndx','--sign-key',key,'-o',arch/'Packages.adb',*sorted(arch.glob('*.apk')))
    apk('verify',arch/'Packages.adb')
def solve(repos,store=None):
    with TemporaryDirectory(dir=Path('test').absolute()) as temp:
        db=Path(temp)
        cfg=db/'repos'
        cfg.write_text(''.join('v3 '+str(p.absolute())+'\n' for p in repos))
        args=['--root',db,'--arch','x86_64','--usermode','--repositories-file',cfg,'--initdb','add']
        apk(*args,'--no-scripts')
        log=apk(*args,'--simulate',*world)
        if store:(Path('logs')/store).write_text(log)
        return set(re.findall(r'Installing (\S+) \(([^)]+)\)',log))
def filename(nv):return '-'.join(nv)+'.apk'

# Select specific approved build outputs, never an entire mutable package directory.
for tree,patterns in {
    'cports':['linux-g15-6.18.66-r1','intel-media-driver-26.3.0-r5511'],
    'graphics':['mesa*-26.3.1-r5511'],
    'desktop':['pipewire*-1.6.12-r5511','thunar*-4.20.6-r5511','dwl*-0.9-r3',
               'firmware-g15*-20261213-r1','g15-profile-20261213-r3','scrap-*-20261213-r3',
               'yambar*-1.11.0-r5511'],
    'agents':['mihomo-1.19.35-r3'],
    'rust':['codex-cli-0.177.3-r3'],
}.items():
    for pattern in patterns:
        for a in Path(tree+'/packages').glob('*/x86_64/'+pattern+'.apk'):
            if '-doc-' in a.name or '-devel-' in a.name:continue
            if a.name.startswith('codex-cli-') and a.name!='codex-cli-'+next((p.split('=')[1] for p in world if p.startswith('codex-cli=')),'none')+'.apk': continue
            os.link(a,arch/a.name)
apk('verify',*sorted(arch.glob('*.apk')))
reindex()
indexes=[Path('inputs/main'),Path('inputs/user')]
urls={}
for base in indexes:
    p=base/'x86_64/Packages.adb'
    apk('verify',p,trust=official)
    for nv in re.findall(r'^  - name: (\S+)\n    version: (\S+)',apk('adbdump',p),re.M):
        urls[nv]=f'https://repo.chimera-linux.org/current/{base.name}/x86_64/{filename(nv)}'
required=solve([payload/'repo',*indexes])
upstream=[nv for nv in sorted(required) if not (arch/filename(nv)).exists()]
lock=Path(prefix+'urls')
lock.write_text(''.join(urls[nv]+'\n' for nv in upstream))
if not plain and any(not (Path('pkg')/filename(nv)).is_file() for nv in upstream):
    sp.run([sys.executable,root/'src/fetch.py'],check=True)
apk('verify',*(Path('pkg')/filename(nv) for nv in upstream),trust=official)
for nv in upstream:os.link(Path('pkg')/filename(nv),arch/filename(nv))
keep={filename(nv) for nv in required}
for file in arch.glob('*.apk'):
    if file.name not in keep:file.unlink()
assert {p.name for p in arch.glob('*.apk')}==keep
reindex()
assert solve([payload/'repo'],prefix+'trial.log')==required
names={n for n,v in required}
assert {'linux-g15','firmware-g15','dwl','yambar','scrap-session','g15-profile','llvm23-clang','llvm23-lld','lldb','musl-devel','thunar','udisks','gvfs','mate-polkit'}<=names
assert not names.intersection('xwayland xserver-xorg-core glibc gcompat flatpak networkmanager fdk-aac xfce4-panel libmpdclient xfsprogs btrfs-progs f2fs-tools firmware-linux-meta systemd nvidia-driver'.split())
assert (not names.intersection(optional)) if plain else optional<=names
print(f'Validated {len(names)} signed packages, {len(upstream)} upstream, offline world OK ({prefix or "personal"}).')
