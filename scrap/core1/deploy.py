#!/usr/bin/env python3
"""Parallel, local installation on the existing Dell SCRAP 0.3 system only."""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import pwd
import re
import shutil
import subprocess
import sys
import tempfile
from uuid import UUID

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build

HERE = build.HERE
BOOT = Path("/boot/scrap-core1")
CUSTOM = Path("/boot/grub/custom.cfg")
BOX = Path("/opt/blackbox")
STATE = Path("/var/lib/scrap-core")
DATA = Path("/var/lib/scrap/blackbox")
HOME = Path("/home/scrap")
MARK = "# SCRAP Core 1 / managed\n"
REQUIRED = ("bwrap dinit turnstiled codex codex-code-mode-host git python3 apk g15-desktop "
            "foot dwl fcitx5 dhcpcd iwctl mihomo rsync sd-tmpfiles udevadm ip zstd").split()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def normal_dir(path):
    require(path.is_dir() and path.resolve() == path, f"需要真实目录 {path}")


def owned(path):
    normal_dir(path)
    info = path.stat()
    require(info.st_uid == 0 and info.st_mode & 0o022 == 0, f"需要 root 独占写入 {path}")


def newdir(path, mode=0o755):
    path.mkdir(mode=mode, exist_ok=True)
    owned(path)


def atomic(path, data, mode=0o644):
    fd, name = tempfile.mkstemp(prefix=".scrap-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fp:
            os.fchmod(fd, mode)
            fp.write(data)
            fp.flush()
            os.fsync(fd)
        os.replace(name, path)
        sync_dir(path.parent)
    finally:
        Path(name).unlink(missing_ok=True)


def sync_dir(path):
    fd = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def menu(uuid, version):
    uuid = str(UUID(uuid))
    require(re.fullmatch("[0-9a-f]{16}", version), "启动版本号无效")
    return MARK + f"""menuentry 'SCRAP Core 1   [{version}]' --id scrap-core1 {{
    search --no-floppy --fs-uuid --set=root {uuid}
    set gfxpayload=keep
    linux /boot/scrap-core1/{version}/vmlinuz rdinit=/init quiet
    initrd /boot/scrap-core1/{version}/initrd
}}
"""


def active(uuid):
    require(not CUSTOM.is_symlink(), f"拒绝替换链接 {CUSTOM}")
    if not CUSTOM.exists():
        return None
    content = CUSTOM.read_text()
    found = re.search(r"\[([0-9a-f]{16})\]", content)
    require(found and content == menu(uuid, found[1]), f"保留已有的自定义引导文件 {CUSTOM}")
    return found[1]


def target(removing=False):
    require(os.geteuid() == 0, "请在戴尔的原 SCRAP 0.3 里通过 doas 执行。")
    require(Path("/sys/class/dmi/id/product_name").read_text().strip() == "Dell G15 5511",
            "仅支持 Dell G15 5511。")
    require(Path("/sys/firmware/efi").is_dir(), "请从原来的 UEFI 启动项进入。")
    require(not Path("/run/core-ready").exists() and not Path("/opt/scrap/start").exists(),
            "请从 SCRAP 0.3 维护新版。")
    device, fs, uuid = command("findmnt", "-n", "-o", "SOURCE,FSTYPE,UUID", "/").split()
    require(fs == "ext4" and re.fullmatch("/dev/nvme[0-9]+n[0-9]+p[0-9]+", device),
            "需要原机 NVMe 上的 ext4 根分区。")
    uuid = str(UUID(uuid))
    for path in [CUSTOM.parent, BOOT.parent]:
        owned(path)
        require(path.stat().st_dev == Path("/").stat().st_dev, f"只支持同一根分区 {path}")
    if removing:
        active(uuid)
        return uuid
    for path in [STATE.parent, HOME.parent, BOOT, BOX.parent, BOX, STATE, DATA.parent, DATA,
                 BOX / "releases"]:
        if path.exists() or path.is_symlink():
            owned(path)
            require(path.stat().st_dev == Path("/").stat().st_dev, f"只支持同一根分区 {path}")
    if BOOT.exists():
        require((BOOT / ".scrap-core1").is_file(), f"保留已有目录 {BOOT}")
    if DATA.exists():
        require((DATA / ".scrap-core1").is_file(), f"保留已有目录 {DATA}")
    if BOX.exists():
        require((BOX / ".scrap-core1").is_file(), f"保留已有目录 {BOX}")
    if STATE.exists():
        require((STATE / ".scrap-core1").is_file(), f"保留已有目录 {STATE}")
    grub = (CUSTOM.parent / "grub.cfg").read_text()
    require(uuid in grub and re.search(r"(?m)^\s*source\s+[^\n]*?/custom\.cfg\s*$", grub)
            and "menuentry " in grub, "未确认原 GRUB 包含当前分区和 custom.cfg 入口。")
    active(uuid)
    return uuid


def account():
    user = pwd.getpwnam("scrap")
    require(user.pw_dir == str(HOME), f"需要原有用户目录 {HOME}")
    normal_dir(HOME)
    require(HOME.stat().st_uid == user.pw_uid, f"目录所有者异常 {HOME}")
    for area in ["src", "out"]:
        path = HOME / area
        if path.exists() or path.is_symlink():
            normal_dir(path)
            require(path.stat().st_uid == user.pw_uid, f"请检查目录所有者 {path}")
    shadow = Path("/etc/shadow")
    require(shadow.is_file() and not shadow.is_symlink() and shadow.stat().st_uid == 0
            and not shadow.stat().st_mode & 0o007, "请检查原系统的账户文件权限。")
    shells = Path("/etc/shells")
    require(shells.is_file() and user.pw_shell in shells.read_text().splitlines(),
            "原账户的登录 Shell 不在 /etc/shells 中。请先确认原系统登录配置。")
    return user


def check_tools(root):
    for name in REQUIRED:
        path = root / "usr/bin" / name
        require(path.is_file() and os.access(path, os.X_OK), f"缺少工具 {path}")
    for name, expected in [
        ("codex", "d9d9ddb1e515ded200444492d13de1f8536d8d706b5d3664ff68aca2888d6de8"),
        ("codex-code-mode-host", "a57c3ee66b943d32ed3ee3b4a844d826a56e06cc0b114dc71eb42ea37b514aad"),
    ]:
        with (root / "usr/bin" / name).open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == expected,
                    f"工具版本不符，预期 Codex 0.177.3 配套文件 {name}")
    for name in ("usr/lib/apk/db/installed", f"usr/lib/modules/{build.KERNEL}/modules.dep",
                 "usr/lib/iwd", "usr/lib/agetty-service", "usr/lib/dinit.d/elogind"):
        require((root / name).is_file(), f"缺少 {root / name}")


def inventory(root):
    origins = set()
    packages = 0
    with (root / "usr/lib/apk/db/installed").open(errors="replace") as f:
        for line in f:
            if line.startswith("P:"):
                packages += 1
            elif line.startswith("o:"):
                origins.add(line[2:].strip())
    require(packages and origins, "无法辨认当前 APK 数据库。")
    console = set((HERE / "origins").read_text().splitlines()) | {"grub"}
    print(f"本体 {len(console) - 1}，含原 GRUB 共 {len(console)}，工具根 {packages} APK、{len(origins)} 个来源，"
          f"共用 {len(origins & console)}，工具根独有 {len(origins - console)}，"
          f"合计 {len(origins | console)} 个来源。")


def snapshot(source, dest, *options):
    subprocess.run(["rsync", "-aHAX", "--numeric-ids", "--one-file-system", *options,
                    str(source) + "/", str(dest) + "/"], check=True)


def create_box(source, dest):
    for directory in "dev proc run sys tmp home/scrap root opt var/log var/lib".split():
        (dest / directory).mkdir(parents=True, exist_ok=True)
    (dest / "tmp").chmod(0o1777)
    (dest / "root").chmod(0o700)
    for name, target_path in {"bin": "usr/bin", "lib": "usr/lib", "lib64": "lib",
                              "sbin": "usr/bin", "var/run": "../run", "var/lock": "../run/lock"}.items():
        (dest / name).symlink_to(target_path)
    snapshot(source / "usr", dest / "usr")
    snapshot(source / "etc", dest / "etc", *["--exclude=/" + path for path in (
        "*shadow*", "ssh", "g15", "wireguard", "ssl/private", "fstab*", "machine-id",
        "resolv.conf*", "mtab", "issue", "dinit.d/boot.d", "crypttab*", "grub.d", "default/grub")])
    for name in ("shadow", "fstab", "resolv.conf"):
        (dest / "etc" / name).touch(mode=0o600 if name == "shadow" else 0o644)
    (dest / "etc/mtab").symlink_to("/proc/mounts")
    for file in (HERE / "box").rglob("*"):
        require(not file.is_symlink(), f"工具脚本不能是符号链接 {file}")
    folder = dest / "opt/scrap"
    shutil.copytree(HERE / "box", folder, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for entry in [folder, *folder.rglob("*")]:
        entry.chmod(0o755 if entry.is_dir() or entry.stat().st_mode & 0o100 else 0o644)
    (dest / "etc/issue").symlink_to("/opt/scrap/issue")
    check_tools(dest)


def persistent(user):
    newdir(DATA.parent)
    if not DATA.exists():
        with tempfile.TemporaryDirectory(dir=DATA.parent) as temp:
            new = Path(temp) / "lib"
            new.mkdir()
            for name in ["iwd", "dhcpcd", "g15-mihomo", "turnstiled/linger", "dbus"]:
                old = Path("/var/lib") / name
                path = new / name
                path.mkdir(parents=True)
                if name in ("iwd", "dhcpcd", "g15-mihomo") and old.is_dir():
                    normal_dir(old)
                    snapshot(old, path)
            atomic(new / ".scrap-core1", MARK.encode())
            new.rename(DATA)
    home = STATE / "home"
    if not home.exists():
        home.mkdir(0o700)
        for area in ("src", "out"):
            (home / area).symlink_to("/work/" + area)
        os.chown(home, user.pw_uid, user.pw_gid)
    normal_dir(home)
    require(home.stat().st_uid == user.pw_uid, f"请检查 {home} 的所有者")
    for area in ("src", "out"):
        path = HOME / area
        if not path.exists():
            path.mkdir(0o700)
            os.chown(path, user.pw_uid, user.pw_gid, follow_symlinks=False)


def box_id():
    link = BOX / "current"
    if not link.is_symlink():
        require(not link.exists(), f"保留已有目录 {link}")
        return None
    value = os.readlink(link)
    require(re.fullmatch("releases/[a-z0-9_-]+", value), f"未知工具版本 {value}")
    return value.split("/")[1]


def select_box(version):
    require(re.fullmatch("[a-z0-9_-]+", version), "工具版本名无效")
    folder = BOX / "releases" / version
    owned(folder)
    check_tools(folder)
    require((folder / "opt/scrap/start").is_file(), "缺少工作环境启动脚本")
    previous = box_id()
    if previous != version:
        with tempfile.TemporaryDirectory(dir=BOX) as temp:
            link = Path(temp) / "current"
            link.symlink_to("releases/" + version)
            os.replace(link, BOX / "current")
        sync_dir(BOX)
    print("工具版本", version, "原版本", previous or "无")


def publish_box():
    with tempfile.TemporaryDirectory(dir=BOX / "releases", prefix="staging-") as temp:
        folder = Path(temp) / "root"
        folder.mkdir()
        create_box(Path("/"), folder)
        version = "box-" + os.urandom(5).hex()
        folder.rename(BOX / "releases" / version)
    select_box(version)


def version_of(files):
    return build.digest(b"".join(bytes.fromhex(build.digest(files[name]))
                                  for name in sorted(files)))[:16]


def verify_core(version):
    directory = BOOT / version
    owned(directory)
    files = {name: (directory / name).read_bytes()
             for name in ("vmlinuz", "initrd", "files.sha256")}
    require(version_of(files) == version, f"引导文件校验失败 {directory}")


def enable(uuid, version):
    text = menu(uuid, version)
    verify_core(version)
    subprocess.run(["grub-script-check"], input=text.encode(), check=True)
    current = active(uuid)
    if current == version:
        return
    if current:
        atomic(STATE / "previous", (current + "\n").encode())
    os.sync()
    atomic(CUSTOM, text.encode())
    require(active(uuid) == version, "入口回读失败")


def install(uuid, user, files, refresh):
    newdir(BOX.parent)
    for path in [STATE, BOX, BOOT]:
        if not path.exists():
            newdir(path)
            atomic(path / ".scrap-core1", MARK.encode())
    newdir(BOX / "releases")
    persistent(user)
    if not box_id() or refresh:
        publish_box()
    else:
        select_box(box_id())
    version = version_of(files)
    destination = BOOT / version
    if not destination.exists():
        with tempfile.TemporaryDirectory(dir=BOOT) as temp:
            staging = Path(temp) / "boot"
            staging.mkdir()
            for name, data in files.items():
                atomic(staging / name, data)
            staging.rename(destination)
    atomic(STATE / "enabled", MARK.encode())
    enable(uuid, version)


def verify(uuid):
    version = active(uuid)
    require(version, "尚未启用新版入口。")
    verify_core(version)
    require((STATE / "enabled").is_file() and (STATE / "home").is_dir(), "缺少持久目录。")
    require(box_id() and DATA.is_dir(), "工具根或状态目录缺失。仍可从本体启动。")
    check_tools(BOX / "current")
    for name in ("start", "devices", "check-codex", "probe.py", "dinit.d/boot"):
        path = BOX / "current/opt/scrap" / name
        require(path.is_file(), f"工具入口缺失 {path}")
    inventory(BOX / "current")
    print(f"已核对启动文件 {version} 和工具入口 {box_id()}。仍需真机启动验证。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "install", "refresh-box", "verify",
                                           "rollback", "previous", "select-box"])
    parser.add_argument("version", nargs="?")
    args = parser.parse_args()
    require(bool(args.version) == (args.action == "select-box"), "仅 select-box 需要工具版本名。")
    os.environ["PATH"] = "/usr/bin:/bin"
    os.umask(0o022)
    uuid = target(removing=args.action == "rollback")
    lock = os.open(CUSTOM.parent, os.O_DIRECTORY)
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if args.action == "rollback":
        if active(uuid):
            CUSTOM.unlink()
            sync_dir(CUSTOM.parent)
        print("新版菜单已撤下，原启动项和全部数据保留。")
        return
    if args.action == "verify":
        verify(uuid)
        return
    if args.action == "previous":
        enable(uuid, (STATE / "previous").read_text().strip())
        verify(uuid)
        return
    if args.action == "select-box":
        select_box(args.version)
        return
    user = account()
    require(os.uname().release == build.KERNEL, f"需要从原内核 {build.KERNEL} 启动。")
    check_tools(Path("/"))
    inventory(Path("/"))
    space = shutil.disk_usage("/").free
    print(f"根分区可用 {space / 2**30:.1f} GiB。")
    refresh = args.action == "refresh-box"
    require(space > (4 * 2**30 if not box_id() or refresh else 128 * 2**20), "空间不足，保留原系统。")
    subprocess.run(["grub-script-check"], input=menu(uuid, "0" * 16).encode(), check=True)
    files = build.assemble(Path("/"), uuid, user.pw_uid, user.pw_gid)
    print("已核对本体输入，内存中构建成功", version_of(files))
    if args.action == "check":
        print("预检通过。未写入启动项或工具目录。")
        return
    install(uuid, user, files, refresh)
    verify(uuid)
    print("没有重启。下次开机手选 SCRAP Core 1，原系统仍为默认项。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(f"操作停止。{exc}")
