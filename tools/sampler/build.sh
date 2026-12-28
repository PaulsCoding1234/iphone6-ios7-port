#!/bin/bash
# Builds the sampler (armv7, iOS 7) without an SDK, checks every import against iOS 7's own libraries and signs it (SHA-1, ad hoc).
set -e; cd "$(dirname "$0")/../.."; O=build/sampler; mkdir -p $O; PY="${PY:-python3}"
clang -target armv7-apple-ios7.0 -isysroot /var/empty -ffreestanding -Os -fno-stack-protector -Wall -c tools/sampler/sampler.c -o $O/s.o
U=$(nm -u $O/s.o | sort -u)
$PY - $U <<'P'
import sys; sys.path.insert(0,"tools"); from dsc_abi import C
c=C("build/cache7/dyld_shared_cache_armv7s"); sy=set()
for l in c.i:
    if l.startswith("/usr/lib/system/") or l=="/usr/lib/libSystem.B.dylib": sy|=set(c.syms(l))
bad=[w for w in sys.argv[1:] if w not in sy]; print("imports",len(sys.argv)-1,"missing in iOS 7:",bad); sys.exit(bool(bad))
P
printf -- '--- !tapi-tbd-v2\narchs: [ armv7, armv7s ]\nplatform: ios\ninstall-name: /usr/lib/libSystem.B.dylib\nexports:\n  - archs: [ armv7, armv7s ]\n    symbols: [ dyld_stub_binder, %s ]\n...\n' "$(echo $U | sed 's/ /, /g')" >$O/libSystem.tbd
clang -target armv7-apple-ios7.0 -isysroot /var/empty -nostdlib -L$O -lSystem $O/s.o -o $O/ios7sampler
# Xcode's linker leaves the Thumb bit out of LC_MAIN; iOS 7's dyld needs it (Apple's own binaries have it set)
python3 - $O/ios7sampler <<'P'
import struct,sys
f=open(sys.argv[1],"r+b"); b=f.read(); n=struct.unpack_from("<I",b,16)[0]; q=28
for _ in range(n):
    c,z=struct.unpack_from("<II",b,q)
    if c==0x80000028: e=struct.unpack_from("<Q",b,q+8)[0]; f.seek(q+8); f.write(struct.pack("<Q",e|1)); print("entry",hex(e|1))
    q+=z
P
printf '<?xml version="1.0" encoding="UTF-8"?><plist version="1.0"><dict><key>task_for_pid-allow</key><true/><key>get-task-allow</key><true/><key>platform-application</key><true/></dict></plist>' >$O/ent.xml
ldid -Hsha1 -S$O/ent.xml $O/ios7sampler
cat >$O/local.ios7sampler.plist <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>Label</key><string>local.ios7sampler</string><key>ProgramArguments</key><array><string>/usr/libexec/ios7sampler</string></array><key>RunAtLoad</key><true/></dict></plist>
P
plutil -convert binary1 $O/local.ios7sampler.plist; file $O/ios7sampler
