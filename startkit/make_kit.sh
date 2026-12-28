#!/bin/bash
# make_kit.sh OUT : puts everything needed to start the phone into one folder that works on its own.
set -e; . "$(dirname "$0")/../device/lib.sh"; O="$1"; [ -n "$O" ] || { echo "usage: make_kit.sh OUT"; exit 1; }; mkdir -p "$O/bin" "$O/boot"
cp "$T/gaster" "$T/irecovery" "$O/bin/"; for f in iBSS iBEC DeviceTree Kernelcache.ios7; do cp "$W/build/boot/$f.img4" "$O/boot/"; done
cp "$(dirname "$0")/start.command" "$O/Start iPhone 6.command"; chmod 755 "$O/Start iPhone 6.command" "$O"/bin/*; cd "$O"; shasum -a 256 bin/* boot/* >checksums.txt; echo "made: $O"
