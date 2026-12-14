"""Make a virtual USB FILE for the QEMU acceptance test. Never accepts a device."""
import os, subprocess, struct, lzma,sys
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1]/'build')
d=Path('test');d.mkdir(exist_ok=True)
assert d.resolve().parent==Path.cwd()
img=d/'vtoy.next'
if img.exists():img.unlink()
size=3*1024*1024
a,b=2048,size-65536
v=Path('ventoy-1.1.19')
with img.open('xb') as out:
 out.truncate(size*512)
 mbr=bytearray((v/'boot/boot.img').read_bytes())
 mbr[384:400]=os.urandom(16);mbr[440:444]=os.urandom(4)
 def entry(active,ptype,start,sec):
  return struct.pack('<B3sB3sII',active,b'\xfe\xff\xff',ptype,b'\xfe\xff\xff',start,sec)
 mbr[446:510]=entry(0x80,7,a,b-a)+entry(0,0xef,b,size-b)+bytes(32)
 mbr[510:]=b'\x55\xaa'
 assert len(mbr)==512
 out.write(mbr)
 out.write(lzma.decompress((v/'boot/core.img.xz').read_bytes())[:2047*512])
 out.seek(b*512)
 out.write(lzma.decompress((v/'ventoy/ventoy.disk.img.xz').read_bytes())[:65536*512])
subprocess.run(['mkfs.fat','-F','32','-n','Ventoy','--offset',str(a),img,str((b-a)//2)],check=True)
iso=Path('trial.iso') if '--stage' in sys.argv else Path('../release/SCRAP-G15-5511-v0.3-x86_64.iso')
subprocess.run(["mmd","-i",str(img)+"@@1048576","::iso"],check=True)
subprocess.run(['mcopy','-i',str(img)+'@@1048576',iso,'::iso/SCRAP-G15-5511-v0.3-x86_64.iso'],check=True)
img.replace(d/'vtoy.img')
