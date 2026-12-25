#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
# A login-less user service does not inherit the chat's Python environment.
pyver=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
for pkg in dbus-fast pillow; do
    case "$pkg" in dbus-fast) module=dbus_fast ;; pillow) module=PIL ;; esac
    if ! python3 -c "import $module" >/dev/null 2>&1; then
        for site in /nix/store/*-python"$pyver"-"$pkg"-*/lib/python"$pyver"/site-packages; do
            [ -d "$site/$module" ] || continue
            export PYTHONPATH="$site${PYTHONPATH:+:$PYTHONPATH}"
            break
        done
    fi
done
exec python3 -u -B bay_area_weather.py "$@"
