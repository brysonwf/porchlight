#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Install Porchlight (root):
#   sh install.sh   -> /usr/local/bin/porchlight, /usr/share/porchlight/porchlightlib, the app entry, and the
#                      background part as a systemd user service for every user (OpenDuo's shell starts nothing
#                      from ~/.config/autostart); opensnitch-ui leaves the menu and the autostart.
# Needs: opensnitch (daemon), python3-opensnitch-ui (its protocol), python3-grpcio, python3-gi, and for the window PySide6 and Kirigami: the list is in
# tools/build-deb.sh, "Depends".
set -e
D=$(cd "$(dirname "$0")" && pwd); R=${DESTDIR:-}
install -Dm755 "$D/porchlight" "$R/usr/local/bin/porchlight"
rm -rf "$R/usr/share/porchlight/porchlightlib"          # an older version had other files
install -d "$R/usr/share/porchlight/porchlightlib/qml"
install -m644 "$D"/porchlightlib/*.py "$R/usr/share/porchlight/porchlightlib/"
install -m644 "$D"/porchlightlib/qml/*.qml "$R/usr/share/porchlight/porchlightlib/qml/"
install -d "$R/usr/local/share/applications"
for s in 512 256 128 64 48 32; do
    install -Dm644 "$D/icons/$s.png" "$R/usr/share/icons/hicolor/${s}x$s/apps/org.altbryson.Porchlight.png"
done
for s in tray tray-new; do
    install -Dm644 "$D/icons/$s.svg" "$R/usr/share/icons/hicolor/scalable/apps/org.altbryson.Porchlight-$s.svg"
done
gtk-update-icon-cache -qtf "$R/usr/share/icons/hicolor" 2>/dev/null || true
cat > "$R/usr/local/share/applications/org.altbryson.Porchlight.desktop" << 'EOT'
[Desktop Entry]
Type=Application
Name=Porchlight
Comment=Firewall: who connected, in and out
Exec=/usr/local/bin/porchlight
Icon=org.altbryson.Porchlight
Categories=Network;Security;
X-Purism-FormFactor=Workstation;Mobile;
EOT
# one firewall window: OpenSnitch's own leaves the menu (its package stays, Porchlight speaks its protocol)
printf '[Desktop Entry]\nType=Application\nName=OpenSnitch\nExec=opensnitch-ui\nIcon=opensnitch-ui\nNoDisplay=true\n' \
    > "$R/usr/local/share/applications/opensnitch_ui.desktop"
install -d "$R/usr/lib/systemd/user"
cat > "$R/usr/lib/systemd/user/porchlight.service" << 'EOT'
[Unit]
# not part of the desktop's session: the firewall asks it with or without one
Description=Porchlight (OpenSnitch UI: allow, catalog, notify)

[Service]
ExecStart=/usr/local/bin/porchlight --service
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
EOT
rm -f "$R/etc/xdg/autostart/porchlight.desktop"
[ -z "$R" ] || exit 0          # into a package: its own script does the rest (tools/build-deb.sh)
for h in /home/*; do
    [ -d "$h" ] || continue
    install -d "$h/.config/autostart"
    # with Exec: MATE's session ignores a hidden entry without one and starts the program after all
    printf '[Desktop Entry]\nType=Application\nName=OpenSnitch\nExec=opensnitch-ui\nHidden=true\n' \
        > "$h/.config/autostart/opensnitch_ui.desktop"
    chown -R "$(stat -c %U "$h"):" "$h/.config/autostart" 2>/dev/null || true
done
systemctl --global enable porchlight.service 2>/dev/null || true
echo "Porchlight installed: as the session user run  systemctl --user enable --now porchlight"
