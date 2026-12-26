import os, glob, subprocess, configparser, math, shutil
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango

class CookieAppMenu(Gtk.Window):
    def __init__(self, panel):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.panel = panel
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_keep_above(True)
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_app_paintable(True)
        vis = self.get_screen().get_rgba_visual()
        if vis: self.set_visual(vis)
        self.set_default_size(520, 560)
        self.btns = []
        self.dragging = False
        self._drag_start = None
        css = Gtk.CssProvider()
        css.load_from_data(b"entry.cos-search{background-image:none;background-color:#1e1e22;color:#fff;caret-color:#fff;border:1px solid #323238;border-radius:20px;padding:9px 16px;font-size:13px;} button.app-tile{background-image:none;background-color:transparent;border:none;border-radius:14px;padding:8px 4px;box-shadow:none;} button.app-tile:hover{background-color:rgba(255,255,255,0.12);} button.pwr-btn{background-image:none;background-color:#1e1e22;color:#f2f2f7;border:1px solid #2e2e34;border-radius:12px;padding:7px 11px;box-shadow:none;} button.pwr-btn:hover{background-color:#2e2e35;} button.pwr-off:hover{background-color:#991b1b;border-color:#dc2626;}")
        self.css = css
        self.connect("draw", self.on_draw)
        self.connect("key-press-event", self.on_key)
        self.connect("focus-out-event", lambda *_: None if (self.dragging or self._drag_start) else self.hide())
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_border_width(18)
        self.add(root)
        self.search = Gtk.Entry()
        self.search.get_style_context().add_class("cos-search")
        self.search.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.search.set_placeholder_text("Uygulama ara...")
        self.search.connect("changed", lambda _: self.filter_grid())
        self.search.connect("activate", self.launch_first)
        root.pack_start(self.search, False, False, 0)
        sc = Gtk.ScrolledWindow()
        sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.grid = Gtk.Grid(row_spacing=10, column_spacing=10, column_homogeneous=True)
        sc.add(self.grid)
        root.pack_start(sc, True, True, 0)
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.CENTER)
        for ic, lbl_t, cmd, danger in [("system-shutdown-symbolic","Kapat","systemctl poweroff",True),("system-reboot-symbolic","Yeniden Başlat","systemctl reboot",False),("system-suspend-symbolic","Uyku","systemctl suspend",False),("system-lock-screen-symbolic","Kilitle","xflock4 || loginctl lock-session",False),("system-log-out-symbolic","Çıkış","xfce4-session-logout --logout || loginctl terminate-user $USER",False)]:
            btn = Gtk.Button()
            ctx = btn.get_style_context(); ctx.add_class("pwr-btn"); ctx.add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
            if danger: ctx.add_class("pwr-off")
            hb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
            hb.pack_start(Gtk.Image.new_from_icon_name(ic, Gtk.IconSize.MENU), False, False, 0)
            lb = Gtk.Label(); lb.set_markup(f'<span foreground="#f2f2f7" size="x-small">{lbl_t}</span>')
            hb.pack_start(lb, False, False, 0); btn.add(hb); btn.connect("clicked", self.run_pwr, cmd); footer.pack_start(btn, False, False, 0)
        root.pack_end(footer, False, False, 0)
        self.apps = self.scan_apps(); self.build_grid()
    def run_pwr(self, btn, cmd):
        self.hide()
        if "lock" in cmd: subprocess.Popen(cmd, shell=True, start_new_session=True); return
        dlg = Gtk.MessageDialog(transient_for=self.panel, flags=0, message_type=Gtk.MessageType.QUESTION, buttons=Gtk.ButtonsType.NONE, text="Emin misiniz?")
        dlg.format_secondary_text("Bu işlemi gerçekleştirmek istediğinize emin misiniz?")
        dlg.add_button("İptal", Gtk.ResponseType.CANCEL)
        ok = dlg.add_button("Evet, Devam Et", Gtk.ResponseType.OK); ok.get_style_context().add_class("destructive-action")
        dlg.set_position(Gtk.WindowPosition.CENTER); res = dlg.run(); dlg.destroy()
        if res == Gtk.ResponseType.OK: subprocess.Popen(cmd, shell=True, start_new_session=True)

    def on_draw(self, _, cr):
        w, h = self.get_allocated_width(), self.get_allocated_height(); r = 18
        cr.new_sub_path(); cr.arc(w-r,r,r,-math.pi/2,0); cr.arc(w-r,h-r,r,0,math.pi/2); cr.arc(r,h-r,r,math.pi/2,math.pi); cr.arc(r,r,r,math.pi,3*math.pi/2); cr.close_path()
        cr.set_source_rgba(0.067,0.067,0.075,0.96); cr.fill_preserve(); cr.set_source_rgba(0.22,0.22,0.25,0.9); cr.set_line_width(1.2); cr.stroke(); return False

    def scan_apps(self):
        disp = os.environ.get("DISPLAY", ":0")
        dirs = ["/usr/share/applications", os.path.expanduser("~/.local/share/applications")] if disp.startswith(":0") else [os.path.expanduser("~/.config/panel-cookie/applications")]
        seen, res = set(), []
        for d in dirs:
            for fp in glob.glob(os.path.join(d, "*.desktop")):
                bn = os.path.basename(fp)
                if bn in seen: continue
                seen.add(bn); cp = configparser.ConfigParser(interpolation=None)
                try:
                    cp.read(fp, encoding="utf-8"); sec = cp["Desktop Entry"]
                    if sec.get("NoDisplay","").lower()=="true" or sec.get("Hidden","").lower()=="true": continue
                    name = sec.get("Name[tr]") or sec.get("Name"); ex = sec.get("Exec",""); ic = sec.get("Icon","application-x-executable"); wm = sec.get("StartupWMClass","")
                    if name and ex: res.append({"name":name,"cmd":" ".join(p for p in ex.split() if not p.startswith("%")),"icon":ic,"path":fp,"cg":wm or bn[:-8].split(".")[-1]})
                except Exception: pass
        return sorted(res, key=lambda x: x["name"].lower())

    def on_btn_press(self, w, ev):
        if ev.button == 1: self._drag_start = (ev.x_root, ev.y_root); self.dragging = False
    def on_btn_motion(self, w, ev):
        if self._drag_start and not self.dragging and (abs(ev.x_root-self._drag_start[0])>10 or abs(ev.y_root-self._drag_start[1])>10):
            self.dragging = True
            if self.get_window(): self.get_window().set_cursor(Gdk.Cursor.new_from_name(self.get_display(), "grabbing"))
    def on_btn_release(self, w, ev, app):
        if ev.button != 1: return
        if self.get_window(): self.get_window().set_cursor(None)
        was_drag = self.dragging; self.dragging = False; self._drag_start = None
        if not was_drag: self.hide(); subprocess.Popen(app["cmd"], shell=True, start_new_session=True); return
        rx, ry = ev.x_root, ev.y_root; px, py = self.panel.get_position(); pw, ph = self.panel.get_size(); mx, my = self.get_position(); mw, mh = self.get_size()
        if px <= rx <= px + pw and py <= ry <= py + ph:
            pins = self.panel.config.setdefault("pinned", [])
            if not any(x.get("cg","").lower() == app["cg"].lower() for x in pins):
                pins.append({"name":app["name"],"icon":app["icon"],"exec":app["cmd"],"cg":app["cg"]}); self.panel.apply_all()
        elif not (mx <= rx <= mx + mw and my <= ry <= my + mh):
            desk = os.path.expanduser("~/Masaüstü") if os.path.isdir(os.path.expanduser("~/Masaüstü")) else os.path.expanduser("~/Desktop")
            if os.path.isdir(desk): dst = os.path.join(desk, os.path.basename(app["path"])); shutil.copy2(app["path"], dst); os.chmod(dst, 0o755)
        self.hide()

    def build_grid(self):
        it = Gtk.IconTheme.get_default()
        for app in self.apps:
            btn = Gtk.Button(); btn.get_style_context().add_class("app-tile"); btn.get_style_context().add_provider(self.css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
            btn.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.POINTER_MOTION_MASK); btn.app_data = app
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); img = Gtk.Image()
            try: img.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(app["icon"],48,48,True) if (os.path.isabs(app["icon"]) and os.path.exists(app["icon"])) else it.load_icon(app["icon"],48,Gtk.IconLookupFlags.FORCE_SIZE))
            except Exception: img.set_from_icon_name("application-x-executable", Gtk.IconSize.DIALOG)
            lbl = Gtk.Label(); lbl.set_markup(f'<span foreground="#f2f2f7" size="small">{GLib.markup_escape_text(app["name"])}</span>'); lbl.set_justify(Gtk.Justification.CENTER); lbl.set_ellipsize(Pango.EllipsizeMode.END); lbl.set_max_width_chars(12)
            box.pack_start(img, False, False, 0); box.pack_start(lbl, False, False, 0); btn.add(box)
            btn.connect("button-press-event", self.on_btn_press); btn.connect("motion-notify-event", self.on_btn_motion); btn.connect("button-release-event", self.on_btn_release, app)
            self.btns.append(btn)
        self.filter_grid()

    def filter_grid(self):
        for w in self.grid.get_children(): self.grid.remove(w)
        q = self.search.get_text().strip().lower(); idx = 0
        for btn in self.btns:
            if not q or q in btn.app_data["name"].lower(): self.grid.attach(btn, idx%4, idx//4, 1, 1); idx += 1
        self.grid.show_all()
    def launch_first(self, _):
        kids = self.grid.get_children()
        if kids: app = kids[-1].app_data; self.hide(); subprocess.Popen(app["cmd"], shell=True, start_new_session=True)
    def on_key(self, _, ev):
        if ev.keyval == Gdk.KEY_Escape: self.hide(); return True
        return False
    def toggle(self):
        if self.get_visible(): self.hide(); return
        if self.search.get_text(): self.search.set_text("")
        else: self.filter_grid()
        pos = self.panel.config.get("position", "top"); px, py = self.panel.get_position(); pw, ph = self.panel.get_size(); mw, mh = 520, 560
        nx, ny = {"top":(px+6,py+ph+6),"bottom":(px+6,py-mh-6),"left":(px+pw+6,py+6),"right":(px-mw-6,py+6)}.get(pos, (px+6,py+ph+6))
        self.move(max(0, nx), max(0, ny)); self.show_all(); self.present(); self.search.grab_focus()
