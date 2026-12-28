#!/bin/bash
# From DFU: boots the SSH ramdisk, mounts the system partition and writes the changed cache blocks. Leaves the data partition alone.
D="$(cd "$(dirname "$0")" && pwd)"; . "$D/lib.sh"
"$D/1-boot-ramdisk.sh" "${1:-3000}" || die "ramdisk step failed"
# iOS 7 was powered off without unmounting and the volume has no journal: the kernel refuses to mount it (EINVAL) until fsck marks it clean.
rt 90 'fsck_hfs -y -f /dev/disk0s1s1 2>&1 | tail -1'
rt 15 'mount_hfs /dev/disk0s1s1 /mnt1; echo "mount rc $?"'
"$D/7-update-cache.sh" "$W/build/cache7-prev/dyld_shared_cache_armv7s" || die "cache update failed"
say "ready for the next boot"
