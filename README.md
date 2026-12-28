# Xperia XZ Premium Native 4K

在 **Sony Xperia XZ Premium 双卡版 G8142** 上启用原生 4K。分辨率切换 2.1.0 让面板和合成器保持 4K，日常可降低 Android 渲染分辨率，观看 VR 时可在手机上校准物理像素密度。

[下载 2.1.0](https://github.com/tod47/xperia-xz-premium-native-4k/releases/tag/v2.1.0) · [内核补丁](kernel/maple-id6.patch) · [本地构建](kernel/build.py) · [English summary](#english-summary)

| 渲染模式 | Android 渲染尺寸 | 面板输出 | 界面密度 |
|---|---|---|---|
| 1080p | 1080 × 1920 | 2160 × 3840 · 60 Hz | 410 DPI |
| 4K | 2160 × 3840 | 2160 × 3840 · 60 Hz | 820 DPI |

> **实验性修改，仅在一台 G8142 上验证。** 测试系统为 LineageOS 21.0-20240616-UNOFFICIAL-maple_dsds，Android 14，4.4.302-whatawurst+，面板 ID 6，已有 Magisk 30.6。其他面板、ROM、内核和 G8141 未验证。错误镜像可能导致黑屏、无法开机或数据丢失。请不要上传或使用他人的 boot 镜像。

## 已有双模式内核

1. 先按下文核对第六版双模式内核和 2160 × 3840 合成尺寸。仅装 APK 无法为单模式内核增加 4K。旧版用户若处在物理 1080p 模式，请先在旧版恢复并验证全屏 4K。
2. 安装上方发布页中的 APK，打开「分辨率切换」。请先检查 [Mode.sh](app/Mode.sh)，确认信任后再通过 Magisk 授权。
3. 点「1080p 渲染」或「4K」调整界面。与 2.0.1 相比，日常切换不再请求物理 1080p，也不改写合成器宽高或重载显示服务。这样可以避免把 1080p 面板首选项与 4K 合成尺寸一起保存。卸载前建议切回 4K，Android 会保留渲染覆盖设置。

### VR 双眼画面偏小

当 4K 面板仍向应用报告约 403 ppi，VR 播放器可能把屏幕估得过大。在测试机上，刷新显示服务后读数恢复到约 807 × 806 ppi。这里的物理密度与控制界面大小的 820 DPI 分开计算。

点「校准 4K VR」恢复 4K 渲染并检查密度。检测到上述异常时才提示刷新。**先保存工作，确认刷新会关闭运行中的应用并返回锁屏。** 解锁后重新打开工具核对密度，再打开播放器。正常读数不会触发刷新，未知读数会停止。应用不会在开机时自动运行，冷启动后若复发可再次校准。

## 从单模式内核开始

需要已解锁且可恢复的测试机、可用的 ADB 与 Fastboot、自己的完整启动分区备份，以及与本项目匹配的内核和 Magisk ramdisk。先确认有独立于屏幕和 Android 的恢复路径。没有这些条件时请止步于源码检查。**本仓库不分发启动镜像，也不自动写入分区。**

### 1. 检查设备并备份

以下示例适用于 macOS / Linux。只连接目标设备，或设置 ANDROID_SERIAL 指定设备。读取启动分区需要支持 Root 调试的 ROM。不要公开备份和设备标识。

```sh
adb devices -l
adb root
adb wait-for-device
adb shell getprop ro.product.model
adb shell getprop ro.lineage.version
adb shell cat /sys/class/graphics/fb0/msm_fb_panel_info
adb shell cat /sys/class/graphics/fb0/modes
```

确认型号、版本和 panel_name=6 一致后，选择一个全新的私有目录，核对设备端和本地 SHA-256 相同。将备份另存到安全位置。

```sh
umask 077
mkdir -p build
( set -C; adb exec-out cat /dev/block/bootdevice/by-name/boot > build/original.img )
adb shell sha256sum /dev/block/bootdevice/by-name/boot
shasum -a 256 build/original.img
```

### 2. 构建第六版

实测环境为 Python 3.13、上游 dtc 1.7.2 和 patch。可用 DTC 环境变量指定 dtc 的绝对路径。在仓库根目录运行：

```sh
python3 kernel/build.py build/original.img build/maple-v6.img
```

构建器核对 Android boot v0 头、内核及附加设备树哈希、目标指令、面板 DTB、Magisk 目录及重打包结果。未知输入会被拒绝。不要删除检查来适配其他 ROM。通过检查也不能证明其他设备可用。

- [设备树补丁](kernel/boot-dts.patch) 为 ID 6 两路 DSI 恢复 4K 时序及 DSC，保留 1080p 默认启动。
- [内核构建器](kernel/build.py) 为已知 ARM64 映像中 mdss_dsi_cmdlist_commit 的间接调用增加空函数指针检查，复用一处跟踪调用的空间。修复针对切换期间遇到的空回调崩溃。
- [启动配置](kernel/maple-display.rc) 在已有 Magisk 的 overlay.d 中设置合成器宽高。仅设置物理模式时，曾出现把左上角 1080 × 1920 放大到整个 4K 屏幕的故障。

### 3. 先从内存启动

保存工作并确认本机 Fastboot 恢复可用。工具仅接受与当前分区一致的 64 MiB 备份和能在本地重新生成的镜像。将 SERIAL 替换为自己的设备序列号。启动时可能需要在电脑上允许 USB 配件连接。

```sh
python3 tools/temporary_boot.py SERIAL build/original.img build/maple-v6.img
```

启动后先检查屏幕。如果合成范围不正确，保持 ADB 连接。可通过以下命令请求已验证的显示模式，前提是系统确实列出了两种模式，且 vendor.display.fb_width 和 fb_height 分别为 2160 和 3840。

```sh
adb shell cmd display set-user-preferred-display-mode 2160 3840 60.000004 0
adb shell wm size
# 仅当物理尺寸已经为 2160x3840 时执行
adb shell wm density 820
python3 tools/verify.py 2160
```

亮屏并打开切换应用，在 4K 渲染下使用参数 2160。校验工具的 1080 参数仅适用于旧版物理 1080p，不适用于 2.1.0 的逻辑覆盖。它检查物理尺寸、DPI、合成范围及图层源和目标矩形。动态壁纸或其他图层可能使结果不确定。必须另行目视检查锁屏、桌面四角、触控、横竖屏和多次息屏唤醒。截图完整和系统报告亮屏都不足以证明实体屏显示正常。

### 4. 安装和恢复边界

临时启动不写 boot，但 Android 首选模式和 DPI 可以跨重启保留。需要回退时，先清除显示偏好。仅在原 boot 分区未修改的临时测试中，重启就会加载原内核。

```sh
adb shell cmd display clear-user-preferred-display-mode 0
adb shell wm size reset
adb shell wm density reset
adb reboot
```

本机正式验证采用 Fastboot 仅写入 boot，再回读比较镜像字节和补零到分区大小后的哈希。临时版曾正常而正式刷入黑屏，不能假设二者等价。**只有确认本机是非 A/B 的 G8142、已多次临时验证、具备已核验备份和独立恢复能力时**，才考虑手动执行以下步骤。不要锁回引导程序或写入其他分区。

```sh
adb reboot bootloader
fastboot -s SERIAL getvar product
# 确认 G8142 和本机镜像无误后单独执行
fastboot -s SERIAL flash boot build/maple-v6.img
fastboot -s SERIAL reboot
```

正式写入后如黑屏且 ADB 可用，先清除上述三个显示设置，再进入 Fastboot。核对设备型号和备份哈希后，用同一台设备的原始镜像恢复：

```sh
fastboot -s SERIAL flash boot build/original.img
fastboot -s SERIAL reboot
```

恢复后关闭临时开启的 Root 调试。系统更新可能覆盖内核，不要跨版本复用镜像。

## 构建应用与运行测试

需要 JDK 17、Android SDK、Build Tools 36.0.0、zip 和 Bash。设置 ANDROID_HOME 和 JAVA_HOME。默认平台目录为 android-37.0，可用 ANDROID_PLATFORM 指定已安装的平台。默认生成本地开发签名，不能覆盖发布版。正式构建可设置 SIGNING_KEY 指向自有密钥库，签名工具将提示输入密码。

```sh
./app/build.sh
adb install -r build/switch.apk
python3 -m unittest discover -s tests -p test_display.py
python3 tests/test_switch.py
```

测试包含四分之一屏、密度不匹配、息屏无数据、未知镜像、渲染切换失败回退、首选模式未保存、VR 校准确认和权限拒绝。应用只支持受测设备的两种模式。它不会下载镜像、修改 boot 或在后台常驻。

## 实测与移植

| 检查 | 单台 G8142 的结果 |
|---|---|
| 第六版临时启动 | 两次自动进入完整 4K，三轮息屏唤醒通过 |
| 正式写入 | 分区回读吻合，用户确认显示和触控正常 |
| 应用 2.0.1 | 4K → 1080p → 4K，两个方向都核对了全屏范围、DPI 和实体画面 |
| 应用 2.1.0 | 两轮 1080p 渲染与 4K 渲染切换，面板与合成器保持 4K。实机刷新后双眼覆盖范围恢复，模拟异常密度验证确认分支 |
| 尚未覆盖 | 长时间 VR、正对银幕的观影效果、其他硬件、系统升级、2.1.0 冷启动 |

[内核源码补丁](kernel/maple-id6.patch) 面向 [whatawurst 的 lineage-21 基线](https://github.com/whatawurst/android_kernel_sony_msm8998/tree/267bc39c46e5ea83ee28749b973bbbf353974139)。已检查补丁能应用于两个对应源文件。源码路径保留原跟踪调用，尚未重新编译或上机验证。实机使用的是上面的本地镜像构建路径，两条路径不要叠加使用。

面板时序来自 [Sony 历史版设备树](https://github.com/whatawurst/android_kernel_sony_msm8998/blob/b083c25b25fd84bf53a478ad6f1651f43b6a3f90/arch/arm/boot/dts/qcom/dsi-panel-maple.dtsi)，Copyright © 2016 Sony Mobile Communications Inc. 驱动上下文来自 [mdss_dsi_host.c](https://github.com/whatawurst/android_kernel_sony_msm8998/blob/267bc39c46e5ea83ee28749b973bbbf353974139/drivers/video/fbdev/msm/mdss_dsi_host.c)，Copyright © 2012–2018, 2020 The Linux Foundation，含 © 2017 Sony Mobile Communications Inc. 修改。项目以 [GPL-2.0-only](LICENSE) 发布。独立社区实验，与 Sony 和 LineageOS 无隶属关系。

## English summary

Version 2.1.0 keeps the panel and compositor at 2160 × 3840 at 60 Hz and switches Android rendering between 1080p and 4K. Tested on one Xperia XZ Premium G8142, panel ID 6, LineageOS 21 build 20240616, Magisk 30.6. Requires root and the compatible v6 configuration. Restore physical 4K before upgrading from 2.0.1.

If VR views appear too small, use the 4K VR calibration button. It restores 4K rendering and checks for stale physical density near 403 ppi. Only a confirmed refresh restarts the display stack, closes apps and returns to the lock screen. Save your work first. Recheck for approximately 806 ppi after unlocking. This check does not run automatically at boot.

Build locally from your own verified backup. The experimental builder checks an exact kernel and device tree. Never bypass these checks. Only attempt a RAM boot with an independent recovery plan. A successful RAM boot does not guarantee a successful permanent boot. No boot image or signing key is distributed. The separate source patch has only been checked for clean application.
