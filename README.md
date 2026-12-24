# Panel Cookie

A lightweight, customizable GTK3/Cairo desktop panel and widget system built for X11 and XFCE.

## Features
- **Ultra-Light Performance:** Uses ~75 MB RAM with near-zero idle CPU usage.
- **Built-in Whisker Menu Launcher:** 9-dot application grid with automatic edge snapping.
- **Full Customization:** Adjust position (top, bottom, left, right), thickness, length, icon sizes, clock fonts, and open-window indicator styles.
- **Live System Popups:** Interactive CPU & RAM monitor, Wi-Fi network switcher, volume slider, and clock/calendar.
- **Dock & Widgets:** Pin running apps with a right-click, drag-and-drop shortcuts, and add custom Python/HTML widgets.

---

## Important Note Before Running
**Running `panel.py` directly on its own is not enough.** Panel Cookie relies on external system tools and XFCE components (such as `xfce4-whiskermenu-plugin`, `wmctrl`, `xorg-xprop`, `libwnck3`, `NetworkManager`, and `PulseAudio`/`PipeWire`) to manage windows, dock geometry, and the application menu.

Please use the setup script or `makepkg` below so all required dependencies and system configurations are properly installed.

---

## Quick Installation

### Option 1: Using the Setup Script (Recommended)
1. Clone this repository (use the HTTPS clone URL from the green **Code** button above):
   ```bash
   git clone https://github.com/virtaxx/Panel-cookie.git
   cd Panel-cookie
   ```
2. Make the setup script executable and run it to install all required packages and start the panel:
   ```bash
   chmod +x "Install additional and required packages.sh"
   ./"Install additional and required packages.sh"
   ```

### Option 2: Manual Package Build (Arch / Manjaro)
If you prefer to build and install the native Arch package directly via `PKGBUILD`:
```bash
git clone https://github.com/virtaxx/Panel-cookie.git
  
cd Panel-cookie
makepkg -si
```

---

## Required System Packages
If you are on a different Linux distribution, ensure the following packages are installed before launching:
- `xfce4-whiskermenu-plugin` (Application menu)
- `wmctrl` & `xorg-xprop` (Window management & X11 dock strut reservation)
- `python` & `python-gobject` (GTK3 bindings)
- `libwnck3` (Window tracking)
- `networkmanager` (Wi-Fi popup controls)
- `libpulse` / `pavucontrol` (Volume slider controls)

---

## Usage
- **Launch Panel:** Run `panel-cookie` from your terminal or open **Panel Cookie** from your Applications menu (it will also start automatically on login).
- **Preferences:** Click the gear icon (`⚙`) on the right side of the panel or right-click anywhere on the panel to open **Panel Preferences**.
- **Pin Apps to Dock:** Right-click any open application icon on the panel and select **Pin to Dock**, or drag `.desktop` shortcuts onto the panel.
