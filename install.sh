#!/bin/bash
# User-local installer. --check stages a complete copy without touching systemd.
set -euo pipefail
cd -- "$(dirname -- "$0")"
case "${1:-}" in
  '') check=false ;;
  --check) check=true ;;
  *) echo 'Usage: ./install.sh [--check]' >&2; exit 2 ;;
esac
unit=bay-area-weather.service
dest="$HOME/.local/share/bay-area-weather"
units="$HOME/.config/systemd/user"
if [[ "$PWD" == "$dest" ]]; then
    echo 'Run from a source checkout, not the installed copy.' >&2; exit 1
fi
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/app"/{fonts,photos,sounds}
for file in *.py; do
    case "$file" in test_*|render_previews.py|golden_gate_study.py) continue ;; esac
    install -m644 "$file" "$stage/app/"
done
install -m644 fonts/{Inter.ttf,OFL.txt} "$stage/app/fonts/"
install -m644 photos/*.jpg photos/CREDITS.md "$stage/app/photos/"
install -m644 sounds/*.wav sounds/*.md "$stage/app/sounds/"
install -m644 gallery.png README.md "$stage/app/"
install -m755 run-bay-area-weather.sh "$stage/app/"
# Match the service's clean environment. Import and render without weather
# requests, a display window, or a D-Bus sensor/LED claim.
(
    cd "$stage/app"
    export PATH=/usr/bin:/bin
    command -v curl >/dev/null || { echo 'curl is required.' >&2; exit 1; }
    env -i HOME="$HOME" PATH="$PATH" PYTHONNOUSERSITE=1 ./run-bay-area-weather.sh --check
) || { echo 'Check Python, Pillow and dbus-fast; see README.md.' >&2; exit 1; }
if $check; then exit 0; fi
if (( EUID == 0 )); then echo 'Run as the regular Lapis user, not root.' >&2; exit 1; fi
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}"
manager() {
    busctl --user call org.freedesktop.systemd1 /org/freedesktop/systemd1 org.freedesktop.systemd1.Manager "$@"
}
# Some Lapis shells can reach the user manager only via its D-Bus interface.
busctl --user status org.freedesktop.systemd1 >/dev/null || {
    echo 'Cannot reach your systemd user manager. Run in a Lapis login terminal.' >&2; exit 1;
}
if ! busctl --system introspect ai.pamir.Lapis1 /ai/pamir/Lapis1/AppWindowManager ai.pamir.Lapis1.AppWindowManager >/dev/null; then
    echo 'Lapis app-window service unavailable. Check the device firmware.' >&2; exit 1
fi
mkdir -p "$dest" "$units"
cp -R "$stage/app/." "$dest/"
install -m644 "$unit" "$units/$unit"
manager Reload >/dev/null
manager EnableUnitFiles asbb 1 "$unit" false false >/dev/null
manager Reload >/dev/null
manager RestartUnit ss "$unit" replace >/dev/null
echo "Installed in $dest. Open Bay Area Weather in the app switcher."
