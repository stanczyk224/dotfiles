#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
exec /usr/bin/python -I desktop.py install "$@"
