# Fixed commands only. Arguments are supplied by the two in-app buttons.
PATH=/system/bin:/vendor/bin
[ "$(id -u)" = 0 ] || exit 11
[ "$(getprop ro.product.model)" = G8142 ] || exit 12
[ -n "$(getprop init.svc_debug_pid.vendor.hwcomposer-2-1)" ] || exit 12
fb=/sys/class/graphics/fb0
grep -qx U:1080x1920p-60 "$fb/modes" && grep -qx U:2160x3840p-60 "$fb/modes" || exit 12
case "$(cat "$fb/mode")" in
 U:1080x1920p-60) old=1080;;
 U:2160x3840p-60) old=2160;;
 *) exit 12;;
esac
fw=$(getprop vendor.display.fb_width)
fh=$(getprop vendor.display.fb_height)
case "$fw:$fh" in 1080:1920|2160:3840) ;; *) exit 12;; esac
case "$1" in 1080|2160) target=$1;; *) exit 12;; esac
trace(){ echo "$*"; }
selectmode(){
 trace "requested $1"
 if [ "$1" = 1080 ]; then h=1920; dpi=410; else h=3840; dpi=820; fi
 cmd display set-user-preferred-display-mode "$1" "$h" 60.000004 0 || return 1
 trace "mode submitted"
 i=0
 until [ "$(cat "$fb/mode")" = "U:${1}x${h}p-60" ]; do
  i=$((i+1)); [ "$i" -lt 40 ] || return 1
  sleep 0.15
 done
 trace "active $(cat "$fb/mode")"
 wm size reset || return 1
 if [ "$dpi" = 410 ]; then wm density reset; else wm density 820; fi || return 1
 sleep 0.4
 trace "$(wm size) $(wm density)"
 [ "$(wm size)" = "Physical size: ${1}x${h}" ] || return 1
 [ "$(wm density|tail -1|awk '{print $NF}')" = "$dpi" ] || return 1
 setprop vendor.display.fb_width "$1" && setprop vendor.display.fb_height "$h" || return 1
 trace "fb $(getprop vendor.display.fb_width) $(getprop vendor.display.fb_height)"
 [ "$(getprop vendor.display.fb_width):$(getprop vendor.display.fb_height)" = "$1:$h" ]
}
if selectmode "$target"; then
 if [ "$fw" != "$target" ]; then
  trace "restart"
  setprop ctl.restart vendor.hwcomposer-2-1 && exit 0
 else exit 0; fi
fi
selectmode "$old" || exit 14
exit 73
