"""Run the 8.4.1 kernel's own priority->class lookup (0xffffff8002a59c2c) on iOS 7 and on translated request values."""
import struct
from unicorn import *; from unicorn.arm64_const import *
b=open("build/kc841/kc.raw","rb").read(); segs=[];o=32
for _ in range(struct.unpack_from("<I",b,16)[0]):
    c,z=struct.unpack_from("<II",b,o)
    if c==0x19: segs.append(struct.unpack_from("<QQQQ",b,o+24))
    o+=z
def rd(v,n): f=next(f+v-a for a,s,f,z in segs if a<=v<a+z); return b[f:f+n]
B=0xffffff8002a55000
def cls(p):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM); u.mem_map(B,0xb000); u.mem_write(B,rd(B,0x9000)); u.mem_write(B+0x9000,rd(B+0x9000,0x1000)); u.mem_map(0x10000,0x10000); u.reg_write(UC_ARM64_REG_SP,0x18000)
    u.reg_write(UC_ARM64_REG_X0,p&0xffffffffffffffff); u.reg_write(UC_ARM64_REG_LR,0x10000); u.emu_start(0xffffff8002a59c2c,0x10000,count=400)
    r=u.reg_read(UC_ARM64_REG_X0)&0xffffffff; return r-(1<<32) if r>>31 else r
if __name__=="__main__":
    for n,p in [("iOS7 HIGH",0),("iOS7 DEFAULT",1),("iOS7 LOW",2),("iOS7 BG",3),("iOS7 HIGH+oc",0x10000),("iOS7 DEFAULT+oc",0x10001),("0x20ff",0x20ff),("0x10ff",0x10ff),("0x8ff",0x8ff),("0x4ff",0x4ff),("0x2ff",0x2ff),("0x1ff",0x1ff),("0x800008ff",0xffffffff800008ff)]:
        try: r=cls(p)
        except UcError as e: r=str(e)
        print(f"{n:16} {p&0xffffffff:#10x} -> class index {r}","" if isinstance(r,str) or 0<=r<=5 else "  => rejected with EINVAL")
