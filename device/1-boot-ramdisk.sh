#!/bin/bash
# Non-destructive: boots an iOS 8.4.1 SSH ramdisk and lists the disks (mounts none).
. "$(dirname "$0")/lib.sh"; B="$W/build/ramdisk8"
pwn "$1"; loaders "$B/iBSS.img4" "$B/iBEC.img4"; send "$B/ramdisk.img4"; cmd ramdisk; send "$B/tree.img4"; cmd devicetree; send "$B/kernel.img4"; cmd bootx
proxy; last=; for i in $(seq 1 75); do u=$(ioreg -p IOUSB -l -w0 | awk -F'= ' '/"idVendor"/{v=$2} /"idProduct"/{p=$2} /"idVendor"|"idProduct"/{if(v==1452&&p)print p}' | sort -u | tr '\n' ' '); [ "$u" != "$last" ] && say "usb product: ${u:-none}"; last="$u"
  [ $((i%3)) = 0 ] && r true 2>/dev/null && { up=1; break; }; sleep 1; done; [ -n "$up" ] || die "ramdisk SSH did not come up"; say "ramdisk SSH is up"
r 'uname -a; ls -l /dev/disk0*; mount' 2>&1 | tee "$L/layout.txt"
