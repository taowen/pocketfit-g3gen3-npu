# Pocket FIT NPU 技术说明

## 已验证设备

| 项目 | 实测值 |
| --- | --- |
| 设备 | AYANEO Pocket FIT，SG8350P，SoC ID 682 |
| 固件 | Android 14，`01.00_20251218_private_user`，`eng.scm.20251218.030651` |
| 内核 | `6.1.75-android14-11-maybe-dirty`，ARM64 |
| 推理 | QNN 2.40.0，HTP V75，量化 ReLU，两组输入各 128 个输出逐项正确 |

已验证一台设备，实测时 SELinux 为 permissive。脚本不改 SELinux、系统分区或启动镜像。加载内核模块可能导致设备重启，先保存正在使用的内容。安装器会核对固件指纹、内核版本和 SoC ID。

## 给自己的原生程序使用

先运行一次 `install`。将 ARM64 Android 可执行文件推送到掌机并赋予执行权限，再通过兼容启动器运行，例如：

```sh
adb -s SERIAL push my_inference /data/local/tmp/my_inference
adb -s SERIAL shell chmod 755 /data/local/tmp/my_inference
adb -s SERIAL shell "xsu -c '/data/local/pocketfit-htp/profile /data/local/tmp/my_inference'"
```

程序需要使用 QNN HTP 后端。启动器为子进程设置 `LD_LIBRARY_PATH` 和 `ADSP_LIBRARY_PATH`。它在私有挂载命名空间内让 QNN 读到兼容的 SoC ID 557，然后降到 Android shell UID 执行程序。原生程序、模型和输出目录需要对该 UID 具有相应权限。设备其他进程继续读取真实 ID 682。

## 原理与验收

1. 原厂驱动和 CDSP 固件已经随设备出厂，但运行时设备树中的 CDSP 节点标记为 `no`。模块检查板型、SoC 和寄存器范围后，使用节点已有的资源注册 platform device，由 `qcom_q6v5_pas` 驱动接管。
2. 脚本按设备名称找到 remoteproc，启动 `cdsp.mdt`，等待 FastRPC 通道和 `vendor.cdsprpcd`。设备号不作固定假设。
3. QNN 2.40.0 对真实 ID 682 报 `No Snapdragon SOC detected`。兼容启动器只调整测试进程看到的设备 ID，计算仍在本机执行。运行库、V75 Stub、Skel 和 Prepare 均来自同版 AAR。
4. 测试只打开 `libQnnHtp.so`，创建、编译并执行量化 ReLU 图，检查两组不同输入的全部输出。它验证 HTP 路径和数值正确性，未测量大型模型的兼容性或吞吐量。

## 从源码构建

发布构建使用 Windows PowerShell、Python 3.10、Git、Android NDK `27.0.12077973`，以及指向 Android SDK 的 `ANDROID_HOME`。在仓库根目录运行：

```powershell
python scripts/kernel-inputs.py --serial SERIAL
./scripts/build-module.ps1
./scripts/build-test.ps1
Get-FileHash build/pocketfit_cdsp.ko,build/profile,build/htp_relu -Algorithm SHA256
```

`kernel-inputs.py` 从设备读取原厂模块和嵌入的内核头文件；模块构建使用这些头文件、内核配置和原厂模块的符号 CRC。`build-test.ps1` 获取固定提交的高通 QNN API 头文件，再用 NDK 编译兼容启动器和验收程序。将输出与 [SHA256SUMS](SHA256SUMS) 对照。安装器优先使用哈希匹配的本地构建。具备该内核完整构建树的开发者也可以使用 [Kbuild](module/Kbuild) 构建模块。

本项目代码使用 GPL-2.0-only。高通运行库、SDK 头文件和设备固件沿用各自的许可，仓库和 Release 只分发本项目的源码或构建产物。[高通 QNN 2.40.0 发布包](https://repo.maven.apache.org/maven2/com/qualcomm/qti/qnn-runtime/2.40.0/) · [QNN API 头文件来源](https://github.com/qualcomm/geniex-qairt-plugin/tree/33efbf95624e58adbffac7d70090920603753acc/qnn-api)
