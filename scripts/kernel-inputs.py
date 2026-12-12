"""Collect the build inputs from the stock device without changing its state."""
import argparse
import io
import lzma
from pathlib import Path
import shutil
import subprocess
import tarfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--serial", required=True)
args = parser.parse_args()
adb = ["adb", "-s", args.serial]
dest = Path(__file__).resolve().parents[1] / "build/kernel"
dest.mkdir(parents=True, exist_ok=True)
for remote, name in [
    ("/system_dlkm/flatten/lib/modules/kheaders.ko", "kheaders.ko"),
    ("/vendor_dlkm/lib/modules/.", "stock-vendor"),
    ("/system_dlkm/lib/modules/.", "stock-system"),
]:
    subprocess.run([*adb, "pull", remote, str(dest / name)], check=True)

module = (dest / "kheaders.ko").read_bytes()
payload = module[module.index(b"\xfd7zXZ\x00"):]
archive = lzma.LZMADecompressor().decompress(payload)
headers = dest / "headers"
with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
    for entry in tar:
        path = (headers / entry.name).resolve()
        if not path.is_relative_to(headers.resolve()):
            raise ValueError(entry.name)
        if entry.isdir():
            path.mkdir(parents=True, exist_ok=True)
        elif entry.isfile():
            with tar.extractfile(entry) as source, path.open("wb") as output:
                shutil.copyfileobj(source, output)
        else:
            raise ValueError(f"Unexpected archive entry {entry.name}")
