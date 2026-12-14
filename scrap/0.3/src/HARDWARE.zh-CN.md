# Dell G15 5511 · 0.3 的硬件取舍

依据这台戴尔用早期 Live 启动时的驱动绑定、固件日志和模块清单。原始记录在 /home/builder/G15-5511/hardware/live-20261213-8Va6zo 。本版尚未在实体戴尔上启动。

| 部件 | 观测结果 | 0.3 的处理 |
| --- | --- | --- |
| CPU | Core i7-11800H，Tiger Lake-H | 保留匹配的 06-8d-01 微码，早期载入 |
| 显示 | 10de:2560，GA106M，RTX 3060，独显直连 | 保留 nouveau、NVK、Zink 和 17 个 GA106 固件文件，包括 GSP 570.144。独显直连时不再将核显不可见视作故障 |
| 核显 | BIOS 独显直连状态下隐藏 | 为切回混合模式保留 i915 和 3 个 Tiger Lake 核显固件，未验证切换 |
| 无线 | 8086:43f0，Intel AX201 | 保留 QuZ-a0-hr-b0-77 对应的单一 Wi-Fi 固件 |
| 蓝牙 | 8087:0026 | 保留 ibt-19-0-4 的 sfi 和 ddc |
| 有线 | 10ec:2600，Killer E2600，XID 541 | r8169，保留 rtl8168h-2 |
| 声音 | Tiger Lake-H SOF，ALC3254，双数字麦克风 | 保留 sof-tgl-h.ri 和 sof-hda-generic-2ch.tplg |
| 存储 | 15b7:5007，WD PC SN530 512 GB | 保留 NVMe、VMD、ext4 和 FAT 支持 |
| 散热 | 上一版交流电启动曾切入 performance，真机切到 balanced 后风扇下降 | TLP 的交流电、电池、未知供电状态均为 BAL。继续使用固件自动温控 |

本版沿用 v0.2 的 27 份固件和 214 个外置模块。142 个真机加载过的模块全部保留。未加载的模块仍覆盖混合显卡、热插拔、USB 外设、蓝牙、休眠相关功能和 TUN 等用途。内建驱动不计入模块数。

完整内核配置在 /home/builder/G15-5511/v0.3/release/audit/config-6.18.66-1-g15 。模块和固件清单在 /home/builder/G15-5511/v0.3/release/audit/modules.txt 和 /home/builder/G15-5511/v0.3/release/audit/firmware.tsv 。

每个载荷的原包、用途、摘要和许可见 /home/builder/G15-5511/v0.3/release/audit/firmware-licenses.tsv 。从签名原包重新解出文件并比对的结果在 /home/builder/G15-5511/v0.3/release/audit/firmware-checks.txt 。固件目录中的许可证档案来自上游文档包，里面也有其他器件的许可文本。文件数量按实际固件载荷统计。无线法规数据库另计。

## 戴尔上的复核次序

1. 先保持当前独显直连设置。默认项进入桌面后检查内屏、外屏、亮度、键盘和触摸板。独显黑屏时从 Console recovery 取资料。切回混合模式前，先记录 BIOS 现有设置。
2. 打开 Win + F1，分别接电和用电池检查 balanced。用 doas g15-hardware 查看没有绑定驱动的设备及固件报错。记录内核版本、PCI 或 USB ID 与错误原文，别把个人代理文件放进日志。
3. 连接 AX201、有线网络及蓝牙耳机，播放并录音。确认阵列麦克风、摄像头、扬声器、耳机插孔、键盘音量键和静音。测局域网传输，再开关代理测直连。检查对端主机指纹。
4. 先保存工程，验证手动锁屏和解锁。再测试合盖、唤醒和外屏热插拔，确认回到锁屏并能恢复网络与声音。电池供电时观察一段时间的实际温度、功耗和续航。
5. 驱动裁剪留到上述结果齐全之后。每轮只改一类驱动，保留这张已验证的救援镜像和原来的可启动环境。
