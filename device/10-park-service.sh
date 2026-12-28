#!/bin/bash
# 10-park-service.sh LABEL [--restore] : ramdisk running, system partition on /mnt1. Moves a launchd job to /System/Library/Disabled7 (or back).
. "$(dirname "$0")/lib.sh"; proxy; A="/mnt1/System/Library/LaunchDaemons/$1.plist"; B="/mnt1/System/Library/Disabled7/$1.plist"; [ "$2" = --restore ] && { t=$A; A=$B; B=$t; }
rt 8 mount | grep -q 'disk0s1s1 on /mnt1' || die "system partition is not mounted"
r "[ -f $B ] && [ ! -f $A ] || mv $A $B; sync; [ -f $B ] && [ ! -f $A ] && ls -l $B" || die "moving $1 failed"; say "$1: ${2:-parked}"
