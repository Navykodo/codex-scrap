"""Read-only checks on the three powered-off QEMU test files. Never prints settings."""
from pathlib import Path
from hashlib import sha256
import subprocess as sp, sys, re, os, tomllib
os.chdir(Path(__file__).resolve().parents[1]/'build')
for n in sys.argv[1:] or ['prepared','usb','plain']:
    assert n in {'prepared','usb','plain'}
    p=Path('test')/(n+'.disk')
    assert p.is_file() and not p.is_symlink() and not p.with_suffix('.pid').exists()
    def debug(op):
        return sp.check_output(['debugfs','-R',op,str(p)+'?offset=1074790400'],stderr=sp.DEVNULL)
    def read(path):return debug('cat '+path)
    def exists(path):return b'Inode:' in debug('stat '+path)
    def private(path):return b'Mode:  0600' in debug('stat '+path)
    def esp(path):return sp.check_output(['mtype','-i',str(p)+'@@1048576','::EFI/'+path])
    assert esp('SCRAP/grubx64.efi').startswith(b'MZ')
    fallback=esp('BOOT/BOOTX64.EFI')
    if n=='prepared':assert fallback==Path('test/sample.txt').read_bytes()
    else:assert fallback.startswith(b'MZ')
    assert read('/etc/hostname')==b'scrap\n'
    assert not exists('/opt/g15/live') and not exists('/usr/bin/g15-install')
    assert b'nopass live' not in read('/etc/doas.conf')
    assert b'scraptest:' in read('/etc/passwd') and b'\nlive:' not in read('/etc/passwd')
    assert b'vmlinuz-6.18.66-1-g15' in read('/boot/grub/grub.cfg')
    assert read('/boot/vmlinuz-6.18.66-1-g15')==Path('iso/live/vmlinuz').read_bytes()
    initrd=read('/boot/initrd.img-6.18.66-1-g15')
    assert b'GenuineIntel.bin' in initrd and len(initrd)>100000
    assert read('/usr/share/g15/MANUAL.zh-CN.md')==Path('../src/ports/user/scrap-session/files/MANUAL.zh-CN.md').read_bytes()
    assert b'step=5\n' in read('/usr/bin/g15-menu')
    world=set(read('/etc/apk/world').decode().splitlines())
    base=Path('plain-payload' if n=='plain' else 'payload')
    if n=='plain':
        # A rollback from a local file pins the package digest.
        world={('scrap-session' if item.startswith('scrap-session><') else item) for item in world}
    assert world==set((base/'world').read_text().splitlines())
    if n=='plain':
        for path in ['/usr/bin/codex','/usr/bin/mihomo','/usr/bin/sshd','/etc/g15/host','/home/scraptest/.codex','/var/lib/g15-mihomo']:
            assert not exists(path)
    else:
        for path in ['/usr/bin/codex','/usr/bin/mihomo','/usr/bin/sshd','/etc/dinit.d/boot.d/g15-mihomo','/etc/dinit.d/boot.d/g15-remote']:
            assert exists(path)
        assert private('/etc/g15/host') and read('/etc/g15/login')==b'scraptest\n'
        personal=Path('ram/payload/personal')
        path='/home/scraptest/.codex/'
        assert private(path+'config.toml') and not exists(path+'auth.json')
        orig=(personal/'config.toml').read_text().replace('/home/builder/','/home/scraptest/')
        expected=tomllib.loads(orig)
        expected['model_catalog_json']=path+'g15-models.json'
        assert tomllib.loads(read(path+'config.toml').decode())==expected
        for src,out in [('models.json',path+'g15-models.json'),('provider-env',path+'g15-provider-env')]+[(f,'/var/lib/g15-mihomo/'+f) for f in ('config.yaml','Country.mmdb','geosite.dat')]:
            assert private(out) and read(out)==(personal/src).read_bytes()
    print(n,'OK: EFI fallback, GRUB, microcode, kernel, account, APK world, manual, volume and selected settings')
