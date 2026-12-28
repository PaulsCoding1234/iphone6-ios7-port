#!/bin/bash
# Ramdisk running: puts the stack sampler (tools/sampler) on the system partition. --remove takes it off again. Leaves both partitions unmounted.
. "$(dirname "$0")/lib.sh"; O="$W/build/sampler"; B=/mnt1/usr/libexec/ios7sampler; J=/mnt1/System/Library/LaunchDaemons/local.ios7sampler.plist; proxy
rt 8 mount | grep -q 'disk0s1s1 on /mnt1' || { rt 60 'fsck_hfs -y -f /dev/disk0s1s1 2>&1 | tail -1'; rt 15 'mount_hfs /dev/disk0s1s1 /mnt1' >/dev/null; }
rt 8 mount | grep -q 'disk0s1s1 on /mnt1' || die "system partition is not mounted"
if [ "$1" = --remove ]; then r "rm -f $B $J; sync" && say "sampler removed"; else
  r "cat >$B && chown 0:0 $B && chmod 755 $B" <"$O/ios7sampler" || die "copy failed"; r "cat >$J && chown 0:0 $J && chmod 644 $J; sync" <"$O/local.ios7sampler.plist" || die "copy failed"
  for p in "$B:$O/ios7sampler" "$J:$O/local.ios7sampler.plist"; do [ "$(r "cat ${p%%:*}" | shasum)" = "$(shasum <"${p#*:}")" ] || die "${p%%:*} differs"; done; r "ls -l $B $J"; say "sampler installed and verified"; fi
rt 15 'umount /mnt1; echo "umount s1 $?"; mount | grep -q mnt2 && umount /mnt2; echo "umount s2 $?"'; rt 60 'for i in 1 2; do fsck_hfs -n -f /dev/disk0s1s$i 2>&1 | tail -1; done'
