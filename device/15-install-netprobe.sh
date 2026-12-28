#!/bin/bash
# Ramdisk running: installs the network test program (tools/netprobe) with its two launchd jobs. --remove takes it off again. Leaves both partitions unmounted.
. "$(dirname "$0")/lib.sh"; O="$W/build/netprobe"; B=/mnt1/usr/libexec/netprobe; J=/mnt1/System/Library/LaunchDaemons; proxy
rt 8 mount | grep -q 'disk0s1s1 on /mnt1' || { rt 60 'fsck_hfs -y -f /dev/disk0s1s1 2>&1 | tail -1'; rt 15 'mount_hfs /dev/disk0s1s1 /mnt1' >/dev/null; }
rt 8 mount | grep -q 'disk0s1s1 on /mnt1' || die "system partition is not mounted"
if [ "$1" = --remove ]; then r "rm -f $B $J/local.netprobe.net.plist $J/local.netprobe.watch.plist; sync" && say "netprobe removed"; else
  put(){ r "cat >$2 && chown 0:0 $2 && chmod $3 $2; sync" <"$1" || die "copy failed"; [ "$(r "cat $2" | shasum)" = "$(shasum <"$1")" ] || die "$2 differs"; }
  put "$O/netprobe" $B 755; for m in net watch; do put "$O/local.netprobe.$m.plist" $J/local.netprobe.$m.plist 644; done; r "ls -l $B $J/local.netprobe.*"; say "netprobe installed and verified"; fi
rt 15 'umount /mnt1; echo "umount s1 $?"; mount | grep -q mnt2 && umount /mnt2; echo "umount s2 $?"'; rt 60 'for i in 1 2; do fsck_hfs -n -f /dev/disk0s1s$i 2>&1 | tail -1; done'
