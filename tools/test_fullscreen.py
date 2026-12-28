"""Runs iOS 7's image-suffix and tall-screen code from a cache in an ARM emulator for a given screen. usage: test_fullscreen.py CACHE..."""
import sys,struct; sys.path.insert(0,"tools/sampler"); sys.path.insert(0,"tools")
from symbolize import Sym
from unicorn import *; from unicorn.arm_const import *
R=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
def run(c,fn,out,stubs,w,h,scale=2):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    for a,z,f in c.m: u.mem_map(a,(z+0xfff)&~0xfff); u.mem_write(a,bytes(c.b[f:f+z]))
    u.mem_map(0x100000,0x100000); u.mem_map(0x700000,0x1000); u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000); u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
    st=[""]; rd=lambda a,n:bytes(u.mem_read(a,n)); cs=lambda a:rd(a,80).split(b"\0")[0].decode("latin1"); r=lambda i:u.reg_read(R[i]); objs={}
    def ret(v): u.reg_write(R[0],v&0xffffffff); u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    def hook(u,pc,sz,_):
        if pc not in stubs: return
        if stubs[pc]=="stret":
            p,sel=r(0),cs(r(2)); v={"bounds":(0,0,w,h),"size":(w*scale,h*scale)}[sel]; u.mem_write(p,struct.pack("<%df"%len(v),*v)); return ret(p)
        if stubs[pc]=="class": return ret(0x8000)      # NSClassFromString
        sel=cs(r(1))
        if sel in("stringByAppendingFormat:","initWithFormat:"):
            sp=u.reg_read(UC_ARM_REG_SP); d=struct.unpack("<d",struct.pack("<I",r(3))+rd(sp,4))[0]; f=cs(struct.unpack("<I",rd(r(2)+8,4))[0])
            base=objs.get(r(0),"") if sel[0]=="s" else ""; k=0x9000+len(objs)*16; objs[k]=base+f%d; return ret(k)
        if sel=="userInterfaceIdiom": return ret(0)
        if sel=="_pointsPerInch": return ret(struct.unpack("<I",struct.pack("<f",163))[0])
        if sel=="retain": return ret(r(0))
        return ret(0x8000)            # currentDevice, mainScreen, alloc, currentMode
    u.hook_add(UC_HOOK_CODE,hook); u.mem_write(0x110000,struct.pack("<8I",0,0,0,0,0,0x8000,0,0)); u.reg_write(R[0],0x110000)
    u.reg_write(UC_ARM_REG_SP,0x1f0000); u.reg_write(UC_ARM_REG_LR,0x700001); u.emu_start(fn|1,0x700000,count=20000); assert u.reg_read(UC_ARM_REG_PC)&~1==0x700000 and u.reg_read(UC_ARM_REG_SP)==0x1f0000
    v=struct.unpack("<I",rd(out,4))[0]; return objs.get(v,""),v&255
SB=(0x345df8b0,0x39b55f4c,{0x345ef894:"msg",0x345ef8b4:"stret"}); UK=(0x2ff71064,0x388bed70+0x34,{0x3030ad50:"msg",0x3030ad80:"stret"}); PL=(0x33e2bbc8,0x399db4d0,{0x33ebbe68:"msg",0x33ebbe88:"stret",0x33eba548:"class"})
for p in sys.argv[1:]:
    c=Sym(p).c; print("==",p.split("/")[-2])
    for nm,w,h in(("iPhone 6",375,667),("old 3.5-inch app",320,480)): print(f"  {nm:17} {w}x{h}: SpringBoard suffix {run(c,*SB,w,h)[0]!r}, UIKit suffix {run(c,*UK,w,h)[0]!r}, Photos tall screen {run(c,*PL,w,h)[1]}")
