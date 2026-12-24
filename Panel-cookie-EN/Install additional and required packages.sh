#!/bin/bash
set -e
echo "Installing required packages for Panel Cookie..."
sudo pacman -S --needed --noconfirm xfce4-whiskermenu-plugin wmctrl xorg-xprop python python-gobject libwnck3 networkmanager libpulse git base-devel
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
makepkg -si --noconfirm
nohup panel-cookie >/dev/null 2>&1 &
echo "Panel Cookie has been installed and started!"
