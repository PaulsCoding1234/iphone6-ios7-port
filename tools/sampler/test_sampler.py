"""Runs the sampler in an ARM emulator with a fake libSystem: two processes, one thread with a known 3-frame stack. Checks the text it writes."""
import struct,sys
from unicorn import *; from unicorn.arm_const import *
b=open(sys.argv[1],"rb").read(); n=struct.unpack_from("<I",b,16)[0]; q=28; seg=[]; ind=None
for _ in range(n):
    c,z=struct.unpack_from("<II",b,q)
    if c==1:
        nm=b[q+8:q+24].rstrip(b"\0").decode(); seg.append((nm,)+struct.unpack_from("<4I",b,q+24)); 
        for i in range(struct.unpack_from("<I",b,q+48)[0]):
            e=q+56+68*i; seg[-1]+=((b[e:e+16].rstrip(b"\0").decode(),)+struct.unpack_from("<9I",b,e+32),)
    if c==2: so,ns,st,_=struct.unpack_from("<4I",b,q+8)
    if c==11: ind=struct.unpack_from("<I",b,q+56)[0]
    if c==0x80000028: ent=struct.unpack_from("<Q",b,q+8)[0]
    q+=z
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB); base=next(s[1] for s in seg if s[0]=="__TEXT")
for nm,va,vs,fo,fs,*sec in seg:
    if nm=="__PAGEZERO": continue
    u.mem_map(va,(vs+0xfff)&~0xfff); u.mem_write(va,b[fo:fo+fs])
STUB=0x700000; u.mem_map(STUB,0x1000); u.mem_write(STUB,struct.pack("<I",0xe12fff1e)*1024); names={}
u.mem_map(0x600000,0x20000); u.mem_map(0x800000,0x10000)
for s in seg:
    for x in s[5:]:
        if x[7]&0xff in(6,7):
            for j in range(x[2]//4):
                k=struct.unpack_from("<I",b,ind+4*(x[8]+j))[0]
                if k>=0x40000000: continue
                t=st+struct.unpack_from("<I",b,so+12*k)[0]; nm=b[t:b.index(b"\0",t)].decode(); a=STUB+0x10*len(names)+0x10; names[a]=nm
                if nm=="_mach_task_self_": u.mem_write(0x800f00,struct.pack("<I",0x103)); a=0x800f00
                u.mem_write(x[1]+4*j,struct.pack("<I",a))
out=bytearray(); slept=[0]; R=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
mem={0x1000000:struct.pack("<2I",0x1000100,0xAAAA1),0x1000100:struct.pack("<2I",0x1000200,0xAAAA2),0x1000200:struct.pack("<2I",0,0xAAAA3)}
regs=list(range(0x10,0x21)); regs[7]=0x1000000; regs[15]=0x381f5a50; regs[14]=0xBEEF1
def cstr(a): r=bytearray(u.mem_read(a,300)); return bytes(r[:r.index(0)]).decode()
def h(uc,a,sz,_):
    nm=names.get(a)
    if not nm: return
    r=[uc.reg_read(x) for x in R]; sp=uc.reg_read(UC_ARM_REG_SP); W=lambda p,*v:uc.mem_write(p,struct.pack("<%dI"%len(v),*[x&0xffffffff for x in v])); ret=0
    if nm=="_sleep":
        slept[0]+=r[0]
        if r[0]>=3600: uc.emu_stop()
    elif nm=="_write": out.extend(uc.mem_read(r[1],r[2])); ret=r[2]
    elif nm=="_open": ret=3
    elif nm=="_getpid": ret=99
    elif nm=="_snprintf":
        f=cstr(r[2]); args=[r[3]]+list(struct.unpack("<40I",uc.mem_read(sp,160))); o="";i=k=0
        import re
        def sub(m):
            nonlocal k; v=args[k]; k+=1; return cstr(v) if m[0][-1]=="s" and m[0]!="%06us" else m[0].replace("l","") % v
        t=re.sub(r"%(?:06u|ld|u|d|x|s)",sub,f).encode()[:r[1]-1]; uc.mem_write(r[0],t+b"\0"); ret=len(t)
    elif nm=="_proc_listallpids": W(r[0],0,57,63,99); ret=4
    elif nm=="_proc_name": uc.mem_write(r[1],{57:b"backboardd\0",63:b"launchd\0"}.get(r[0],b"\0")); ret=5
    elif nm=="_task_for_pid": W(r[2],0x500+r[1]); 
    elif nm=="_task_info": ret=5
    elif nm=="_task_threads": W(0x801000,0x900); W(r[1],0x801000); W(r[2],1)
    elif nm=="_thread_get_state": W(r[2],*regs)
    elif nm=="_vm_read_overwrite":
        d=mem.get(r[1]); ret=0 if d else 1
        if d: uc.mem_write(r[3],d[:r[2]]); W(struct.unpack("<I",uc.mem_read(sp,4))[0],r[2])
    elif nm not in("_fsync","_sync","_time","_mach_port_deallocate","_vm_deallocate","_thread_info"): raise SystemExit("unexpected call "+nm)
    uc.reg_write(R[0],ret&0xffffffff)
u.reg_write(UC_ARM_REG_C1_C0_2,0xf00000); u.reg_write(UC_ARM_REG_FPEXC,0x40000000)   # vector unit on
u.hook_add(UC_HOOK_CODE,h); u.reg_write(UC_ARM_REG_SP,0x61f000); u.reg_write(UC_ARM_REG_LR,STUB+0xff0); assert ent&1,"entry point lacks the Thumb bit"
try: u.emu_start(base+ent,0,count=5000000)
except UcError as e:
    pc=u.reg_read(UC_ARM_REG_PC); print(e,"pc",hex(pc),bytes(u.mem_read(pc&~3,8)).hex(),"cpsr",hex(u.reg_read(UC_ARM_REG_CPSR)),"lr",hex(u.reg_read(UC_ARM_REG_LR)),names.get(pc)); print(out.decode()[-400:]); raise SystemExit(1)
t=out.decode(); print(t[:900]); assert t.count("=== round")==5 and "=== done" in t and slept[0]-3600==170 and t.count("backboardd kr 0")==5 and t.count("launchd kr 0")==1 and "stack 381f5a50 beef1 aaaa1 aaaa2 aaaa3\n" in t; print("sampler OK")
