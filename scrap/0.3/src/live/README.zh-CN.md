# Dell G15 5511 · SCRAP 0.3

## 开机

在戴尔上按 F12 选择 UEFI USB，在 Ventoy 选择名称含 v0.3 的镜像，再选 Boot in normal mode。默认进入内存中的 Live 桌面。展开软件包需要一点时间。建议至少 8 GiB 内存。此镜像没有 Secure Boot 签名。如果原系统使用 BitLocker，更改固件设置前请确认有恢复密钥。

- 第一项从 tty1 自动进入 dwl。全程不自动安装。Live 用户 live 有免密 doas 权限，关机后内存里的修改消失。
- 第二项 Local only 进入普通图形驱动的命令行，关闭 SSH。此时也可输入 `g15-desktop`，或用 `g15-desktop --software` 尝试软件渲染。从此项安装的硬盘系统不启用 SSH。
- 第三项 Intel graphics 仅适合已切回混合显卡、内屏能由核显驱动的情况。安装器会将该项屏蔽 Nouveau 的参数带入硬盘系统。独显直连时优先用第一项。如果第一项黑屏，试第四项 Console recovery。第五项是串口诊断。两种诊断模式均不启用 SSH。
- 进入桌面后点右上角 Wi-Fi 选择网络，或插网线。备用方式为终端运行 `iwctl`，用 `device list` 核对设备。本机之前使用 wlp0s20f3。依次输入 `station wlp0s20f3 scan`、`station wlp0s20f3 get-networks`、`station wlp0s20f3 connect "网络名"` 和 `exit`。按提示输入无线密码。
- 按 Win + Ctrl + L 锁定硬盘系统，运行 `scrap-manual` 阅读八章维修手册。按 Win + F1 查看网络地址、SSH 主机指纹和平台模式。电源菜单可以关机，终端也可以运行 `doas poweroff`。运行 `doas g15-hardware` 查看驱动绑定和固件提示。

## 桌面与电源

直接从 tty1 进入 dwl。没有图形登录管理器。硬盘启动时先在 tty1 登录。Win + Enter 新建终端，Win + P 启动应用，Win + B 打开 Firefox，Win + Shift + E 打开目录的默认应用（初始为 Thunar），Win + W 选择网络，Ctrl + Space 切换输入法。首次启动 Rime 可能需要等待初始化。Win + 1 到 9 切换工作区，Win + Shift + C 关闭窗口，Win + Shift + Q 退出桌面。重新进入用 `g15-desktop`。点击音量调节，滚轮增减音量，右键静音。

/etc/tlp.d/90-g15.conf 将交流电和电池默认都设为 BAL。用 `cat /sys/firmware/acpi/platform_profile` 核对实际状态，预期 balanced。没有修改风扇控制曲线和温度保护。独显直连看不到 Intel UHD 属于已知情况。

## 管理连接

标准启动时，仅 Dell G15 5511 在 192.0.2.x 局域网建立监听。TCP 2222 只接受 192.0.2.10 上配对的台式机 Ed25519 公钥，登录名为 live 或安装时创建的非 root 账号。禁用密码、root 登录和转发。Live 管理员可以免密提权，硬盘系统的 doas 需要本地密码。请保管好台式机及其专用私钥。若要关闭服务，用 `doas dinitctl disable g15-remote`。地址发生变化时可用 `doas dinitctl restart g15-remote` 以及 `g15-ssh-status`。

每次 Live 启动都生成新主机密钥，硬盘安装时生成一对独立、持久的主机密钥。首次连接请将台式机显示的 SHA256 指纹与 Win + F1 的 Host 行逐字比对。无需传送照片或密钥。镜像中仅含登录用的公钥。仅在可信局域网开启远程管理。

## 个人配置

Live 和硬盘系统均直接使用明文配置。开机后联网，点击 Codex 即可启动。点击顶栏的代理菜单可查看状态或开关代理。镜像内含代理节点凭据，能读取 U 盘或 ISO 的人也能取出这些信息。仅供本人使用，请勿上传或分享。Linux 文件权限限制其他普通账户访问，无法防止离线读取。

- 直接使用台式机 /home/builder/.codex/config.toml 和对应模型目录，按新用户名修改家目录和模型目录引用。没有复制登录库或环境中的 API 密钥。配置里的 MCP 服务、插件和项目目录引用保留，但对应程序和文件未迁移。
- Live 配置存放在 /home/live/.codex/config.toml 。若硬盘用户名取 builder，则配置位于 /home/builder/.codex/config.toml 。点击 Codex 或运行 `g15-codex`，若缺少提供商的环境变量，会提示隐藏输入本次会话的密钥。若已自行设置该环境变量，直接运行 `codex` 即可。`codex --version` 可以离线运行。
- /var/lib/g15-mihomo/config.yaml 由当前生效的 Clash Verge 文件生成，保留节点、策略组、规则、DNS、TUN 和本机混合端口 7897。去掉桌面 GUI 的控制接口，家中 192.0.2.0/24 从 TUN 排除，避免中断 SSH。Mihomo 由 dinit 以独立账号和 CAP_NET_ADMIN 运行。默认随系统启动。可用 `g15-proxy status`、`g15-proxy off`、`g15-proxy on` 查看、停止或启动。开启和关闭会同步下次开机行为。该快照不含 Clash Verge 的图形界面、运行时缓存和订阅自动更新任务。

## 安装

先备份，核对硬盘和分区后从顶栏「电源」选择「安装到硬盘…」，或运行 `g15-install`。命令仅在 Live 中提供。安装器支持 NVMe、GPT、UEFI、ext4 根分区和 FAT EFI 系统分区。不自动缩容或删除已有分区，没有磁盘加密、交换分区或休眠到磁盘。不要为了识别硬盘随意更改原系统的 RAID 或 AHCI 设置。

1. 方式 1 只适用于确认空白的 NVMe，至少 12 GiB。写入 GPT、1 GiB EFI 分区，并将剩余空间格式化为 ext4。没有检测到签名不能保证没有重要数据。
2. 方式 2 使用同一 NVMe 上预先准备的空 ext4 分区（至少 10 GiB）和 FAT EFI 分区。拒绝非空根分区及已存在的 /boot/efi/EFI/SCRAP 目录，不格式化原分区。没有空分区时请先退出并另行规划。
3. 只有按屏幕提示键入 INSTALL 加实际整盘路径才会写盘。确认前按空回车可以取消。安装器向选定的 EFI 分区添加 GRUB，并请求创建 SCRAP 启动项。原系统通过 F12 启动。设置个人密码。看到 Installation complete 后运行 `doas poweroff`，关机后拔掉 U 盘再开机。若固件拒绝启动项，可手选 /EFI/SCRAP/grubx64.efi 。安装日志在 /var/log/g15-install.log 。

## 维护

`apk list --installed` 查看软件清单。直接依赖在 /etc/apk/world ，固件清单在 /usr/share/g15/firmware.tsv ，许可证位于 /usr/share/g15/licenses ，内核配置见 /boot/config-6.18.66-1-g15 。官方滚动仓库不会自动维护这些自编包。升级前先用 `doas apk upgrade --simulate` 检查，保留可以回退的启动盘。
