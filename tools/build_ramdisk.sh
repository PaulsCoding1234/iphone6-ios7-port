#!/bin/bash
# build_ramdisk.sh BOBIKA8_FOLDER TOOLS_FOLDER BOOT_FOLDER OUT : makes the SSH ramdisk that installs iOS 7.
# iOS 8.4.1's own restore ramdisk + the SSH programs that come with bobikA8 + two text libraries from the iOS 12 ramdisk (re-signed with SHA-1 for iOS 8).
set -euo pipefail; cd "$(dirname "$0")/.."; BK="$1"; T="$2"; B="$3"; O="$4"; M="$BK/assets/backup/legacy-ios-kit/IM4M8"
D="$O/tmp"; rm -rf "$D"; mkdir -p "$D"
one(){ local f; f=("$@"); [ ${#f[@]} = 1 ] && [ -e "${f[0]}" ] || { echo "expected exactly one of: $*" >&2; exit 1; }; printf '%s' "${f[0]}"; }
C="$(dirname "$(one "$BK"/cache/iPhone7,2/components-12H321-*/restore-ramdisk.im4p)")"; R="$(one "$BK"/cache/iPhone7,2/ramdisk-source-lik-*/ramdisk)"
quiet(){ "$@" >"$D/log" 2>&1 || { cat "$D/log" >&2; exit 1; }; }
quiet "$T/img4" -i "$C/restore-ramdisk.im4p" -o "$D/rd.dmg"; quiet "$T/img4" -i "$R" -o "$D/rd12.dmg"
gunzip -c "$BK/assets/backup/ssh.tar.gz" >"$D/ssh.tar"
for l in iconv.2 charset.1; do quiet "$T/hfsplus" "$D/rd12.dmg" extract "/usr/lib/lib$l.dylib" "$D/lib$l.dylib"
  [ -s "$D/lib$l.dylib" ] || tar -xOf "$D/ssh.tar" "usr/lib/lib$l.dylib" >"$D/lib$l.dylib" 2>/dev/null || tar -xOf "$D/ssh.tar" "./usr/lib/lib$l.dylib" >"$D/lib$l.dylib"
  chmod 755 "$D/lib$l.dylib"; quiet codesign -f -s - --digest-algorithm=sha1,sha256 -i "com.apple.lib$l" "$D/lib$l.dylib"; done
python3 - "$D/ssh.tar" "$D/tools.tar" "$D" <<'P'
import io,re,sys,tarfile
src,out,D=sys.argv[1:]; n=0
drop=re.compile(r"trollstore|usr/share|usr/lib/(engines|ossl|terminfo|libmagic)|local/bin/(wget|procexp|jlutil|filemon|netbottom|lsdtrip|shaihulud|dbclient|ssh$)|/(img4|img4tool|snaputil|nano|rnano|sqlite3)$|\._")
keep_stock={"bin/cat","bin/launchctl","usr/bin/sed","usr/lib/libresolv.9.dylib"}      # the 8.4.1 ramdisk's own copies stay
with tarfile.open(src) as a, tarfile.open(out,"w",format=tarfile.USTAR_FORMAT) as b:
    for m in a:
        k=m.name[2:] if m.name.startswith("./") else m.name; k=k.rstrip("/")
        if drop.search(m.name+("/" if m.isdir() else "")) or k in keep_stock or (k.startswith("private/etc/") and not k.startswith(("private/etc/dropbear","private/etc/profile"))): continue
        b.addfile(m,a.extractfile(m) if m.isreg() else None); n+=1
    for l in("libiconv.2.dylib","libcharset.1.dylib"):
        d=open(f"{D}/{l}","rb").read(); i=tarfile.TarInfo("usr/lib/"+l); i.size=len(d); i.mode=0o755; b.addfile(i,io.BytesIO(d))
print("SSH tools:",n+2,"entries")
P
"$T/hfsplus" "$D/rd.dmg" untar "$D/tools.tar" 2>&1 | grep -iE 'error|fail|space' && exit 1
for p in usr/local/bin/restored_external usr/local/bin/dropbear bin/bash usr/bin/tar; do "$T/hfsplus" "$D/rd.dmg" extract "/$p" "$D/x" >/dev/null 2>&1; { tar -xOf "$D/ssh.tar" "$p" 2>/dev/null || tar -xOf "$D/ssh.tar" "./$p"; } | cmp -s - "$D/x" || { echo "ramdisk check failed: $p" >&2; exit 1; }; done
# the restore iBEC, without the option that may reformat the storage and with the boot text on the screen
python3 -m pyimg4 im4p extract -i "$(one "$BK"/output/*/8.4.1/boot/iBEC-restore.im4p)" -o "$D/ibec.raw" >/dev/null
python3 - "$D/ibec.raw" <<'P'
import sys
b=open(sys.argv[1],"rb").read(); a=b"serial=3 -v wdt=-1 nand-enable-reformat=1 -restore"; assert b.count(a)==1,"unexpected boot arguments in iBEC-restore"
n=b" "*9+b"-v wdt=-1"+b" "*24+b"-restore"; assert len(n)==len(a); open(sys.argv[1],"wb").write(b.replace(a,n))
P
quiet "$T/img4" -i "$D/ibec.raw" -o "$O/iBEC.img4" -M "$M" -A -T ibec; quiet "$T/img4" -i "$D/rd.dmg" -o "$O/ramdisk.img4" -M "$M" -A -T rdsk
quiet "$T/img4" -i "$C/kernel.rkrn.im4p" -o "$O/kernel.img4" -M "$M" -T rkrn; cp "$B/iBSS.img4" "$O/iBSS.img4"; cp "$B/DeviceTree.img4" "$O/tree.img4"; rm -rf "$D"
