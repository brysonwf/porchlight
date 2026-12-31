# Porchlight

A phone firewall that stays out of the way: every app may connect until you say no. Built on [OpenSnitch](https://github.com/evilsocket/opensnitch).
Version 0.5.2, for Debian 13 with KDE Plasma.

![The window on a monitor: the list of apps beside one app's page. Below it the same pages, one at a time, on a phone's screen.](docs/porchlight.png)

*Made-up apps. On top a monitor, below a phone's screen: the list, then the app you tapped.*

## Using it

- **A new app connects:** it is let through, and a notification says so ("Weather connected to api.weather.example"), with a **Deny** button.
- **Block an app, or allow it again:** tap it in the list and turn its switch. It takes a few seconds to count.
- **The list** shows each app, whether it is allowed, whether it came with the phone or was installed later, and when it was last used.
  ↑ means it connects out, ↓ that it listens for others. The button at the top changes the order.
- **An app's page** also shows when it first connected, how often, its program and where to.
- **The tray icon** is green when a new app has connected and you have not looked yet, else gray. A click opens the window, another closes it.
  Quit takes the window and the icon away; the firewall goes on.

On a monitor the list and the app's page stand side by side, on a phone's screen one at a time. A very wide window shows the list in columns; click a
heading to sort. Colors, fonts and the 12 or 24 hour clock follow your KDE settings.

Porchlight goes by **who is asking**. Your carrier's services count as one, so do the system's (updates, the clock, network checks), and each app counts
together with its helper programs. Any other program has its own line.

## Install

There is no ready-made package yet; you build it, which takes a moment. You need Debian 13 and a kernel with `nfqueue`: Debian's own has it, a phone's may not.

    sudo apt install git
    git clone https://github.com/brysonwf/porchlight
    cd porchlight
    sh tools/build-deb.sh
    sudo apt install ./dist/porchlight_*_all.deb

This also installs OpenSnitch, which does the blocking. Its own window must not run beside Porchlight. It is gone from the menu, but still starts
when you log in; this stops it:

    mkdir -p ~/.config/autostart
    printf '[Desktop Entry]\nType=Application\nName=OpenSnitch\nExec=opensnitch-ui\nHidden=true\n' > ~/.config/autostart/opensnitch_ui.desktop

Then start Porchlight's background part, as yourself and not as root, and open Porchlight from the app list:

    systemctl --user enable --now porchlight

**Update:** close the window, then in the same folder:

    git pull
    rm -rf dist
    sh tools/build-deb.sh
    sudo apt install ./dist/porchlight_*_all.deb
    systemctl --user daemon-reload
    systemctl --user restart porchlight

**Remove:** `sudo apt remove porchlight`. OpenSnitch stays, and so do the rules, blocked apps included: they are the files `porchlight-*.json` in
`/etc/opensnitchd/rules`.

**The older window:** up to 0.4.3 it was made with GTK. To go back, run `git checkout fecac4d`, then the update steps from `rm -rf dist` on, with
`--allow-downgrades` after `apt install`. `git switch main` and the update steps bring you forward again. Your list and your choices stay.

## What it cannot do

- **Block the way in.** Apps that listen are only shown; OpenSnitch judges what goes out.
- **See Android apps (Waydroid).** Their traffic passes by OpenSnitch.
- **Tell apart apps that share one program.** Block one web app that runs in Chrome, and Chrome and the others are blocked too.

Tested on a Surface Duo 2 with KDE Plasma 6.3, with its own screens and on a monitor. The 0.5 window has passed its touch tests on a simulated Duo;
with a real finger on the phone it is not tried yet. Other desktops are not tested.

## Your own groups

To let several programs count as one, name them in `~/.config/porchlight/groups.json` (or, for everybody, `/etc/porchlight/groups.json`), then restart
the background part with `systemctl --user restart porchlight`:

    {"backup": {"title": "Your backup wants to connect", "why": "Nightly backups.", "processes": ["restic", "rclone"]}}

What Porchlight saw and what you decided is in `~/.local/share/porchlight/`, only on your device.

## License

GPL-3.0-or-later (it uses OpenSnitch's GPL-3.0 protocol files). See [LICENSE](LICENSE).

Written by Claude (Anthropic's AI) working on the phone end to end, with Bryson directing and testing.
