"""Runs the four functions that made every web request wait, from a cache, in an ARM emulator. usage: test_webwait.py CACHE...
Any call out of the function is recorded; one that would ask another process fails the test."""
import sys,struct; sys.path.insert(0,"tools/sampler"); sys.path.insert(0,"tools")
from symbolize import Sym
from unicorn import *; from unicorn.arm_const import *
def run(Y,fn,r0,mem={},r1=0):
    c=Y.c; u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); calls=[]
    for a,z,f in c.m: u.mem_map(a,(z+0xfff)&~0xfff); u.mem_write(a,bytes(c.b[f:f+z]))
    u.mem_map(0x100000,0x100000); u.mem_map(0x700000,0x1000); u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000); u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
    for a,b in mem.items(): u.mem_write(a,b)
    # a call leaves the function through its stub or directly: stop at the first instruction outside the function's own range
    v,n=RANGE[fn]
    def edge(u,pc,sz,_):
        if v<=pc<v+n or pc==0x700000: return
        calls.append(target(Y,pc)); u.reg_write(UC_ARM_REG_R0,0); u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    u.hook_add(UC_HOOK_CODE,edge); u.reg_write(UC_ARM_REG_R0,r0); u.reg_write(UC_ARM_REG_R1,r1); u.reg_write(UC_ARM_REG_SP,0x1f0000); u.reg_write(UC_ARM_REG_LR,0x700001)
    for i in range(4,12): u.reg_write(UC_ARM_REG_R0+i,0xa0+i)
    u.emu_start(v|1,0x700000,count=20000)
    assert u.reg_read(UC_ARM_REG_PC)&~1==0x700000 and u.reg_read(UC_ARM_REG_SP)==0x1f0000,"did not return cleanly"
    assert all(u.reg_read(UC_ARM_REG_R0+i)==0xa0+i for i in range(4,12) if i not in(9,)),"changed a register it must keep"
    return u.reg_read(UC_ARM_REG_R0),calls,u
def target(Y,pc):   # name behind an ARM stub: ldr ip,[pc]; add ip,pc,ip; ldr pc,[ip]
    w=lambda a:struct.unpack("<I",Y.c.b[Y.c.o(a):Y.c.o(a)+4])[0]; n=Y.name(pc)
    if w(pc)&0xfffff000==0xe59fc000 and w(pc+4)==0xe08fc00c: return Y.name(w((pc+12+w(pc+8+(w(pc)&0xfff)))&0xffffffff))
    return n
RANGE={"start":(0x2ed03ad8,0x224),"cell":(0x38242980,0x128),"flags":(0x2fca3af0,0xda)}
ok=bad=0
def check(t,x):
    global ok,bad; ok+=bool(x); bad+=not x; print("  ok  " if x else "  FAIL",t)
for p in sys.argv[1:]:
    Y=Sym(p); print("==",p.split("/")[-2]); T=0x120000
    for kind,extra in(("run loop",{0x78:0x5000}),("queue",{0xcc:0x6000})):
        b=bytearray(0x100); struct.pack_into("<I",b,0x68,0x1111)
        for k,v in extra.items(): struct.pack_into("<I",b,k,v)
        r,c,u=run(Y,"start",T,{T:bytes(b)}); m=bytes(u.mem_read(T,0x100)); s=[x.split("`")[1].split("+")[0] for x in c]
        check(f"FSEventStreamStart, {kind} stream: returns {r}, started {m[0x64]}, calls {s}",r==1 and m[0x64]==1 and "_register_with_server" not in s)
        check("  its queue source is resumed exactly once" if kind=="queue" else "  nothing is resumed",s.count("_dispatch_resume")==(kind=="queue"))
    r,c,u=run(Y,"cell",2); check(f"interface is cellular: {r}, calls {len(c)}",r==0 and not c)
    r,c,u=run(Y,"flags",0x130000,{T:struct.pack("<I",2)},T); f=struct.unpack("<I",u.mem_read(T,4))[0]; check(f"reachability flags 2 stay {f}, calls {len(c)}",f==2 and not c)
print(ok,"ok,",bad,"failed"); sys.exit(bad>0)
