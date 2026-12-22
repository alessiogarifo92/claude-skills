# Decisions and plan

## Decisions (2026-12)
| Decision | Why |
|---|---|
| Runs on the phone, home Wi-Fi only | The PC is not left on; TV and tablet never leave home. Kubernetes and an always-on hub were rejected |
| Local web app, Python standard library | Reuses the existing Termux, adb pairing and Claude login; nothing to build or install. A native Kotlin app stays possible later |
| Claude proposes, the user taps | A model with direct adb access could disable the wrong thing |
| No SmartThings in the MVP | Personal tokens last 24 hours, so it needs an OAuth integration; and it cannot clean a tablet or phone. Useful only for Samsung TVs and appliances |
| Built anyway, although tools exist | [Tellyscope](https://github.com/man15h/tellyscope) and [CleanYourTV](https://github.com/Gathin23/cleanyourtv) cover TVs only. None was found that covers TV, tablet and phone, explains problems in plain words and asks before each change |

## To prove on the real devices
The automated tests use a fake adb. Not yet proven: starting from the widget, finding a device by itself on the Wi-Fi (Android may block it; typing the address still works), and each action on the real TV and tablet.

## Tickets
Drafts, in order. Not published as issues yet.

1. **First run on the real devices.** Install, connect TV, tablet and phone, check and clean each. Done when all three show a check and one change is undone.
2. **Weekly check.** Check connected devices once a week and notify only if something needs attention. Needs Termux:API; no automatic changes.
3. **TV remote.** Arrows, OK, Back, Home, volume and text typing from the phone.
4. **See the screen.** A screenshot of the TV or tablet, also for Claude to explain an error on it. Shown before it is sent.
5. **Install an app.** Send an APK from the phone to the TV or tablet, with its name and a confirmation.
6. **Free big space.** Show what takes the space (video, downloads, app data); deleting is always chosen item by item.
7. **Windows PC.** A small companion for the PC: same check, startup programs, temporary files. Only while the PC is on.
8. **SmartThings.** Samsung TV and appliances: state and on/off, through OAuth. First check that the user owns a device it would control.
9. **Native app decision.** Only if Termux proves annoying in daily use: compare a Kotlin app with an embedded adb library.
