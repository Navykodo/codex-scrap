pkgname = "yambar"
pkgver = "1.11.0"
pkgrel = 5511
build_style = "meson"
configure_args = [
    "--auto-features=disabled",
    "-Dbackend-wayland=enabled",
    "-Dbackend-x11=disabled",
    "-Dplugin-label=enabled",
    "-Dplugin-script=enabled",
    "-Dplugin-clock=enabled",
    "-Dplugin-pipewire=enabled",
]
hostmakedepends = [
    "bison",
    "flex",
    "meson",
    "pkgconf",
    "scdoc",
]
makedepends = [
    "fcft-devel",
    "json-c-devel",
    "libyaml-devel",
    "linux-headers",
    "pipewire-devel",
    "pixman-devel",
    "tllist",
    "wayland-devel",
    "wayland-protocols",
]
pkgdesc = "Wayland status panel for SCRAP"
license = "MIT"
url = "https://codeberg.org/dnkl/yambar"
source = f"{url}/releases/download/{pkgver}/yambar-{pkgver}.tar.gz"
sha256 = "9859ef16ba16069c3442283d76607712c0b7bc602b6fadf41b2c3d97a754d5f9"


def post_install(self):
    self.install_license("LICENSE")


def post_patch(self):
    # The upstream full example assumes every backend is installed.
    # Exercise its positive test with the configuration shipped on this image.
    self.cp(self.files_path / "bar.yml", "test/full-conf-good.yml")
