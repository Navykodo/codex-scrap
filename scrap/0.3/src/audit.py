"""Summarize the actual install transaction and verify the signed image inputs."""
from pathlib import Path
import os,re,subprocess,hashlib,shutil,csv
base=Path(__file__).resolve().parents[1]
os.chdir(base/'build')
out=base/'release/audit'
out.mkdir(exist_ok=True,parents=True)
arch=Path('payload/repo/x86_64')
index=arch/'Packages.adb'
pub=Path('payload/keys').absolute()
packages=sorted(arch.glob('*.apk'))
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
subprocess.run(['bin/apk','--keys-dir',pub,'verify',index,*packages],check=True,stdout=subprocess.DEVNULL)
fields=subprocess.check_output(['bin/apk','adbdump',index],text=True).split('  - name: ')[1:]
assert len(fields)==len(packages)
installed=set(re.findall(r'Installing ([^ ]+) \(',Path('logs/trial.log').read_text()))
assert len(installed)==len(packages) and installed
assert {'linux-g15','firmware-g15','dwl','codex-cli','mesa-vulkan','iwd','tlp','pipewire','fcitx5-rime','g15-profile','scrap-session','scrap-proxy','scrap-proxy-dinit','scrap-codex','scrap-remote','scrap-remote-dinit','llvm23-clang','llvm23-lld','lldb','musl-devel','udisks','mate-polkit','gvfs','openssh','mihomo','thunar','yambar','iwmenu','brightnessctl'} <= installed
assert not installed.intersection('linux-lts linux-generic nvidia nvidia-driver gcompat glibc systemd xwayland xserver-xorg-core networkmanager age xfce4-panel g15-ssh flatpak fdk-aac firmware-linux firmware-linux-meta base-full-fs libmpdclient btrfs-progs xfsprogs f2fs-tools'.split())
assert installed=={block.splitlines()[0] for block in fields}
assert (base/'src/world').read_bytes()==Path('payload/world').read_bytes()
upstream={url.split('/')[-1]:url for url in Path('urls').read_text().splitlines()}
world={item.split('=')[0] for item in Path('payload/world').read_text().split() if not item.startswith('!')}
virtual={"clang":"llvm-clang","lld":"llvm-lld"}
world={virtual.get(n,n) for n in world}
direct=set()
deps=[]
with (out/'packages.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n')
 w.writerow(['package','version','installed','origin','license','project','cports_commit','apk_sha256','selected','description','source_apk','bytes_unpacked'])
 for block in fields:
  name=block.splitlines()[0]
  d=dict(re.findall(r'^    ([a-z-]+): (.*)$',block,re.M))
  p=arch/f"{name}-{d['version']}.apk"
  if name in world:direct.add(name)
  for kind,rows in re.findall(r'^    (depends|provides|install-if):[^\n]*\n((?:      - [^\n]*\n)+)',block,re.M):
   for line in rows.splitlines():deps.append((name,kind,line[8:]))
  w.writerow([name,d['version'],'yes' if name in installed else 'media only',d.get('origin',''),d.get('license',''),d.get('url',''),d.get('repo-commit',''),digest(p),'yes' if name in world else 'auto',d.get('description',''),upstream.get(p.name,'local cports'),d.get('installed-size','0')])
d,=Path('pkglinux/usr/lib/modules').glob('*-g15')
mods=sorted(str(p.relative_to(d/'apk-dist')) for p in d.rglob('*.ko.zst'))
assert len(mods)==214 and not any('amdgpu' in a for a in mods)
loaded=set((base/'baseline/modules-loaded.txt').read_text().splitlines())
assert len(loaded)==142
built={Path(m).name.split('.')[0].replace('-','_') for m in mods}
assert loaded<=built and 'tun' in built, loaded-built
assert len(Path('desktop/main/firmware-g15/files/firmware.tsv').read_text().splitlines())==27
(out/'live-modules.txt').write_text('\n'.join(sorted(loaded))+'\n')
(out/'modules.txt').write_text('\n'.join(mods)+'\n')
for path in [Path('payload/world'),Path('desktop/main/firmware-g15/files/firmware.tsv'),Path('urls'),Path('fw-urls'),*pub.glob('g15-*.pub'),*list((d/'apk-dist/boot').glob('config-*'))]:
 shutil.copyfile(path,out/path.name)
assert digest(base/'src/linux-g15.config')==digest(out/'config-6.18.66-1-g15')
assert digest(Path('iso/live/vmlinuz'))==digest(d/'apk-dist/boot/vmlinuz-6.18.66-1-g15')
for line in (out/'firmware.tsv').read_text().splitlines():
 sha,file,reason=line.split('  ',2)
 assert digest(Path('desktop/main/firmware-g15/files/firmware')/file)==sha
for file in ('init','deploy','account','g15-install','README.zh-CN.md'):
 assert digest(base/'src/live'/file)==digest((Path('ram') if file=='init' else Path('ram/payload'))/file)
assert not any(p.suffix in ('.rsa','.key') for p in Path('ram').rglob('*'))
checks=Path('profile-audit')
if checks.exists():shutil.rmtree(checks)
checks.mkdir()
assert world==direct,world-direct
for capability,provider in virtual.items():
 assert any(n==provider and rel=="provides" and v.split("=")[0]==capability for n,rel,v in deps)
assert len(deps)>len(packages)
with (out/'dependencies.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n')
 w.writerow(['package','relation','requirement_or_capability'])
 w.writerows(deps)
local=[p for p in packages if p.name not in upstream]
assert len(local)+len(upstream)==len(packages)
(out/'local-apks.txt').write_text(''.join(p.name+'\n' for p in local))
plain=set(re.findall(r'Installing ([^ ]+) \(',Path('logs/plain-trial.log').read_text()))
assert plain<installed and not plain.intersection({'mihomo','codex-cli','openssh','scrap-remote','scrap-codex','scrap-proxy'})
(out/'personal-only.txt').write_text(''.join(p+'\n' for p in sorted(installed-plain)))
shutil.copyfile('plain-payload/world',out/'world-without-addons')
def extract(*items):
 subprocess.run(['bin/apk','--keys-dir',pub,'extract','--no-chown','--destination',checks,*items],check=True,stdout=subprocess.DEVNULL)
extract(*arch.glob('g15-profile-*.apk'),*arch.glob('scrap-*.apk'),*arch.glob('firmware-g15-*.apk'))
subprocess.run(['python3','../src/personal.py','--verify'],check=True)
assert not list(checks.rglob('*.age')) and not list(checks.rglob('g15-import'))
assert not any(p.name in ('auth.json','config.toml','config.yaml','unlock-code','host','cache.db') for p in checks.rglob('*'))
digests=set()
for p in checks.rglob('*'):
 if p.is_file() and not p.is_symlink():
  assert b'PRIVATE KEY-----' not in p.read_bytes()
  digests.add(digest(p))
for src in (base/'src/ports/user').glob('*/files/*'):
 if src.is_file() and src.name!='LICENSE':assert digest(src) in digests,src
assert digest(checks/'usr/share/g15/bar.yml')==digest(base/'src/ports/main/yambar/files/bar.yml')
assert digest(checks/'usr/share/g15/firmware.tsv')==digest(out/'firmware.tsv')
assert digest(checks/'etc/tlp.d/90-g15.conf')==digest(base/'src/ports/user/g15-profile/files/90-g15.conf')
assert not any((base/'src/ports/user/g15-profile/template.py').read_text().find(x)>=0 for x in ['codex','mihomo','openssh','thunar','dwl'])
assert 'thunar' not in (base/'src/ports/main/dwl/files/config.h').read_text().lower()
assert 'thunar' not in (checks/'usr/share/g15/bar.yml').read_text().lower()
assert digest(checks/'usr/lib/firmware/intel-ucode/06-8d-01')==digest(Path('micro/kernel/x86/microcode/GenuineIntel.bin'))
licenses=[
 ('intel-ucode/', 'ucode-intel-', 'ucode-intel/license'),
 ('i915/', 'firmware-linux-i915-', 'firmware-linux/LICENSE.i915'),
 ('iwlwifi-', 'firmware-linux-iwlwifi-', 'firmware-linux/LICENCE.iwlwifi_firmware'),
 ('intel/ibt-', 'firmware-linux-intel-bt-', 'firmware-linux/LICENCE.ibt_firmware'),
 ('intel/sof', 'firmware-sof-', 'firmware-sof/LICENCE.Intel'),
 ('rtl_nic/', 'firmware-linux-rtl_nic-', 'firmware-linux/LICENSE.r8169'),
 ('nvidia/ga106/gsp/', 'firmware-linux-nvidia-gsp-', 'firmware-linux/LICENCE.nvidia'),
 ('nvidia/', 'firmware-linux-nvidia-', 'firmware-linux/LICENCE.nvidia')]
fwdir=checks/'usr/lib/firmware'
rows=[]
for text in (out/'firmware.tsv').read_text().splitlines():
 sha,name,reason=text.split('  ',2)
 assert digest(fwdir/name)==sha
 tag,origin,lic=next(rule for rule in licenses if name.startswith(rule[0]))
 assert (checks/'usr/share/g15/licenses'/lic).is_file()
 package,=[p for p in Path('firmware').glob(origin+'*.apk') if p.name[len(origin)].isdigit()]
 rows.append(['/usr/lib/firmware/'+name,reason,sha,package.name,'/usr/share/g15/licenses/'+lic])
assert len(rows)==len([p for p in fwdir.rglob('*') if p.is_file()])==27
with (out/'firmware-licenses.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n')
 w.writerow(['path','reason','sha256','source_apk','license'])
 w.writerows(sorted(rows))
extra=sorted(Path('firmware').glob('*.apk'))+sorted(Path('inputs').glob('*/x86_64/Packages.adb'))+sorted(p for p in Path('upstream').iterdir() if not p.name.endswith('.iso') and not p.name.startswith('codex'))+[Path('bin/apk'),Path('iso/live/vmlinuz'),Path('iso/live/initrd'),index]
(out/'inputs.sha256').write_text(''.join(f'{digest(p)}  {p}\n' for p in extra))
print(len(packages),'signed APKs,',len(local),'local,',len(plain),'offline variant,',len(mods),'modules,',len(rows),'firmware files.')
