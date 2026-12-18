#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Install Porchlight (root):
#   sh install.sh   -> /usr/local/bin/porchlight, /usr/share/porchlight/porchlightlib, the app entry, and the
#                      background part as a systemd user service for every user (OpenDuo's shell starts nothing
#                      from ~/.config/autostart); opensnitch-ui's own autostart is switched off.
# Needs: opensnitch (daemon), python3-opensnitch-ui (its protocol), python3-grpcio, gir1.2-adw-1.
set -e
D=$(cd "$(dirname "$0")" && pwd); R=${DESTDIR:-}
install -Dm755 "$D/porchlight" "$R/usr/local/bin/porchlight"
install -d "$R/usr/share/porchlight/porchlightlib"
install -m644 "$D"/porchlightlib/*.py "$R/usr/share/porchlight/porchlightlib/"
install -d "$R/usr/local/share/applications"
cat > "$R/usr/local/share/applications/org.altbryson.Porchlight.desktop" << 'EOT'
[Desktop Entry]
Type=Application
Name=Porchlight
Comment=Firewall: who connected, in and out
Exec=/usr/local/bin/porchlight
Icon=security-high
Categories=Network;Security;
X-Purism-FormFactor=Workstation;Mobile;
EOT
install -d "$R/usr/lib/systemd/user"
cat > "$R/usr/lib/systemd/user/porchlight.service" << 'EOT'
[Unit]
Description=Porchlight (OpenSnitch UI: allow, catalog, notify)
PartOf=graphical-session.target
After=graphical-session.target

[Service]
ExecStart=/usr/local/bin/porchlight --service
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
EOT
rm -f "$R/etc/xdg/autostart/porchlight.desktop"
for h in /home/*; do
    [ -d "$h" ] || continue
    install -d "$h/.config/autostart"
    printf '[Desktop Entry]\nType=Application\nName=OpenSnitch\nHidden=true\n' > "$h/.config/autostart/opensnitch_ui.desktop"
    chown -R "$(stat -c %U "$h"):" "$h/.config/autostart" 2>/dev/null || true
done
systemctl --global enable porchlight.service 2>/dev/null || true
echo "Porchlight installed: as the session user run  systemctl --user enable --now porchlight"
