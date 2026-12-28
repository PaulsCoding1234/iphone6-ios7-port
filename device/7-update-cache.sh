#!/bin/bash
# Ramdisk running, system partition mounted on /mnt1: writes only the 4 KB blocks of the system cache that differ from OLD, then compares the whole file.
. "$(dirname "$0")/lib.sh"; NEW="$W/build/cache7/dyld_shared_cache_armv7s"; OLD="$1"; C=/mnt1/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s; proxy
rt 8 mount | grep -q 'disk0s1s1 on /mnt1' || die "system partition is not mounted"
[ "$(stat -f %z "$NEW")" = "$(stat -f %z "$OLD")" ] || die "sizes differ"
B=$(python3 - "$OLD" "$NEW" <<'P'
import sys
a,b=(open(x,"rb") for x in sys.argv[1:]); i=0; S=1<<20
while True:
    x,y=a.read(S),b.read(S)
    if not x: break
    if x!=y: [print(i*256+k) for k in range(256) if x[k*4096:k*4096+4096]!=y[k*4096:k*4096+4096]]
    i+=1
P
); say "changed blocks: $(echo $B)"
for k in $B; do dd if="$NEW" bs=4096 skip=$k count=1 2>/dev/null | r "dd of=$C bs=4096 seek=$k count=1 conv=notrunc 2>/dev/null" || die "write failed"; done
for n in 1 2 3; do r true && break; sleep 2; done   # sshd sometimes refuses a login right after many short ones
a=$(r "sync; cat $C" | shasum | cut -d' ' -f1); [ "$a" = "$(shasum "$NEW" | cut -d' ' -f1)" ] && say "system cache on the phone matches" || die "system cache differs"
rt 15 'umount /mnt1; echo "umount s1 $?"; umount /mnt2; echo "umount s2 $?"'; rt 40 'for i in 1 2; do fsck_hfs -n -f /dev/disk0s1s$i 2>&1 | tail -1; done'; say "cache updated"
