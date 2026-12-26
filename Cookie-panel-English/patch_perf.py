import os
p = os.path.expanduser("~/benim-panelim/panel.py")
s = open(p).read()

old_perf = '''        elif kind == "perf":
            self.box.pack_start(Gtk.Label(label="<b>Canlı System Performance</b>", use_markup=True, xalign=0), False, False, 0)
            lbl = Gtk.Label(xalign=0); self.box.pack_start(lbl, False, False, 0)
            def upd():
                if not self.get_visible(): self.timer_id = None; return False
                cpu, ram, used_gb, tot_gb, top_proc = self.panel.get_detailed_perf()
                lbl.set_markup(f"Processor (CPU): <b>%{cpu}</b>\\nMemory (RAM): <b>{used_gb:.1f} / {tot_gb:.1f} GB (%{ram})</b>\\n\\n<b>En Çok Kaynak Kullananlar:</b>\\n{top_proc}")
                return True
            upd(); self.timer_id = GLib.timeout_add(1200, upd)
            b1 = Gtk.Button(label="Görev Yöneticisini Aç"); b1.get_style_context().add_class("accent")
            b1.connect("clicked", lambda *a: (subprocess.Popen(["xfce4-taskmanager"]), self.close_pop()))
            self.box.pack_start(b1, False, False, 0)'''

new_perf = '''        elif kind == "perf":
            self.ipod_idx = 0
            tabs = ["Genel Bakış", "Süreçler", "Disk Durumu", "Görev Yöneticisi"]
            hdr = Gtk.Label(label="<span foreground='#32d74b'><b>● CANLI PERFORMANS (iPOD MENÜ)</b></span>", use_markup=True, xalign=0)
            self.box.pack_start(hdr, False, False, 0)
            lcd = Gtk.Label(xalign=0); lcd.set_line_wrap(True)
            self.box.pack_start(lcd, False, False, 0)
            wheel = Gtk.Grid(column_spacing=6, row_spacing=6, column_homogeneous=True)
            b_up = Gtk.Button(label="▲ Yukarı"); b_dn = Gtk.Button(label="▼ Aşağı"); b_ok = Gtk.Button(label="● SEÇ"); b_ok.get_style_context().add_class("accent")
            wheel.attach(b_up, 1, 0, 1, 1); wheel.attach(b_ok, 1, 1, 1, 1); wheel.attach(b_dn, 1, 2, 1, 1)
            self.box.pack_start(wheel, False, False, 0)
            def draw_ipod():
                if not self.get_visible(): self.timer_id = None; return False
                cpu, ram, ugb, tgb, procs = self.panel.get_detailed_perf()
                du = shutil.disk_usage("/"); dk = round(du.used / du.total * 100)
                menu_txt = "\\n".join([f"<span foreground='#32d74b'><b>▶ {t}</b></span>" if i == self.ipod_idx else f"   {t}" for i, t in enumerate(tabs)])
                info = [
                    f"CPU: <b>%{cpu}</b>  |  RAM: <b>{ugb:.1f}/{tgb:.1f} GB (%{ram})</b>",
                    f"<b>En Çok Kullananlar:</b>\\n{procs}",
                    f"Ana Disk (/): <b>%{dk}</b> ({round(du.free/1073741824,1)} GB Boş)",
                    "Sistem Görev Yöneticisini başlatmak için SEÇ'e bas"
                ][self.ipod_idx]
                lcd.set_markup(f"{menu_txt}\\n────────────────────\\n{info}")
                return True
            def step(d): self.ipod_idx = (self.ipod_idx + d) % len(tabs); draw_ipod()
            def act():
                if self.ipod_idx == 3: subprocess.Popen(["xfce4-taskmanager"]); self.close_pop()
                else: step(1)
            b_up.connect("clicked", lambda *a: step(-1)); b_dn.connect("clicked", lambda *a: step(1)); b_ok.connect("clicked", lambda *a: act())
            draw_ipod(); self.timer_id = GLib.timeout_add(1200, draw_ipod)'''

if old_perf in s:
    s = s.replace(old_perf, new_perf)
    open(p, "w").write(s)
