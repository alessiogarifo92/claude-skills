# Casa

Check and clean the devices at home (Android/Google TV, Android tablet, phone) from the phone, without a terminal. Ask Claude what is wrong in plain words; it can look, but every change waits for a tap.

Runs entirely on the phone, inside the Termux container that already holds adb and Claude Code. No server, no account, no dependencies beyond Python and adb. The interface is in Italian.

## Install (once)

Termux:Widget (and Termux:Boot, to start at boot) must come from the same source as Termux itself. To see which one it is, run `echo $TERMUX_APK_RELEASE` in Termux:

| It prints | Widget | Boot |
|---|---|---|
| `F_DROID` | [F-Droid](https://f-droid.org/en/packages/com.termux.widget) | [F-Droid](https://f-droid.org/en/packages/com.termux.boot/) |
| `GITHUB` | [GitHub](https://github.com/termux/termux-widget/releases/latest) | [GitHub](https://github.com/termux/termux-boot/releases/latest) |

`INSTALL_FAILED_SHARED_USER_INCOMPATIBLE` means the source is the wrong one: take the other. Do not uninstall Termux to fix it, that deletes the container, the pairing keys and the Claude login.

In Termux (not inside the container):

```bash
mkdir -p "$HOME/casa-app" && curl -fsSL https://codeload.github.com/alessiogarifo92/claude-skills/tar.gz/main | tar xz -C "$HOME/casa-app" --strip-components=2 --wildcards '*/home-devices/*' && bash "$HOME/casa-app/casa.sh" install
```

Then:
1. Android Settings → Apps → Termux → allow "Display over other apps", and set Battery to "Unrestricted".
2. Long-press the home screen → Widgets → Termux:Widget. Tap **Casa**: it starts the app and opens it in the browser.
3. In Chrome, menu → "Add to Home screen" gives it its own icon. That icon only opens a running app; after a phone restart tap the widget first, or install Termux:Boot and open it once.

**Casa con Claude** in the same widget starts Claude Code Remote Control, to work on the devices from the Claude app. The first time it needs answers in the Termux window (trust the folder, enable Remote Control).

`casa.sh update` downloads the latest version. Overrides (container, user, version) go in `~/.casa/config`, see the top of `casa.sh`.

## Connect a device

Tap **+** and follow the steps. The app looks for the device on the Wi-Fi, so normally only the 6-digit code is typed. Android switches Wireless debugging off at every restart: turn it on again, then tap "Ricollega". There is no way around this without root.

Keep the phone and the devices on the same home Wi-Fi; do not use this on a public network, because Wireless debugging is on.

## How it is built

| File | Job |
|---|---|
| `casa.sh` | Termux side: shortcuts, start, boot, Remote Control, update |
| `casa/adb.py`, `mdns.py`, `devices.py` | find, pair, connect; follow a device whose port or address changed |
| `casa/health.py` | the check and its thresholds |
| `casa/actions.py` | the only changes that exist; each is verified afterwards and logged |
| `casa/assistant.py`, `devctl`, `proposals.py` | Claude, its single tool, and the cards waiting for a tap |
| `casa/server.py`, `web/` | local web app |

**Safety.**
- The server listens on `127.0.0.1` only and needs a secret key kept in `~/.casa/token`; other sites and other apps on the phone are refused.
- Claude runs as the user's own `claude` with a single allowed command, `devctl`, which reads and proposes. It cannot run adb, other programs, or a change. Text coming from a device could mislead its answer, not act.
- System, Google, Samsung, Xiaomi, banking and identity apps cannot be stopped or disabled.
- Questions use the user's own Claude plan. Do not offer this app to other people with this login: each person needs their own.

## Tests

```bash
cd home-devices && python3 -m unittest discover -s tests -t . && bash tests/casa_sh_test.sh
```

They use `tests/fake_adb`, not real devices. See [docs/plan.md](docs/plan.md) for what still has to be proven on the real ones and what comes next.
