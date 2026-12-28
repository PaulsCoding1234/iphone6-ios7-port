#!/bin/bash
# DFU -> ramdisk -> copies iOS 7's logs, crash reports and a list of changed files to the Mac. Leaves the ramdisk running for fixes.
D="$(cd "$(dirname "$0")" && pwd)"; . "$D/lib.sh"; [ "$1" = --now ] || "$D/1-boot-ramdisk.sh" 3000 || die "ramdisk step failed"
umask 077; O="$L/pull-$(date +%H%M%S)"; mkdir -p "$O"; proxy
rt 90 'fsck_hfs -n -f /dev/disk0s1s2 2>&1 | tail -3; mount_hfs /dev/disk0s1s2 /mnt2 2>&1 | grep -v re-key; fsck_hfs -y -f /dev/disk0s1s1 2>&1 | tail -1; mount_hfs /dev/disk0s1s1 /mnt1 2>&1 | grep -v re-key; mount' | tee "$O/mounts.txt"
rt 30 'cd /mnt2 && find . -type f -size -20000k ! -path "./mobile/Library/PreinstalledAssets/*" -exec stat -f "%Sm %z %N" -t "%m-%d %H:%M:%S" {} +' >"$O/files.txt"
r 'cd /mnt2 && tar -cf - --exclude=./mobile/Library/PreinstalledAssets . 2>/dev/null' >"$O/var.tar" </dev/null & p=$!; for i in $(seq 1 45); do kill -0 $p 2>/dev/null || break; sleep 1; done; kill $p 2>/dev/null
mkdir "$O/var"; tar -xf "$O/var.tar" -C "$O/var" 2>/dev/null; say "logs in ${O##*/}: $(wc -l <"$O/files.txt" | tr -d ' ') files on the data partition"
ls -la "$O/var/log" "$O/var/logs" 2>/dev/null; find "$O/var" -name '*.ips' -o -name '*.plist' -path '*CrashReporter*' -o -name '*.panic*' -o -path '*Logs*' -type f | sed "s|$O/||" | sort | head -60
echo "=== crash reports ==="; find "$O/var" \( -name '*.ips' -o -name '*.panic' -o -name '*.crash' -o -path '*CrashReporter*latest*' \) -type f -exec ls -la {} \; 2>/dev/null | awk '{print $5, $NF}'
echo "=== ios7.log (my asl file), last 40 ==="; tail -40 "$O/var/log/ios7.log" 2>/dev/null
echo "=== any backboardd / SpringBoard / configd / wifid mentions in logs ==="
grep -rhoE '(backboardd|SpringBoard|configd|lockdownd|wifid|mediaserverd|assertiond)\[[0-9]+\].{0,80}' "$O/var/log" "$O/var/logs" 2>/dev/null | sort -u | tail -40
