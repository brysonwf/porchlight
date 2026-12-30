# Porchlight

A phone firewall that stays out of the way, built on [OpenSnitch](https://github.com/evilsocket/opensnitch). Version 0.4.

- Every new connection is **allowed** and written down; nothing waits for an answer.
- The first time an app connects, a **notification** says so ("Firefox connected to example.com"), with a **Deny** button.
- The **Porchlight app** is one list: every app's icon and name, whether it is allowed, whether it came with the phone or was
  installed later, when it last connected, and an arrow up when it connects out and down when it listens on the phone. A menu sets
  the order. In a very wide window the list has columns, with the first time, how often and where to; tap a heading to sort. Tap an app
  for its own page, with all of that and the switch that blocks it from connecting out: the list itself has nothing to touch by
  accident while scrolling.
- The way **in** is only shown, not blocked: OpenSnitch judges what goes out. A listener of the system or another user shows its
  port when its program cannot be seen.
- An icon in the **tray**, where the desktop has one: gray, or green while a new app waits for your yes or no. A click opens Porchlight,
  another one closes it. Quit closes the window and takes the icon away; the firewall goes on.
- The window has a close button on a monitor and none on the phone; Ctrl+W and Alt+F4 close it too.
- **One screen or two.** On a phone's screen one page at a time. On a monitor the window is both screens of a Surface Duo: the apps on
  the left, the chosen app's page on the right, with larger text where a monitor's points are small. Made narrower it is one page again.

Porchlight judges by **who is asking**, not by program and address: your carrier (named from the SIM), the system (updates, the
clock, network checks), each installed app with its helper programs, and each unknown program by itself.

OpenSnitch's daemon does the hard part: it sees each new connection, finds the program behind it, and enforces the rules.
Porchlight takes the place of its window and speaks the daemon's own protocol.

The window is made with KDE's toolkit, Qt 6 and Kirigami.
Used on the Surface Duo 2 with KDE Plasma (Debian 13, on OpenDuo's drivers); nothing in it is made for one phone.

## Install

Debian 13 or newer:

    sh tools/build-deb.sh
    sudo apt install ./dist/porchlight_*_all.deb
    systemctl --user enable --now porchlight      # as yourself, not root

Then open Porchlight from the app list. OpenSnitch's own window leaves the menu and no longer starts by itself, because the two
cannot run at the same time; its package stays, since Porchlight uses its protocol files.

The kernel must be able to queue connections for a program (`nfqueue`). Debian's own kernel can; a phone's kernel may not.

Without a package: `sudo sh install.sh` puts the same files in the same places; what else is needed stands in `tools/build-deb.sh`.

## Groups

Add or change groups in `/etc/porchlight/groups.json` or `~/.config/porchlight/groups.json`:

    {"backup": {"title": "Your backup wants to connect", "why": "Nightly backups.", "processes": ["restic", "rclone"]}}

`PORCHLIGHT_SOCKET` sets the socket (default `unix:///tmp/osui.sock`, the daemon's `Server.Address`).

What Porchlight saw and decided is in `~/.local/share/porchlight/`; the rules themselves are files in `/etc/opensnitchd/rules`.

## Not yet

**Android apps (Waydroid):** their traffic is forwarded from the container, not sent by a program on the phone, so OpenSnitch does
not see it.

## License

GPL-3.0-or-later (it uses OpenSnitch's GPL-3.0 protocol files). See [LICENSE](LICENSE).

Written by Claude (Anthropic's AI) working on the phone end to end, with Bryson directing and testing.
