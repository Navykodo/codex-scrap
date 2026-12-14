"""Freeze local build inputs. The source kit copies only reviewed source archives into the ISO."""
from pathlib import Path
import os,hashlib,subprocess as sp,shutil,re
root=Path(__file__).resolve().parents[1]
os.chdir(root/'build')
out=root/'release/sources'
out.mkdir(parents=True,exist_ok=True)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def copy(p,q):
    q.parent.mkdir(parents=True,exist_ok=True)
    if not q.exists() or sha(q)!=sha(p):shutil.copyfile(p,q)
def archive(dest,base,*args):
    tmp=dest.with_name(dest.name+'.next')
    with tmp.open('wb') as f:
        sp.run(['tar','--sort=name','--mtime=@0','--owner=0','--group=0','-I','zstd -3 -T2','-cf','-',*args],cwd=base,stdout=f,check=True)
    tmp.replace(dest)
for tree,patterns in {
    'desktop':['v0.9.tar.gz','thunar-4.20.6.tar.bz2','yambar-1.11.0.tar.gz','pipewire-1.6.12.tar.gz'],
    'graphics':['mesa-26.3.1.tar.xz'],
    'cports':['linux-6.18.66.tar.xz','intel-media-26.3.0.tar.gz'],
    'agents':['v1.19.35.tar.gz'],
    'rust':['rust-v0.177.3.tar.gz','90a65f88*.tar.gz','librusty_v8*.a.gz','src_binding_ptrcomp*.rs']
}.items():
    for pattern in patterns:
        p,=Path(tree+'/sources/by_sha256').glob('?'*64+'_'+pattern)
        assert p.name[:64]==sha(p)
        copy(p,out/'cports-distfiles'/tree/p.name)
for p in Path('inputs').glob('*/x86_64/Packages.adb'):
    copy(p,out/p)
for p in Path('upstream').glob('*20261103-bootstrap.tar.gz'):
    copy(p,out/p)
for p in ['sha256sums.txt','sha256sums.txt.minisig','20261103.pub']:
    copy(Path('upstream')/p,out/'upstream'/p)
commit='15b5e27c8f6db92d4966b0a3875387580481bceb'
sp.run(['git','-C','desktop','archive','--format=tar.gz','-o',out/f'cports-{commit}.tar.gz',commit],check=True)
archive(out/'mihomo-modules.tar.zst','agents/cbuild_cache/golang','--exclude=*.lock','pkg/mod/cache/download')
src=Path('rust/bldroot/builddir/codex-cli-0.177.3/wrksrc/codex-rs')
if (src/'vendor').exists():
    archive(out/'codex-rs-vendor.tar.zst',src,'vendor','.cargo/config.toml','Cargo.toml','Cargo.lock')
assert (out/'codex-rs-vendor.tar.zst').stat().st_size>10000000
# Include signed development tools and libraries from the builders. No signing or user data.
cache=Path('test/toolchain')
if cache.exists():shutil.rmtree(cache)
cache.mkdir()
for tree in ('rust','agents','graphics','desktop','cports'):
    for p in Path(tree+'/cbuild_cache/apk/x86_64').glob('*.apk'):
        if not re.search(r'\.[0-9a-f]{8}\.apk$',p.name):continue
        dest=cache/p.name
        if not dest.exists():os.link(p,dest)
keys=Path('bootstrap/etc/apk/keys').absolute()
apks=sorted(cache.glob('*.apk'))
sp.run(['bin/apk','--keys-dir',keys,'verify',*apks],stdout=sp.DEVNULL,check=True)
for tool in ['go-1.27.3','cargo-1.100.1','rust-1.100.1','rust-std-1.100.1','llvm23-clang-23.1.7']:
    assert list(cache.glob(tool+'-r*.apk')),tool
print(len(apks),'signed APKs in compiler and build cache',flush=True)
manifest=root/'release/audit/toolchain.sha256'
manifest.write_text(''.join(f'{sha(p)}  {p.name}\n' for p in apks))
archive(out/'build-apks.tar.zst',cache,'.')
copy(Path('bin/apk'),out/'apk-tools-static')
(out/'apk-tools-static').chmod(0o755)
import configparser
mesa=Path('graphics/bldroot/builddir/mesa-26.3.1/wrksrc/subprojects')
if (mesa/'packagecache').exists():
    for wrap in mesa.glob('*-rs.wrap'):
        config=configparser.ConfigParser(interpolation=None)
        config.read(wrap)
        item=config['wrap-file']
        part=mesa/'packagecache'/item['source_filename']
        assert sha(part)==item['source_hash']
        copy(part,out/'mesa-rust'/part.name)
assert len(list((out/'mesa-rust').glob('*')))==31
db=root/'build/source/cports.git'
if not db.exists():
    sp.run(['git','clone','--bare','--single-branch','--no-tags','https://github.com/chimera-linux/cports.git',db],check=True)
bundle=out/'cports-history.bundle'
if not bundle.exists():
    sp.run(['git','--git-dir',db,'bundle','create',bundle,'HEAD'],check=True)
sp.run(['git','--git-dir',db,'bundle','verify',bundle],stdout=sp.DEVNULL,check=True)
files=sorted(p for p in out.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
(out/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(out)}\n' for p in files))
print(len(files),'archives, snapshots and build inputs')
