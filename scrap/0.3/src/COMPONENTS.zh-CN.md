# SCRAP 0.3 从手头的事查到源码

这套系统按一人维护设计。先定位哪个程序做了这个动作，再决定要改个人配置、服务启用项，还是包的编译方式。先拿自己能验证的一件事开刀。

## 主动选择的 87 个包

下面按职责列出 /etc/apk/world 里的正向选择，精确版本和 19 个排除项看[直接清单](/home/builder/G15-5511/v0.3/release/audit/world)。clang 和 lld 是由 llvm-clang 和 llvm-lld 提供的名字。其余依赖由 APK 解析，包括手册、翻译、用户服务和共享库。

| 要做的事 | 直接选择 | 不再提供时会影响什么 |
| --- | --- | --- |
| 安装和升级 | base-full-minimal chimera-repo-user | 基础命令、musl、dinit、APK 和 user 软件源 |
| 从内置盘启动 | linux-g15 base-kernel initramfs-tools grub-x86_64-efi efibootmgr | 内核、初始内存盘、EFI 启动文件和启动项 |
| 识别硬件和散热 | g15-profile firmware-g15 firmware-g15-initramfs-tools iucode-tool tlp | 设备固件、早期微码、平台节能策略和本机诊断 |
| 查看驱动和处理分区 | pciutils usbutils util-linux-dmesg util-linux-lscpu util-linux-uuid-progs util-linux-mount util-linux-fdisk | 识别设备、看日志、按 UUID 挂载和安装前检查 |
| 维护本机文件系统 | e2fsprogs dosfstools util-linux-mkfs util-linux-fstrim | ext4、EFI FAT 和 SSD 空闲空间回收 |
| 账号与本机会话 | shadow opendoas dinit-dbus elogind-meta | 建账号、管理员操作、座席、用户服务和睡眠 |
| 查资料、备份、校时 | less file rsync chrony tzdb | 分页阅读、识别文件、复制备份、网络对时和时区 |
| 有线、Wi-Fi 和蓝牙 | dhcpcd iwd wireless-regdb iwmenu bluez | 获取地址、无线认证、无线频段限制、图形选网和蓝牙 |
| 录放声音 | pipewire pipewire-alsa pipewire-bluetooth wireplumber alsa-ucm-conf | 音频流、ALSA 接入、蓝牙音频、设备路由和声卡配置 |
| 图形加速和视频 | mesa-dri mesa-vulkan vulkan-loader intel-media-driver libva | OpenGL、Vulkan、混合模式的 Intel 视频接口 |
| 管窗口和日常动作 | wlroots0.20 dwl scrap-session foot fuzzel mako yambar brightnessctl | 平铺、终端、启动器、通知、顶栏、快捷操作和背光 |
| 输入和显示汉字 | fonts-dejavu fonts-noto-sans-cjk fcitx5 fcitx5-rime | 字形、输入法框架与拼音 |
| 锁屏和截图 | swaylock swayidle grim slurp wl-clipboard | 手动与睡前锁屏、截屏、区域选择与命令行剪贴板 |
| 管文件和移动盘 | thunar gvfs udisks mate-polkit | 文件窗口、回收站、设备挂载与图形授权 |
| 浏览、取文件和隔离进程 | firefox curl ca-certificates bubblewrap | 网页、HTTPS 信任链、下载和应用沙盒 |
| 断网写程序 | neovim git ripgrep clang lld lldb musl-devel | 编辑、版本控制、搜索、编译、链接、断点和 C 头文件 |
| 在线助手 | codex-cli scrap-codex | Codex 和当前服务商的启动入口。模型计算依赖远端 |
| 规则代理 | mihomo scrap-proxy scrap-proxy-dinit | 代理内核、开关和后台服务 |
| 远程维护 | openssh scrap-remote scrap-remote-dinit | SSH 程序、配对限制和后台服务 |

## 改一件事从哪里开始

- 风扇。先读 /sys/firmware/acpi/platform_profile，再看 /etc/tlp.d/90-g15.conf，最后查 dinit 启动的 tlp。TLP 选模式，平台固件按负载调速。
- 文件。点「文件」或 Win + Shift + E → /usr/bin/g15-menu → GIO → /home/live/.config/mimeapps.list。换账号要改自己的配置。换文件管理器不必改 dwl。
- 音量。键盘、声音按钮和滚轮 → /usr/bin/g15-menu 的 step → wpctl → WirePlumber、PipeWire。改步长只需重打 scrap-session。Win + Ctrl + L 调 swaylock，睡前锁屏由 /usr/bin/g15-session 启动的 swayidle 负责。
- 登录。账号的登录配置判断 tty1 → /usr/bin/g15-desktop 选显示设备 → dwl 启动 /usr/bin/g15-session。若程序崩溃，先查当前登录会话的 g15-session.log。用 echo "$XDG_RUNTIME_DIR" 找到所在目录。
- 移除联网选件。重新制盘时，测试变体由同一份 world 移走三组选件及配置，另加三个排除项。不需要维护第二份选包清单。现有硬盘先停相关服务，再用 apk del --simulate 观察关联包。服务生成的个人文件和家目录资料要自行备份和处理，卸包不会清走所有数据。

## 查一个看不懂的依赖

以 Thunar 为例，用 apk info --depends thunar 和 apk info --rdepends libxfce4ui 查两头。若看到 so: 开头的库要求，用[依赖表](/home/builder/G15-5511/v0.3/release/audit/dependencies.tsv)查同名 provides。表中 depends 是要求，provides 是能力，install-if 是自动安装条件。共享依赖可能同时服务于多个程序。移除前的最终判断以 APK 模拟结果为准。

[软件清单](/home/builder/G15-5511/v0.3/release/audit/packages.tsv)记录每个 APK 的版本、用途、许可标识、原始包、安装体积与 SHA-256。用 origin 查[配方索引](/home/builder/G15-5511/v0.3/release/audit/source-index.tsv)。每行有本地配方、摘要、项目主页和对应版本的出处。阅读配方里的 source、sha256、依赖和构建选项，再看同一提交的补丁。许可证字段取自包元数据，custom 字段需要读项目原文。

**保留的复杂性。** Thunar 没有面板插件，仍依赖 exo、xfconf、libxfce4ui 和旧 X 会话库。Firefox 和 GTK 等保留部分 X11 客户端库。udev 和 sd-tools 有 systemd 项目来源。GVfs 排除了七个后端，仍有 libnfs、libbluray 等间接依赖。yambar 只编译 Wayland、标签、脚本、时钟和 PipeWire 支持。系统没有 X.Org 服务端、XWayland、systemd PID 1、NetworkManager、Flatpak、glibc 兼容层、全量固件或 NVIDIA 闭源用户态驱动。

**远端的边界。** 本地 Codex 和 Mihomo 有源码与构建配方。模型权重、远端算力、网络出口和服务价格仍不由本机掌控。项目和构建步骤要保存在本地 Git。个人配置所在目录和备份介质按私有资料保管。
