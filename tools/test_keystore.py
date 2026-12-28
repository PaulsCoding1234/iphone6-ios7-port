"""Runs iOS 7's own key store code from a patched cache in an ARM emulator. Kernel calls are answered by this script; an open of AppleKeyStore
that reaches the kernel counts as HANG (that is what the phone does). usage: test_keystore.py CACHE [CACHE...]"""
import sys,struct; sys.path.insert(0,"tools/sampler"); sys.path.insert(0,"tools")
from symbolize import Sym
from unicorn import *; from unicorn.arm_const import *
RG=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
class Hang(Exception): pass
class M:
    def __init__(s,cache):
        s.Y=Sym(cache); c=s.Y.c; u=s.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB)
        for a,z,f in c.m: u.mem_map(a,(z+0xfff)&~0xfff); u.mem_write(a,bytes(c.b[f:f+z]))
        u.mem_map(0x100000,0x100000); u.mem_map(0x700000,0x1000); u.mem_write(0x700000,b"\x70\x47"*0x800)
        u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000); u.reg_write(UC_ARM_REG_FPEXC,0x40000000); s.log=[]; s.h={}; s.stub={}
        for img in("IOKit","MobileKeyBag"):
            p=next(p for p in c.i if p.endswith("/"+img)); b=c.b; h=c.o(c.i[p]); q=h+28; sec=[]
            for _ in range(struct.unpack_from("<I",b,h+16)[0]):
                k,z=struct.unpack_from("<II",b,q)
                if k==1:
                    for i in range(struct.unpack_from("<I",b,q+48)[0]):
                        e=q+56+68*i; sec.append(struct.unpack_from("<9I",b,e+32))
                if k==2: so,_,st,_=struct.unpack_from("<4I",b,q+8)
                if k==11: ind=struct.unpack_from("<I",b,q+56)[0]
                q+=z
            for a,z,_,_,_,_,fl,r1,r2 in sec:
                if fl&255==8:
                    for j in range(z//r2):
                        x=struct.unpack_from("<I",b,ind+4*(r1+j))[0]
                        if x<0x40000000: t=st+struct.unpack_from("<I",b,so+12*x)[0]; s.stub[a+j*r2]=b[t:b.find(b"\0",t)].decode()
        io=lambda n:s.addr("IOKit",n)
        s.real={n:io(n) for n in("_IOServiceOpen","_IOConnectCallMethod","_IOConnectCallScalarMethod","_IOConnectCallStructMethod")}
        s.fake={io("_io_object_get_class"):s.getclass,io("_io_service_open_extended"):s.kopen,io("_io_connect_method"):s.kcall}
        u.hook_add(UC_HOOK_CODE,s.code)
    def addr(s,img,n):
        p=next(p for p in s.Y.c.i if p.endswith("/"+img)); ks,ns=s.Y.tab(s.Y.c.i[p]); return ks[ns.index(n)]
    def args(s,n=12): sp=s.u.reg_read(UC_ARM_REG_SP); return [s.u.reg_read(x) for x in RG]+list(struct.unpack("<%dI"%n,s.u.mem_read(sp,4*n)))
    def w(s,p,*v): s.u.mem_write(p,struct.pack("<%dI"%len(v),*[x&0xffffffff for x in v]))
    def ret(s,v): s.u.reg_write(RG[0],v&0xffffffff); s.u.reg_write(UC_ARM_REG_PC,s.u.reg_read(UC_ARM_REG_LR))
    def getclass(s,a): s.u.mem_write(a[1],{0x501:b"AppleKeyStore\0",0x502:b"AppleKeyStoreX\0",0x503:b"IOMobileFramebuffer\0"}[a[0]]); s.log.append("class?"); return 0
    def kopen(s,a):
        s.log.append(f"KERNEL open service {a[0]:#x} type {a[2]}")
        if a[0]==0x501: raise Hang()
        s.w(a[7],0); s.w(a[8],0x900+a[0]); return 0
    def kcall(s,a): s.log.append(f"KERNEL call conn {a[0]:#x} sel {a[1]} scalars {a[3]} struct {a[5]}"); return 0x77
    def code(s,u,pc,sz,_):
        if pc in s.fake:
            try: s.ret(s.fake[pc](s.args()))
            except Hang: s.log.append("HANG"); u.emu_stop()
            return
        n=s.stub.get(pc)
        if not n: return
        a=s.args()
        if n in s.real: s.log.append(n); u.reg_write(UC_ARM_REG_PC,s.real[n]|1); return
        if n=="_pthread_once":
            s.log.append(n); lr=u.reg_read(UC_ARM_REG_LR); u.reg_write(UC_ARM_REG_PC,a[1]); return      # run the initialiser; it returns to our caller
        v={"_IOServiceMatching":0x400,"_IOServiceGetMatchingService":0x501,"_IOObjectRelease":0,"_IORegistryEntryFromPath":0x501,"_mach_error_string":0,"_IOServiceClose":0}.get(n)
        if v is None: s.log.append("other "+n); v=0
        s.ret(v)
    def call(s,fn,*a):
        u=s.u; s.log=[]; sp=0x1f0000; st=a[4:]
        if st: s.w(sp,*st)
        for r in(4,5,6,7,8,9,10,11): u.reg_write(UC_ARM_REG_R0+r,0x44440000+r)
        for r,v in zip(RG,a): u.reg_write(r,v&0xffffffff)
        u.reg_write(UC_ARM_REG_SP,sp); u.reg_write(UC_ARM_REG_LR,0x700001); u.emu_start(fn|1,0x700000,count=200000)
        if s.log and s.log[-1]=="HANG": return "HANG"
        assert u.reg_read(UC_ARM_REG_PC)&~1==0x700000,("did not return",hex(u.reg_read(UC_ARM_REG_PC)),s.log)
        assert u.reg_read(UC_ARM_REG_SP)==sp and all(u.reg_read(UC_ARM_REG_R0+r)==0x44440000+r for r in(4,5,6,7,8,10,11)),"registers not preserved"
        return u.reg_read(RG[0])
for p in sys.argv[1:]:
    print("==",p.split("/")[-2]); m=M(p); r=lambda a,n=1:struct.unpack("<%dI"%n,m.u.mem_read(a,4*n)); bad=0
    def ck(t,ok): 
        global bad; print("  ","ok  " if ok else "FAIL",t); return ok
    lk=m.call(m.addr("MobileKeyBag","_MKBGetDeviceLockState"),0); ck(f"MKBGetDeviceLockState -> {lk}  (3 = no passcode)",lk==3)
    if lk=="HANG": continue
    ck("second call too, without reopening",m.call(m.addr("MobileKeyBag","_MKBGetDeviceLockState"),0)==3 and "_IOServiceOpen" not in m.log)
    v=m.call(m.addr("MobileKeyBag","_MKBDeviceUnlockedSinceBoot")); print("       MKBDeviceUnlockedSinceBoot ->",hex(v) if isinstance(v,int) else v)
    O,C=m.real["_IOServiceOpen"],m.real["_IOConnectCallMethod"]; ot=0x110000
    ck("open AppleKeyStore: local connection, kernel not asked",m.call(O,0x501,0x103,0,ot)==0 and not any("KERNEL" in x for x in m.log)); K=r(ot)[0]
    for sv in(0x502,0x503): ck(f"open other class {sv:#x}: goes to the kernel",m.call(O,sv,0x103,2,ot)==0 and r(ot)[0]==0x900+sv and m.log[-1]==f"KERNEL open service {sv:#x} type 2")
    ck("call on another connection: goes to the kernel",m.call(C,0x903,5,0,0,0x120000,336,0,0,0,0)==0x77 and m.log[-1]=="KERNEL call conn 0x903 sel 5 scalars 0 struct 336")
    key=bytes(range(1,33)); m.u.mem_write(0x120000,key); m.w(0x121000,7,0,6,0); m.w(0x122000,1); m.w(0x123000,72)
    e=m.call(C,K,10,0x121000,2,0x120000,32,0x124000,0x122000,0x125000,0x123000); W=bytes(m.u.mem_read(0x125000,40)); ck("wrap 32-byte key -> 40 bytes, class returned",e==0 and r(0x123000)[0]==40 and W[:32]==key and r(0x124000,2)==(6,0) and r(0x122000)[0]==1)
    m.w(0x123000,32); m.w(0x122000,1); e=m.call(C,K,11,0x121000,2,0x125000,40,0x124000,0x122000,0x126000,0x123000); ck("unwrap gives the same key",e==0 and r(0x123000)[0]==32 and bytes(m.u.mem_read(0x126000,32))==key)
    m.u.mem_write(0x125027,b"\0"); m.w(0x123000,32); ck("unwrap of damaged data refused",m.call(C,K,11,0x121000,2,0x125000,40,0,0,0x126000,0x123000)==0xe00002c2)
    m.w(0x123000,16); ck("too small a buffer refused, size reported",m.call(C,K,10,0x121000,2,0x120000,32,0,0,0x126000,0x123000)==0xe00002be and r(0x123000)[0]==40)
    m.w(0x122000,1); ck("unknown request: unsupported",m.call(C,K,24,0,0,0,0,0x124000,0x122000,0,0)==0xe00002c7 and r(0x122000)[0]==0)
