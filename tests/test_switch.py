from pathlib import Path
import subprocess as sp, tempfile

source = Path("app/Mode.sh").read_text()
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)
    (p / "modes").write_text("U:1080x1920p-60\nU:2160x3840p-60\n")
    mock = """
id(){ echo "$uid"; }
sleep(){ :; }
getprop(){ case "$1" in ro.product.model) echo G8142;; init.svc_debug_pid.vendor.hwcomposer-2-1) echo 1118;; vendor.display.fb_width) cat width;; vendor.display.fb_height) cat height;; esac; }
cmd(){ if [ "$3" != "$fail" ]; then echo "U:${3}x${4}p-60" >mode; fi; }
wm(){ if [ "$1" = size ]; then sed 's/U:/Physical size: /;s/p-60//' mode; elif [ "$2" = reset ];then echo 410 >density;elif [ -n "$2" ];then echo "$2" >density;else echo "Physical density: $(cat density)";fi; }
setprop(){ case "$1" in vendor.display.fb_width) echo "$2">width;; vendor.display.fb_height) echo "$2">height;; ctl.restart) echo "$2">restart;; esac; }
"""
    for old, target, uid, fail, expected in [
        (2160, 1080, 0, 0, 0),
        (1080, 2160, 0, 0, 0),
        (2160, 1080, 1, 0, 11),
        (2160, 1440, 0, 0, 12),
        (2160, 1080, 0, 1080, 73),
        (2160, 2160, 0, 0, 0),
    ]:
        for k, v in dict(
            width=old,
            height=old * 16 // 9,
            mode=f"U:{old}x{old*16//9}p-60",
            density=410 * old // 1080,
            restart="",
        ).items():
            (p / k).write_text(str(v) + "\n")
        r = sp.run(
            [
                "sh",
                "-c",
                f"uid={uid}; fail={fail}; set -- {target}\n"
                + mock
                + source.replace("fb=/sys/class/graphics/fb0", "fb=.").replace(
                    "PATH=/system/bin:/vendor/bin", "PATH=/bin:/usr/bin"
                ),
            ],
            cwd=p,
        )
        end = old if expected else target
        assert (
            r.returncode == expected
            and int((p / "width").read_text()) == end
            and int((p / "density").read_text()) == 410 * end // 1080
            and bool((p / "restart").read_text().strip()) == (old != end)
        ), (old, target, r)
        print(old, target, "exit", r.returncode, "OK")
