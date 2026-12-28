#!/bin/bash
# Ramdisk running, system partition on /mnt1: installs the re-signed programs from build/apps7. The first run keeps Apple's originals in /System/Library/Disabled7/apps. --restore puts them back.
. "$(dirname "$0")/lib.sh"; proxy; cd "$W/build/apps7" || die "no build/apps7"; K=/mnt1/System/Library/Disabled7/apps
rt 8 mount | grep -q 'disk0s1s1 on /mnt1' || die "system partition is not mounted"
F=(); while IFS= read -r f; do F+=("${f#./}"); done < <(find . -type f | sort); [ ${#F[@]} = 12 ] || die "expected 12 programs, found ${#F[@]}"
if [ "$1" = --restore ]; then for f in "${F[@]}"; do r "[ -f '$K/$f' ] && cat '$K/$f' >'/mnt1/$f'" || die "restore of $f failed"; done; r sync; say "original programs restored"; exit; fi
tar -cf - "${F[@]}" | r "mkdir -p /mnt1/System/Library/Disabled7/new && cd /mnt1/System/Library/Disabled7/new && tar -xf -" || die "copy failed"
{ echo "cd /mnt1 || exit 1; N=System/Library/Disabled7/new"; for f in "${F[@]}"; do echo "f='$f'; [ -f \"\$f\" ] || exit 2; [ -f \"$K/\$f\" ] || { mkdir -p \"$K/\${f%/*}\" && cp -p \"\$f\" \"$K/\$f\"; } || exit 3; chown 0:80 \"\$N/\$f\"; chmod 755 \"\$N/\$f\"; mv -f \"\$N/\$f\" \"\$f\" || exit 4"; done; echo "rm -rf \$N; sync"; } >"$L/install-apps.sh"
r "$(cat "$L/install-apps.sh")" || die "install failed"
for n in 1 2 3; do r true && break; sleep 2; done
a=$(r "cd /mnt1; $(printf "cat '%s'; " "${F[@]}")" | shasum); b=$(cat "${F[@]}" | shasum); [ "$a" = "$b" ] && say "12 re-signed programs installed and verified" || die "programs on the phone differ"
