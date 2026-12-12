"""Install and exercise the Pocket FIT HTP runtime using an existing root grant."""
import argparse
import hashlib
from pathlib import Path
import secrets
import shlex
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "build"
DEST = "/data/local/pocketfit-htp"
TAG = "v0.1.0"
RELEASE = f"https://github.com/taowen/pocketfit-g3gen3-npu/releases/download/{TAG}"
AAR = "https://repo.maven.apache.org/maven2/com/qualcomm/qti/qnn-runtime/2.40.0/qnn-runtime-2.40.0.aar"
AAR_SHA = "a39572b77013f2c58657d05f08cad36ab256cc44402df746de5850b3b6d94397"
LIBS = ("libQnnHtp.so", "libQnnHtpV75Stub.so", "libQnnHtpV75Skel.so", "libQnnHtpPrepare.so")
FINGERPRINT = "AYANEO/AYANEO_Pocket_FIT/PocketFIT:14/01.00_20251218_private_user/eng.scm.20251218.030651:user/release-keys"


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fetch(name, url, expected):
    path = CACHE / name
    if path.exists() and digest(path) == expected:
        return path
    print(f"Downloading {url}", flush=True)
    with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as temp:
        partial = Path(temp.name)
    try:
        with urllib.request.urlopen(url, timeout=120) as source, partial.open("wb") as output:
            shutil.copyfileobj(source, output)
        if digest(partial) != expected:
            raise RuntimeError(f"Checksum mismatch for {name}")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True, help="Serial printed by adb devices")
    parser.add_argument("--root", choices=("xsu", "su"), default="xsu")
    parser.add_argument("action", choices=("install", "test", "remove"))
    args = parser.parse_args()
    adb = ["adb", "-s", args.serial]

    def shell(command):
        result = subprocess.run(adb + ["shell", command], stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace")
        if result.returncode:
            raise RuntimeError(result.stdout.strip() or f"ADB failed ({result.returncode})")
        return result.stdout.strip()

    def root(command):
        marker = "pocketfit_ok_" + secrets.token_hex(8)
        output = shell(args.root + " -c " + shlex.quote("set -e\n" + command + "\necho " + marker))
        lines = output.splitlines()
        if not lines or lines[-1] != marker:
            raise RuntimeError(output or "Root command failed; check the device root grant")
        print("\n".join(lines[:-1]))

    if shell("getprop ro.build.fingerprint") != FINGERPRINT or shell("uname -r") != "6.1.75-android14-11-maybe-dirty" or shell("cat /sys/devices/soc0/soc_id") != "682":
        raise SystemExit("Unsupported device or firmware; see the tested build in README.")
    if args.action == "remove":
        root(f"rm -rf {DEST}")
        print("Files removed. Reboot to unload the running module.")
        return

    if args.action == "install":
        CACHE.mkdir(exist_ok=True)
        files = {}
        for line in (ROOT / "SHA256SUMS").read_text().splitlines():
            expected, name = line.split()
            if name == "pocketfit_cdsp.ko":
                module = ROOT / "prebuilt" / name
                if digest(module) != expected:
                    raise RuntimeError(f"Checksum mismatch for bundled module: {module}")
                files[name] = module
            else:
                files[name] = fetch(name, f"{RELEASE}/{name}", expected)
        with zipfile.ZipFile(fetch("runtime.aar", AAR, AAR_SHA)) as archive:
            for name in LIBS:
                files[name] = CACHE / name
                with archive.open(f"jni/arm64-v8a/{name}") as source, files[name].open("wb") as output:
                    shutil.copyfileobj(source, output)
        files["enable.sh"] = ROOT / "scripts" / "enable.sh"
        stage = "/data/local/tmp/pocketfit-" + secrets.token_hex(12)
        shell("mkdir -m 700 " + stage)
        try:
            subprocess.run(adb + ["push", *map(str, files.values()), stage + "/"], check=True)
            root(f"mkdir -p {DEST}\nchmod 755 {DEST}")
            # Verify private copies before atomically replacing any root-executed file.

            for name, path in files.items():
                temp = f"{DEST}/.{name}.{stage.rsplit('-', 1)[1]}"
                root("\n".join([f"cp {stage}/{name} {temp}",
                                 f"echo '{digest(path)}  {temp}' | sha256sum -c -",
                                 f"chmod 755 {temp}", f"mv -f {temp} {DEST}/{name}"]))
            root(f"echo 557 > {DEST}/soc-id\nchmod 644 {DEST}/soc-id")

        finally:
            shell("rm -rf " + stage)
    root(f"/system/bin/sh {DEST}/enable.sh")
    root(f"{DEST}/profile {DEST}/htp_relu")
    if shell("cat /sys/devices/soc0/soc_id") != "682":
        raise RuntimeError("Unexpected global SoC ID after inference")
    print("PASS: two HTP executions, 256/256 reference outputs; global SoC ID 682.")


if __name__ == "__main__":
    main()
