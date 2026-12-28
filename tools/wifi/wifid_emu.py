# runs wifid's own request builders with stand-ins, and records every (cmd,type,val,len) handed to ioctl
import struct,sys,os
from unicorn import *; from unicorn.arm_const import *
d=open(os.environ["IOS7_ROOT"]+"/usr/sbin/wifid","rb").read()
class E:
    def __init__(s):
        u=s.u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); u.reg_write(UC_ARM_REG_C1_C0_2,0xf<<20); u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
        u.mem_map(0,0x200000); u.mem_map(0x20000000,0x400000); u.mem_map(0x40000000,0x100000); u.mem_map(0x50000000,0x100000)
        n=struct.unpack_from("<I",d,16)[0]; o=28; secs=[]
        for _ in range(n):
            t,z=struct.unpack_from("<II",d,o)
            if t==1:
                va,vs,fo,fs,_,_,ns=struct.unpack_from("<7I",d,o+24)
                if va and fs: u.mem_write(va,d[fo:fo+fs])
                for k in range(ns): secs.append(struct.unpack_from("<9I",d,o+56+68*k+32))
            if t==2: so,_,st,_=struct.unpack_from("<4I",d,o+8)
            if t==11: ind=struct.unpack_from("<I",d,o+56)[0]
            o+=z
        s.names=[]; s.heap=0x20000000
        for a,sz,_,_,_,_,fl,r1,_ in secs:
            if fl&0xff in(6,7):
                for j in range(sz//4):
                    i=struct.unpack_from("<I",d,ind+4*(r1+j))[0]
                    if i>=0x40000000: continue
                    x=struct.unpack_from("<I",d,so+12*i)[0]; nm=d[st+x:d.find(b"\0",st+x)].decode(); s.names.append(nm)
                    p=0x40000000+16*len(s.names); u.mem_write(p,b"\x1e\xff\x2f\xe1"*4)
                    if nm in("___stack_chk_guard","_kCFAllocatorDefault","_kCFBooleanTrue","_kCFBooleanFalse","_mach_task_self_") : p=0x40080000
                    u.mem_write(a+4*j,struct.pack("<I",p))
        u.hook_add(UC_HOOK_CODE,s.hit,None,0x40000000,0x4007ffff); s.obj=0x20300000
    def alloc(s,n): p=s.heap; s.heap+=(n+63)&~63; return p
    def r32(s,a): return struct.unpack("<I",s.u.mem_read(a,4))[0]
    def hit(s,u,a,sz,_):
        n=s.names[(a>>4&0xffff)-1] if a!=0x4007fff0 else "END"
        r=[u.reg_read(x) for x in(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
        if n=="END": u.emu_stop(); return
        v=s.do(n,r)
        if v is not None: u.reg_write(UC_ARM_REG_R0,v&0xffffffff)
    def do(s,n,r):
        m=s.u
        if n=="_ioctl":
            q=bytes(m.mem_read(r[2],0x20)); t,v,l,p=struct.unpack_from("<4I",q,16); s.io.append((r[1],t,v,l,p))
            return s.ret
        if n in("_malloc",): return s.alloc(max(r[0],16))
        if n=="_calloc": return s.alloc(r[0]*r[1]+16)
        if n in("_bzero","___bzero"): m.mem_write(r[0],bytes(min(r[1],0x10000))); return 0
        if n in("_memset",): m.mem_write(r[0],bytes([r[1]&255])*min(r[2],0x10000)); return r[0]
        if n in("_memcpy","_memmove","___memcpy_chk"): m.mem_write(r[0],bytes(m.mem_read(r[1],min(r[2],0x10000)))) ; return r[0]
        if n=="_CFNumberGetValue": m.mem_write(r[2],struct.pack("<I",s.num)); return 1
        if n=="_CFDataGetLength" or n=="_CFStringGetLength": return s.dl
        if n=="_CFDataGetBytes": return 0
        if n in("_CFDataGetBytePtr","_CFDataGetMutableBytePtr"): return 0x20380000
        if n=="_CFArrayGetCount": return s.cnt
        if n=="___error": return 0x40080010
        if n.endswith("GetTypeID"): return 7
        if n=="_CFBooleanGetValue": return 1
        if n.startswith("_CF") or n.startswith("_objc"): return s.obj
        return 0
    def run(s,f,*a,ret=0,num=1,dl=6,cnt=1):
        s.io=[]; s.ret=ret; s.num=num; s.dl=dl; s.cnt=cnt; s.heap=0x20000000; u=s.u; sp=0x500f0000; u.mem_write(sp-0x8000,bytes(0x9000))
        for i,x in enumerate(a[4:]): u.mem_write(sp+4*i,struct.pack("<I",x))
        for r,x in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),a): u.reg_write(r,x)
        u.reg_write(UC_ARM_REG_SP,sp); u.reg_write(UC_ARM_REG_LR,0x4007fff0); u.reg_write(UC_ARM_REG_CPSR,0x1f3)
        try: u.emu_start(f|1,0,count=200000)
        except UcError as e: s.err="%s at %#x"%(e,u.reg_read(UC_ARM_REG_PC)); return None
        s.err=""; return u.reg_read(UC_ARM_REG_R0)
