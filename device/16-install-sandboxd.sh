#!/bin/bash
# Ramdisk running, system on /mnt1: installs sandboxd with its rule tables in iOS 8's order (tools/patch_sandboxd7.py). Apple's original is kept in /System/Library/Disabled7/sandbox; --remove puts it back.
. "$(dirname "$0")/lib.sh"; proxy; F=/mnt1/usr/libexec/sandboxd; K=/mnt1/System/Library/Disabled7/sandbox; NEW="$W/build/sandbox/sandboxd"
rt 8 mount | grep -q 'disk0s1s1 on /mnt1' || die "system partition is not mounted"
if [ "$1" = --remove ]; then r "[ -s $K/sandboxd ] && cp -p $K/sandboxd $F && chown 0:0 $F && chmod 755 $F && sync" && say "original sandboxd restored" || die "restore failed"; exit; fi
[ -f "$NEW" ] || die "build it first: tools/patch_sandboxd7.py"
r "mkdir -p $K; [ -f $K/sandboxd ] || cp -p $F $K/sandboxd; [ -s $K/sandboxd ]" || die "backup failed"
r "cat > $F.new" <"$NEW" || die "copy failed"; [ "$(r "cat $F.new" | shasum)" = "$(shasum <"$NEW")" ] || die "copy on the phone differs"
r "chown 0:0 $F.new; chmod 755 $F.new; mv $F.new $F; sync; ls -l $F $K" || die "installing failed"; say "sandboxd installed and verified"
