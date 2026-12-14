pkgname = "scrap-session"
pkgver = "20261213"
pkgrel = 3
archs = ["x86_64"]
depends = ["dwl", "foot", "fuzzel", "mako", "yambar", "fcitx5-rime", "wireplumber", "brightnessctl", "iwmenu", "swayidle", "swaylock", "glib", "libnotify", "mate-polkit", "opendoas", "less"]
pkgdesc = "SCRAP Wayland session and desktop actions"
license = "0BSD"
url = "https://chimera-linux.org"
options = ["etcfiles"]


def install(self):
    f = self.files_path
    for exe in ("g15-desktop", "g15-session", "g15-help", "g15-bar", "g15-menu", "scrap-manual"):
        self.install_bin(f / exe)
    self.install_file(f / "policies.json", "usr/lib/firefox/distribution")
    self.install_file(f / "profile", "usr/share/g15/fcitx5")
    for name in ("bar.yml", "foot.ini", "fuzzel.ini", "default.custom.yaml", "MANUAL.zh-CN.md"):
        self.install_file(f / name, "usr/share/g15")
    self.install_license(f / "LICENSE")
