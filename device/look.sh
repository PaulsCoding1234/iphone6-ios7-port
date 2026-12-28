#!/bin/bash
. "$(dirname "$0")/lib.sh"; proxy
echo "[fsck s1]"; rt 40 'fsck_hfs -y -f /dev/disk0s1s1 2>&1 | tail -4; mount_hfs /dev/disk0s1s1 /mnt1 2>&1 | grep -v re-key; mount | grep mnt1'
echo "[dirs touched since boot on s2]"; rt 15 'cd /mnt2; find . -newer /mnt2/log/notifyd.log 2>/dev/null | head -60; echo "-- dirs"; find . -type d -exec stat -f "%Sm %N" -t "%m-%d %H:%M:%S" {} + | grep -E "00:0[2-9]:|01:0[2-9]:|2[0-9]:0[2-9]:" | head -60'
echo "[s1 changed files]"; rt 40 'cd /mnt1; find . -newer /mnt1/private/etc/asl.conf 2>/dev/null | head -60'
