"""Boot a locally rebuilt image into RAM on a single, explicitly selected Maple."""

import argparse, hashlib, subprocess, time, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kernel.build import build, require


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("serial")
    cli.add_argument("backup", type=Path)
    cli.add_argument("image", type=Path)
    args = cli.parse_args()

    def run(tool, *params, timeout=20):
        return subprocess.check_output(
            [tool, "-s", args.serial, *params],
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
        ).strip()

    def shell(*params):
        return run("adb", "shell", *params)

    require(shell("getprop", "ro.product.model") == "G8142", "incorrect model")
    require(
        shell("getprop", "ro.lineage.version") == "21.0-20240616-UNOFFICIAL-maple_dsds",
        "incorrect ROM",
    )
    require(
        "panel_name=6"
        in shell("cat", "/sys/class/graphics/fb0/msm_fb_panel_info").splitlines(),
        "wrong panel",
    )
    data = args.backup.read_bytes()
    require(
        len(data) == 64 * 1024**2
        and shell("sha256sum", "/dev/block/bootdevice/by-name/boot").split()[0]
        == hashlib.sha256(data).hexdigest(),
        "backup must match installed boot partition",
    )
    expected = build(data)
    require(expected == args.image.read_bytes(), "image does not match local build")
    print(
        "Temporary boot can cause a black screen or reboot. Save your work and have recovery ready."
    )
    if input("Type RAM to continue: ") != "RAM":
        return
    run("adb", "reboot", "bootloader")
    for _ in range(80):
        devices = subprocess.check_output(["fastboot", "devices"], text=True, timeout=5)
        if any(
            line.split()[:2] == [args.serial, "fastboot"]
            for line in devices.splitlines()
        ):
            break
        time.sleep(1)
    else:
        raise SystemExit("Fastboot unavailable. Check USB and accessory approval.")
    require(
        "product: G8142" in run("fastboot", "getvar", "product"),
        "wrong Fastboot product",
    )
    require(expected == args.image.read_bytes(), "image changed")
    print(run("fastboot", "boot", str(args.image.resolve()), timeout=60))


if __name__ == "__main__":
    main()
