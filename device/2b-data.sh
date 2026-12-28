#!/bin/bash
# DESTRUCTIVE: formats the data partition again and fills it. Run right after a fresh ramdisk boot.
. "$(dirname "$0")/lib.sh"; F="$W/build/flash"; [ "$1" = --erase-this-iphone ] || die "refusing without --erase-this-iphone"; proxy
m=$(rt 8 mount); [[ "$m" == *" on / "* ]] || die "cannot read the mount list"; [[ "$m" == *disk0s1s2* ]] && die "data partition is mounted"
r '/sbin/newfs_hfs -s -J -v Data -b 4096 /dev/disk0s1s2' || die "format failed"; r 'mount_hfs /dev/disk0s1s2 /mnt2' || die "mount failed"
r "/usr/bin/tar --numeric-owner -xpf - -C /mnt2" <"$F/data.tar" >"$L/untar-data.log" 2>&1 || die "data.tar failed: $(tail -2 "$L/untar-data.log")"
r 'mkdir -p /mnt2/log; ls /mnt2; sync; umount /mnt2; fsck_hfs -n -f /dev/disk0s1s2 2>&1 | tail -2; fsck_hfs -n -f /dev/disk0s1s1 2>&1 | tail -1'; say "data partition done"
