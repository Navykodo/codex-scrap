"""Copy only maintainable inputs and audited documentation into the release."""
from pathlib import Path
import shutil, os, hashlib, subprocess
root=Path(__file__).resolve().parents[1]
os.chdir(root)
dest=Path('release/recipes')
if dest.exists():shutil.rmtree(dest)
dest.mkdir(parents=True)
for n in ('cports','graphics','desktop','agents','rust'):
 assert subprocess.check_output(['git','-C','build/'+n,'rev-parse','HEAD'],text=True).strip()=='15b5e27c8f6db92d4966b0a3875387580481bceb'
ignore=shutil.ignore_patterns('*.key','*.rsa','__pycache__','*.pyc','.git','.cache','desktop.pub')
shutil.copytree('src',dest/'src',ignore=ignore)
for clone,pkg in [('cports','main/linux-g15'),('cports','main/intel-media-driver'),('graphics','main/mesa'),('desktop','main/pipewire'),('desktop','user/thunar')]:
 shutil.copytree(Path('build')/clone/pkg,dest/'overlay'/clone/pkg,ignore=ignore)
for pkg in Path('src/ports').glob('*/*'):
 clone={'codex-cli':'rust','mihomo':'agents'}.get(pkg.name,'desktop')
 for p in pkg.rglob('*'):
  if p.is_file() and p.suffix!='.pyc':
   q=Path('build')/clone/p.relative_to('src/ports')
   assert p.read_bytes()==q.read_bytes(),p
for item in ['urls','fw-urls','plain-urls']:
 shutil.copyfile(Path('build')/item,dest/item)
shutil.copyfile('src/REBUILD.zh-CN.md',dest/'README.zh-CN.md')
Path('release/README.zh-CN.md').write_text(Path('src/live/README.zh-CN.md').read_text()+'\n'+Path('src/RELEASE.zh-CN.md').read_text())
for name in ['HARDWARE.zh-CN.md','COMPONENTS.zh-CN.md']:
 shutil.copyfile(Path('src')/name,Path('release')/name)
shutil.copyfile('src/ports/user/scrap-session/files/MANUAL.zh-CN.md','release/MANUAL.zh-CN.md')
shutil.copyfile('../SCRAP.md','release/SCRAP.md')
shutil.copytree('baseline',dest/'baseline',ignore=lambda path,names: [x for x in names if x!='modules-loaded.txt'])
assert not any(f.suffix in ('.key','.rsa') or f.is_symlink() for f in dest.rglob('*'))
for f in dest.rglob('*'):
 if f.is_file():
  assert f.name not in ('auth.json','config.toml','config.yaml','desktop.pub','host','provider-env','models.json')
  assert b'BEGIN '+b'OPENSSH PRIVATE KEY-----' not in f.read_bytes()
  assert b'BEGIN '+b'PRIVATE KEY-----' not in f.read_bytes()
  assert b'BEGIN '+b'RSA PRIVATE KEY-----' not in f.read_bytes()
print('Recipes:',sum(p.is_file() for p in dest.rglob('*')),'files')
