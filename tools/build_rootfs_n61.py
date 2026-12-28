#!/usr/bin/env python3
"""Turn the extracted iOS 7.1.2 (iPhone5,1) tree into an iPhone 6 system for the 8.4.1 kernel; emit root.tar + data.tar.
usage: build_rootfs_n61.py ROOT OWNERS.json CACHE IOS8_MOUNT OUTDIR [OVERLAY]   (OVERLAY: folder tree of changed programs that replaces or adds files)"""
import json,os,plistlib,shutil,stat,sys,tarfile,time
R,OWN,CACHE,I8,OUT=sys.argv[1:6]; own=json.load(open(OWN)); extra={}; log=[]
def note(s): log.append(s); print(" -",s)
def put(src,rel,mode=None):
    d=os.path.join(R,rel); os.makedirs(os.path.dirname(d),exist_ok=True)
    if os.path.isdir(src):
        for b,ds,fs in os.walk(src):
            for f in fs: put(os.path.join(b,f),os.path.join(rel,os.path.relpath(os.path.join(b,f),src)))
        return
    if os.path.lexists(d): os.chmod(d,0o644); os.remove(d)
    shutil.copyfile(src,d); extra[rel]=mode or stat.S_IMODE(os.stat(src).st_mode)&0o755|0o444
def plist(rel,fn):
    p=os.path.join(R,rel); d=plistlib.load(open(p,"rb")); fn(d); os.chmod(p,0o644); plistlib.dump(d,open(p,"wb"),fmt=plistlib.FMT_BINARY)
DSC="System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s"
p=os.path.join(R,DSC); os.chmod(p,0o644); shutil.copyfile(CACHE,p); note("patched shared cache")
p=os.path.join(R,"etc/fstab") if not os.path.islink(os.path.join(R,"etc")) else os.path.join(R,"private/etc/fstab")
os.chmod(p,0o644); open(p,"w").write("/dev/disk0s1s1 / hfs rw 0 1\n/dev/disk0s1s2 /private/var hfs rw,nosuid,nodev 0 2\n"); note("fstab for the 8.4.1 partition layout")
p=os.path.join(R,"usr/libexec/locationd"); os.chmod(p,0o755); f=open(p,"r+b"); f.seek(0x128128); b=f.read(4); assert b.hex() in("f0b503af","14207047"); f.seek(0x128128); f.write(bytes.fromhex("14207047")); f.close(); note("locationd hardware id (Skeuse site)")
for rel in("usr/share/firmware/multitouch/N61.mtprops","usr/share/firmware/wifi/C-4345__s-B1","Library/Audio/Tunings/N61","usr/standalone/firmware/SmartIOFirmwareT7000.bin"): put(os.path.join(I8,rel),rel); note("from 8.4.1: "+rel)
J="System/Library/LaunchDaemons/com.apple.jetsamproperties.%s.plist"; put(os.path.join(R,J%"N41"),J%"N61",0o644); note("jetsam properties N41 -> N61")
MT=os.path.join(R,"System/Library/Frameworks/MediaToolbox.framework")
if os.path.isdir(MT+"/N41"): put(MT+"/N41","System/Library/Frameworks/MediaToolbox.framework/N61"); note("MediaToolbox N41 -> N61")
env=lambda **k:(lambda d:d.setdefault("EnvironmentVariables",{}).update(k))
plist("System/Library/LaunchDaemons/com.apple.backboardd.plist",env(CA_NO_ACCEL="1")); plist("System/Library/LaunchDaemons/com.apple.SpringBoard.plist",env(CI_NO_ACCEL="1")); note("software compositing (iOS 7 has no A8 GPU driver)")
os.makedirs(R+"/System/Library/Disabled7",exist_ok=True)
for n in("com.apple.CommCenter","com.apple.CommCenterClassic","com.apple.mobile.softwareupdated","com.apple.softwareupdateservicesd","com.apple.mobile.obliteration","com.apple.mobile.keybagd"):   # keybagd without a key bag reboots into recovery mode
    a=f"{R}/System/Library/LaunchDaemons/{n}.plist"
    if os.path.exists(a): os.rename(a,f"{R}/System/Library/Disabled7/{n}.plist")
    own[f"System/Library/Disabled7/{n}.plist"]=own.get(f"System/Library/LaunchDaemons/{n}.plist",[0,0,0o644,0])
note("parked: cellular, software update, obliteration, key bag daemons")
if len(sys.argv)>6:
    V=sys.argv[6]; n=0
    for b,ds,fs in os.walk(V):
        for f in fs:
            q=os.path.join(b,f); rel=os.path.relpath(q,V); m=stat.S_IMODE(os.stat(q).st_mode); put(q,rel,m); n+=1
            if rel in own: own[rel][2]=m
    note(f"changed programs: {n}")
def owner(rel):
    if rel in own: return own[rel][0],own[rel][1],own[rel][2]&0o7777
    q=rel
    while q and q not in own: q=os.path.dirname(q)
    u,g=(own[q][0],own[q][1]) if q else (0,0); return u,g,extra.get(rel,0o755 if os.path.isdir(os.path.join(R,rel)) else None)
SKIP={".DS_Store",".fseventsd",".Trashes",".HFS+ Private Directory Data\r"}
os.makedirs(OUT,exist_ok=True); cnt={}
with tarfile.open(OUT+"/root.tar","w",format=tarfile.PAX_FORMAT) as rt, tarfile.open(OUT+"/data.tar","w",format=tarfile.PAX_FORMAT) as dt:
    for b,ds,fs in os.walk(R):
        ds.sort()
        for n in sorted(ds+fs):
            if n in SKIP: ds[:]=[x for x in ds if x!=n]; continue
            full=os.path.join(b,n); rel=os.path.relpath(full,R); isdata=rel.startswith("private/var/")
            ti=(dt if isdata else rt).gettarinfo(full,arcname=rel[len("private/var/"):] if isdata else rel)
            if ti is None: continue
            u,g,m=owner(rel); ti.uid,ti.gid,ti.uname,ti.gname=u,g,"",""
            if m is not None: ti.mode=m
            if ti.islnk(): ti.type=tarfile.REGTYPE; ti.linkname=""; ti.size=os.path.getsize(full)
            t=dt if isdata else rt
            if ti.isreg():
                if not os.access(full,os.R_OK): os.chmod(full,stat.S_IMODE(os.stat(full).st_mode)|0o400)   # tar keeps the recorded iOS mode
                with open(full,"rb") as fh: t.addfile(ti,fh)
            else: t.addfile(ti)
            cnt[t.name]=cnt.get(t.name,0)+1
for k,v in cnt.items(): print(os.path.basename(k),v,"entries",round(os.path.getsize(k)/1e9,2),"GB")
