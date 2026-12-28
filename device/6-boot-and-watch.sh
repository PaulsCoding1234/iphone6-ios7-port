#!/bin/bash
# Boots iOS 7 from DFU and records what the phone does over USB for about a minute.
D="$(cd "$(dirname "$0")" && pwd)"; . "$D/lib.sh"; "$D/3-boot-ios7.sh" "${1:-3000}" || die "boot step failed"
proxy; last=x; for i in $(seq 1 35); do u=$("$T/irecovery" -m 2>/dev/null | head -1); [ -n "$u" ] || u=$(ioreg -p IOUSB -l -w0 | awk -F'= ' '/"USB Product Name"/{n=$2} /"idProduct"/{print $2}' | tr '\n' ' '); [ "$u" != "$last" ] && say "usb: ${u:-none}"; last="$u"; sleep 2; done
python3 "$W/tools/lockdown_version.py" 2>&1 | grep -vi 'connect:' | tee -a "$L/run.log"; say "watch finished"
