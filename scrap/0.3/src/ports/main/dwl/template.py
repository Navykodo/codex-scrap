pkgname = "dwl"
pkgver = "0.9"
pkgrel = 3
build_style = "makefile"
make_build_args = ["PREFIX=/usr", "VERSION=0.9", "XWAYLAND=", "XLIBS="]
make_install_args = make_build_args
hostmakedepends = ["pkgconf", "wayland-progs"]
makedepends = ["libinput-devel", "libxkbcommon-devel", "wayland-devel", "wayland-protocols", "wlroots0.20-devel"]
depends = ["foot"]
pkgdesc = "Small tiling compositor for the G15 without XWayland"
license = "GPL-3.0-or-later AND MIT"
url = "https://codeberg.org/dwl/dwl"
source = f"{url}/archive/v{pkgver}.tar.gz"
sha256 = "635c1c352c32f2e69d7acf95053ed6178e8614b51485f221bae78255b0bf3e3d"
# Upstream ships no test suite. The ISO is exercised in QEMU.
options = ["!check"]

def post_patch(self):
    self.do("sed", "-i", "", "s/^input_method_relay_create()$/input_method_relay_create(void)/", "ime.h")
    self.cp(self.files_path / "config.h", "config.h")

def post_install(self):
    self.install_license("LICENSE")
    self.install_license("LICENSE.dwm")
