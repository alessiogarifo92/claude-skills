#!/data/data/com.termux/files/usr/bin/bash
# Casa launcher. Runs in native Termux (from a home screen shortcut) and starts everything inside the
# proot-distro container that already holds adb, its pairing keys and Claude Code.
#
#   casa.sh install   create the home screen shortcuts and the start-at-boot script
#   casa.sh           start the app (or just open it, when it is already running)
#   casa.sh remote    also reachable from the Claude app: start Claude Code Remote Control
#   casa.sh boot      same as start, without opening the browser (used by Termux:Boot)
#   casa.sh update    download the latest version
#
# Optional overrides in ~/.casa/config:  CASA_DISTRO=ubuntu  CASA_USER=root  CASA_REF=main
set -u
APP="$(cd "$(dirname "$(readlink -f "$0")")" && pwd -P)"
DATA="$HOME/.casa"
RUNTIME="${PREFIX:-/data/data/com.termux/files/usr}/var/lib/proot-distro"
URL="http://127.0.0.1:8765"
CASA_DISTRO="" CASA_USER="" CASA_REF="main"
mkdir -p "$DATA" && chmod 700 "$DATA"
# shellcheck disable=SC1091
[ -f "$DATA/config" ] && . "$DATA/config"

die() { echo "ERRORE: $*" >&2; exit 1; }

rootfs_of() { # new layout first, then the one used before proot-distro 5
  local r
  for r in "$RUNTIME/containers/$1/rootfs" "$RUNTIME/installed-rootfs/$1"; do
    [ -d "$r" ] && { echo "$r"; return; }
  done
}

find_container() { # the container with adb; the user is the one owning the pairing keys
  local dir name root home
  command -v proot-distro >/dev/null || die "proot-distro non c'è. Apri Termux e scrivi: pkg install proot-distro"
  if [ -z "$CASA_DISTRO" ]; then
    for dir in "$RUNTIME"/containers/* "$RUNTIME"/installed-rootfs/*; do
      name="${dir##*/}"; root="$(rootfs_of "$name")"
      if [ -n "$root" ] && { [ -e "$root/usr/bin/adb" ] || [ -L "$root/usr/bin/adb" ]; }; then CASA_DISTRO="$name"; break; fi
    done
  fi
  [ -n "$CASA_DISTRO" ] || die "non trovo un ambiente con adb. Scrivi il suo nome in $DATA/config, per esempio CASA_DISTRO=ubuntu"
  if [ -z "$CASA_USER" ]; then
    CASA_USER=root; root="$(rootfs_of "$CASA_DISTRO")"
    if [ ! -f "$root/root/.android/adbkey" ]; then
      for home in "$root"/home/*; do [ -f "$home/.android/adbkey" ] && CASA_USER="${home##*/}"; done
    fi
  fi
}

inside() { # run a command in the container, with the app and its data at fixed paths
  proot-distro login "$CASA_DISTRO" --user "$CASA_USER" --bind "$APP:/opt/casa" --bind "$DATA:/opt/casa-data" -- \
    env CASA_DATA=/opt/casa-data "$@"
}

running() { curl -fs -m 2 "$URL/health" >/dev/null 2>&1; }

open_when_ready() {
  local i
  for i in $(seq 1 40); do
    if running; then termux-open-url "$URL/?k=$(cat "$DATA/token")"; return; fi
    sleep 0.5
  done
  echo "Casa non si è avviata entro 20 secondi (tentativi: $i)." >&2
}

ensure_token() { # created here, so the browser can be opened before the server has written anything
  [ -s "$DATA/token" ] && return
  (umask 077; head -c 24 /dev/urandom | base64 | tr '+/' '-_' | tr -d '=\n' > "$DATA/token")
}

serve() {
  find_container
  termux-wake-lock 2>/dev/null || true
  inside python3 /opt/casa/run.py
}

stop_server() { pkill -f /opt/casa/run.py 2>/dev/null || true; } # so that the new version is the one that runs

shortcut() { # shortcut <file> <casa.sh command>
  printf '#!/data/data/com.termux/files/usr/bin/bash\nexec bash "%s/casa.sh" %s\n' "$APP" "$2" > "$1"
  chmod 700 "$1"
}

case "${1:-start}" in
  install)
    find_container
    inside sh -c 'command -v python3 >/dev/null && command -v adb >/dev/null' || die "in $CASA_DISTRO mancano python3 o adb"
    stop_server
    ensure_token
    mkdir -p "$HOME/.shortcuts" "$HOME/.termux/boot"; chmod 700 "$HOME/.shortcuts" "$HOME/.termux/boot"
    shortcut "$HOME/.shortcuts/Casa" start
    shortcut "$HOME/.shortcuts/Casa con Claude" remote
    shortcut "$HOME/.termux/boot/casa" boot
    echo "Fatto (ambiente: $CASA_DISTRO, utente: $CASA_USER). Ora aggiungi il widget Termux:Widget alla schermata Home."
    ;;
  start)
    ensure_token
    if running; then open_when_ready; exit 0; fi
    open_when_ready &
    serve
    ;;
  boot)
    ensure_token
    running && exit 0
    serve > "$DATA/boot.log" 2>&1
    ;;
  remote)
    find_container
    termux-wake-lock 2>/dev/null || true
    # A folder of its own: Claude Code remembers "trust this folder" everywhere except in the home directory.
    echo "Se compare una domanda (Trust...? oppure Enable Remote Control?), scrivi y e premi Invio."
    echo "Poi apri l'app Claude, sezione Code: la sessione si chiama Casa. Lascia aperta questa finestra."
    # ANDROID_ROOT makes Claude Code 2.1.347+ crash here (anthropics/claude-code#117449). Unset it in the
    # login shell: the container's profile sets it again.
    # shellcheck disable=SC2016 # expanded inside the container
    inside bash -lc 'unset ANDROID_ROOT; PATH="$PATH:$HOME/.local/bin:$HOME/.npm-global/bin:/usr/local/bin"; mkdir -p "$HOME/casa" && cd "$HOME/casa" && exec claude remote-control --name "Casa"'
    code=$?
    # Termux closes the window with the command: keep it open, or the reason is never seen.
    echo; echo "Casa con Claude si è fermata (codice $code). Il motivo è scritto qui sopra."
    read -r -p "Premi Invio per chiudere. " _ || true
    exit "$code"
    ;;
  update)
    tmp="$(mktemp -d "$DATA/update.XXXXXX")"
    trap 'rm -rf "$tmp"' EXIT
    curl -fsSL "https://codeload.github.com/alessiogarifo92/claude-skills/tar.gz/$CASA_REF" -o "$tmp/app.tgz" || die "download non riuscito"
    tar xzf "$tmp/app.tgz" -C "$tmp" --strip-components=1
    [ -f "$tmp/home-devices/casa.sh" ] || die "la versione $CASA_REF non contiene l'app"
    cp -R "$tmp/home-devices/." "$APP/"
    stop_server
    echo "Aggiornata. Riapri Casa."
    exit 0 # this file has just been replaced: do not read further
    ;;
  *) sed -n '2,12p' "$0"; exit 2 ;;
esac
