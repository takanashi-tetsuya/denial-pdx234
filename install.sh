#!/bin/sh
# Run from a checkout. Never pipe an installer from the network into a shell.
set -eu
umask 077
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 -IB "$root/local/run.py" "$@"
