#!/bin/bash
# Step 2: ERASES the iPhone 6 and installs iOS 7.1.2 from the files made by 1-build.sh. Needs the phone in DFU mode twice.
#   usage: installer/2-install.sh
W="$(cd "$(dirname "$0")/.." && pwd)"; [ -e "$W/build/.done/all" ] || { echo "Run installer/1-build.sh first."; exit 1; }
. "$W/device/lib.sh"; F="$W/build/flash"; C=System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s
[ -x "$T/irecovery" ] || die "bobikA8 not found in $BK. Set BOBIKA8 to its folder."
ready(){ local n; for n in 1 2 3 4 5 6; do r true 2>/dev/null && return; sleep 2; done; die "the phone does not answer any more. Put it in DFU mode and start this again"; }   # its SSH refuses logins that follow each other too quickly
dfu(){ cat <<T

Put the iPhone 6 in DFU mode, connected to this Mac:
  1. Hold Home and Power together for about 10 seconds.
  2. Let go of Power, but keep holding Home for about 10 more seconds.
  3. The screen must stay black. An Apple logo or a cable picture means: try again.

T
}
cat <<'T'
This installs iOS 7.1.2 on an iPhone 6. Please read:
  - EVERYTHING on the phone is erased: photos, apps, accounts, messages. Make a backup first.
  - After every shutdown the phone only starts with the help of this Mac.
  - Phone calls, mobile data, Touch ID and Bluetooth do not work. Saved passwords are not protected.
  - It is experimental: so far iOS 7 has run on one iPhone 6. To go back, restore the phone with Finder.
T
printf '\nType ERASE to go on: '; read -r a; [ "$a" = ERASE ] || { echo "Nothing was changed."; exit 1; }

dfu; say "waiting for the phone"; wait_mode '^DFU' "${WAIT:-1800}" >/dev/null || die "no phone in DFU mode was found; nothing was changed"
is_n61 || die "this is not an iPhone 6 (iPhone7,2); nothing was changed"
# iOS 7 cannot check Activation Lock on this phone, so only a phone that its owner had activated is accepted: bobikA8's backup holds that phone's own activation record.
e="$(q ECID)"; e="$(printf '%s' "${e#0x}" | tr 'A-F' 'a-f')"; while [ ${#e} -lt 16 ]; do e="0$e"; done
R="$BK/devices/$e/backup"; [ -s "$R/activation_record.plist" ] && plutil -extract AccountToken raw "$R/activation_record.plist" >/dev/null 2>&1 && (cd "$R" && shasum -a 256 -c checksums.sha256 >/dev/null 2>&1) ||
  die "bobikA8 has no activation record of this phone. Set the phone up normally on iOS 12.5.8 (not locked to somebody's Apple account), run bobikA8's 'dump', then its 'downgrade', and start this again. Nothing was changed"
"$W/device/1-boot-ramdisk.sh" 60 || die "the installer did not start on the phone; nothing was changed. Put it in DFU mode and start this again"

ready; x="$(rt 10 'uname -a; mount; ls /dev/disk0s1s1 /dev/disk0s1s2')"; grep -q 'iPhone7,2' <<<"$x" && grep -q ' on / ' <<<"$x" || die "unexpected answer from the phone; nothing was changed"
grep -q disk0s1s1.on <<<"${x// /.}" && die "the system partition is in use; nothing was changed"
n="$(grep -c '^/dev/disk0s1s[12]$' <<<"$x")"; [ "$n" = 2 ] || die "the phone does not have the storage layout of iOS 8.4.1. Run bobikA8's 'downgrade' first. Nothing was changed"
ready; g="$(r 'dd if=/dev/rdisk0s1s1 bs=4096 count=1 2>/dev/null' | python3 -c 'import struct,sys; b=sys.stdin.buffer.read(); print(b[1024:1026] in (b"H+",b"HX") and struct.unpack_from(">I",b,1064)[0]*struct.unpack_from(">I",b,1068)[0]//10**6 or 0)')"
[ "${g:-0}" -ge 2900 ] || die "the system partition has an unexpected size (${g:-unknown} MB, about 3000 needed). Run bobikA8's 'downgrade' first. Nothing was changed"

ready; say "erasing the phone"; r '/sbin/newfs_hfs -s -v System -b 4096 /dev/disk0s1s1 && /sbin/newfs_hfs -s -J -v Data -b 4096 /dev/disk0s1s2' >"$L/format.log" 2>&1 || die "formatting failed (see logs/device/format.log). Put the phone in DFU mode and start this again"
again="Put the phone in DFU mode and start this again; it begins from the start"
fill(){ # fill ARCHIVE DEVICE FOLDER
  ready; rt 20 "mount_hfs $2 $3" >/dev/null; rt 10 mount | grep -q "^$2 on $3 " || die "the phone did not open its new storage. $again"
  ready; local t=$SECONDS; say "copying $1 ($(du -h "$F/$1" | awk '{print $1}')); this takes a few minutes, keep the phone connected"
  r "/usr/bin/tar --numeric-owner -xpf - -C $3" <"$F/$1" >"$L/copy-$1.log" 2>&1 || die "copying failed (see logs/device/copy-$1.log). $again"; say "$1 copied in $((SECONDS-t)) s"; }
fill root.tar /dev/disk0s1s1 /mnt1
for f in "$C:cache7/dyld_shared_cache_armv7s" "usr/libexec/sandboxd:sandbox/sandboxd" "usr/libexec/wifiFirmwareLoader:wifi/wifiFirmwareLoader"; do
  ready; a="$(r "sync; cat /mnt1/${f%%:*}" | shasum)"; [ "$a" = "$(shasum <"$W/build/${f#*:}")" ] || die "a file on the phone is not what was sent: ${f%%:*}. $again"; done; say "system files verified"
fill data.tar /dev/disk0s1s2 /mnt2
ready; r 'G=/mnt2/logs/mediaserverd; mkdir -p /mnt2/log $G && printf 0 >$G/h6isp.guard && : >$G/h6isp.log && chown -R 501:501 $G; sync; cd /; umount /mnt1; umount /mnt2; sync' >"$L/finish.log" 2>&1
for i in 1 2; do ready; c="$(rt 90 "fsck_hfs -n -f /dev/disk0s1s$i 2>&1 | tail -1")"; grep -q 'appears to be OK' <<<"$c" || die "the check of partition $i failed: $c. $again"; done; say "iOS 7.1.2 is installed and checked"
rt 6 reboot >/dev/null 2>&1; [ -f "$L/iproxy.pid" ] && kill "$(cat "$L/iproxy.pid")" 2>/dev/null; rm -f "$L/iproxy.pid"
echo; echo "Now the first start. The phone may show an Apple logo or a cable picture; that is normal."; sleep 5
"$W/Start iPhone 6/Start iPhone 6.command" || { echo "The installation itself is complete. Start the phone with: Start iPhone 6/Start iPhone 6.command"; exit 1; }
echo; echo "Keep the folder 'Start iPhone 6' and a copy of it: the phone needs it after every shutdown."
