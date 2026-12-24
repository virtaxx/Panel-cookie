import os, sys, json, time, shutil, subprocess, gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib, Pango

USER_CFG_DIR = os.path.expanduser("~/.config/panel-cookie")
WIDGETS_DIR = os.path.join(USER_CFG_DIR, "ogeler")
os.makedirs(WIDGETS_DIR, exist_ok=True)
CONFIG_PATH = os.path.join(USER_CFG_DIR, "config.json")
DEFAULT_CFG = {"position": "top", "thickness": 44, "length": 100, "icon_size": 28, "sys_icon_size": 22, "clock_font": "Sans", "clock_size": 13, "clock_style": "normal", "clock_weight": 700, "indicator_style": "dot", "sys_vis": {"taskbar": True, "perf": True, "wifi": True, "vol": True, "clock": True}, "pinned": [], "widgets": [], "sys_icons": {"perf": "utilities-system-monitor", "wifi": "network-wireless", "vol": "audio-volume-high", "clock": "clock"}}

def get_icon_theme():
    th = Gtk.IconTheme.new()
    try: t = subprocess.check_output(["xfconf-query", "-c", "xsettings", "-p", "/Net/IconThemeName"], stderr=subprocess.DEVNULL).decode().strip()
    except: t = "Papirus-Dark"
    th.set_custom_theme(t or "Papirus")
    return th

def scan_apps():
    apps, seen = [], set()
    for d in ("/usr/share/applications", os.path.expanduser("~/.local/share/applications")):
        if not os.path.isdir(d): continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".desktop"): continue
            name = icon = exec_cmd = wmclass = ""; nodisp = False
            try:
                for line in open(os.path.join(d, fn), encoding="utf-8", errors="ignore"):
                    line = line.strip()
                    if line.startswith("Name=") and not name: name = line[5:]
                    elif line.startswith("Icon=") and not icon: icon = line[5:]
                    elif line.startswith("Exec=") and not exec_cmd: exec_cmd = " ".join([t for t in line[5:].split() if not t.startswith("%")])
                    elif line.startswith("StartupWMClass=") and not wmclass: wmclass = line[15:]
                    elif line == "NoDisplay=true": nodisp = True
            except: pass
            if name and exec_cmd and not nodisp and name not in seen:
                seen.add(name); apps.append({"name": name, "icon": icon or "application-x-executable", "exec": exec_cmd, "cg": wmclass or fn[:-8].split(".")[-1]})
    return apps

class IconPicker(Gtk.Dialog):
    def __init__(self, parent, cur, th):
        super().__init__(title="Select Icon", transient_for=parent, modal=True)
        self.selected, self.th = cur, th; self.set_default_size(400, 350)
        box = self.get_content_area(); box.set_spacing(8); box.set_margin_top(10); box.set_margin_bottom(10); box.set_margin_start(10); box.set_margin_end(10)
        entry = Gtk.SearchEntry(placeholder_text="Search icon (e.g. wifi, audio, terminal)..."); box.pack_start(entry, False, False, 0)
        sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.flow = Gtk.FlowBox(valign=Gtk.Align.START, max_children_per_line=7, selection_mode=Gtk.SelectionMode.SINGLE)
        sw.add(self.flow); box.pack_start(sw, True, True, 0)
        icons = sorted([i for i in th.list_icons(None) if not i.endswith("-symbolic") and "." not in i])
        def pop(q=""):
            for c in self.flow.get_children(): self.flow.remove(c)
            lst = [i for i in icons if q in i.lower()][:35] if q else ["utilities-system-monitor","network-wireless","audio-volume-high","clock","utilities-terminal","preferences-system","folder","firefox","battery","applications-other"]
            for n in lst:
                try:
                    b = Gtk.Button(); b.set_tooltip_text(n); b.add(Gtk.Image.new_from_pixbuf(th.load_icon(n, 28, 0)))
                    b.connect("clicked", lambda _, x=n: (setattr(self, "selected", x), self.response(Gtk.ResponseType.OK)))
                    self.flow.add(b)
                except: pass
            self.flow.show_all()
        entry.connect("search-changed", lambda e: pop(e.get_text().strip().lower()))
        pop(); self.show_all()

class AppPicker(Gtk.Dialog):
    def __init__(self, parent, th):
        super().__init__(title="Select App Shortcut", transient_for=parent, modal=True)
        self.selected, self.th = None, th; self.set_default_size(400, 380)
        box = self.get_content_area(); box.set_spacing(8); box.set_margin_top(10); box.set_margin_bottom(10); box.set_margin_start(10); box.set_margin_end(10)
        entry = Gtk.SearchEntry(placeholder_text="Type application name..."); box.pack_start(entry, False, False, 0)
        sw = Gtk.ScrolledWindow(); sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.lb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); sw.add(self.lb); box.pack_start(sw, True, True, 0)
        apps = scan_apps()
        def pop(q=""):
            for c in self.lb.get_children(): self.lb.remove(c)
            for a in [x for x in apps if q in x["name"].lower()][:25]:
                b = Gtk.Button(); hb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                try: hb.pack_start(Gtk.Image.new_from_pixbuf(th.load_icon(a["icon"], 22, 0)), False, False, 0)
                except: pass
                hb.pack_start(Gtk.Label(label=a["name"], xalign=0), True, True, 0); b.add(hb)
                b.connect("clicked", lambda _, item=a: (setattr(self, "selected", item), self.response(Gtk.ResponseType.OK)))
                self.lb.pack_start(b, False, False, 0)
            self.lb.show_all()
        entry.connect("search-changed", lambda e: pop(e.get_text().strip().lower()))
        pop(); self.show_all()

class PrefsApp(Gtk.Window):
    def __init__(self):
        super().__init__(title="Panel Preferences")
        self.th = get_icon_theme(); self.cfg = DEFAULT_CFG.copy()
        if os.path.exists(CONFIG_PATH):
            try: self.cfg.update(json.load(open(CONFIG_PATH)))
            except: pass
        self.set_default_size(430, 450); self.set_position(Gtk.WindowPosition.CENTER); self.set_keep_above(True)
        css = Gtk.CssProvider()
        css.load_from_data(b"window, notebook, notebook stack, scrolledwindow, viewport { background-color: #18181b; color: #f4f4f5; } notebook header { background-color: #121214; } notebook tab { background-color: #18181b; color: #a1a1aa; padding: 8px 14px; } notebook tab:checked { background-color: #27272a; color: #ffffff; font-weight: bold; } label, checkbutton { color: #f4f4f5; } button { background-color: #27272a; color: #ffffff; border: 1px solid #3f3f46; border-radius: 6px; padding: 6px 10px; } button:hover { background-color: #3f3f46; }")
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        nb = Gtk.Notebook(); self.add(nb)
        b1 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=14, margin_bottom=14, margin_start=14, margin_end=14)
        b1.pack_start(Gtk.Label(label="<b>Panel Position</b>", use_markup=True, xalign=0), False, False, 0)
        gr = Gtk.Grid(column_spacing=8, row_spacing=8, column_homogeneous=True)
        for t, p, c, r in [("Top","top",0,0), ("Bottom","bottom",1,0), ("Left","left",0,1), ("Right","right",1,1)]:
            bt = Gtk.Button(label=t); bt.connect("clicked", lambda _, x=p: self.set_val("position", x)); gr.attach(bt, c, r, 1, 1)
        b1.pack_start(gr, False, False, 0)
        for tit, k, mn, mx, st in [("Panel Thickness (px)","thickness",32,72,2), ("Panel Length (%)","length",40,100,5), ("App Icon Size (px)","icon_size",20,48,2)]:
            b1.pack_start(Gtk.Label(label=f"<b>{tit}</b>", use_markup=True, xalign=0), False, False, 0)
            sc = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, mn, mx, st); sc.set_value(self.cfg.get(k, DEFAULT_CFG[k]))
            sc.connect("value-changed", lambda w, key=k: self.set_val(key, int(w.get_value()))); b1.pack_start(sc, False, False, 0)
        nb.append_page(b1, Gtk.Label(label="Appearance"))

        b2 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
        b2.pack_start(Gtk.Label(label="<b>Widget Icon Size (px)</b>", use_markup=True, xalign=0), False, False, 0)
        sc2 = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 14, 38, 1); sc2.set_value(self.cfg.get("sys_icon_size", 22))
        sc2.connect("value-changed", lambda w: self.set_val("sys_icon_size", int(w.get_value()))); b2.pack_start(sc2, False, False, 0)

        fr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        fr.pack_start(Gtk.Label(label="<b>Clock Font:</b>", use_markup=True, xalign=0), False, False, 0)
        fb = Gtk.FontButton.new_with_font(self.cfg.get("clock_font", "Sans") + " " + str(self.cfg.get("clock_size", 13)))
        def on_f(btn):
            d = btn.get_font_desc()
            self.cfg["clock_font"] = d.get_family() or "Sans"; self.cfg["clock_size"] = max(9, d.get_size() // 1024)
            self.cfg["clock_style"] = "italic" if d.get_style() in (Pango.Style.ITALIC, Pango.Style.OBLIQUE) else "normal"
            self.cfg["clock_weight"] = int(d.get_weight()); self.save()
        fb.connect("font-set", on_f); fr.pack_start(fb, True, True, 0); b2.pack_start(fr, False, False, 0)

        ir = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        ir.pack_start(Gtk.Label(label="<b>Open App Indicator:</b>", use_markup=True, xalign=0), False, False, 0)
        cmb = Gtk.ComboBoxText()
        for i, (oid, onm) in enumerate([("dot","Dot (●)"),("line","Line (▬)"),("square","Square (■)"),("diamond","Diamond (◆)"),("none","Hidden")]):
            cmb.append(oid, onm)
            if oid == self.cfg.get("indicator_style", "dot"): cmb.set_active(i)
        cmb.connect("changed", lambda c: self.set_val("indicator_style", c.get_active_id()))
        ir.pack_start(cmb, True, True, 0); b2.pack_start(ir, False, False, 0)

        ab = Gtk.Button(label="+ Add Widget from Folder"); ab.connect("clicked", self.add_widget); b2.pack_start(ab, False, False, 0)
        self.wl = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); sw = Gtk.ScrolledWindow(); sw.add(self.wl); b2.pack_start(sw, True, True, 0)
        nb.append_page(b2, Gtk.Label(label="Widgets & Settings"))

        b3 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
        pb = Gtk.Button(label="+ Add App Shortcut"); pb.connect("clicked", self.add_pin); b3.pack_start(pb, False, False, 0)
        self.pl = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); sw2 = Gtk.ScrolledWindow(); sw2.add(self.pl); b3.pack_start(sw2, True, True, 0)
        nb.append_page(b3, Gtk.Label(label="Shortcuts"))

        self.draw_widgets(); self.draw_pins(); self.connect("destroy", Gtk.main_quit); self.show_all()

    def save(self): json.dump(self.cfg, open(CONFIG_PATH, "w"))
    def set_val(self, k, v): self.cfg[k] = v; self.save()

    def draw_widgets(self):
        for c in self.wl.get_children(): self.wl.remove(c)
        vis = self.cfg.setdefault("sys_vis", DEFAULT_CFG["sys_vis"].copy())
        for k, nm in [("taskbar","Açık Applications Çubuğu"),("perf","Live Performance"),("wifi","Wi-Fi Indicator"),("vol","Volume Indicator"),("clock","Clock Indicator")]:
            r = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            chk = Gtk.CheckButton(); chk.set_active(vis.get(k, True)); chk.connect("toggled", lambda w, x=k: (vis.__setitem__(x, w.get_active()), self.save()))
            r.pack_start(chk, False, False, 0); r.pack_start(Gtk.Label(label=nm, xalign=0), True, True, 0)
            if k not in ("clock", "taskbar"):
                ib = Gtk.Button(label="Select Icon"); ib.connect("clicked", lambda _, x=k: self.pick_sys(x)); r.pack_start(ib, False, False, 0)
            self.wl.pack_start(r, False, False, 0)
        for i, it in enumerate(self.cfg.get("widgets", [])):
            r = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6); r.pack_start(Gtk.Label(label=it["name"], xalign=0), True, True, 0)
            ib = Gtk.Button(label="Select Icon"); ib.connect("clicked", lambda _, idx=i: self.pick_w(idx))
            db = Gtk.Button(label="Delete"); db.connect("clicked", lambda _, idx=i: (self.cfg["widgets"].pop(idx), self.save(), self.draw_widgets()))
            r.pack_start(ib, False, False, 0); r.pack_start(db, False, False, 0); self.wl.pack_start(r, False, False, 0)
        self.wl.show_all()

    def pick_sys(self, k):
        d = IconPicker(self, self.cfg["sys_icons"].get(k, "applications-other"), self.th)
        if d.run() == Gtk.ResponseType.OK: self.cfg["sys_icons"][k] = d.selected; self.save()
        d.destroy()

    def pick_w(self, idx):
        d = IconPicker(self, self.cfg["widgets"][idx].get("icon", "applications-other"), self.th)
        if d.run() == Gtk.ResponseType.OK: self.cfg["widgets"][idx]["icon"] = d.selected; self.save(); self.draw_widgets()
        d.destroy()

    def add_widget(self, _):
        d = Gtk.FileChooserDialog(title="Select Widget Folder", transient_for=self, action=Gtk.FileChooserAction.SELECT_FOLDER)
        d.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL, "Select", Gtk.ResponseType.OK)
        if d.run() == Gtk.ResponseType.OK:
            src = d.get_filename(); d.destroy(); nm = os.path.basename(src.rstrip("/")); wid = f"{nm}_{int(time.time())}"
            shutil.copytree(src, os.path.join(WIDGETS_DIR, wid))
            self.cfg.setdefault("widgets", []).append({"id": wid, "name": nm, "icon": "applications-other"}); self.save(); self.draw_widgets()
        else: d.destroy()

    def draw_pins(self):
        for c in self.pl.get_children(): self.pl.remove(c)
        pins = self.cfg.setdefault("pinned", [])
        for i, it in enumerate(pins):
            r = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6); r.pack_start(Gtk.Label(label=it["name"], xalign=0), True, True, 0)
            rb = Gtk.Button(label="Remove"); rb.connect("clicked", lambda _, idx=i: (pins.pop(idx), self.save(), self.draw_pins()))
            r.pack_start(rb, False, False, 0); self.pl.pack_start(r, False, False, 0)
        self.pl.show_all()

    def add_pin(self, _):
        d = AppPicker(self, self.th)
        if d.run() == Gtk.ResponseType.OK and d.selected: self.cfg.setdefault("pinned", []).append(d.selected); self.save(); self.draw_pins()
        d.destroy()

if __name__ == "__main__": PrefsApp(); Gtk.main()
