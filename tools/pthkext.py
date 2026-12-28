"""Map com.apple.kec.pthread inside the 8.4.1 kernelcache: segments and the function table it hands the kernel."""
import struct,sys
b=open("build/kc841/kc.raw","rb").read(); base=0xffffff8002a55000
segs=[];o=32
for _ in range(struct.unpack_from("<I",b,16)[0]):
    c,z=struct.unpack_from("<II",b,o)
    if c==0x19: segs.append(struct.unpack_from("<QQQQ",b,o+24))
    o+=z
def off(v): return next(f+v-a for a,s,f,z in segs if a<=v<a+z)
h=off(base); o=h+32
for _ in range(struct.unpack_from("<I",b,h+16)[0]):
    c,z=struct.unpack_from("<II",b,o)
    if c==0x19:
        n=b[o+8:o+24].rstrip(b"\0").decode(); v=struct.unpack_from("<QQQQ",b,o+24); print(n,[hex(x) for x in v])
        for i in range(struct.unpack_from("<I",b,o+64)[0]):
            q=o+72+80*i; print("   ",b[q:q+16].rstrip(b"\0").decode(),[hex(x) for x in struct.unpack_from("<QQ",b,q+32)])
    o+=z
