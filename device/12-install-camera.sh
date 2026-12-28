#!/bin/bash
# Ramdisk running, system on /mnt1 and data on /mnt2: installs the camera plug-in with its firmware and set files. --rotate-rear / --rotate-front turn a picture by 180 degrees, --remove takes everything out again.
. "$(dirname "$0")/lib.sh"; proxy; M=/mnt1/System/Library/MediaCapture; cd "$W/build/camera" || die "no build/camera"
m="$(rt 8 mount)"; for x in 'disk0s1s1 on /mnt1' 'disk0s1s2 on /mnt2'; do grep -q "$x" <<<"$m" || die "not mounted: $x"; done
if [ "$1" = --remove ]; then r "rm -f $M/H6ISP.mediacapture $M/H6ISP/*; sync"; say "camera plug-in removed"; exit; fi
F=(H6ISP.mediacapture); while IFS= read -r f; do F+=("$f"); done < <(find H6ISP -type f -name '*.bin' | sort); [ ${#F[@]} = 18 ] || die "expected 18 files, found ${#F[@]}"
tar -cf - "${F[@]}" | r "mkdir -p $M && cd $M && tar -xf -" || die "copy failed"
c="cd $M; rm -f H6ISP/rotate-rear H6ISP/rotate-front;"; for o in "$@"; do case $o in --rotate-rear|--rotate-front) c="$c : > H6ISP/${o#--};";; *) die "unknown option $o";; esac; done
r "$c chown -R 0:0 .; chmod 755 . H6ISP H6ISP.mediacapture; chmod 644 H6ISP/*; G=/mnt2/logs/mediaserverd; mkdir -p \$G; printf 0 > \$G/h6isp.guard; : > \$G/h6isp.log; chown -R 501:501 \$G; sync" || die "setting permissions failed"
a=$(r "cd $M; cat ${F[*]}" | shasum); b=$(cat "${F[@]}" | shasum); [ "$a" = "$b" ] && say "camera plug-in installed and verified (${#F[@]} files) $*" || die "files on the phone differ"
