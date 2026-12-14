"""Read every boot-critical byte from the final ISO and compare it with the audited inputs."""
from pathlib import Path
import hashlib,os,subprocess,struct,tempfile
root=Path(__file__).resolve().parents[1]
os.chdir(root/'build')
iso,=(root/'release').glob('*.iso')
def sha(f):
 with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read_image(path):
 return subprocess.Popen(['isoinfo','-i',iso,'-R','-x',path],stdout=subprocess.PIPE)
assert sha(iso)==Path(str(iso)+'.sha256').read_text().split()[0]
for name in ('/live/scrap-03','/live/vmlinuz','/live/initrd','/EFI/BOOT/BOOTX64.EFI','/boot/grub/grub.cfg','/efi.img','/README.zh-CN.md'):
 p=read_image(name)
 h=hashlib.file_digest(p.stdout,'sha256').hexdigest()
 assert p.wait()==0 and h==sha(Path('iso'+name)),name
 print(name,h)
efi=subprocess.check_output(['mtype','-i','iso/efi.img','::EFI/BOOT/BOOTX64.EFI'])
assert efi==Path('iso/EFI/BOOT/BOOTX64.EFI').read_bytes() and efi[:2]==b'MZ'
print('EFI image matches standalone GRUB')
with Path('iso/live/initrd').open('rb') as f:
 blobs=set()
 for i in range(2):
  while True:
   hdr=f.read(110)
   assert hdr[:6] in (b'070701',b'070702')
   fields=[int(hdr[j:j+8],16) for j in range(6,110,8)]
   assert fields[2:4]==[0,0]
   size=fields[6]; n=fields[11]
   name=f.read(n).rstrip(b'\0').decode()
   f.seek((-f.tell())%4,1)
   if name=='TRAILER!!!':
    f.seek((-f.tell())%512,1)
    break
   assert not name.startswith('/') and '..' not in Path(name).parts
   assert not name.endswith(('.rsa','.key','.pem.key'))
   if name.startswith('payload/') or name in ('init','kernel/x86/microcode/GenuineIntel.bin'):
    if size:
     data=f.read(size)
     checkfile=Path('micro' if i==0 else 'ram')/name
     assert hashlib.sha256(data).hexdigest()==sha(checkfile),name
     blobs.add(name)
   else:f.seek(size,1)
   f.seek((-f.tell())%4,1)
 assert not f.read(1)
 assert {k for k in blobs if k.startswith('payload/personal/')}=={'payload/personal/'+k for k in ['config.toml','models.json','provider-env','config.yaml','Country.mmdb','geosite.dat']}
 assert {'init','payload/g15-install' ,'payload/world','kernel/x86/microcode/GenuineIntel.bin'} <= blobs
 assert len([k for k in blobs if k.endswith('.apk')])==len(list(Path('payload/repo/x86_64').glob('*.apk')))
 print('Early microcode and embedded packages match the build tree')
with iso.open('rb') as f:
 f.seek(17*2048)
 boot=f.read(2048)
 assert boot[0:7]==b'\x00CD001\x01' and b'EL TORITO' in boot[:50]
 f.seek(struct.unpack_from('<I',boot,71)[0]*2048)
 catalog=f.read(64)
 assert catalog[1]==0xef and catalog[32:34]==b'\x88\x00'
 f.seek(struct.unpack_from('<I',catalog,40)[0]*2048)
 assert f.read(Path('iso/efi.img').stat().st_size)==Path('iso/efi.img').read_bytes()
 print('El Torito UEFI catalog points to the checked FAT image')
subprocess.run(['python3','-B',root/'src/sourcekit/check.py',iso,Path('iso/sources')],check=True)
print('Image OK',iso.stat().st_size,'bytes')
