pkgname = "scrap-codex"
pkgver = "20261213"
pkgrel = 3
archs = ["x86_64"]
depends = ["codex-cli"]
pkgdesc = "Terminal launcher for the chosen Codex provider"
license = "0BSD"
url = "https://chimera-linux.org"
options = ["etcfiles"]


def install(self):
    f = self.files_path
    self.install_bin(f / "g15-codex")
    self.install_license(f / "LICENSE")
