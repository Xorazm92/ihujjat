#!/usr/bin/env bash
# iHujjat — boshqaruv (Linux / macOS).  ./BOSHQARUV-HAMMASI.sh [start|stop|restart|status|serve|build]
set -e
cd "$(dirname "$0")"
exec python3 boshqaruv.py "${1:-status}" "${@:2}"
