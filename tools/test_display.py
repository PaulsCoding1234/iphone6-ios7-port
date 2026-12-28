"""Display calls of a patched cache against the real 8.4.1 kernel code. usage: test_display.py CACHE [CACHE...]
Runs the cache's own functions (swap submit, default framebuffer, brightness correction) in an ARM emulator up to the kernel call, then runs
the kernel's swap size check (0xffffff8002b94160) in an ARM64 emulator with the size that arrived."""
import sys,struct; sys.path.insert(0,"tools"); import patch_cache7_a8 as P
from unicorn import *; from unicorn.arm_const import *; from unicorn.arm64_const import *
sys_argv=sys.argv; sys.argv=["x"]; exec(open("tools/kxref.py").read().split('if __name__')[0]); sys.argv=sys_argv
LIB,ST,OBJ,DATA=0x32778000,0x100000,0x200000,0x396a0000
def user(C,fn,r1=0,r2=0):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); u.mem_map(LIB,0x9000); u.mem_write(LIB,C.rd(LIB,0x9000)); u.mem_map(ST,0x10000); u.mem_map(OBJ,0x10000); u.mem_map(0x300000,0x1000)
    u.mem_map(0x396a8000,0x10000); u.mem_write(0x396a8000,struct.pack("<I",0x300000)*0x4000)      # stack-guard pointers
    for i in range(78): u.mem_write(OBJ+0x10+4*i,struct.pack("<I",0x5000+i))
    u.mem_write(OBJ+0x10+75*4,struct.pack("<I",0xffffffff)); u.mem_write(OBJ+0xc,struct.pack("<I",0x707)); got=[]
    def h(uc,a,s,d):
        if a in(0x3277eadc,0x3277eaec):
            r=[uc.reg_read(x) for x in(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]; sp=uc.reg_read(UC_ARM_REG_SP)
            n=r[3]*(8 if a==0x3277eadc else 1); got.append((r,bytes(uc.mem_read(r[2],n)) if n else b"",struct.unpack("<2I",uc.mem_read(sp,8)))); uc.emu_stop()
    u.hook_add(UC_HOOK_CODE,h); u.reg_write(UC_ARM_REG_SP,ST+0x8000); u.reg_write(UC_ARM_REG_LR,ST+1); u.reg_write(UC_ARM_REG_R0,OBJ); u.reg_write(UC_ARM_REG_R1,r1); u.reg_write(UC_ARM_REG_R2,r2)
    u.emu_start(fn|1,0,count=3000); assert got; return got[0]
def kernel(size):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM); pg=0xffffff8002b94000; u.mem_map(pg,0x1000); u.mem_write(pg,b[v2f(pg):v2f(pg)+0x1000]); u.mem_map(0x100000,0x10000); res=[]
    u.mem_map(0xffffff8002b8a000,0x3000); u.mem_map(0xffffff8002b95000,0x1000)
    for a in(0xffffff8002b8c1fc,0xffffff8002b8a314,0xffffff8002b95584): u.mem_write(a,struct.pack("<I",0xd65f03c0))   # lock, trace, log -> ret
    q=lambda a,v:u.mem_write(a,struct.pack("<Q",v)); q(0x1000d8+0x1000,0x102000); q(0x102000,0x103000); q(0x103580,0x104000)
    def h(uc,a,s,d):
        if a==0xffffff8002b95584: res.append("size mismatch")
        if a==0x104000: res.append("accepted"); uc.emu_stop()
        if a==0x105000: uc.emu_stop()
    u.hook_add(UC_HOOK_CODE,h); u.reg_write(UC_ARM64_REG_SP,0x10f000); u.reg_write(UC_ARM64_REG_X30,0x105000); u.reg_write(UC_ARM64_REG_X0,0x101000); u.reg_write(UC_ARM64_REG_X1,0x106000); u.reg_write(UC_ARM64_REG_X2,size)
    u.emu_start(0xffffff8002b94160,0,count=200); return res[0]
for p in sys.argv[1:]:
    C=P.Cache(p); print("==",p)
    r,m,_=user(C,0x3277a830); w=struct.unpack("<%dI"%(len(m)//4),m)
    print(f"  swap: selector {r[1]}, {r[3]} bytes, first 75 words unchanged: {w[:75]==tuple(0x5000+i for i in range(75))}, tail {[hex(x) for x in w[75:]]}\n        real kernel check: {kernel(r[3])}")
    r,m,s=user(C,0x32779c20,0,0x201000); print(f"  default framebuffer: selector {r[1]}, {r[3]} inputs {struct.unpack('<%dQ'%r[3],m)}, output pointers set: {all(s)}   (kernel wants 2)")
    r,m,_=user(C,0x3277ac54,0x10000); print(f"  brightness correction: selector {r[1]}, {r[3]} input {struct.unpack('<%dQ'%r[3],m)}   (kernel: 50 = brightness correction, 49 = set_display_size)")
