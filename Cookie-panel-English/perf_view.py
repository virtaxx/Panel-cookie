import os, json, shutil, subprocess, gi
gi.require_version("Gtk", "3.0"); gi.require_version("WebKit2", "4.1")
from gi.repository import Gtk, Gdk, GLib, WebKit2

def get_stats():
    mem = {l.split()[0].rstrip(":"): int(l.split()[1]) for l in open("/proc/meminfo") if len(l.split()) >= 2}
    ram_pct = round((1 - mem.get("MemAvailable", 0) / max(1, mem.get("MemTotal", 1))) * 100)
    du = shutil.disk_usage("/")
    disk_pct = round(du.used / du.total * 100)
    cpu_pct = min(100, round(os.getloadavg()[0] * 25))
    return {"cpu": cpu_pct, "ram": ram_pct, "disk": disk_pct}

def open_unified_perf(panel, cx, cy):
    win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    win.set_decorated(False); win.set_keep_above(True); win.set_default_size(290, 250)
    g = (Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)).get_geometry()
    px, py = panel.get_position(); pw, ph = panel.get_size(); pos = panel.config.get("position", "top")
    rx, ry = {"top":(px+cx-145, py+ph+4), "bottom":(px+cx-145, py-254), "left":(px+pw+4, py+cy-125), "right":(px-294, py+cy-125)}[pos]
    win.move(max(g.x+6, min(rx, g.x+g.width-296)), max(g.y+6, min(ry, g.y+g.height-256)))
    win.connect("focus-out-event", lambda *a: win.destroy())
    wv = WebKit2.WebView(); win.add(wv)

    def on_pol(v, dec, dtype):
        if dtype == WebKit2.PolicyDecisionType.NAVIGATION_ACTION and dec.get_request().get_uri() == "close:":
            win.destroy(); dec.ignore(); return True
        return False
    wv.connect("decide-policy", on_pol)

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: "Sans", sans-serif; user-select: none; }}
    body {{ background: #141416; color: #f2f2f7; padding: 16px; display: flex; flex-direction: column; gap: 12px; height: 100vh; justify-content: space-between; border: 1px solid #2c2c2e; }}
    .baslik {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #2c2c2e; padding-bottom: 8px; }}
    .baslik h3 {{ font-size: 14px; font-weight: 700; color: #ffffff; }}
    .rozet {{ background: rgba(50, 215, 75, 0.18); color: #32d74b; font-size: 11px; padding: 2px 8px; border-radius: 99px; font-weight: 600; }}
    .satir {{ display: flex; flex-direction: column; gap: 5px; background: #1e1e22; padding: 10px; border-radius: 8px; }}
    .etiket {{ display: flex; justify-content: space-between; font-size: 12px; color: #aeaeb2; }}
    .etiket b {{ color: #ffffff; }}
    .bar-dis {{ width: 100%; height: 6px; background: #2c2c30; border-radius: 99px; overflow: hidden; }}
    .bar-ic {{ height: 100%; background: linear-gradient(90deg, #0a84ff, #5e5ce6); border-radius: 99px; transition: width 0.3s; }}
    .alt-btn {{ background: #2c2c30; color: #ffffff; border: none; padding: 8px; border-radius: 7px; font-size: 12px; font-weight: 600; cursor: pointer; }}
    .alt-btn:hover {{ background: #3a3a40; }}
    </style></head><body>
    <div class="baslik"><h3>Sistem Durumu</h3><span class="rozet">CANLI</span></div>
    <div class="satir"><div class="etiket"><span>İşlemci Yükü</span><b id="tc">--%</b></div><div class="bar-dis"><div class="bar-ic" id="bc"></div></div></div>
    <div class="satir"><div class="etiket"><span>Memory (RAM)</span><b id="tr">--%</b></div><div class="bar-dis"><div class="bar-ic" id="br"></div></div></div>
    <div class="satir"><div class="etiket"><span>Depolama (/)</span><b id="td">--%</b></div><div class="bar-dis"><div class="bar-ic" id="bd"></div></div></div>
    <button class="alt-btn" onclick="window.location.href='close:'">Shut Down</button>
    <script>
      function sync(d) {{
        document.getElementById("tc").textContent = "%" + d.cpu; document.getElementById("bc").style.width = d.cpu + "%";
        document.getElementById("tr").textContent = "%" + d.ram; document.getElementById("br").style.width = d.ram + "%";
        document.getElementById("td").textContent = "%" + d.disk; document.getElementById("bd").style.width = d.disk + "%";
      }}
      sync({json.dumps(get_stats())});
    </script></body></html>"""
    wv.load_html(html, "file:///")
    GLib.timeout_add(1500, lambda: (wv.run_javascript(f"sync({json.dumps(get_stats())});", None, None, None), win.get_visible())[1])
    win.show_all(); win.present()
