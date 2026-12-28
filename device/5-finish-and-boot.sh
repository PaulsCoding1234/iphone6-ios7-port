#!/bin/bash
# DESTRUCTIVE (data partition only). DFU -> ramdisk -> data partition -> restart -> DFU -> iOS 7, then watches the phone.
D="$(cd "$(dirname "$0")" && pwd)"; . "$D/lib.sh"; [ "$1" = --erase-this-iphone ] || die "refusing without --erase-this-iphone"
"$D/1-boot-ramdisk.sh" 3000 || die "ramdisk step failed"
"$D/2b-data.sh" --erase-this-iphone || die "data step failed"
say "restarting the phone; second DFU needed"; rt 6 'reboot' >/dev/null; sleep 4; exec "$D/6-boot-and-watch.sh"
