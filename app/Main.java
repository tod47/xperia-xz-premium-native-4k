package local.xperia.reswitch;
import android.app.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.concurrent.*;
public class Main extends Activity {
  static final int BG = 0xff0b1621, CARD = 0xff172838, ACC = 0xff71e7cc, TEXT = 0xfff3f7fb,
                   SUB = 0xffafc2d2;
  boolean busy = false;
  String note = "";
  int dp(int n) {
    return Math.round(n * getResources().getDisplayMetrics().density);
  }
  GradientDrawable bg(int color, int radius) {
    GradientDrawable g = new GradientDrawable();
    g.setColor(color);
    g.setCornerRadius(dp(radius));
    return g;
  }
  LinearLayout box(LinearLayout parent, int top, int color, int pad) {
    LinearLayout b = new LinearLayout(this);
    b.setOrientation(LinearLayout.VERTICAL);
    b.setBackground(bg(color, 20));
    b.setPadding(dp(pad), dp(pad), dp(pad), dp(pad));
    LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(-1, -2);
    l.topMargin = dp(top);
    parent.addView(b, l);
    return b;
  }
  TextView text(LinearLayout b, String s, int size, int color, int margin, boolean bold) {
    TextView t = new TextView(this);
    t.setText(s);
    t.setTextColor(color);
    t.setTextSize(size);
    t.setIncludeFontPadding(false);
    if (bold)
      t.setTypeface(Typeface.DEFAULT_BOLD);
    t.setPadding(0, dp(margin), 0, 0);
    b.addView(t, -1, -2);
    return t;
  }
  void option(LinearLayout b, int w, boolean active, boolean enabled) {
    boolean hi = w == 2160;
    LinearLayout c = box(b, 12, active ? 0xff123936 : CARD, 19);
    if (active) {
      GradientDrawable g = bg(0xff123936, 20);
      g.setStroke(dp(1), ACC);
      c.setBackground(g);
    }
    c.setGravity(Gravity.CENTER_VERTICAL);
    String name = hi ? "4K" : "1080p 渲染";
    text(c, name + "     " + (active ? "·  当前模式，点按校准" : "→"), 21, active ? ACC : TEXT, 0,
        true);
    text(c, hi ? "2160 × 3840    /    820 DPI" : "1080 × 1920    /    410 DPI", 15, SUB, 7, false);
    c.setContentDescription(name + (active ? "，当前模式，点按校准" : "，切换渲染尺寸"));
    c.setFocusable(true);
    if (enabled && !busy) {
      c.setOnClickListener(v -> change(w));
      c.setForeground(new RippleDrawable(
          android.content.res.ColorStateList.valueOf(0x33ffffff), null, bg(-1, 20)));
    } else if (!active)
      c.setAlpha(.55f);
  }
  void draw() {
    ScrollView scroll = new ScrollView(this);
    scroll.setBackgroundColor(BG);
    LinearLayout b = new LinearLayout(this);
    b.setOrientation(1);
    b.setPadding(dp(23), dp(28), dp(23), dp(24));
    scroll.addView(b);
    setContentView(scroll);
    Display d = getWindowManager().getDefaultDisplay();
    Display.Mode m = d.getMode();
    int w = m.getPhysicalWidth(), h = m.getPhysicalHeight(),
        dpi = getResources().getDisplayMetrics().densityDpi;
    Point p = new Point();
    d.getRealSize(p);
    boolean low = false, hi = false;
    for (Display.Mode a : d.getSupportedModes())
      if (Math.round(a.getRefreshRate()) == 60) {
        low |= a.getPhysicalWidth() == 1080 && a.getPhysicalHeight() == 1920;
        hi |= a.getPhysicalWidth() == 2160 && a.getPhysicalHeight() == 3840;
      }
    boolean ok = low && hi && "G8142".equals(Build.MODEL);
    text(b, "XPERIA   /   G8142", 13, ACC, 0, true);
    text(b, "分辨率切换", 30, TEXT, 10, true);
    LinearLayout state = box(b, 22, CARD, 18);
    text(state, "物理输出    " + w + " × " + h + "   ·   " + Math.round(m.getRefreshRate()) + " Hz",
        16, TEXT, 0, true);
    text(state, "渲染尺寸    " + p.x + " × " + p.y + "   ·   " + dpi + " DPI", 14, SUB, 8, false);
    android.util.DisplayMetrics dm = new android.util.DisplayMetrics();
    d.getRealMetrics(dm);
    boolean calibrated = dm.xdpi > 800 && dm.xdpi < 815 && dm.ydpi > 800 && dm.ydpi < 815;
    text(state, "物理密度    " + Math.round(dm.xdpi) + " × " + Math.round(dm.ydpi) + " ppi", 14, SUB, 6, false);
    LinearLayout vr = box(b, 14, 0xff173342, 17);
    text(vr, "校准 4K VR    →", 20, ACC, 0, true);
    text(vr, calibrated ? "密度正常，点按可检查 4K 渲染" : "VR 画面偏小？点按检查物理密度", 14, TEXT, 5, false);
    vr.setFocusable(true);
    if (ok && !busy) vr.setOnClickListener(v -> change(0));
    text(b, "渲染分辨率   ·   面板保持 4K", 14, SUB, 18, true);
    option(b, 2160, w == 2160 && p.x == 2160 && p.y == 3840 && dpi == 820, ok);
    option(b, 1080, w == 2160 && p.x == 1080 && p.y == 1920 && dpi == 410, ok);
    text(b, !ok ? "未检测到 G8142 双模式内核。" : busy ? "正在核对显示参数…" :
        note.isEmpty() ? "日常切换无需重载系统。VR 校准会先检查密度，发现异常时需确认后才重载界面。" : note,
        14, !ok || !note.isEmpty() ? 0xffffd492 : SUB, 14, false);
  }
  void change(int w) {
    if (busy || !(w == 1080 || w == 2160 || w == 0 || w == -1))
      return;
    busy = true;
    note = "";
    draw();
    getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    new Thread(() -> {
      int code = -1;
      try (BufferedReader r =
               new BufferedReader(new InputStreamReader(getAssets().open("mode.sh")))) {
        StringBuilder script = new StringBuilder("set -- " + (w == 0 ? "probe" : w == -1 ? "vr" : Integer.toString(w)) + "\n");
        String line;
        while ((line = r.readLine()) != null) script.append(line).append('\n');
        ProcessBuilder pb = new ProcessBuilder("/product/bin/su", "-c", script.toString());
        pb.redirectErrorStream(true);
        java.lang.Process pr = pb.start();
        pr.getOutputStream().close();
        if (pr.waitFor(45, TimeUnit.SECONDS))
          code = pr.exitValue();
        else
          pr.destroy();
        try (BufferedReader out = new BufferedReader(new InputStreamReader(pr.getInputStream()))) {
          String msg;
          while ((msg = out.readLine()) != null) android.util.Log.i("Reswitch", msg);
        }
      } catch (Exception e) {
        android.util.Log.e("Reswitch", "Mode change", e);
      }
      final int result = code;
      android.util.Log.i("Reswitch", "Result " + result);
      runOnUiThread(() -> {
        if (isDestroyed())
          return;
        busy = false;
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        note = result == 0 ? (w <= 0 ? "4K 和物理密度正常，请重新打开 VR 播放器。" : "已验证渲染尺寸和界面密度。")
            : result == 18 ? "检测到 4K 下仍在使用 1080p 的物理密度。"
            : result == 13 ? "未确认 4K 首选模式已保存，已停止重载。"
            : result == 15 ? "显示服务重载失败。"
            : result == 16 ? "无法确认物理密度，未重载。"
            : result == 17 ? "已请求刷新，解锁后请再次检查。"

            : result == 12 ? "显示服务或内核不匹配，未切换。"
            : result == 73 ? "切换未完成，已恢复 4K 渲染。"
            : result == 14 ? "恢复失败，请连接电脑检查。"
                           : "未获得 Root 权限，请在 Magisk 中允许「分辨率切换」后重试。";
        draw();
        if (result == 18 && !isFinishing()) {
          new AlertDialog.Builder(this).setTitle("刷新 4K 物理密度？")
              .setMessage("系统只报告约 403 ppi。刷新会关闭运行中的应用并返回锁屏。请先保存工作，解锁后重新打开播放器。")
              .setNegativeButton("取消", null).setPositiveButton("刷新并锁屏", (d,i) -> change(-1)).show();
        }
      });
    }).start();
  }
  public void onCreate(Bundle b) {
    super.onCreate(b);
    getWindow().setStatusBarColor(BG);
    getWindow().setNavigationBarColor(BG);
  }
  public void onResume() {
    super.onResume();
    draw();
  }
  public void onConfigurationChanged(android.content.res.Configuration c) {
    super.onConfigurationChanged(c);
    draw();
  }
}
