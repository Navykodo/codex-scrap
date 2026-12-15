# 从开机追到源码

这份说明给改系统的人和 Codex。标准工作树在 `/home/scrap/src/codex-scrap`。以下代码链接指向当前版本，绝对路径表示运行时的位置。首装和撤回看[操作页](README.md)。

## 一条启动路径

1. **选择版本**　原 GRUB 从 `/boot/grub/grub.cfg` 引用 `/boot/grub/custom.cfg`。[发布程序](deploy.py)的 `menu` 只生成一项，按 UUID 找根分区，加载 `/boot/scrap-core1/<版本>/vmlinuz` 和 `/boot/scrap-core1/<版本>/initrd`。版本取三份产物内容摘要的前 16 位。选择旧项时完全走原流程。
2. **装入本体**　[组装程序](build.py)为内存盘生成两段 newc 归档。前段放 i7-11800H 的 `06-8d-01` 微码，后段是 gzip 压缩的根目录。[内核入口](system/init)把文件移到 tmpfs，执行 `switch_root`。独立挂载的根目录让 Codex 的嵌套沙盒能创建自己的运行环境。
3. **找到持久数据**　[启动脚本](system/usr/libexec/core-start)挂载设备、内核接口、运行时目录和指定 UUID 的 ext4 分区。只接受已有启用标记的磁盘。找不到必要状态就提示并重启，交回默认启动项。黑盒目录缺失不会阻止登录。首版仍依赖这块 SSD、原来的账户文件和引导器。
4. **登录**　[平衡模式脚本](system/usr/bin/g15-balance)尝试载入 `platform_profile` 和 `alienware-wmi`，检查固件提供的选项并选择 `balanced`。[dinit 启动项](system/etc/dinit.d/boot)启动 turnstile 和 tty1。BusyBox getty 和 login 经过 [PAM](system/etc/pam.d/login)进入普通用户的 FreeBSD sh。只有 `doas` 和 `unix_chkpwd` 带 setuid。管理操作要求原账户认证，管理员权限覆盖整台机器。
5. **工作会话**　[box 命令](system/usr/bin/box)请求 [dinit 服务](system/etc/dinit.d/blackbox)运行[启动器](system/usr/libexec/scrap-box)。它从工具副本运行 bubblewrap，借用本体 musl 和 libcap 进入独立挂载与 PID 命名空间，在里面挂载 proc。[内部入口](box/start)用容器模式的 dinit 按[服务清单](box/dinit.d/boot)启动 udev、D-Bus、elogind、turnstile、iwd、dhcpcd 和 tty2。有本机配置时才请求 Mihomo。登录后仍是普通用户。
6. **退出**　`box stop` 请求工作环境退出，停止网络服务、清理非回环网卡地址、放下接口、解除模块和固件挂载并切回 tty1。内核已加载的驱动可留到重启。关机时系统 dinit 停止服务，执行[卸载脚本](system/usr/libexec/core-unmount)，最后交给内核。

## 文件放在哪里

| 路径 | 归属和寿命 |
| --- | --- |
| `/usr`、`/etc`、`/run`、`/var/log` | tty1 上属于内存盘。现场改动重启消失，持久修改应提交到源码。`/etc/shadow` 单独只读绑定，密码更新仍回 0.3 进行 |
| `/state/disk` | 0.3 根分区，仅 tty1 管理员可进入。原系统的数据依旧真实可写，避免直接删除或改动 |
| `/var/lib/scrap-core/home` | 原磁盘上本体专用家目录，映射为 tty1 的 `/home/scrap`。不执行原桌面的登录脚本 |
| `/home/scrap/src`、`/home/scrap/out` | 原系统和 tty2 下的源码、输出目录。在 tty1 经 `/work/src`、`/work/out` 共享。通过本体家目录里的同名链接访问。三个环境会看到相同改动 |
| `/opt/blackbox/releases/<版本>` | 从 0.3 复制的工具根，拥有自己的 `/usr`、配置、动态链接器和 APK 数据库。`/opt/blackbox/current` 是可切换的相对链接 |
| `/var/lib/scrap/blackbox` | 工作会话内的 `/var/lib`。首次安装从旧系统复制 iwd、dhcpcd 和 Mihomo 数据，以后分别维护。包含敏感资料，不能同步到 Git |
| `/home/scrap` | 在 tty2 直接挂载原有家目录，保留 Codex 和个人配置。这里的删除与覆盖也会影响原系统 |
| `/var/log/box.log` | tty1 上当前开机的工作服务日志。无线日志可在 tty2 查看 `/var/log/iwd.log`。分享前去除私人信息 |

工具根的 `/etc` 使用本机副本。复制时跳过旧启动配置、SSH 身份、账户口令文件等，完整规则见 `create_box`。本地副本仍应视为私有。两边共享内核、设备、网络和部分文件，特权设备服务能影响整机。工作会话只适合可信软件。普通用户的工具沙盒保留，管理工作回 tty1 或 0.3 做。

## 19 这个数是怎样得到的

[输入清单](inputs.tsv)逐行记录原 APK 来源、SHA-256 和文件路径，共 68 个输入。共享库按实际使用的 SONAME 取文件内容。签名 BusyBox 单独校验。[本体清单](origins)按以下口径计数。

| 来源 | 数量 | 范围 |
| --- | ---: | --- |
| 原版 APK 的 origin | 15 | acl、base-files、chimerautils、dinit、firmware-g15、libcap、libedit、linux-g15、linux-pam、linux-pam-base、llvm23、musl、ncurses、opendoas、turnstile |
| 新增 APK | 1 | scrap-busybox，补充登录、挂载、vi 等命令 |
| 独立维护的本地代码 | 3 | scrap-init、scrap-balance、scrap-box，按三个责任分别计数，尚未拆成三个 APK |
| 原系统引导 | 1 | GRUB，计入从开机到登录的总数 |

所以本体 19 项，含 GRUB 20 项。其中 16 项来自 APK。独立源码项目、静态嵌入的代码和固件内部实现不能完全由 origin 反映。主板固件、工具链的构建依赖和外部模型服务没有算成运行时 APK。本体沿用上一版内核配置，只有两份外置模块和一份 Intel 微码进入内存盘。GPU、无线、声卡等固件在工具副本中。详见[硬件取舍](../0.3/src/HARDWARE.zh-CN.md)和[固件清单](../0.3/audit/firmware.tsv)。

测试副本取自 0.3 已安装集合，省略远程配对包，加入已补发的执行助手。工具根 736 个 APK、398 个 origin。含 GRUB 的 20 项里有 16 项重合，工具独有 382 项，合计 402 项。应用内部的第三方依赖仍存在。戴尔以 `verify` 读到的实际数量为准。虚拟机内核约 11.47 MiB，压缩内存盘含微码约 2.35 MiB。每次刷新工具版本在测试中另占约 2.4 GiB，旧目录不会自动清理。

## 修改和重建

- 先选一个行为。在共享工作树改源码，不直接改正在运行的 `/usr`。修改本体命令时先看 [build.py](build.py) 的 `APPLETS`、[输入清单](inputs.tsv)和[本体文件树](system/)。若删去某个 origin 的最后一个文件，需要更新清单、计数测试和本文。启动目录中 `files.sha256` 记录内存盘内条目的模式、内容摘要与路径，链接摘要按链接目标计算。
- 在 0.3 或具备相同输入的工作环境可先生成候选，输出目录必须未占用。下面取根分区 UUID 的命令在 **0.3** 运行。工具环境有独立根目录，不能直接以它的挂载信息代替原机 UUID。

```sh
python3 -B /home/scrap/src/codex-scrap/scrap/core1/tests/check.py
python3 -B /home/scrap/src/codex-scrap/scrap/core1/build.py \
  --uuid "$(findmnt -n -o UUID /)" --uid "$(id -u)" --gid "$(id -g)" \
  --output /home/scrap/out/core1-trial
```

- 发布前回到 0.3 执行[首装命令](README.md)。`install` 从工作树重新组装，复用已有工具版本。改了[工具目录](box/)的脚本、服务、驱动加载顺序或更新了旧系统的软件包，需要 `refresh-box`。它从 0.3 重新复制工具根，也会发布当前工作树中的本体。输出里有新旧工具名称。保留可用版本到真机复测通过。
- 查原 APK 版本与许可看[包清单](../0.3/audit/packages.tsv)。在 0.3 运行 `python3 /home/scrap/src/codex-scrap/sources.py musl` 按需取回原料，`python3 /home/scrap/src/codex-scrap/sources.py --all` 取回 0.3 已归档源码。新代码和 BusyBox 完整源码随本仓库交付。旧版大体积上游归档仍在[原源码发行页](https://github.com/Navykodo/codex-scrap/releases/tag/scrap-0.3-sources)。原机额外安装或升级的包要重新审计。
- 改 BusyBox 看[配方](ports/user/scrap-busybox/template.py)和[配置](ports/user/scrap-busybox/files/allno.config)。本次使用 cports `15b5e27c8f6db92d4966b0a3875387580481bceb`、0.3 构建依赖及 `linux-pam-devel-1.7.2-r0`，后者 APK 摘要为 `e633d48b14aea89a7defe57983604b488d2dee7dc8824fdd871fd92914695218`。先准备已初始化并有本地签名密钥的 cports 工作树，把配方目录复制到 `/home/scrap/src/cports/user/scrap-busybox`，将源码包放在 `/home/scrap/src/cports/sources/scrap-busybox-1.37.0`。从 `/home/scrap/src/cports` 以普通用户运行 `/home/scrap/src/cports/cbuild pkg user/scrap-busybox`。配方内包含必要的源码修正。新版本只保留一份签名 APK、对应公钥和源码，重新计算[三份摘要](payload.sha256)并复测。私钥不得进入工作树。安装本版无需在戴尔上编译 BusyBox。
- 编译器、cports 构建环境并不随原有桌面自动安装。已在构建主机用 cports 生成签名 APK，尚未在戴尔的黑盒里自举完整编译工具链。首版支持从锁定文件重新组装，不承诺全系统从零离线编译或跨工具链逐字节复现。

## 验证记录

2026-12-15，隔离 QEMU/KVM、OVMF、GRUB 2.12、虚拟 NVMe 和一次性账户。测试机型字符串模拟目标机，使用真实的 0.3 内核和软件包。没有接触戴尔磁盘。

- 已验证预检、重复安装、拒绝外部菜单和错误摘要、撤回菜单、修改欢迎语、切回旧本体、刷新并切回原工具版本。原 GRUB 配置文件内容保持不变。
- 已验证缺少整个黑盒时冷启动、拒绝错误密码、普通账户登录、权限边界、复制、diff、vi 保存、重启后回读和关机。有 QEMU、OpenSSL、e2fsprogs、zstd 和 0.3 输入的 Linux 测试机可运行 `python3 -B /home/scrap/src/codex-scrap/scrap/core1/tests/boot.py`。可用 `--stock` 指向解出的根目录，`--apk` 指定 apk-tools 可执行文件。测试只创建临时虚拟盘。
- 已经从 UEFI 菜单启动，通过虚拟键盘在 tty1 和 tty2 分别登录，运行 `/opt/scrap/check-codex`，在模拟模型和断网条件下验证真实 Codex 0.177.3、执行助手、沙盒读写与结果回传，返回 tty1 停止工具并关机。另测了两轮启停，移走当前工具链接后本体仍能运行。该测试不会使用个人端点或真实密钥。
- 真机待验收包括独显直连内屏、内置键盘、接电和电池的 balanced、合盖唤醒、无线及有线、DNS、Mihomo、真实模型连接、dwl、中文字体和输入法、音频与锁屏。虚拟机可以验证 iwd 和 dhcpcd 进程启动，不能证明无线能关联。原内核缺少 iwd 报告的 WPS 和部分企业认证功能。不要提前删掉 0.3 救援路径。
