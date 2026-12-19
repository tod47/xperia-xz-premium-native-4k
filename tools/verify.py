"""Read-only ADB check of Maple output, scaling and split composition."""

import argparse, re, subprocess


def verify(stat, w):
    h = w * 16 // 9
    dpi = w * 410 // 1080

    def check(ok, detail):
        if not ok:
            raise ValueError(detail)

    check(
        f"Physical size: {w}x{h}" in stat and "Override size" not in stat,
        "unexpected physical or forced size",
    )
    check(
        re.search(r"\bres: \d+x\d+", stat),
        "no compositor data; wake the screen and retry",
    )
    densities = re.findall("density: ([0-9]+)", stat)
    check(densities and int(densities[-1]) == dpi, "unexpected density")
    check(
        f"\n{w}\n{h}\n" in stat
        and f"width={w}, height={h}," in stat
        and f"res: {w}x{h}" in stat,
        "mode and framebuffer disagree",
    )
    check(
        "sw421dp" in stat and "fps: 60" in stat, "unexpected UI width or refresh rate"
    )
    full = set()
    for row in stat.splitlines():
        f = [v.strip() for v in row.split("|")]
        if len(f) < 11 or f[3] not in ("Comp-1", "Comp-2"):
            continue
        size = tuple(map(int, re.findall(r"\d+", f[6])))
        if len(size) != 2 or not (w <= size[0] <= w + 32 and size[1] == h):
            continue
        src, dst = [tuple(map(int, f[i].split())) for i in (8, 9)]
        if src == dst:
            full.add(src)
        elif dst in ((0, 0, w // 2, h), (w // 2, 0, w, h), (0, 0, w, h)):
            raise ValueError("unexpected crop or scaling on full-frame layer")
    check(
        ((0, 0, w // 2, h) in full and (w // 2, 0, w, h) in full)
        or (0, 0, w, h) in full,
        "no full-size layer found; check with switcher in foreground",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("width", choices=[1080, 2160], type=int)
    args = cli.parse_args()
    stat = subprocess.check_output(
        [
            "adb",
            "shell",
            'wm size; wm density; getprop vendor.display.fb_width; getprop vendor.display.fb_height; cmd display get-user-preferred-display-mode 0; dumpsys display |grep mActiveSfDisplayMode=; am get-config|head -1; dumpsys SurfaceFlinger|grep -E "res: |Comp-1|Comp-2" |head -16',
        ],
        text=True,
        timeout=20,
    )
    try:
        verify(stat, args.width)
    except ValueError as exc:
        cli.exit(1, str(exc) + "\n")
    print(
        "Mode and crop checks passed. Verify the physical screen and touch separately."
    )
