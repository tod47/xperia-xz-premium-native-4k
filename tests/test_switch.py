"""Run the release script offline, replacing Android services with local stubs."""
from pathlib import Path
import subprocess
import tempfile

script = Path("app/Mode.sh").read_text().replace(
    "fb=/sys/class/graphics/fb0", "fb=."
).replace("PATH=/system/bin:/vendor/bin", "PATH=/bin:/usr/bin")
mock = r"""
id(){ echo "$uid"; }
sleep(){ :; }
sync(){ :; }
getprop(){
 case "$1" in
 ro.product.model) echo G8142;;
 vendor.display.fb_width) echo "$fw";;
 vendor.display.fb_height) echo 3840;;
 init.svc.vendor.hwcomposer-2-1) echo running;;
 init.svc.bootanim) echo stopped;;
 esac
}
cmd(){
 case "$2" in
 get-user-preferred-display-mode) echo "User preferred display mode: 2160 3840 60.000004";;
 set-user-preferred-display-mode) echo "$3 $4" >>requests; echo U:2160x3840p-60 >mode;;
 esac
}
abx2xml(){
 [ "$saved" = yes ] || return 1
 echo '<display unique-id="local:0">
 <resolution-width>2160</resolution-width>
 <resolution-height>3840</resolution-height>
 </display>'
}
wm(){
 case "$1:$2" in
 size:) sed 's/U:/Physical size: /;s/p-60//' mode; cat override;;
 size:reset) : >override;;
 size:1080x1920) echo 'Override size: 1080x1920' >override;;
 density:) echo "Physical density: $(cat density)";;
 density:reset) [ "$fail" = no ] || return 1; echo 410 >density;;
 density:820) echo 820 >density;;
 *) exit 98;;
 esac
}
dumpsys(){ echo "mActiveSfDisplayMode=width=2160, height=3840, xDpi=$ppi.8, yDpi=$ppi.1"; }
setprop(){ echo "$*" >>props; }
"""


def run(target, expected, *, ppi=806, uid=0, fw=2160, saved="yes",
        fail="no", panel=2160, low=False):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "modes").write_text("U:1080x1920p-60\nU:2160x3840p-60\n")
        (p / "mode").write_text(f"U:{panel}x{panel*16//9}p-60\n")
        (p / "density").write_text("410" if low else "820")
        (p / "override").write_text("Override size: 1080x1920\n" if low else "")
        for name in ["props", "requests"]:
            (p / name).touch()
        args = f"uid={uid}; fw={fw}; saved={saved}; fail={fail}; ppi={ppi}; set -- {target}\n"
        r = subprocess.run(["sh", "-c", args + mock + script], cwd=p, timeout=5)
        assert r.returncode == expected, (target, expected, r.returncode)
        assert (p / "props").read_text().strip() == (
            "ctl.restart vendor.hwcomposer-2-1" if expected == 17 else "")
        assert all(line == "2160 3840" for line in (p / "requests").read_text().splitlines())
        if expected in (0, 17, 18, 73):
            assert (p / "mode").read_text().strip() == "U:2160x3840p-60"
            small = target == 1080 and expected == 0
            assert int((p / "density").read_text()) == (410 if small else 820)
            assert bool((p / "override").read_text()) == small
        print(target, expected, "OK")


run(1080, 0)
run(2160, 0, low=True)
run("probe", 0, low=True)
run("probe", 18, ppi=403)
run("vr", 17, ppi=403)
run("vr", 0)
run("vr", 16, ppi=900)
run("vr", 13, ppi=403, saved="no")
run(2160, 0, panel=1080)
run(1080, 73, fail="yes")
run(1440, 12)
run(2160, 12, fw=1080)
run(2160, 11, uid=2000)
