import os
p = os.path.expanduser("~/benim-panelim/panel.py")
s = open(p).read()

if "Pango" not in s:
    s = s.replace("from gi.repository import Gtk, Gdk, GdkX11, GLib, WebKit2, Wnck", "from gi.repository import Gtk, Gdk, GdkX11, GLib, Pango, WebKit2, Wnck")

s = s.replace('"clock_size": 13,', '"clock_size": 13, "clock_style": "normal", "clock_weight": 700,')

old_prefs_init = '''class PrefsWindow(Gtk.Window):
    def __init__(self, panel):
        super().__init__(title="Panel Preferences")
        self.panel = panel; self.set_default_size(420, 420); self.set_position(Gtk.WindowPosition.CENTER); self.set_keep_above(True)
        nb = Gtk.Notebook(); self.add(nb)'''

new_prefs_init = '''class PrefsWindow(Gtk.Window):
    def __init__(self, panel):
        super().__init__(title="Panel Preferences")
        self.panel = panel; self.save_timer = None
        self.set_default_size(430, 440); self.set_position(Gtk.WindowPosition.CENTER); self.set_keep_above(True)
        css = Gtk.CssProvider()
        css.load_from_data(b"""
            window, notebook, notebook stack, scrolledwindow, viewport { background-color: #18181b; color: #f4f4f5; }
            notebook header { background-color: #121214; border-bottom: 1px solid #27272a; }
            notebook tab { background-color: #18181b; color: #a1a1aa; padding: 8px 14px; border: none; }
            notebook tab:checked { background-color: #27272a; color: #ffffff; font-weight: bold; }
            label, checkbutton { color: #f4f4f5; }
            button { background-color: #27272a; color: #ffffff; border: 1px solid #3f3f46; border-radius: 6px; padding: 6px 10px; }
            button:hover { background-color: #3f3f46; }
            scale trough { background-color: #27272a; min-height: 6px; border-radius: 3px; }
            scale highlight { background-color: #3b82f6; border-radius: 3px; }
            scale slider { background-color: #ffffff; min-width: 14px; min-height: 14px; border-radius: 50%; }
        """)
        self.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        nb = Gtk.Notebook(); self.add(nb)'''

s = s.replace(old_prefs_init, new_prefs_init)

old_font = '''        def on_font(fb):
            desc = fb.get_font_desc()
            self.panel.config["clock_font"] = desc.get_family()
            self.panel.config["clock_size"] = max(9, desc.get_size() // 1024)
            self.panel.save_and_apply()'''

new_font = '''        def on_font(fb):
            desc = fb.get_font_desc()
            self.panel.config["clock_font"] = desc.get_family() or "Sans"
            self.panel.config["clock_size"] = max(9, desc.get_size() // 1024)
            st = desc.get_style()
            self.panel.config["clock_style"] = "italic" if st in (Pango.Style.ITALIC, Pango.Style.OBLIQUE) else "normal"
            self.panel.config["clock_weight"] = int(desc.get_weight())
            self.panel.apply_fast()'''

s = s.replace(old_font, new_font)
s = s.replace('self.panel.config[key] = val; self.panel.save_and_apply()', 'self.panel.config[key] = val; self.panel.apply_fast()')

fast_methods = '''    def apply_fast(self):
        if self.loaded:
            pos, thick, icon_sz = self.config.get("position","top"), self.config.get("thickness",44), self.config.get("icon_size",28)
            sys_sz, c_font, c_size = self.config.get("sys_icon_size", 22), self.config.get("clock_font", "Sans"), self.config.get("clock_size", 13)
            c_style, c_weight = self.config.get("clock_style", "normal"), self.config.get("clock_weight", 700)
            vis = json.dumps(self.config.get("sys_vis", DEFAULT_CFG["sys_vis"]))
            self.wv.run_javascript(f"applyStyle(\'{pos}\', {thick}, {icon_sz}, {sys_sz}, {json.dumps(c_font)}, {c_size}, \'{c_style}\', {c_weight}, {vis});", None, None, None)
        if getattr(self, "_save_id", None): GLib.source_remove(self._save_id)
        self._save_id = GLib.timeout_add(180, lambda: (setattr(self, "_save_id", None), self.save_and_apply(), False)[2])

    def save_and_apply(self):'''

if "def apply_fast" not in s:
    s = s.replace("    def save_and_apply(self):", fast_methods)

old_js_call = 'if self.loaded: self.wv.run_javascript(f"applyStyle(\'{pos}\', {thick}, {icon_sz}, {sys_sz}, {json.dumps(c_font)}, {c_size}, {vis});", None, None, None)'
new_js_call = 'c_style, c_weight = self.config.get("clock_style", "normal"), self.config.get("clock_weight", 700)\n        if self.loaded: self.wv.run_javascript(f"applyStyle(\'{pos}\', {thick}, {icon_sz}, {sys_sz}, {json.dumps(c_font)}, {c_size}, \'{c_style}\', {c_weight}, {vis});", None, None, None)'
s = s.replace(old_js_call, new_js_call)

open(p, "w").write(s)
