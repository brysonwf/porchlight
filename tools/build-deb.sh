#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Builds dist/porchlight_<version>_all.deb: the same files in the same places as install.sh, so either can replace the other.
#   sh tools/build-deb.sh
set -eu
D=$(cd "$(dirname "$0")/.." && pwd); V=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' "$D/porchlight"); mkdir -p "$D/dist"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; umask 022; p=$t/porchlight; mkdir -p "$p/DEBIAN"
DESTDIR=$p sh "$D/install.sh"
rm -f "$p/usr/share/icons/hicolor/icon-theme.cache"
cat > "$p/DEBIAN/control" <<CTL
Package: porchlight
Version: $V
Architecture: all
Maintainer: Porchlight <porchlight@localhost>
Depends: opensnitch, python3-opensnitch-ui, python3-grpcio, python3-gi,
 python3-pyside6.qtwidgets, python3-pyside6.qtqml, python3-pyside6.qtquick, python3-pyside6.qtquickcontrols2, python3-pyside6.qtdbus,
 qml6-module-org-kde-kirigami, qml6-module-org-kde-kirigamiaddons-formcard, qml6-module-org-kde-kirigamiaddons-tableview,
 qml6-module-org-kde-desktop, qt6-svg-plugins, qt6-wayland
Section: net
Priority: optional
Description: phone firewall that stays out of the way
 A window for the OpenSnitch firewall: every new app is allowed and listed,
 with a notification to deny it. Lives in the tray where the desktop has one.
CTL
printf '#!/bin/sh\n[ "$1" = configure ] || exit 0\nsystemctl --global enable porchlight.service 2>/dev/null || true\n' > "$p/DEBIAN/postinst"
printf '#!/bin/sh\n[ "$1" = remove ] || exit 0\nsystemctl --global disable porchlight.service 2>/dev/null || true\n' > "$p/DEBIAN/prerm"
chmod 755 "$p/DEBIAN/postinst" "$p/DEBIAN/prerm"
dpkg-deb --root-owner-group --build "$p" "$D/dist/porchlight_${V}_all.deb"
