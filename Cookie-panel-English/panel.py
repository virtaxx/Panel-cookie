from menu_view import CookieAppMenu
import os, sys, json, time, shutil, datetime, subprocess, threading, urllib.parse, gi
gi.require_version("Gtk", "3.0"); gi.require_version("GdkX11", "3.0"); gi.require_version("Wnck", "3.0")
from gi.repository import Gtk, Gdk, GdkX11, GLib, Pango, Wnck
import perf_view

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USER_CFG_DIR = os.path.expanduser("~/.config/panel-cookie")
WIDGETS_DIR = os.path.join(USER_CFG_DIR, "ogeler")
os.makedirs(WIDGETS_DIR, exist_ok=True)
CONFIG_PATH = os.path.join(USER_CFG_DIR, "config.json")
DEFAULT_CFG = {"position": "top", "thickness": 44, "length": 100, "icon_size": 28, "sys_icon_size": 22, "clock_font": "Sans", "clock_size": 13, "clock_style": "normal", "clock_weight": 700, "indicator_style": "dot", "sys_vis": {"menu": True, "taskbar": True, "perf": True, "wifi": True, "vol": True, "clock": True}, "pinned": [], "widgets": [], "sys_icons": {"perf": "utilities-system-monitor", "wifi": "network-wireless", "vol": "audio-volume-high", "clock": "clock"}}

def clamp_pos(panel, w_ref, pw_w, pw_h):
    g = (Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)).get_geometry()
    px, py = panel.get_position(); pw, ph = panel.get_size(); pos = panel.config.get("position", "top")
    alloc = w_ref.get_allocation() if w_ref else None
    cx = (alloc.x + alloc.width // 2) if alloc else pw // 2
    cy = (alloc.y + alloc.height // 2) if alloc else ph // 2
    if pos == "top": nx, ny = px + cx - pw_w // 2, py + ph + 4
    elif pos == "bottom": nx, ny = px + cx - pw_w // 2, py - pw_h - 4
    elif pos == "left": nx, ny = px + pw + 4, py + cy - pw_h // 2
    else: nx, ny = px - pw_w - 4, py + cy - pw_h // 2
    return max(g.x + 6, min(nx, g.x + g.width - pw_w - 6)), max(g.y + 6, min(ny, g.y + g.height - pw_h - 6))

def install_dnd(widget, cb):
    widget.drag_dest_set(Gtk.DestDefaults.DROP, [Gtk.TargetEntry.new("text/uri-list", 0, 0)], Gdk.DragAction.COPY)
    widget.connect("drag-motion", lambda w, c, x, y, t: (Gdk.drag_status(c, Gdk.DragAction.COPY, t), True)[1])
    widget.connect("drag-drop", lambda w, c, x, y, t: (w.drag_get_data(c, Gdk.Atom.intern("text/uri-list", False), t), True)[1])
    def recv(w, c, x, y, data, info, t):
        uris = data.get_uris() if data else []
        Gtk.drag_finish(c, True, False, t)
        for u in uris:
            p = urllib.parse.unquote(u.replace("file://", "")).strip()
            if os.path.isdir(p) or p.endswith(".desktop"): GLib.timeout_add(150, lambda path=p: (cb(path), False)[1]); break
    widget.connect("drag-data-received", recv)

class SysPopup(Gtk.Window):
    def __init__(self, panel):
        super().__init__(type=Gtk.WindowType.TOPLEVEL); self.panel, self.tid = panel, None; self.set_decorated(False); self.set_keep_above(True); self.set_resizable(False)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=14, margin_bottom=14, margin_start=14, margin_end=14)
        self.add(self.box); self.connect("focus-out-event", lambda *a: self.close_pop()); self.connect("delete-event", lambda w, e: (self.close_pop(), True)[1])
    def close_pop(self):
        if self.tid: GLib.source_remove(self.tid); self.tid = None
        self.hide()
    def open_kind(self, kind, w_ref):
        self.close_pop()
        for c in self.box.get_children(): self.box.remove(c)
        self.set_size_request(300, -1)
        if kind == "vol":
            self.box.pack_start(Gtk.Label(label="<b>Volume Control</b>", use_markup=True, xalign=0), False, False, 0)
            sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 120, 2); sc.set_value(self.panel.get_vol()); sc.set_value_pos(Gtk.PositionType.RIGHT)
            sc.connect("value-changed", lambda w: subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{int(w.get_value())}%"])); self.box.pack_start(sc, False, False, 0)
            b1 = Gtk.Button(label="Sesi Shut Down / Aç"); b1.connect("clicked", lambda *a: subprocess.Popen(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]))
            b2 = Gtk.Button(label="Audio Mixer"); b2.connect("clicked", lambda *a: (subprocess.Popen(["pavucontrol"]), self.close_pop()))
            self.box.pack_start(b1, False, False, 0); self.box.pack_start(b2, False, False, 0)
        elif kind == "wifi":
            cur = self.panel.get_wifi(); self.box.pack_start(Gtk.Label(label=f"<b>Wi-Fi: {cur}</b>", use_markup=True, xalign=0), False, False, 0)
            for ssid, sig, act in self.panel.list_wifi():
                b = Gtk.Button(label=f"{'✓ ' if act else ''}{ssid[:22]} (%{sig})"); b.connect("clicked", lambda _, s=ssid: (subprocess.Popen(["nmcli", "dev", "wifi", "connect", s]), self.close_pop())); self.box.pack_start(b, False, False, 0)
            b1 = Gtk.Button(label="Wi-Fi Aç / Shut Down"); b1.connect("clicked", lambda *a: (subprocess.Popen(["nmcli", "radio", "wifi", "off" if cur != "Off" else "on"]), self.close_pop()))
            b2 = Gtk.Button(label="Network Connections"); b2.connect("clicked", lambda *a: (subprocess.Popen(["nm-connection-editor"]), self.close_pop()))
            self.box.pack_start(b1, False, False, 0); self.box.pack_start(b2, False, False, 0)
        elif kind == "clock":
            lbl = Gtk.Label(xalign=0); self.box.pack_start(lbl, False, False, 0)
            def tick():
                if not self.get_visible(): self.tid = None; return False
                lbl.set_markup(datetime.datetime.now().strftime("<span size='x-large'><b>%H:%M:%S</b></span>\n%a, %b %d, %Y")); return True
            tick(); self.tid = GLib.timeout_add(1000, tick); self.box.pack_start(Gtk.Calendar(), True, True, 0)
        self.show_all(); self.enforce_vis(); _, nat = self.get_preferred_size(); nx, ny = clamp_pos(self.panel, w_ref, max(300, nat.width), nat.height); self.move(nx, ny); self.present()

class WinPopup(Gtk.Window):
    def __init__(self, panel):
        super().__init__(type=Gtk.WindowType.POPUP); self.panel, self.wid, self.rect = panel, None, (0,0,0,0); self.set_decorated(False); self.set_keep_above(True)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6); self.add(self.box)
    def hide_now(self):
        if self.wid: GLib.source_remove(self.wid); self.wid = None
        self.hide()
    def check(self):
        if not self.get_visible(): self.wid = None; return False
        _, mx, my = Gdk.Display.get_default().get_default_seat().get_pointer().get_position()
        bx1, by1, bx2, by2 = self.rect; wx, wy = self.get_position(); ww, wh = self.get_size()
        if not (bx1-6 <= mx <= bx2+6 and by1-6 <= my <= by2+6) and not (wx-8 <= mx <= wx+ww+8 and wy-8 <= my <= wy+wh+8): self.wid = None; self.hide(); return False
        return True
    def show_wins(self, cg, w_ref):
        for c in self.box.get_children(): self.box.remove(c)
        wins = [w for w in self.panel.wnck.get_windows() if not w.is_skip_tasklist() and w.get_window_type() == Wnck.WindowType.NORMAL and (w.get_class_group_name() or w.get_name() or str(w.get_xid())) == cg]
        if not wins: self.hide_now(); return
        for w in wins:
            r = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4); b = Gtk.Button(label=(w.get_name() or cg)[:30]); cb = Gtk.Button(label="X")
            b.connect("clicked", lambda _, win=w: (win.unminimize(int(time.time())) if win.is_minimized() else None, win.activate(int(time.time())), self.hide_now()))
            cb.connect("clicked", lambda _, win=w: (win.close(int(time.time())), self.hide_now())); r.pack_start(b, True, True, 0); r.pack_start(cb, False, False, 0); self.box.pack_start(r, False, False, 0)
        self.show_all(); self.enforce_vis(); _, nat = self.get_preferred_size(); px, py = self.panel.get_position(); al = w_ref.get_allocation()
        self.rect = (px+al.x-4, py+al.y-4, px+al.x+al.width+4, py+al.y+al.height+4); self.move(*clamp_pos(self.panel, w_ref, nat.width, nat.height))
        if not self.wid: self.wid = GLib.timeout_add(90, self.check)

class NativePanel(Gtk.Window):
    def __init__(self):
        super().__init__(); self.icache, self.pcpu, self.mt, self.htimer = {}, None, 0, None
        self.theme = Gtk.IconTheme.new()
        try: tn = subprocess.check_output(["xfconf-query", "-c", "xsettings", "-p", "/Net/IconThemeName"], stderr=subprocess.DEVNULL).decode().strip()
        except: tn = "Papirus-Dark"
        self.theme.set_custom_theme(tn or "Papirus"); self.config = DEFAULT_CFG.copy()
        if os.path.exists(CONFIG_PATH):
            try: self.config.update(json.load(open(CONFIG_PATH)))
            except: pass
        self.set_type_hint(Gdk.WindowTypeHint.DOCK); self.set_decorated(False); self.stick(); self.set_keep_above(True)
        css = Gtk.CssProvider()
        css.load_from_data(b"""
            window { background-color: #111113; color: #f2f2f7; }
            button.pbtn { background: transparent; transition: none; border: none; border-radius: 8px; padding: 0 6px; margin: 0; min-width: 0; min-height: 0; color: #f2f2f7; box-shadow: none; }
            button.sqbtn { padding: 0; }
            button.pbtn:hover { background-color: rgba(255,255,255,0.13); }
            button.pbtn.active { background-color: rgba(255,255,255,0.17); }
            separator { background-color: rgba(255,255,255,0.16); min-width: 1px; min-height: 1px; }
        """)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.root = Gtk.Box(spacing=6); self.add(self.root)
        self.btn_menu = Gtk.Button(); self.btn_menu.get_style_context().add_class("pbtn"); self.btn_menu.get_style_context().add_class("sqbtn"); self.btn_menu.set_tooltip_text("Applications")
        da = Gtk.DrawingArea(); da.set_size_request(32, 32); da.set_halign(Gtk.Align.CENTER); da.set_valign(Gtk.Align.CENTER); da.connect("draw", self.draw_dots_menu); self.btn_menu.add(da)
        self.btn_menu.connect("clicked", lambda *a: self.open_whisker()); self.btn_menu.connect("button-release-event", lambda w, e: (self.open_whisker(), True)[1] if e.button == 1 else False)

        self.taskbox = Gtk.Box(spacing=4)
        self.wbox = Gtk.Box(spacing=4)
        self.sysbox = Gtk.Box(spacing=4)

        self.btn_perf = Gtk.Button(); self.btn_perf.get_style_context().add_class("pbtn")
        hb_p = Gtk.Box(spacing=5); self.img_perf = Gtk.Image(); self.lbl_perf = Gtk.Label(label="CPU --%")
        hb_p.pack_start(self.img_perf, False, False, 0); hb_p.pack_start(self.lbl_perf, False, False, 0); self.btn_perf.add(hb_p)
        self.btn_perf.connect("clicked", lambda w: perf_view.open_unified_perf(self, w.get_allocation().x + w.get_allocation().width//2, w.get_allocation().y + w.get_allocation().height//2))

        self.btn_wifi = Gtk.Button(); self.btn_wifi.get_style_context().add_class("pbtn"); self.btn_wifi.get_style_context().add_class("sqbtn"); self.img_wifi = Gtk.Image(); self.btn_wifi.add(self.img_wifi)
        self.btn_wifi.connect("clicked", lambda w: self.spop.open_kind("wifi", w))

        self.btn_vol = Gtk.Button(); self.btn_vol.get_style_context().add_class("pbtn"); self.btn_vol.get_style_context().add_class("sqbtn"); self.img_vol = Gtk.Image(); self.btn_vol.add(self.img_vol)
        self.btn_vol.connect("clicked", lambda w: self.spop.open_kind("vol", w))

        self.btn_clock = Gtk.Button(); self.btn_clock.get_style_context().add_class("pbtn"); self.lbl_clock = Gtk.Label(label="--:--"); self.btn_clock.add(self.lbl_clock)
        self.btn_clock.connect("clicked", lambda w: self.spop.open_kind("clock", w))

        self.btn_prefs = Gtk.Button(); self.img_prefs = Gtk.Image(); self.btn_prefs.add(self.img_prefs); self.btn_prefs.get_style_context().add_class("pbtn"); self.btn_prefs.get_style_context().add_class("sqbtn"); self.btn_prefs.set_tooltip_text("Panel Preferences")
        self.btn_prefs.connect("clicked", lambda *a: self.open_prefs())

        for w in (self.btn_perf, self.btn_wifi, self.btn_vol, self.btn_clock, self.btn_prefs): self.sysbox.pack_start(w, False, False, 0)
        self.pop = WinPopup(self); self.spop = SysPopup(self); self.wnck = Wnck.Screen.get_default(); self.wnck.force_update()
        for s in ("window-opened", "window-closed", "active-window-changed"): self.wnck.connect(s, lambda *a: self.refresh_tasks())
        install_dnd(self, self.on_drop)
        self.connect("button-press-event", lambda w, e: (self.open_prefs(), True)[1] if e.button == 3 else False)
        self.connect("realize", lambda w: self.apply_all()); self.show_all(); self.enforce_vis(); self.tick(); GLib.timeout_add(2000, self.tick)

    def draw_dots_menu(self, w, cr):
        al = w.get_allocation(); sz = min(al.width, al.height); cr.set_source_rgb(1, 1, 1)
        for r in (0.2, 0.5, 0.8):
            for c in (0.2, 0.5, 0.8):
                cr.arc(al.width * c, al.height * r, sz * 0.11, 0, 6.283); cr.fill()

    def draw_ind(self, w, cr, count, active, style):
        if count <= 0 or style == "none": return
        al = w.get_allocation(); n = min(count, 3)
        cr.set_source_rgb(1, 1, 1) if active else cr.set_source_rgb(0.69, 0.70, 0.71)
        for i in range(n):
            cx = al.width / 2.0 + (i - (n - 1) / 2.0) * 9; cy = al.height - 3.5
            if style == "line": cr.rectangle(cx - 6, cy - 1.5, 12, 3); cr.fill()
            elif style == "square": cr.rectangle(cx - 2.5, cy - 2.5, 5, 5); cr.fill()
            elif style == "diamond":
                cr.save(); cr.translate(cx, cy); cr.rotate(0.785); cr.rectangle(-2.5, -2.5, 5, 5); cr.fill(); cr.restore()
            else: cr.arc(cx, cy, 2.5, 0, 6.283); cr.fill()

    def open_prefs(self): subprocess.Popen([sys.executable, os.path.join(BASE_DIR, "prefs.py")])
    def open_whisker(self):
        self.pop.hide_now()
        if not hasattr(self, "app_menu"):
            self.app_menu = CookieAppMenu(self)
        self.app_menu.toggle()


    def get_pb(self, name, sz):
        key = f"{name}_{sz}"
        if key in self.icache: return self.icache[key]
        if name and self.theme.has_icon(name):
            try: self.icache[key] = self.theme.load_icon(name, sz, 0); return self.icache[key]
            except: pass
        return None

    def get_vol(self):
        try:
            for t in subprocess.check_output(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], stderr=subprocess.DEVNULL).decode().split():
                if t.endswith("%"): return int(t.rstrip("%"))
        except: pass
        return 50
    def get_wifi(self):
        try:
            for l in subprocess.check_output(["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"], stderr=subprocess.DEVNULL).decode().splitlines():
                if l.startswith(("yes:", "evet:")): return l.split(":", 1)[1][:18] or "Bağlı"
            return "Off" if subprocess.check_output(["nmcli", "radio", "wifi"], stderr=subprocess.DEVNULL).decode().strip() == "disabled" else "Disconnected"
        except: return "Ağ"
    def list_wifi(self):
        nets, seen = [], set()
        try:
            for l in subprocess.check_output(["nmcli", "-t", "-f", "ACTIVE,SSID,SIGNAL", "dev", "wifi", "list"], stderr=subprocess.DEVNULL).decode().splitlines():
                p = l.split(":")
                if len(p) >= 3 and p[1] and p[1] not in seen: seen.add(p[1]); nets.append((p[1], p[2], p[0] in ("yes", "evet")))
        except: pass
        return nets[:8]

    def tick(self):
        if os.path.exists(CONFIG_PATH) and os.path.getmtime(CONFIG_PATH) != self.mt:
            self.mt = os.path.getmtime(CONFIG_PATH)
            try: self.config.update(json.load(open(CONFIG_PATH))); self.apply_all()
            except: pass
        p = [int(x) for x in open("/proc/stat").readline().split()[1:8]]; idle, tot = p[3]+p[4], sum(p); cpu = 0
        if self.pcpu: di, dt = idle-self.pcpu[0], tot-self.pcpu[1]; cpu = max(0, min(100, round((1-di/max(1,dt))*100)))
        self.pcpu = (idle, tot); mem = {l.split()[0].rstrip(":"): int(l.split()[1]) for l in open("/proc/meminfo") if len(l.split()) >= 2}
        ram = round((1 - mem.get("MemAvailable", 0) / max(1, mem.get("MemTotal", 1))) * 100)
        self.lbl_perf.set_text(f"CPU {cpu}% · RAM {ram}%")
        vert = self.config.get("position", "top") in ("left", "right")
        self.lbl_clock.set_text(datetime.datetime.now().strftime("%H\n%M" if vert else "%H:%M"))
        return True

    def on_drop(self, src):
        if src.endswith(".desktop") and os.path.isfile(src):
            nm = ic = ex = wc = ""
            for l in open(src, encoding="utf-8", errors="ignore"):
                l = l.strip()
                if l.startswith("Name=") and not nm: nm = l[5:]
                elif l.startswith("Icon=") and not ic: ic = l[5:]
                elif l.startswith("Exec=") and not ex: ex = " ".join([t for t in l[5:].split() if not t.startswith("%")])
                elif l.startswith("StartupWMClass=") and not wc: wc = l[15:]
            cg = wc or os.path.basename(src)[:-8].split(".")[-1]; pins = self.config.setdefault("pinned", [])
            if ex and not any(x.get("cg", "").lower() == cg.lower() for x in pins): pins.append({"name": nm or cg, "icon": ic or "application-x-executable", "exec": ex, "cg": cg}); self.apply_all()
        else:
            nm = os.path.basename(src.rstrip("/")); wid = f"{nm}_{int(time.time())}"; shutil.copytree(src, os.path.join(WIDGETS_DIR, wid))
            self.config.setdefault("widgets", []).append({"id": wid, "name": nm, "icon": "applications-other"}); self.apply_all()

    def refresh_tasks(self):
        for c in self.taskbox.get_children(): self.taskbox.remove(c)
        act, gr, order, pmap = self.wnck.get_active_window(), {}, [], {}
        isz = self.config.get("icon_size", 28); ind = self.config.get("indicator_style", "dot")
        for idx, p in enumerate(self.config.get("pinned", [])):
            k = p["cg"].lower(); al_p = {"thunar": ("org.xfce.thunar", "system-file-manager"), "xfce4-terminal": ("org.xfce.terminal", "utilities-terminal")}; pb = next((self.get_pb(n, isz) for n in [p.get("icon", "")] + list(al_p.get(k, ())) + [k, f"org.xfce.{k}"] if self.get_pb(n, isz)), None) or self.get_pb("application-x-executable", isz)
            gr[k] = {"cg": p["cg"], "xid": 0, "title": p["name"], "pb": pb, "active": False, "count": 0, "exec": p["exec"], "pin": idx}; order.append(k)
            for tok in (k, p.get("name", "").lower(), os.path.basename(p.get("exec", "").split()[0]).lower()):
                if len(tok) >= 3: pmap[tok] = k
        al = {"thunar": ("org.xfce.thunar", "system-file-manager"), "xfce4-terminal": ("org.xfce.terminal", "utilities-terminal")}
        for w in self.wnck.get_windows():
            if w.is_skip_tasklist() or w.get_window_type() != Wnck.WindowType.NORMAL: continue
            cg = w.get_class_group_name() or w.get_name() or str(w.get_xid())
            inst = (w.get_class_instance_name() or "").lower()
            wtitle = (w.get_name() or "").lower()
            low = cg.lower()
            haystack = f"{low} {inst} {wtitle}"
            k = pmap.get(low) or pmap.get(inst) or next((pmap[pk] for pk in pmap if pk in haystack), low); is_a = act is not None and w.get_xid() == act.get_xid()
            if k not in gr:
                ico_nm = next((n for n in list(al.get(low, ())) + [low, f"org.xfce.{low}", low.split("-")[0]] if self.get_pb(n, isz)), "")
                pb = self.get_pb(ico_nm, isz) if ico_nm else (w.get_icon().scale_simple(isz, isz, 2) if w.get_icon() else None)
                gr[k] = {"cg": cg, "xid": w.get_xid(), "title": w.get_name() or cg, "pb": pb, "ico_name": ico_nm, "active": is_a, "count": 1, "exec": "", "pin": -1}; order.append(k)
            else:
                if gr[k]["count"] == 0 or is_a: gr[k]["cg"], gr[k]["xid"], gr[k]["title"] = cg, w.get_xid(), w.get_name() or cg
                gr[k]["count"] += 1
                if is_a: gr[k]["active"] = True
        for k in order:
            it = gr[k]
            eb = Gtk.EventBox(); eb.set_above_child(True); eb.set_tooltip_text(it["title"])
            eb.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
            da = Gtk.DrawingArea(); da.set_size_request(isz + 14, self.config.get("thickness", 44) - 4)
            def draw_tile(w, cr, item=it, style=ind):
                al = w.get_allocation()
                if item.get("hov"):
                    cr.set_source_rgba(1, 1, 1, 0.13); cr.rectangle(2, 2, al.width - 4, al.height - 4); cr.fill()
                elif item["active"]:
                    cr.set_source_rgba(1, 1, 1, 0.17); cr.rectangle(2, 2, al.width - 4, al.height - 4); cr.fill()
                if item["pb"]:
                    Gdk.cairo_set_source_pixbuf(cr, item["pb"], (al.width - item["pb"].get_width()) / 2.0, (al.height - item["pb"].get_height()) / 2.0 - (2 if item["count"] > 0 else 0))
                    cr.paint()
                self.draw_ind(w, cr, item["count"], item["active"], style)
            da.connect("draw", draw_tile); eb.add(da)
            def make_handler(item):
                def _h(w, e):
                    if e.button == 1: self.on_app_click(item); return True
                    if e.button == 3: self.on_app_ctx(e, item); return True
                    return False
                return _h
            eb.connect("button-press-event", make_handler(it))
            eb.connect("enter-notify-event", lambda w, e, item=it, d=da: (item.__setitem__("hov", True), d.queue_draw(), self.on_app_hover(w, item)))
            eb.connect("leave-notify-event", lambda w, e, item=it, d=da: (item.__setitem__("hov", False), d.queue_draw(), GLib.source_remove(self.htimer) if self.htimer else None, setattr(self, "htimer", None)))
            self.taskbox.pack_start(eb, False, False, 0)
        self.taskbox.show_all()

    def on_app_ctx(self, ev, it):
        self.pop.hide_now()
        menu = Gtk.Menu()
        if it.get("pin", -1) >= 0:
            mi = Gtk.MenuItem(label="✕ Unpin from Dock")
            mi.connect("activate", lambda *a: (self.config["pinned"].pop(it["pin"]), self.apply_all()))
        else:
            mi = Gtk.MenuItem(label="📌 Pin to Dock")
            mi.connect("activate", lambda *a: self.pin_running_app(it))
        menu.append(mi); menu.show_all()
        menu.popup_at_pointer(ev)

    def find_desktop_info(self, cg):
        low = cg.lower()
        best = None
        for d in ("/usr/share/applications", os.path.expanduser("~/.local/share/applications")):
            if not os.path.isdir(d): continue
            for fn in sorted(os.listdir(d)):
                if not fn.endswith(".desktop"): continue
                fp = os.path.join(d, fn)
                nm = ic = ex = wc = ""; nodisp = False
                try:
                    for l in open(fp, encoding="utf-8", errors="ignore"):
                        l = l.strip()
                        if l.startswith("Name=") and not nm: nm = l[5:]
                        elif l.startswith("Icon=") and not ic: ic = l[5:]
                        elif l.startswith("Exec=") and not ex: ex = " ".join([t for t in l[5:].split() if not t.startswith("%")])
                        elif l.startswith("StartupWMClass=") and not wc: wc = l[15:]
                        elif l == "NoDisplay=true": nodisp = True
                except: pass
                if nodisp or not ex: continue
                base = fn[:-8].lower(); short = base.split(".")[-1]
                if low in (wc.lower(), base, short):
                    return nm or cg, ic or low, ex
                if not best and len(low) >= 4 and low in base:
                    best = (nm or cg, ic or low, ex)
        return best or (cg, low, low)

    def pin_running_app(self, it):
        nm, ic, cmd = self.find_desktop_info(it["cg"])
        if it.get("ico_name"): ic = it["ico_name"]
        if cmd == it["cg"].lower() and it.get("xid"):
            for w in self.wnck.get_windows():
                if w.get_xid() == it["xid"] and w.get_pid():
                    try:
                        raw = open(f"/proc/{w.get_pid()}/cmdline", "rb").read().split(b"\x00")[0].decode()
                        if raw: cmd = os.path.basename(raw)
                    except: pass
                    break
        pins = self.config.setdefault("pinned", [])
        pins[:] = [x for x in pins if x.get("cg", "").lower() != it["cg"].lower()]
        pins.append({"name": nm, "icon": ic, "exec": cmd, "cg": it["cg"]})
        self.apply_all()

    def on_app_click(self, it):
        if self.htimer: GLib.source_remove(self.htimer); self.htimer = None
        self.pop.hide_now(); ts, act = int(time.time()), self.wnck.get_active_window()
        wins = [w for w in self.wnck.get_windows() if not w.is_skip_tasklist() and w.get_window_type() == Wnck.WindowType.NORMAL and (w.get_xid() == it["xid"] or it["cg"].lower() in (w.get_class_group_name() or "").lower() or (w.get_class_group_name() or "").lower() in it["cg"].lower())]
        if wins and it["count"] > 0:
            target = next((w for w in wins if w.get_xid() == it["xid"]), wins[0])
            if act and act.get_xid() == target.get_xid() and not target.is_minimized():
                target.minimize()
            else:
                if target.is_minimized(): target.unminimize(ts)
                target.activate(ts)
                subprocess.Popen(["wmctrl", "-i", "-a", hex(target.get_xid())])
        elif it.get("exec"):
            subprocess.Popen(it["exec"], shell=True, start_new_session=True)

    def on_app_hover(self, w, it):
        if self.htimer: GLib.source_remove(self.htimer)
        if it["count"] <= 0: return
        self.htimer = GLib.timeout_add(180, lambda: (setattr(self, "htimer", None), self.pop.show_wins(it["cg"], w), False)[2])


    def sync_orientation(self):
        is_v = self.config.get("position", "top") in ("left", "right")
        ori = Gtk.Orientation.VERTICAL if is_v else Gtk.Orientation.HORIZONTAL
        for box_name in ("main_box", "box", "left_box", "taskbox", "sys_box", "right_box"):
            b = getattr(self, box_name, None)
            if isinstance(b, Gtk.Box):
                b.set_orientation(ori)
        if hasattr(self, "lbl_clock"):
            self.lbl_clock.set_angle(90 if is_v else 0)


    def enforce_vis(self):
        vis = self.config.get("sys_vis", {})
        if hasattr(self, "btn_menu"): self.btn_menu.set_visible(vis.get("menu", True))
        if hasattr(self, "taskbox"): self.taskbox.set_visible(vis.get("taskbar", True))
        if hasattr(self, "btn_perf"): self.btn_perf.set_visible(vis.get("perf", True))
        if hasattr(self, "btn_wifi"): self.btn_wifi.set_visible(vis.get("wifi", True))
        if hasattr(self, "btn_vol"): self.btn_vol.set_visible(vis.get("vol", True))
        if hasattr(self, "btn_clock"): self.btn_clock.set_visible(vis.get("clock", True))

    def apply_all(self):
        self.sync_orientation()
        json.dump(self.config, open(CONFIG_PATH, "w"))
        c = self.config; pos, th, lp, ssz = c.get("position","top"), c.get("thickness",44), c.get("length",100), c.get("sys_icon_size",22)
        vert = pos in ("left", "right"); orient = Gtk.Orientation.VERTICAL if vert else Gtk.Orientation.HORIZONTAL
        for b in (self.root, self.taskbox, self.wbox, self.sysbox): b.set_orientation(orient)
        for ch in self.root.get_children(): self.root.remove(ch)
        self.root.pack_start(self.btn_menu, False, False, 1); self.root.pack_start(Gtk.Separator(orientation=orient), False, False, 1)
        self.root.pack_start(self.taskbox, True, True, 0); self.root.pack_start(self.wbox, False, False, 0)
        self.root.pack_start(Gtk.Separator(orientation=orient), False, False, 2); self.root.pack_start(self.sysbox, False, False, 2)
        si = c.get("sys_icons", DEFAULT_CFG["sys_icons"]); vis = c.get("sys_vis", DEFAULT_CFG["sys_vis"])
        self.img_perf.set_from_pixbuf(self.get_pb(si.get("perf", "utilities-system-monitor"), ssz))
        self.img_wifi.set_from_pixbuf(self.get_pb(si.get("wifi", "network-wireless"), ssz))
        self.img_vol.set_from_pixbuf(self.get_pb(si.get("vol", "audio-volume-high"), ssz))
        self.btn_menu.set_visible(vis.get("menu", True)); self.taskbox.set_visible(vis.get("taskbar", True)); self.btn_perf.set_visible(vis.get("perf", True))
        self.btn_wifi.set_visible(vis.get("wifi", True)); self.btn_vol.set_visible(vis.get("vol", True)); self.btn_clock.set_visible(vis.get("clock", True))
        fd = Pango.FontDescription(f"{c.get('clock_font','Sans')} {c.get('clock_size',13)}")
        if c.get("clock_style") == "italic": fd.set_style(Pango.Style.ITALIC)
        fd.set_weight(Pango.Weight(c.get("clock_weight", 700))); self.lbl_clock.override_font(fd)
        g = (Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)).get_geometry()
        if not vert: w, h = int(g.width*lp/100), th; x, y = g.x+(g.width-w)//2, (g.y if pos=="top" else g.y+g.height-h); st = f"0,0,{h},0,0,0,0,0,{x},{x+w-1},0,0" if pos=="top" else f"0,0,0,{h},0,0,0,0,0,0,{x},{x+w-1}"
        else: w, h = th, int(g.height*lp/100); x, y = (g.x if pos=="left" else g.x+g.width-w), g.y+(g.height-h)//2; st = f"{w},0,0,0,{y},{y+h-1},0,0,0,0,0,0" if pos=="left" else f"0,{w},0,0,0,0,{y},{y+h-1},0,0,0,0"
        bsz = th - 6
        self.btn_menu.set_size_request(bsz, bsz)
        for wb in (self.btn_wifi, self.btn_vol, self.btn_prefs): wb.set_size_request(ssz + 12, bsz)
        self.img_prefs.set_from_pixbuf(self.get_pb("preferences-system", ssz))
        self.resize(w, h); self.move(x, y); self.refresh_tasks(); self.root.show_all(); self.enforce_vis()
        if isinstance(self.get_window(), GdkX11.X11Window): subprocess.Popen(["xprop", "-id", str(self.get_window().get_xid()), "-f", "_NET_WM_STRUT_PARTIAL", "32c", "-set", "_NET_WM_STRUT_PARTIAL", st])

if __name__ == "__main__": NativePanel(); Gtk.main()
