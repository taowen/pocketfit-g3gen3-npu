from pathlib import Path
import struct
import subprocess
import os

directory = Path(__file__).resolve().parents[1] / "build/kernel"
toolchain = Path(os.environ["ANDROID_HOME"]) / "ndk/27.0.12077973/toolchains/llvm/prebuilt/windows-x86_64/bin"


def versions_section(module):
    data = module.read_bytes()
    if not data.startswith(b"\x7fELF\x02\x01"):
        raise ValueError(f"Expected a little-endian ELF64 module: {module}")
    offset, = struct.unpack_from("<Q", data, 40)
    size, count, names_index = struct.unpack_from("<HHH", data, 58)
    headers = [struct.unpack_from("<IIQQQQIIQQ", data, offset + index * size)
               for index in range(count)]
    names_offset, names_size = headers[names_index][4:6]
    names = data[names_offset:names_offset + names_size]
    for header in headers:
        start = header[0]
        if names[start:names.index(b"\0", start)] == b"__versions":
            offset, size = header[4:6]
            return data[offset:offset + size]
    return b""


crcs = {}
for module in directory.glob("stock-*/*.ko"):
    for crc, padded_name in struct.iter_unpack("<Q56s", versions_section(module)):
        name = padded_name.rstrip(b"\0").decode()
        if crcs.setdefault(name, crc) != crc:
            raise ValueError(f"Inconsistent stock CRC for {name}")

undefined = subprocess.check_output(
    [toolchain / "llvm-nm.exe", "-u", directory / "pocketfit_cdsp.o"], text=True)
symbols = ["module_layout", *(line.split()[-1] for line in undefined.splitlines())]
versions = ",\n".join('{ 0x%08x, "%s" }' % (crcs[name], name) for name in symbols)
(directory / 'pocketfit_cdsp.mod.c').write_text("""
#include <linux/module.h>
#define INCLUDE_VERMAGIC
#include <linux/vermagic.h>
MODULE_INFO(vermagic, VERMAGIC_STRING);
MODULE_INFO(name, KBUILD_MODNAME);
MODULE_INFO(depends, "");
__visible struct module __this_module __section(".gnu.linkonce.this_module") = {
    .name = KBUILD_MODNAME,
    .init = init_module,
    .exit = cleanup_module,
    .arch = MODULE_ARCH_INIT,
};
static const struct modversion_info versions[] __used __section("__versions") = {
"""+versions+"\n};\n")
