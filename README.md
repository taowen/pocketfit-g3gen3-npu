# 我们让 Pocket FIT 的 NPU 回来了

AYANEO Pocket FIT G3 Gen 3 已实机跑通高通 HTP 推理。

掌机需要 root，电脑需要 Python 3.9+ 和 ADB。把 SERIAL 换成你的设备序列号：

```sh
git clone https://github.com/taowen/pocketfit-g3gen3-npu.git
cd pocketfit-g3gen3-npu
adb devices
python pocketfit.py --serial SERIAL install
```

看到 **PASS · 256/256** 就成功了。默认使用 `xsu`；用 Magisk 请加 `--root su`。重启后把 `install` 换成 `test` 再跑一次。

[预编译内核模块](prebuilt/pocketfit_cdsp.ko) · [支持的固件、接入自己的程序和源码构建](DETAILS.md)
