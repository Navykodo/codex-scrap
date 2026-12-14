# SCRAP 0.3  废铁维修手册
Dell G15 5511 · 个人工作站 · 2026 年 12 月

往后大概率只有你一个人维护这台机器。半年后忘了今天的决定，也该能从一个动作找到负责它的程序，改完能验证，改坏能回去。先做完手头的活，再读需要的那一章。

在桌面终端输入 scrap-manual。空格翻页，/ 后输入关键词并回车，n 找下一处，q 退出。纯文本控制台若看不到中文，先运行 g15-desktop --software，或在另一台电脑上读同名文件。

一  从按电源到桌面           二  内核、驱动、固件和风扇
三  谁在后台运行             四  图形、输入和窗口
五  联网、代理和在线助手     六  软件包、源码和离线开发
七  动手改一处，再改回来     八  重做镜像和救援

文中的家目录用 /home/live 举例。安装后换成自己的家目录。构建机的工作区是 /home/builder/G15-5511/v0.3。终端命令前的 doas 表示管理员权限。

## 一  从按电源到桌面

启动盘和硬盘走两条路，最后都由 dinit 接手。

按 F12 选 UEFI U 盘 → Ventoy 正常模式 → SCRAP 第一项。GRUB 从 /live/vmlinuz 读内核，从 /live/initrd 读微码和临时根目录。内核运行 /init。它在内存中建 /new，把包仓库复制到 /new/opt/g15，用 APK 验签并解包，创建 live 用户，最后切换到新系统。耗时主要在解包，建议至少 8 GiB 内存。卡在第二步看 /new/var/log/g15-live.log，切换成功后看 /var/log/g15-live.log。

临时桌面会自动登录。这里的 doas 免密码，关机即丢失内存中的改动。把要留的文件另存到已确认的持久存储。点「电源」可关机或启动安装器。安装器先列盘，选好方式后还要输入完整确认词才动盘。没有备份时先退出。详情见 /opt/g15/README.zh-CN.md。

硬盘上，UEFI 加载 EFI 系统分区里的 /EFI/SCRAP/grubx64.efi。GRUB 按 /boot/grub/grub.cfg 载入内核和配套的初始内存盘，按 UUID 找 ext4 根，/etc/fstab 指明根和 EFI 分区。普通账号在 tty1 登录。/home/live/.profile 的同名脚本判断是否本地 tty1，再启动 /usr/bin/g15-desktop。停在命令行可以先检查 tty、id、echo "$XDG_RUNTIME_DIR"。管理员账号或远程登录不会自动开桌面。

## 二  内核、驱动、固件和风扇

先跑 doas g15-hardware。这条命令列设备、绑定的驱动和固件错误。再用 uname -r、lspci -nnk、lsusb、lsmod 区分「没找到设备」「设备没有驱动」「驱动找不到固件」。发现设备以后还要实测，例如真的录一段音、连一次网、从睡眠唤醒。

内核 6.18.66-1-g15 的 NVMe、VMD、ext4 和键盘启动路径已内建。/boot/config-6.18.66-1-g15 里 =y 为内建，=m 为模块。214 个外置模块包含之前真机加载的 142 个，也留下了热插拔、混合显卡和恢复所需的余量。不要照一次 lsmod 的输出删驱动。此内核未打开 SATA 的 ATA 栈。

/usr/share/g15/firmware.tsv 记录 27 个文件的摘要、名称和用途。文件名相对 /usr/lib/firmware。许可原文在 /usr/share/g15/licenses。AX201 用 iwlwifi，Killer E2600 用 r8169，板载音频走 SOF。i7-11800H 只带匹配的微码。固件在设备内部运行，开源驱动也可能需要厂商的二进制文件。

风扇突然变响，先看 cat /sys/firmware/acpi/platform_profile。/etc/tlp.d/90-g15.conf 把交流电、电池和未知供电都设成 BAL，预期这里是 balanced。拔插电源各看一次。若变成 performance，查 doas dinitctl status tlp 和 doas tlp-stat -s。若仍是 balanced，再查负载、温度和出风口。风扇曲线和过热保护由固件负责。

## 三  谁在后台运行

dinit 负责系统服务。用 doas dinitctl list 看现状，doas dinitctl status iwd 查一项。对应的服务文件在 /usr/lib/dinit.d，机器自己的启用链接在 /etc/dinit.d/boot.d。start 和 stop 改本次状态，enable 和 disable 还改下次启动。看完一个服务的命令、依赖、运行用户，再决定是否需要它。

turnstile 为登录用户建立运行目录和用户服务。dinitctl --user list 查看当前用户的 D-Bus、PipeWire 和 WirePlumber。声音坏了先运行 wpctl status，再用 wpctl get-volume @DEFAULT_AUDIO_SINK@ 看默认输出和静音。音频流交给 PipeWire，选择和连接设备交给 WirePlumber。蓝牙先查 doas dinitctl status bluetoothd。

elogind 管座席和睡眠。/usr/bin/g15-session 在硬盘登录后启动 swayidle，收到睡眠通知时用 swaylock 锁屏。Win + Ctrl + L 可手动锁定。先试本人密码能否解锁，再试合盖唤醒。Live 没有密码，离开时请关机。屏幕锁无法保护被人拿走的未加密硬盘。

程序通过 D-Bus 请求服务时，polkit 决定是否允许。需要你确认时由独立的 mate-polkit 弹窗询问。不认识的请求先取消。UDisks 负责卷，GVfs 把卷和回收站展示给 Thunar。盘没有出现时看 lsblk -f、udisksctl status 和 gio mount -l。拔盘前先在文件管理器里卸载，等待写入完成。

## 四  图形、输入和窗口

独显直连时由 Nouveau 管显示，Mesa 提供 NVK 和 Zink。内屏接哪块卡，由 /usr/bin/g15-desktop 读取 /sys/class/drm 下已连接的 eDP 接口判断。核显可能被固件隐藏。只有切回混合模式且内屏能由核显驱动，才选 Intel graphics。独显直连黑屏先试 Console recovery 取回文件。

dwl 通过 wlroots 管 Wayland 窗口。Win + Enter 开终端，Win + P 找应用，Win + J/K 换焦点，Win + Shift + 空格切换单窗浮动，Win + T 平铺，Win + E 全屏，Win + 数字换工作区，Win + Shift + C 关窗口。Win + Shift + Q 结束桌面会话，先保存。回到终端后用 g15-desktop 重进。

顶栏由 yambar 读取 /usr/share/g15/bar.yml 的会话副本。时钟和音量用原生模块，/usr/bin/g15-bar 读内核网络和电池状态。点「文件」与 Win + Shift + E 都调用 g15-menu files。mako 显示通知。桌面组件出错，先读 tail "$XDG_RUNTIME_DIR/g15-session.log"。

Fcitx5 接收 Ctrl + 空格，Rime 处理拼音，Noto CJK 显示汉字。首次启动稍等词典部署。fcitx5-remote 输出 2 表示输入法已激活。配置分别在 /home/live/.config/fcitx5 和 /home/live/.local/share/fcitx5/rime。运行 printf '废铁' | wl-copy，再运行 wl-paste 检查剪贴板。Firefox 用 Win + B 打开。此桌面没有 XWayland，依赖 X11 服务端的软件不能直接开窗。

## 五  联网、代理和在线助手

网线插好或点顶栏 Wi-Fi 选网。iwd 负责无线认证，dhcpcd 统一分配地址。连不上时按顺序试 iwctl station list、ip -br addr、ip route、cat /etc/resolv.conf。无线关联成功却没有地址，先查 dhcpcd。已有地址却打不开域名，再查 DNS。只看到 TUN 开，说明有本机虚拟网卡，不能据此判断上游线路通畅。

个人版默认用独立账号运行 Mihomo，规则和数据库在 /var/lib/g15-mihomo，配置是明文。g15-proxy 查看本地状态，g15-proxy off 关闭并取消开机自启，g15-proxy on 恢复。局域网 192.0.2.0/24 不进 TUN。换网络时先确认局域网网段。规则文件是制盘时的快照，不跟随台式机自动更新。

默认配对只允许特定局域网内的台式机公钥，在 2222 端口登录普通账号。Win + F1 看地址和本机指纹。每次 Live 重启会换主机身份，安装到硬盘后保存独立身份。只在可信网络开启。启动盘第二项 Local only 禁用配对登录，也不会在安装时启用它。硬盘上可用 doas dinitctl disable g15-remote 关闭。关闭前确保自己能在本机登录。

点 Codex 或运行 g15-codex。个人设置在 /home/live/.codex/config.toml。没有指定的环境变量时，启动器会隐藏输入，仅交给这次启动的进程。不要把密钥写进工程或命令历史。配置中引用的其他主机程序、插件和项目不一定已安装。客户端源码公开，模型在远端运行，断网会失去模型回答。项目、构建步骤和关键决定请保存在本地，发出代码前确认你愿意交给该服务。

## 六  软件包、源码和离线开发

/etc/apk/world 是主动选择的包和排除项，apk list --installed 才是完整清单。以顶栏为例，按以下顺序查。

    apk info --who-owns /usr/bin/g15-bar
    apk info --contents scrap-session
    apk info --depends scrap-session
    apk info --rdepends yambar
    apk del --simulate yambar

看见模拟删除牵连桌面就停手。APK 记录运行依赖，间接依赖还可能由共享库和自动安装规则引入。构建机 /home/builder/G15-5511/v0.3/release/audit/packages.tsv 给出每个包的版本、来源、许可证和哈希。按 origin 和提交号查 Chimera cports 的 template.py，自己改的包看随附配方。图形库仍带 X11 客户端和部分 Xfce 库，udev 等有 systemd 项目来源。PID 1 是 dinit。

离线试验在新建的临时目录进行。先看清当前路径，完成后把要保留的文件复制进自己的工程。

    cd "$(mktemp -d)"
    git init -q
    printf '%s\n' 'int main(void) { return 0; }' > hello.c
    nvim hello.c
    clang -g -O0 -fuse-ld=lld hello.c -o hello
    ./hello
    lldb ./hello

Neovim 按 i 编辑，按 Esc 再输入 :wq 回车保存。LLDB 依次输入 b main、run、next、continue、quit。若程序已经退出可直接 quit。用 git add hello.c 和 git commit -m '第一个离线测试' 提交。第一次提交需先为项目配置自己的 user.name 和 user.email。用 rg 搜索工程，man git 查看本地手册。额外构建工具随实际工程选择。

## 七  动手改一处，再改回来

练习一。先用 gio mime inode/directory 看默认程序，备份 /home/live/.config/mimeapps.list。用 gio mime inode/directory thunar.desktop 指定 Thunar。换成另一款已装程序的桌面入口名，就能改掉同一项。点「文件」和按 Win + Shift + E，检查两边都打开家目录。还原备份再试。无需重编 dwl。

练习二。用 less /usr/bin/g15-menu 找 step=5。键盘音量键、顶栏滚轮和声音菜单最终都走这里。先在临时目录试一个副本，无需修改系统文件。

    t=$(mktemp -d)
    sed 's/^step=5$/step=2/' /usr/bin/g15-menu > "$t/g15-menu"
    chmod +x "$t/g15-menu"
    wpctl get-volume @DEFAULT_AUDIO_SINK@
    "$t/g15-menu" louder
    "$t/g15-menu" quieter

在中间音量测试，避免碰到上下限。副本只影响直接调用它的动作。要让三个入口都改变，编辑构建机 /home/builder/G15-5511/v0.3/src/ports/user/scrap-session/files/g15-menu，增加同包 template.py 的 pkgrel，重建签名 APK，先试虚拟机。回退用先前保存的已签名包。不要手改 /usr/bin 里的包文件。家目录配置独立于包，恢复原默认值前先保存自己的改动。

## 八  重做镜像和救援

构建机 /home/builder/G15-5511/v0.3/src/world 是直接选包的唯一清单。先读 /home/builder/G15-5511/v0.3/release/recipes/README.zh-CN.md。保留上一版镜像、校验值、签名包和工程备份，在独立副本中工作。只改个人首选项无需重编内核。

构建时先在 cports 沙盒内生成要改的 APK，再用 repo.py 解析并签名离线仓库，mkram 装入微码、Live 引导和个人资料，mkiso 生成 UEFI 光盘。audit.py 查包和硬件，checkiso.py 从镜像读回启动文件。先用虚拟光盘和虚拟 Ventoy 启动，再试空白盘安装、已有分区安装、拔掉镜像重启。个人版含明文代理凭据，镜像、缓存和启动盘都留在自己手里。

硬盘起不来时从启动盘进入 Local only。先看 lsblk -f 与 blkid，按 UUID、容量和文件系统确认目标。只读取回资料时，给空挂载点挂载 ext4 要加 -o ro,noload，避免回放日志。若盘有故障，优先保全原盘，别在唯一副本上修复。确认备份能打开后再考虑修引导或重装。已有非空根分区不接受覆盖安装。

升级前先看 doas apk upgrade --simulate。定制内核、Mesa 等组件要连同依赖和固件一起测试。保留能启动的原介质、原根文件系统备份、/boot 和 EFI 分区备份。只留 GRUB 菜单不能恢复已经被替换的模块。引导恢复后按第二章逐项查设备，最后用自己的工程完整跑一次。
