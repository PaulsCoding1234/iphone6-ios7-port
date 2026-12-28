"""Run the translators in an ARM emulator against known inputs."""
import sys,struct; sys.path.insert(0,"tools"); import patch_cache7_a8 as P
from unicorn import *; from unicorn.arm_const import *
def run(src,dst,regs,stack,mem):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); B=0x100000; u.mem_map(B,0x10000); u.mem_map(0x200000,0x10000); u.mem_map(0x300000,0x10000)
    u.mem_write(B,P.cave(src,B,B+0x8000,"blx")); u.mem_write(0x300000,mem); sp=0x208000; u.mem_write(sp,b"".join(struct.pack("<I",x) for x in stack))
    for r,v in regs.items(): u.reg_write(r,v)
    keep={r:0x1000+r for r in(UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7)}
    for r,v in keep.items(): u.reg_write(r,v)
    u.reg_write(UC_ARM_REG_SP,sp); u.reg_write(UC_ARM_REG_LR,B+0x9001); got={}
    def hook(uc,a,sz,ud):
        if a==B+0x8000:
            s=uc.reg_read(UC_ARM_REG_SP); got["r"]=[uc.reg_read(x) for x in(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]; got["sp"]=s; got["stk"]=struct.unpack("<2I",uc.mem_read(s,8)); got["uc"]=bytes(uc.mem_read(0x200000,0x10000)); got["mem"]=bytes(uc.mem_read(0x300000,0x1000))
            uc.reg_write(UC_ARM_REG_R0,0x55); uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
    u.hook_add(UC_HOOK_CODE,hook); u.emu_start(B|1,B+0x9000,count=5000)
    assert u.reg_read(UC_ARM_REG_SP)==sp and u.reg_read(UC_ARM_REG_R0)==0x55 and all(u.reg_read(r)==v for r,v in keep.items()),"registers/stack not preserved"
    return got
A=(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)
# spawn: attr words numbered 0..19; desc at 0x300000
at=[0x100+i for i in range(20)]; desc=[0x50,0x300100,11,12,13,14,15,16]
m=bytearray(0x1000); struct.pack_into("<8I",m,0,*desc); struct.pack_into("<20I",m,0x100,*at)
g=run(P.SPAWN,0,dict(zip(A,(1,2,0x300000,4))),[0xE17],bytes(m)); d=struct.unpack_from("<8I",g["mem"],0); n=struct.unpack_from("<24I",g["uc"],d[1]-0x200000)
exp=at[:14]+[0,0]+at[14:18]+[0,0]+at[18:20]
assert g["r"]==[1,2,0x300000,4] and g["stk"][0]==0xE17 and d[0]==0x60 and d[2:]==tuple(desc[2:]) and list(n)==exp,(d,n); print("spawn translator OK (attr converted, args and envp intact)")
g=run(P.SPAWN,0,dict(zip(A,(1,2,0,4))),[0xE17],bytes(m)); assert g["r"]==[1,2,0,4] and g["stk"][0]==0xE17; print("spawn translator OK (no attributes: passed through)")
sw=[0x5000+i for i in range(78)]; sw[75]=0x80ff00ff; m=bytearray(0x1000); struct.pack_into("<78I",m,0,*sw)
g=run(P.SWAP,0,dict(zip(A,(7,5,0x300000,312))),[0xAA,0xBB],bytes(m)); w=struct.unpack_from("<84I",g["uc"],g["r"][2]-0x200000)
assert g["r"][0]==7 and g["r"][1]==5 and g["r"][3]==336 and g["stk"]==(0xAA,0xBB) and list(w[:75])==sw[:75] and w[79:]==(0,)*5,w; assert w[75]==w[77]==0x03ff03ff and w[76]==0,[hex(x) for x in w[75:79]]
print("swap translator OK",[hex(x) for x in w[75:79]])
