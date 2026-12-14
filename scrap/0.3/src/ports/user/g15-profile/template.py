pkgname = "g15-profile"
pkgver = "20261213"
pkgrel = 3
archs = ["x86_64"]
depends = ["pciutils", "usbutils", "util-linux-mount", "util-linux-fdisk", "tlp"]
pkgdesc = "Dell G15 5511 hardware settings and diagnostics"
license = "0BSD"
url = "https://chimera-linux.org"
options = ["etcfiles"]


def install(self):
    f = self.files_path
    self.install_bin(f / "g15-hardware")
    self.install_file(f / "modules.conf", "usr/lib/modules-load.d", name="g15.conf")
    self.install_file(f / "90-g15.conf", "etc/tlp.d")
    self.install_license(f / "LICENSE")
