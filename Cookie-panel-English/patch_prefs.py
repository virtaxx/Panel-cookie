import os
p = os.path.expanduser("~/benim-panelim/panel.py")
s = open(p).read()

s = s.replace(
    'DEFAULT_CFG = {"position": "top", "thickness": 44, "length": 100, "icon_size": 28, "widgets": [], "sys_icons": {"perf": "utilities-system-monitor", "wifi": "network-wireless", "vol": "audio-volume-high", "clock": "clock"}}',
    'DEFAULT_CFG = {"position": "top", "thickness": 44, "length": 100, "icon_size": 28, "sys_icon_size": 22, "clock_font": "Sans", "clock_size": 13, "sys_vis": {"perf": True, "wifi": True, "vol": True, "clock": True}, "widgets": [], "sys_icons": {"perf": "utilities-system-monitor", "wifi": "network-wireless", "vol": "audio-volume-high", "clock": "clock"}}'
)

s = s.replace(
    'self.wv.connect("context-menu", lambda *a: True)',
    'self.wv.connect("context-menu", lambda *a: True); self.wv.connect("button-press-event", self.on_button_press)'
)

btn_handler = '''    def on_button_press(self, w, ev):
        if ev.button == 3:
            self.popup.hide_now()
            if not self.prefs_win or not self.prefs_win.get_visible(): self.prefs_win = PrefsWindow(self)
            else: self.prefs_win.present()
            return True
        return False

    def get_perf(self):'''
s = s.replace('    def get_perf(self):', btn_handler)

old_save_js = '''        if self.loaded: self.wv.run_javascript(f"applyStyle(\'{pos}\', {thick}, {icon_sz});", None, None, None)'''
new_save_js = '''        sys_sz = self.config.get("sys_icon_size", 22)
        c_font = self.config.get("clock_font", "Sans")
        c_size = self.config.get("clock_size", 13)
        vis = json.dumps(self.config.get("sys_vis", DEFAULT_CFG["sys_vis"]))
        if self.loaded: self.wv.run_javascript(f"applyStyle(\'{pos}\', {thick}, {icon_sz}, {sys_sz}, {json.dumps(c_font)}, {c_size}, {vis});", None, None, None)'''
s = s.replace(old_save_js, new_save_js)

old_wbox = '''        wbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=14, margin_bottom=14, margin_start=14, margin_end=14)
        add_btn = Gtk.Button(label="+ Add Widget from Folder (Python / HTML / CSS)")
        add_btn.connect("clicked", self.on_add_folder); wbox.pack_start(add_btn, False, False, 0)'''

new_wbox = '''        wbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
        wbox.pack_start(Gtk.Label(label="<b>Widget Icon Size (px)</b>", use_markup=True, xalign=0), False, False, 0)
        sc_sys = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 14, 38, 1)
        sc_sys.set_value(panel.config.get("sys_icon_size", 22)); sc_sys.set_value_pos(Gtk.PositionType.RIGHT)
        sc_sys.connect("value-changed", lambda w: self.update_cfg("sys_icon_size", int(w.get_value())))
        wbox.pack_start(sc_sys, False, False, 0)

        f_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        f_row.pack_start(Gtk.Label(label="<b>Clock Font:</b>", use_markup=True, xalign=0), False, False, 0)
        fbtn = Gtk.FontButton.new_with_font(f"{panel.config.get(\'clock_font\', \'Sans\')} {panel.config.get(\'clock_size\', 13)}")
        def on_font(fb):
            desc = fb.get_font_desc()
            self.panel.config["clock_font"] = desc.get_family()
            self.panel.config["clock_size"] = max(9, desc.get_size() // 1024)
            self.panel.save_and_apply()
        fbtn.connect("font-set", on_font)
        f_row.pack_start(fbtn, True, True, 0); wbox.pack_start(f_row, False, False, 0)

        add_btn = Gtk.Button(label="+ Add Widget from Folder (Python / HTML / CSS)")
        add_btn.connect("clicked", self.on_add_folder); wbox.pack_start(add_btn, False, False, 0)'''

s = s.replace(old_wbox, new_wbox)
open(p, "w").write(s)
