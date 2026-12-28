#!/bin/bash
# Fills the freshly formatted system partition with iOS 7.1.2 and checks it.
. "$(dirname "$0")/lib.sh"; F="$W/build/flash"; proxy; m=$(rt 8 mount); [[ "$m" == *"disk0s1s1 on /mnt1"* ]] || rt 10 'mount_hfs /dev/disk0s1s1 /mnt1'
rt 8 'ls -A /mnt1' | grep -q System && die "system partition is not empty"
t=$SECONDS; say "copying root.tar"; r "/usr/bin/tar --numeric-owner -xpf - -C /mnt1" <"$F/root.tar" >"$L/untar-root.log" 2>&1 || die "root.tar failed: $(tail -2 "$L/untar-root.log")"
say "root.tar copied in $((SECONDS-t))s, tar messages: $(wc -l <"$L/untar-root.log" | tr -d ' ')"
r "printf '\n? [<= Level debug] file /var/log/ios7.log mode=0644 format=bsd\n' >>/mnt1/private/etc/asl.conf; sync"
C=/mnt1/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s
a=$(r "/bin/cat $C" | shasum | cut -d' ' -f1); b=$(shasum "$W/build/cache7/dyld_shared_cache_armv7s" | cut -d' ' -f1); [ "$a" = "$b" ] && say "system cache on the phone matches" || die "system cache differs"
rt 20 'umount /mnt1; echo umount rc $?'; r 'fsck_hfs -n -f /dev/disk0s1s1 2>&1 | tail -2' | tee "$L/fsck-s1.txt"; say "system partition done"
