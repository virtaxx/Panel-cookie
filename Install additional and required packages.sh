#!/bin/bash
set -e
sudo pacman -S --needed --noconfirm rofi wmctrl xorg-xprop python python-gobject libwnck3 networkmanager libpulse papirus-icon-theme
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p ~/.local/share/panel-cookie ~/.config/rofi ~/.config/panel-cookie/applications ~/.local/share/applications ~/.config/autostart
cp -f "$D"/*.py ~/.local/share/panel-cookie/
cp -rf "$D/rofi-tema/"* ~/.config/rofi/ 2>/dev/null || true
printf '[Desktop Entry]\nType=Application\nName=Panel Cookie\nExec=python3 %s/.local/share/panel-cookie/panel.py\nIcon=panel-cookie\nCategories=Utility;System;\nTerminal=false\n' "$HOME" > ~/.local/share/applications/panel-cookie.desktop
cp -f ~/.local/share/applications/panel-cookie.desktop ~/.config/autostart/
ps aux | grep "[p]anel.py" | awk '{print $2}' | xargs -r kill -9
nohup python3 ~/.local/share/panel-cookie/panel.py >/dev/null 2>&1 &
