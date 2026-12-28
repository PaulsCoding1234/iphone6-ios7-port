#!/bin/bash
# Non-destructive: boots the iOS 8.4.1 already on the phone through our signed boot files.
. "$(dirname "$0")/lib.sh"; B="$W/build/boot"; K="${KERNEL:-Kernelcache.ios8.img4}"
pwn "$1"; loaders "$B/iBSS.img4" "$B/iBEC.img4"
send "$B/DeviceTree.img4"; cmd devicetree; send "$B/$K"; cmd bootx; say "booting $K"
