"""Run the installed wqthread hook, straight from the patched cache, in an ARM emulator."""
import sys; sys.path.insert(0,"tools"); import patch_cache7_a8 as P
from unicorn import *; from unicorn.arm_const import *; from capstone import *
C=P.Cache("build/cache7/dyld_shared_cache_armv7s"); md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
print("\n".join(f"{i.address:#x} {i.mnemonic} {i.op_str}" for i in md.disasm(C.rd(0x38267be4,0x48),0x38267be4)))
pg=0x38267000; code=C.rd(pg,0x1000)
def go(r5):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); u.mem_map(pg,0x1000); u.mem_write(pg,code)
    keep=[UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_SP]
    for i,r in enumerate(keep): u.reg_write(r,0x40000+16*i)
    u.reg_write(UC_ARM_REG_R0,0x1234); u.reg_write(UC_ARM_REG_R5,r5); u.emu_start(0x38267bfe|1,0x38267c04,count=50)
    assert u.reg_read(UC_ARM_REG_PC)&~1==0x38267c04 and u.reg_read(UC_ARM_REG_R0)==0x01ef1234 and u.reg_read(UC_ARM_REG_R5)==r5
    assert all(u.reg_read(r)==0x40000+16*i for i,r in enumerate(keep)); return u.reg_read(UC_ARM_REG_R1)
for q,want in((0,0),(1,1),(2,2),(3,3),(0x21,0),(0x19,0),(0x15,1),(0x11,2),(0x9,3),(0x5,3)):
    for hi in(0,0x20000,0x1000000): g=go(q|hi); assert g==want,(hex(q),g,want)
print("wqthread translator OK")
