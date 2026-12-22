#!/usr/bin/env bash
# Tests casa.sh with a fake Termux: throwaway HOME and PREFIX, fake proot-distro. Run: bash home-devices/tests/casa_sh_test.sh
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
FAIL=0
check() { local d="$1"; shift; if "$@" >/dev/null 2>&1; then echo "ok   - $d"; else echo "FAIL - $d"; FAIL=1; fi; }
export HOME="$TMP/home" PREFIX="$TMP/usr" LOG="$TMP/log"
R="$PREFIX/var/lib/proot-distro"
mkdir -p "$HOME" "$TMP/bin" "$R/containers/alpine/rootfs/usr/bin" "$R/installed-rootfs/ubuntu/usr/bin" "$R/installed-rootfs/ubuntu/home/ale/.android"
touch "$R/installed-rootfs/ubuntu/usr/bin/adb" "$R/installed-rootfs/ubuntu/home/ale/.android/adbkey"
printf '#!/bin/bash\necho "proot $*" >> "$LOG"\n' > "$TMP/bin/proot-distro"
printf '#!/bin/bash\necho "open $*" >> "$LOG"\n' > "$TMP/bin/termux-open-url"
printf '#!/bin/bash\n[ -e "$HOME/up" ]\n' > "$TMP/bin/curl"
printf '#!/bin/bash\ntrue\n' > "$TMP/bin/termux-wake-lock"
chmod +x "$TMP/bin/"*; export PATH="$TMP/bin:$PATH"
run() { : > "$LOG"; bash "$ROOT/casa.sh" "$@" > "$TMP/out" 2>&1 < /dev/null; }

run install
check "install succeeds" grep -q "Fatto (ambiente: ubuntu, utente: ale)" "$TMP/out"
check "shortcut starts the app" grep -q "casa.sh\" start" "$HOME/.shortcuts/Casa"
check "second shortcut and boot script exist" test -x "$HOME/.shortcuts/Casa con Claude" -a -x "$HOME/.termux/boot/casa"
check "token is private" test "$(stat -c %a "$HOME/.casa/token")" = 600
key="$(cat "$HOME/.casa/token")"
check "token is long and url-safe" grep -qE '^[A-Za-z0-9_-]{32}$' "$HOME/.casa/token"
run boot
check "boot runs the server in the right container" grep -q "login ubuntu --user ale --bind $ROOT:/opt/casa --bind $HOME/.casa:/opt/casa-data -- env CASA_DATA=/opt/casa-data python3 /opt/casa/run.py" "$LOG"
check "boot does not open the browser" bash -c "! grep -q ^open '$LOG'"
touch "$HOME/up"; run start
check "already running: only opens it" test "$(cat "$LOG")" = "open http://127.0.0.1:8765/?k=$key"
run remote
check "remote control starts in its own folder" grep -q 'casa" && exec claude remote-control' "$LOG"
check "remote control avoids the ANDROID_ROOT crash" grep -q "unset ANDROID_ROOT" "$LOG"
check "remote control: the reason of a stop stays on screen" grep -q "si è fermata (codice 0)" "$TMP/out"
echo 'CASA_DISTRO=alpine CASA_USER=bob' > "$HOME/.casa/config"; run remote
check "config overrides detection" grep -q "login alpine --user bob" "$LOG"
rm "$HOME/.casa/config" "$R/installed-rootfs/ubuntu/usr/bin/adb"; run install
check "no adb anywhere: says what to do" grep -q "ERRORE: non trovo un ambiente con adb" "$TMP/out"
run nonsense
check "unknown command prints the usage" grep -q "casa.sh install" "$TMP/out"
exit $FAIL
