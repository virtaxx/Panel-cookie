#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
TARGET="$HOME/panel-cookie"
command -v pacman >/dev/null && sudo pacman -S --needed --noconfirm xfce4-whiskermenu-plugin wmctrl xorg-xprop python-gobject webkit2gtk-4.1 libwnck3 networkmanager libpulse
command -v apt >/dev/null && sudo apt update && sudo apt install -y xfce4-whiskermenu-plugin wmctrl x11-utils python3-gi gir1.2-webkit2-4.1 gir1.2-wnck-3.0 network-manager pulseaudio-utils
mkdir -p "$TARGET/ogeler" "$HOME/.config/autostart" "$HOME/.config/xfce4/panel"
cp -f "$DIR/"*.py "$DIR/"*.html "$DIR/"*.css "$DIR/"*.json "$TARGET/" 2>/dev/null || true
cp -rf "$DIR/ogeler/"* "$TARGET/ogeler/" 2>/dev/null || true
cp -f "$DIR/whiskermenu-ayar/"*.rc "$HOME/.config/xfce4/panel/" 2>/dev/null || true
printf '[Desktop Entry]\nType=Application\nName=Panel Cookie\nExec=python3 %s/panel.py\nX-GNOME-Autostart-enabled=true\n' "$TARGET" > "$HOME/.config/autostart/panel-cookie.desktop"
pkill -f "$TARGET/panel.py" 2>/dev/null || true
nohup python3 "$TARGET/panel.py" >/dev/null 2>&1 &
