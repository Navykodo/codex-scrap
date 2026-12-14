"""Virtual Ventoy USB for QEMU. Only temporary regular files, no devices or mounts."""
from pathlib import Path
import argparse
import hashlib
import lzma
import os
import shutil
import struct
import subprocess as sp
import tempfile

os.chdir(Path(__file__).resolve().parents[1] / 'build')
os.umask(0o077)
parser = argparse.ArgumentParser()
mode = parser.add_mutually_exclusive_group()
mode.add_argument('--verify', action='store_true')
mode.add_argument('--stage', action='store_true')
args = parser.parse_args()
name = 'SCRAP-G15-5511-v0.3-x86_64.iso'
iso = Path('trial.iso') if args.stage else Path('../release') / name
ventoy = Path('ventoy-1.1.19')
tests = Path('test')
tests.mkdir(exist_ok=True)
if tests.resolve().parent != Path.cwd() or tests.is_symlink() or not iso.is_file():
    raise ValueError('unexpected test path')
disk = tests / 'vtoy.img'
# Leave room for filesystem metadata. FAT32 cannot hold one ISO exceeding 4 GiB.
start = 2048
end = ((iso.stat().st_size + 512 * 1024**2 + 1048575) // 1048576 + 1) * 2048
sectors = end + 65536


def entry(active, kind, begin, n):
    return struct.pack('<B3sB3sII', active, b'\xfe\xff\xff', kind, b'\xfe\xff\xff', begin, n)


def verify(part):
    with iso.open('rb') as f:
        expected = hashlib.file_digest(f, 'sha256').digest()
    with sp.Popen(['ntfscat', part, '/' + name], stdout=sp.PIPE) as p:
        actual = hashlib.file_digest(p.stdout, 'sha256').digest()
        if p.wait() or actual != expected:
            raise ValueError('virtual USB read-back mismatch')
    print('Verified virtual USB file', name, expected.hex())


with tempfile.TemporaryDirectory(dir=tests) as tmp:
    part = Path(tmp) / 'data.img'
    size = (end - start) * 512
    if args.verify:
        if disk.is_symlink() or not disk.is_file() or disk.stat().st_size != sectors * 512:
            raise ValueError('rebuild virtual USB')
        with disk.open('rb') as src, part.open('xb') as dst:
            src.seek(446)
            if src.read(16) != entry(0x80, 7, start, end-start):
                raise ValueError('partition mismatch')
            src.seek(start * 512)
            left = size
            while left:
                chunk = src.read(min(left, 4 * 1024**2))
                if not chunk:
                    raise ValueError('short virtual disk')
                dst.write(chunk)
                left -= len(chunk)
        verify(part)
    else:
        with part.open('xb') as out:
            out.truncate(size)
        sp.run(['mkntfs','-F','-Q','-q','-L','Ventoy','-s','512','-p',str(start),
                '-H','255','-S','63',part], check=True)
        sp.run(['ntfscp',part,iso,'/' + name], check=True)
        verify(part)
        image = Path(tmp) / 'virtual.img'
        with image.open('xb') as out:
            out.truncate(sectors*512)
            mbr = bytearray((ventoy/'boot/boot.img').read_bytes())
            mbr[384:400] = os.urandom(16)
            mbr[440:444] = os.urandom(4)
            mbr[446:510] = entry(0x80,7,start,end-start) + entry(0,0xef,end,sectors-end) + bytes(32)
            mbr[510:] = b'\x55\xaa'
            if len(mbr) != 512:
                raise ValueError('bad MBR')
            out.write(mbr)
            out.write(lzma.decompress((ventoy/'boot/core.img.xz').read_bytes())[:2047*512])
            out.seek(start * 512)
            with part.open('rb') as src:
                shutil.copyfileobj(src, out, 4*1024**2)
            out.seek(end*512)
            out.write(lzma.decompress((ventoy/'ventoy/ventoy.disk.img.xz').read_bytes())[:65536*512])
        image.replace(disk)
