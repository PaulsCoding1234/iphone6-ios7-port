#!/bin/bash
# Ramdisk running, system on /mnt1: replaces iOS 7's Wi-Fi firmware loader. Apple's original is kept in /System/Library/Disabled7/wifi; --remove puts it back.
. "$(dirname "$0")/lib.sh"; proxy; F=/mnt1/usr/libexec/wifiFirmwareLoader; K=/mnt1/System/Library/Disabled7/wifi; NEW="$W/build/wifi/wifiFirmwareLoader"
rt 8 mount | grep -q 'disk0s1s1 on /mnt1' || die "system partition is not mounted"
if [ "$1" = --remove ]; then r "[ -f $K/wifiFirmwareLoader ] && cp -p $K/wifiFirmwareLoader $F && chown 0:0 $F && chmod 755 $F && sync" && say "original Wi-Fi loader restored" || die "restore failed"; exit; fi
[ -f "$NEW" ] || die "build it first: tools/wifi/build.sh"
r "mkdir -p $K; [ -f $K/wifiFirmwareLoader ] || cp -p $F $K/wifiFirmwareLoader; [ -s $K/wifiFirmwareLoader ]" || die "backup failed"
r "cat > $F.new" <"$NEW" || die "copy failed"
[ "$(r "cat $F.new" | shasum)" = "$(shasum <"$NEW")" ] || die "copy on the phone differs"
r "chown 0:0 $F.new; chmod 755 $F.new; mv $F.new $F; sync; ls -l $F $K; ls -l /mnt1/usr/share/firmware/wifi/C-4345__s-B1" || die "installing failed"
say "Wi-Fi loader installed and verified"
