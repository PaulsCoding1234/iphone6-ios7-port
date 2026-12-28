"""test_coreimage.py CACHE... : runs +[CIContext contextWithOptions:] in an ARM emulator, with no CI_NO_ACCEL in the environment, and shows which renderer it asks for."""
import sys; sys.path.insert(0,"tools/sampler"); from symbolize import Sym
from unicorn import *; from unicorn.arm_const import *
bad=0
for p in sys.argv[1:]:
    c=Sym(p).c; u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
    for a,z,f in c.m: u.mem_map(a,(z+0xfff)&~0xfff); u.mem_write(a,bytes(c.b[f:f+z]))
    u.mem_map(0x100000,0x100000); u.mem_map(0x700000,0x1000); u.reg_write(UC_ARM_REG_SP,0x1f0000); u.reg_write(UC_ARM_REG_LR,0x700001); asked=[]
    r=lambda x:u.reg_read(x); cs=lambda a:bytes(u.mem_read(a,60)).split(b"\0")[0].decode("latin1")
    def ret(v): u.reg_write(UC_ARM_REG_R0,v); u.reg_write(UC_ARM_REG_PC,r(UC_ARM_REG_LR))
    def h(uc,a,s,_):
        if a in(0x2d939fc8,0x2d9385e4):
            m=cs(r(UC_ARM_REG_R1)); 
            if m in("glesContextOptions:","clContextOptions:"): asked.append(m); uc.emu_stop()
            else: ret(0)
        elif a==0x2d939868: u.reg_write(UC_ARM_REG_PC,0x2d8eee30); u.reg_write(UC_ARM_REG_CPSR,r(UC_ARM_REG_CPSR)|0x20)   # dispatch_once: run the block
        elif a==0x2d939a28: ret(0)                    # getenv: not set
        elif a==0x2d90af40: ret(1)                    # can_use_gpu: yes, as on the phone
    u.hook_add(UC_HOOK_CODE,h); u.emu_start(0x2d89d6ec|1,0x700000,count=5000); w=asked[0] if asked else "nothing"; print(f"{p.split('/')[-2]:14} asks for {w}"); last=w
sys.exit(last!="clContextOptions:")
