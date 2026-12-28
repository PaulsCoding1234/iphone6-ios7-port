#!/usr/bin/env python3
"""bobikA8's booting iOS 8.4.1 n61 kernel -> hosts the iOS 7.1.2 armv7s shared region. usage: SRC.im4p OUT.im4p
vm_shared_region_create: 32-bit base 0x20000000 -> 0x2c000000 (iOS 7 cache 0x2c000000..0x3c3f4000; iOS 7 dyld sits at 0x2be00000).
IO80211Family: Wi-Fi requests are allowed for programs with com.apple.wlan.authentication or process 0; iOS 7's wifid has no such entitlement.
  The check calls proc_pid()==0; it now calls proc_suser()==0, so any root process may ask, ordinary apps still may not."""
import struct,subprocess,sys,os
src,out=sys.argv[1:3]; t=out+".tmp"; x=out+".extra"; py=[sys.executable,"-m","pyimg4","im4p"]
subprocess.run(py+["extract","-i",src,"-o",t,"--extra",x],check=True,capture_output=True)
d=bytearray(open(t,"rb").read()); e=open(x,"rb").read()
if d[-len(e):]==e: del d[-len(e):]
o=0xffffff8002306dd8-0xffffff8002002000; want=0xd2a58013
cur=struct.unpack_from("<I",d,o)[0]; assert cur in(0xb26303f3,want),hex(cur); struct.pack_into("<I",d,o,want)
def off(v):
    o=32
    for _ in range(struct.unpack_from("<I",d,16)[0]):
        c,z=struct.unpack_from("<II",d,o)
        if c==0x19:
            va,vs,fo,fs=struct.unpack_from("<QQQQ",d,o+24)
            if va<=v<va+fs: return fo+v-va
        o+=z
at,suser=0xffffff80028dd570,0xffffff8002312994; bl=0x94000000|((suser-at)>>2)&0x3ffffff
cur=struct.unpack_from("<I",d,off(at))[0]; assert cur in(0x94000000|((0xffffff80028f6038-at)>>2)&0x3ffffff,bl),hex(cur); struct.pack_into("<I",d,off(at),bl)
open(t,"wb").write(d); subprocess.run(py+["create","-i",t,"-o",out,"-f","rkrn","-d","KernelCacheBuilder-778.30.5","--lzss","--extra",x],check=True,capture_output=True)
os.remove(t); os.remove(x); print("wrote",out,os.path.getsize(out))
