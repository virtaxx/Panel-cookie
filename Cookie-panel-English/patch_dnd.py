import os
p = os.path.expanduser("~/benim-panelim/panel.py")
s = open(p).read()

if "install_folder_dnd" not in s:
    dnd = """
def install_folder_dnd(widget, on_folder):
    widget.drag_dest_set(Gtk.DestDefaults.ALL, [Gtk.TargetEntry.new("text/uri-list", 0, 0)], Gdk.DragAction.COPY)
    def on_drop(w, ctx, x, y, data, info, time_):
        for uri in data.get_uris():
            path = urllib.parse.unquote(uri.replace("file://", "")).strip()
            if os.path.isdir(path):
                on_folder(path); break
    widget.connect("drag-data-received", on_drop)
"""
    s = s.replace("class IconPickerDialog(Gtk.Dialog):", dnd + "\nclass IconPickerDialog(Gtk.Dialog):")
    add_m = """    def add_folder_path(self, src):
        name = os.path.basename(src.rstrip("/")); wid = f"{name}_{int(time.time())}"
        shutil.copytree(src, os.path.join(WIDGETS_DIR, wid))
        idlg = IconPickerDialog(self, "applications-other")
        icon = idlg.selected if idlg.run() == Gtk.ResponseType.OK else "applications-other"
        idlg.destroy()
        self.panel.config.setdefault("widgets", []).append({"id": wid, "name": name, "icon": icon})
        self.panel.save_and_apply(); self.panel.refresh_widgets(); self.refresh_widget_list()

    def on_add_folder(self, _):"""
    s = s.replace("    def on_add_folder(self, _):", add_m)
    s = s.replace('nb.append_page(wbox, Gtk.Label(label="Ögeler"))', 'install_folder_dnd(wbox, self.add_folder_path)\n        nb.append_page(wbox, Gtk.Label(label="Ögeler"))')
    s = s.replace('self.connect("realize", lambda w: self.save_and_apply()); self.show_all()', 'install_folder_dnd(self, self.on_panel_drop)\n        self.connect("realize", lambda w: self.save_and_apply()); self.show_all()')
    p_drop = """    def on_panel_drop(self, src):
        name = os.path.basename(src.rstrip("/")); wid = f"{name}_{int(time.time())}"
        shutil.copytree(src, os.path.join(WIDGETS_DIR, wid))
        idlg = IconPickerDialog(self, "applications-other")
        icon = idlg.selected if idlg.run() == Gtk.ResponseType.OK else "applications-other"
        idlg.destroy()
        self.config.setdefault("widgets", []).append({"id": wid, "name": name, "icon": icon})
        self.save_and_apply(); self.refresh_widgets()

    def icon_to_b64(self, name):"""
    s = s.replace("    def icon_to_b64(self, name):", p_drop)
    open(p, "w").write(s)
