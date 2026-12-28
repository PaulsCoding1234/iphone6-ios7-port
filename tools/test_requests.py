"""Round trip: iOS 7 _pthread_workqueue_addthreads_np (patched cache bytes) -> 8.4.1 kernel lookup -> QoS table -> wqthread translator -> iOS 7 queue."""
import sys,struct; sys.path.insert(0,"tools"); import patch_cache7_a8 as P, test_reqclass as K
from unicorn import *; from unicorn.arm_const import *
C=P.Cache(sys.argv[1]); pg=0x38267000; code=C.rd(pg,0x5000); QOS=struct.unpack("<6I",K.rd(0xffffff8002a5dfb0,24))
def req(prio,opt,n=3):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); u.mem_map(pg,0x5000); u.mem_write(pg,code); u.mem_map(0x3a15d000,0x3000); u.mem_write(0x3a15d000,b"\1"*0x3000); u.mem_map(0x100000,0x10000); got={}
    u.reg_write(UC_ARM_REG_SP,0x108000); u.reg_write(UC_ARM_REG_LR,0x100001); u.reg_write(UC_ARM_REG_R0,prio); u.reg_write(UC_ARM_REG_R1,opt); u.reg_write(UC_ARM_REG_R2,n)
    def h(uc,a,s,d):
        if a==0x3826bb9c: got["a"]=[uc.reg_read(r) for r in(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]; uc.reg_write(UC_ARM_REG_R0,0); uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
    u.hook_add(UC_HOOK_CODE,h); u.emu_start(0x38267a88|1,0x100000,count=200); assert u.reg_read(UC_ARM_REG_SP)==0x108000 and u.reg_read(UC_ARM_REG_R0)==0; return got["a"]
def back(q):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); u.mem_map(pg,0x5000); u.mem_write(pg,code); u.reg_write(UC_ARM_REG_R5,q|0x40000); u.emu_start(0x38267bfe|1,0x38267c04,count=50); return u.reg_read(UC_ARM_REG_R1)
bad=0
for p,name in((0,"HIGH"),(1,"DEFAULT"),(2,"LOW"),(3,"BACKGROUND")):
    for oc in(0,1):
        a=req(p,oc); r=a[3]; s=r-(1<<32) if r>>31 else r; k=K.cls(s); ok=0<=k<=5 and a[:3]==[0x20,0,3]; rp=back(QOS[k]) if ok else None; ro=r>>31; good=ok and rp==p and ro==oc; bad+=not good
        print(f"{name:10} extra={oc}: request {r:#010x} -> class {k} -> thread for queue {rp}, extra={ro}  {'OK' if good else 'WRONG QUEUE'}")
print("ALL OK" if not bad else f"{bad} of 8 wrong"); sys.exit(bool(bad))
