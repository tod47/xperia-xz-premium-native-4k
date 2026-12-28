# G8142 v6 only. Never write vendor framebuffer dimensions or select physical FHD.
PATH=/system/bin:/vendor/bin
[ "$(id -u)" = 0 ] || exit 11
[ "$(getprop ro.product.model)" = G8142 ] || exit 12
fb=/sys/class/graphics/fb0
grep -qx U:2160x3840p-60 "$fb/modes" || exit 12
[ "$(getprop vendor.display.fb_width):$(getprop vendor.display.fb_height)" = 2160:3840 ] || exit 12
[ "$(getprop init.svc.vendor.hwcomposer-2-1)" = running ] || exit 12
case "$1" in 1080|2160|probe|vr) target=$1;; *) exit 12;; esac
panel(){
 [ "$(cat "$fb/mode")" = U:2160x3840p-60 ] &&
 wm size | grep -qx "Physical size: 2160x3840" &&
 cmd display get-user-preferred-display-mode 0 | grep -q "2160 3840 60"
}
saved(){
 abx2xml /data/system/display-manager-state.xml - 2>/dev/null |
 sed -n '/<display unique-id="local:0">/,/<\/display>/p' |
 awk '/<resolution-width>2160<\/resolution-width>/{w=1} /<resolution-height>3840<\/resolution-height>/{h=1} END{exit !(w && h)}'
}
if ! panel || ! saved; then
 cmd display set-user-preferred-display-mode 2160 3840 60.000004 0 || exit 13
 i=0
 until panel && saved; do
  i=$((i+1)); [ "$i" -lt 15 ] || exit 13
  sleep 0.3
 done
fi
check(){
 size=$(wm size)
 density=$(wm density|tail -1|awk '{print $NF}')
 if [ "$1" = 1080 ]; then
  echo "$size" | grep -qx 'Override size: 1080x1920' && [ "$density" = 410 ]
 else
  [ "$size" = 'Physical size: 2160x3840' ] && [ "$density" = 820 ]
 fi
}
apply(){
 if ! check "$1"; then
  if [ "$1" = 1080 ]; then
   wm size 1080x1920 && wm density reset || return 1
  else
   wm size reset && wm density 820 || return 1
  fi
 fi
 sleep 0.5
 panel && check "$1"
}
if ! apply "$target"; then
 apply 2160 || exit 14
 exit 73
fi
case "$target" in probe|vr) ;; *) exit 0;; esac
# Only refresh the compositor for the specific stale FHD scale.
metrics=$(dumpsys display | grep 'mActiveSfDisplayMode=' | head -1)
case "$metrics" in
 *width=2160*height=3840*xDpi=806.*yDpi=806.*) exit 0;;
 *width=2160*height=3840*xDpi=403.*yDpi=403.*) ;;
 *) exit 16;;
esac
[ "$(getprop init.svc.bootanim)" = stopped ] && panel && saved && check 2160 || exit 13
[ "$target" = vr ] || exit 18
sync
setprop ctl.restart vendor.hwcomposer-2-1 || exit 15
exit 17
