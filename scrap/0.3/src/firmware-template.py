pkgname = "firmware-g15"
pkgver = "20261213"
pkgrel = 1
archs = ["x86_64"]
depends = ["iucode-tool"]
pkgdesc = "Dell G15 5511 firmware selection for Tiger Lake and GA106M"
license = "custom:linux-firmware"
url = "https://www.kernel.org"
options = ["!strip", "foreignelf", "etcfiles"]


def install(self):
    self.install_files(self.files_path / "firmware", "usr/lib")
    self.install_files(self.files_path / "licenses", "usr/share/g15")
    self.install_file(self.files_path / "firmware.tsv", "usr/share/g15")
    self.install_license(self.files_path / "licenses/firmware-linux/WHENCE")
    self.install_initramfs(self.files_path / "ucode_intel", name="ucode_intel")
    self.install_file(self.files_path / "ucode-intel", "etc/default")
