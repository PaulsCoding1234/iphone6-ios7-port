"""Runs the Wi-Fi loader in an ARM emulator against a stand-in for the 8.4.1 driver, with the phone's real firmware files, and compares the prepared
NVRAM text with what Apple's own 64-bit loader makes of the same file. usage: test_wifi_loader.py IOS8_ROOT IOS7_CACHE"""
import sys,struct,os,glob,re,subprocess
from unicorn import *; from unicorn.arm_const import *; from unicorn.arm64_const import *
R8,CACHE=sys.argv[1:3]; sys.path.insert(0,"tools"); from dsc_abi import C
FW="/usr/share/firmware/wifi/"; ok=bad=0
def T(n,c,x=""):
    global ok,bad; ok+=bool(c); bad+=not c
    if not c: print("FAILED",n,x)
d=open("build/wifi/wifiFirmwareLoader","rb").read()
# every imported name must exist in iOS 7
exp={"_memcpy","_strlen","_strncmp","_strrchr","dyld_stub_binder"}; c=C(CACHE)
for p in c.i:
    if p.split("/")[-1] in("CoreFoundation","IOKit") or p.startswith("/usr/lib/system/"): exp|=set(c.syms(p))
und=subprocess.run(["xcrun","nm","-u","build/wifi/wifiFirmwareLoader"],capture_output=True,text=True).stdout.split(); T("imports exist in iOS 7",set(und)<=exp,set(und)-exp)
class L:
    def __init__(s,req,loaded=False,kr=0,argv=()):
        s.req=req; s.loaded=loaded; s.log=[]; s.calls=[]; s.kr=kr; s.fds={}; s.objs={}; s.nh=0x70000000; s.maps={}; s.out=None
        u=s.u=Uc(UC_ARCH_ARM,UC_MODE_ARM); u.reg_write(UC_ARM_REG_C1_C0_2,0xf<<20); u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
        u.mem_map(0,0x100000); u.mem_map(0x20000000,0x800000); u.mem_map(0x40000000,0x10000); u.mem_map(0x50000000,0x100000); u.mem_map(0x60000000,0x400000); s.heap=0x20000000
        n=struct.unpack_from("<I",d,16)[0]; o=28; secs=[]
        for _ in range(n):
            t,z=struct.unpack_from("<II",d,o)
            if t==1:
                va,vs,fo,fs,_,_,ns=struct.unpack_from("<7I",d,o+24)
                if va and fs and fs<=vs+0xfff and va<0x100000: u.mem_write(va,d[fo:fo+fs])
                for k in range(ns): secs.append(struct.unpack_from("<9I",d,o+56+68*k+32))
            if t==2: so,_,st,_=struct.unpack_from("<4I",d,o+8)
            if t==11: ind=struct.unpack_from("<I",d,o+56)[0]
            if t==0x80000028: entry=struct.unpack_from("<Q",d,o+8)[0]
            o+=z
        base=0x4000; s.names=[]
        for a,sz,_,_,_,_,fl,r1,_ in secs:
            if fl&0xff in(6,7):
                for j in range(sz//4):
                    i=struct.unpack_from("<I",d,ind+4*(r1+j))[0]
                    if i>=0x40000000: continue
                    x=struct.unpack_from("<I",d,so+12*i)[0]; nm=d[st+x:d.find(b"\0",st+x)].decode(); s.names.append(nm); p=0x40000000+16*len(s.names)
                    u.mem_write(p,b"\x1e\xff\x2f\xe1"); u.mem_write(a+4*j,struct.pack("<I",p))
                    if nm in("_mach_task_self_","_kIOMasterPortDefault"): u.mem_write(p,struct.pack("<I",0x103))
        u.hook_add(UC_HOOK_CODE,s.hit,None,0x40000000,0x4000ffff)
        av=0x20700000; ps=[]
        for i,x in enumerate(("wifiFirmwareLoader",)+tuple(argv)): u.mem_write(av+0x100+32*i,x.encode()+b"\0"); ps.append(av+0x100+32*i)
        u.mem_write(av,struct.pack("<%dI"%(len(ps)+1),*ps,0)); u.reg_write(UC_ARM_REG_R0,len(ps)); u.reg_write(UC_ARM_REG_R1,av)
        u.reg_write(UC_ARM_REG_SP,0x500f0000); u.reg_write(UC_ARM_REG_LR,0x4000fff0); u.emu_start(base+entry,0,count=30000000); s.rc=u.reg_read(UC_ARM_REG_R0)
    def r32(s,a): return struct.unpack("<I",s.u.mem_read(a,4))[0]
    def cs(s,a):
        b=bytearray()
        while (x:=s.u.mem_read(a+len(b),1)[0]): b.append(x)
        return b.decode("latin1")
    def new(s,v): s.nh+=16; s.objs[s.nh]=v; return s.nh
    def fmt(s,f,rd):
        def sub(m):
            t=m[0][-1]
            if t=="%": return "%"
            if "ll" in m[0]: v=rd(8)
            else: v=rd(4)
            return s.cs(v) if t=="s" else hex(v)[2:] if t=="x" else str(v-(1<<32) if v>>31 and v<1<<32 else v)
        return re.sub(r"%(ll|l)?[sdxu%]",sub,f)
    def hit(s,u,a,z,_):
        if a==0x4000fff0: u.emu_stop(); return
        n=s.names[(a>>4&0xfff)-1][1:]; g=[u.reg_read(x) for x in(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]; sp=u.reg_read(UC_ARM_REG_SP); g+=[s.r32(sp+4*i) for i in range(8)]
        r=getattr(s,"f_"+n)(g,sp); u.reg_write(UC_ARM_REG_R0,(r or 0)&0xffffffff)
    def args(s,g,sp,skip):   # iOS armv7 varargs: words, 64-bit values not aligned
        st=[skip]
        def rd(n):
            v=0
            for i in range(n//4): v|=(g[st[0]] if st[0]<4 else s.r32(sp+4*(st[0]-4)))<<32*i; st[0]+=1
            return v
        return rd
    def f_syslog(s,g,sp): s.log.append(s.fmt(s.cs(g[1]),s.args(g,sp,2)))
    def f_snprintf(s,g,sp): t=s.fmt(s.cs(g[2]),s.args(g,sp,3)).encode()[:g[1]-1]; s.u.mem_write(g[0],t+b"\0"); return len(t)
    def f_IOServiceMatching(s,g,sp): s.match=s.cs(g[0]); return s.new("m")
    def f_IOServiceGetMatchingService(s,g,sp): return s.new("svc") if s.match=="AppleBCMWLANCore" else 0
    def f_IOServiceOpen(s,g,sp): s.calls.append(("open",g[2])); s.u.mem_write(g[3],struct.pack("<I",0x55)); return 0 if g[2]==0x57694669 else 0xe00002c7
    def f_IOServiceClose(s,g,sp): s.calls.append("close")
    def f_IOConnectCallScalarMethod(s,g,sp): s.calls.append(g[1]); return 0 if g[1] in(0,1) and g[3]==0 else 0xe00002c2
    def f_IOConnectCallStructMethod(s,g,sp):
        c,sel,ip,il,op,ol=g[:6]; s.calls.append(sel)
        if sel==2:
            if il!=0x30 or s.r32(ol)!=0x58: return 0xe00002c2
            s.prep=struct.unpack("<4Q4i",s.u.mem_read(ip,0x30)); 
            if s.kr: return s.kr
            m=[]; a=0x60000000
            for z in s.prep[:4]: m.append((a if z else 0,z)); a+=(z+0xfff)&~0xfff; 
            s.maps=m; q=struct.pack("<QQQQQQQQQQQ",*m[0],0xff,*m[1],*m[2],0xff,*m[3],0xff); s.u.mem_write(op,q); return 0
        if sel==3:
            if il!=0x58 or op or ol: return 0xe00002c2
            q=struct.unpack("<11Q",s.u.mem_read(ip,0x58)); s.done=q; s.out=[bytes(s.u.mem_read(a,n)) if a and n else b"" for a,n in((q[0],q[1]),(q[3],q[4]),(q[5],q[6]),(q[8],q[9]))]; s.loaded=True; return 0
        return 0xe00002c7
    def f_IORegistryEntryCreateCFProperty(s,g,sp): k=s.objs[g[1]]; return s.new(True) if k=="FirmwareLoaded" and s.loaded else s.new(s.req) if k=="RequestedFiles" and s.req is not None else 0
    def f_CFStringCreateWithCString(s,g,sp): return s.new(s.cs(g[1]))
    def f_CFGetTypeID(s,g,sp): return {str:1,list:2,bool:3}[type(s.objs[g[0]])]
    def f_CFStringGetTypeID(s,g,sp): return 1
    def f_CFArrayGetTypeID(s,g,sp): return 2
    def f_CFBooleanGetTypeID(s,g,sp): return 3
    def f_CFBooleanGetValue(s,g,sp): return s.objs[g[0]]
    def f_CFArrayGetCount(s,g,sp): return len(s.objs[g[0]])
    def f_CFArrayGetValueAtIndex(s,g,sp): return s.new(s.objs[g[0]][g[1]])
    def f_CFDictionaryGetValue(s,g,sp): v=s.objs[g[0]].get(s.objs[g[1]]); return s.new(v) if v is not None else 0
    def f_CFStringGetCString(s,g,sp): s.u.mem_write(g[1],s.objs[g[0]].encode()+b"\0"); return 1
    def f_CFRelease(s,g,sp): return 0
    def f_open(s,g,sp):
        p=R8+s.cs(g[0])
        if not os.path.isfile(p): return 0xffffffff
        s.fds[len(s.fds)+3]=open(p,"rb"); return len(s.fds)+2
    def f_lseek(s,g,sp): off,wh=g[1]|g[2]<<32,g[3]; return s.fds[g[0]].seek(off,wh)
    def f_read(s,g,sp): b=s.fds[g[0]].read(min(g[2],100000)); s.u.mem_write(g[1],b); return len(b)
    def f_close(s,g,sp): return 0
    def f_malloc(s,g,sp): p=s.heap; s.heap+=(g[0]+63)&~63; return p
    def f_memcpy(s,g,sp): s.u.mem_write(g[0],bytes(s.u.mem_read(g[1],g[2]))); return g[0]
    def f_strlen(s,g,sp): return len(s.cs(g[0]))
    def f_strncmp(s,g,sp): a,b=s.cs(g[0])[:g[2]],s.cs(g[1])[:g[2]]; return (a>b)-(a<b)
    def f_strrchr(s,g,sp): i=s.cs(g[0]).rfind(chr(g[1])); return g[0]+i if i>=0 else 0
    def f_sleep(s,g,sp): return 0
# Apple's 64-bit normalizer, run as it is: 0x100006208(path, &size) -> buffer
A=open(R8+"/usr/libexec/wifiFirmwareLoader","rb").read()
def apple(path):
    if struct.unpack_from("<I",A,0)[0]==0xfeedfacf: off=0
    raw=open(path,"rb").read(); u=Uc(UC_ARCH_ARM64,UC_MODE_ARM); u.reg_write(UC_ARM64_REG_CPACR_EL1,3<<20); u.mem_map(0x100000000,0x100000); u.mem_map(0x20000000,0x100000); u.mem_map(0x40000000,0x10000); u.mem_map(0x50000000,0x100000)
    o=32; secs=[]
    for _ in range(struct.unpack_from("<I",A,16)[0]):
        t,z=struct.unpack_from("<II",A,o)
        if t==0x19:
            va,vs,fo,fs,_,_,ns=struct.unpack_from("<4Q3I",A,o+24)
            if va>=0x100000000 and fs and va<0x100100000: u.mem_write(va,A[fo:fo+fs])
            for k in range(ns): secs.append(struct.unpack_from("<QQ8I",A,o+72+80*k+32))
        if t==2: so,_,st,_=struct.unpack_from("<4I",A,o+8)
        if t==11: ind=struct.unpack_from("<I",A,o+56)[0]
        o+=z
    names=[]
    for sec in secs:
        a,sz,fl,r1=sec[0],sec[1],sec[6],sec[7]
        if fl&0xff in(6,7):
            for j in range(sz//8):
                i=struct.unpack_from("<I",A,ind+4*(r1+j))[0]
                if i>=0x40000000: continue
                x=struct.unpack_from("<I",A,so+16*i)[0]; names.append(A[st+x:A.find(b"\0",st+x)].decode()); p=0x40000000+16*len(names); u.mem_write(p,bytes.fromhex("c0035fd6")); u.mem_write(a+8*j,struct.pack("<Q",p))
    h=[0x20000000]; log=[]
    def hit(u,a,z,_):
        if a==0x4000fff0: u.emu_stop(); return
        n=names[(a>>4&0xfff)-1]; g=[u.reg_read(UC_ARM64_REG_X0+i) for i in range(8)]; log.append(n); r=0
        cs=lambda p:bytes(u.mem_read(p,64)).split(b"\0")[0]
        if n in("_malloc","_calloc"): r=h[0]; h[0]+=((g[0]*(g[1] if n=="_calloc" else 1))+63)&~63
        elif n.startswith("_open"): r=3
        elif n.startswith("_fstat"): u.mem_write(g[1],bytes(144)); u.mem_write(g[1]+96,struct.pack("<Q",len(raw)))
        elif n.startswith("_read"): u.mem_write(g[1],raw[:g[2]]); r=min(len(raw),g[2])
        elif n in("_memcmp","_strncmp"): r=0 if bytes(u.mem_read(g[0],g[2]))==bytes(u.mem_read(g[1],g[2])) else 1
        elif n=="_strlen": r=len(cs(g[0]))
        elif n in("_memcpy","_memmove","___memcpy_chk"): u.mem_write(g[0],bytes(u.mem_read(g[1],g[2]))); r=g[0]
        elif n in("_bzero",): u.mem_write(g[0],bytes(g[1]))
        elif n=="___maskrune": r=0
        elif n in("_close","_free","_asl_log","_lseek","_fclose"): r=0
        else: raise SystemExit("Apple's loader called "+n)
        u.reg_write(UC_ARM64_REG_X0,r)
    u.hook_add(UC_HOOK_CODE,hit,None,0x40000000,0x4000ffff); u.mem_write(0x50000000,path[-60:].encode()+b"\0"); u.reg_write(UC_ARM64_REG_X0,0x50000000); u.reg_write(UC_ARM64_REG_X1,0x50001000)
    u.reg_write(UC_ARM64_REG_SP,0x500f0000); u.reg_write(UC_ARM64_REG_LR,0x4000fff0); u.emu_start(0x100006208,0,count=5000000)
    p=u.reg_read(UC_ARM64_REG_X0); n=struct.unpack("<Q",u.mem_read(0x50001000,8))[0]; return bytes(u.mem_read(p,n)) if p else None
D="C-4345__s-B1/"; rd=lambda n:open(R8+FW+n,"rb").read(); nv=sorted(os.path.basename(p) for p in glob.glob(R8+FW+D+"*.txt")); T("NVRAM files found",len(nv)==11,len(nv))
full=lambda n:[{"Firmware":D+"missing.trx","NVRAM":D+"missing.txt","Regulatory":D+"missing.clmb","TxCap":D+"missing.txcb"},{"Firmware":D+"tempranillo.trx","NVRAM":D+n,"Regulatory":D+"tempranillo.clmb","TxCap":D+"tempranillo.txcb"}]
for n in nv:
    l=L(full(n)); want=apple(R8+FW+D+n); T(n+" exit code",l.rc==0,l.log); T(n+" calls",l.calls==[("open",0x57694669),0,2,3,1,"close"],l.calls)
    if l.out:
        T(n+" firmware",l.out[0]==rd(D+"tempranillo.trx")); T(n+" NVRAM like Apple",l.out[1]==want,(len(l.out[1]),want and len(want)))
        T(n+" regulatory",l.out[2]==rd(D+"tempranillo.clmb")); T(n+" power table",l.out[3]==rd(D+"tempranillo.txcb"))
        T(n+" numbers",l.prep==(len(rd(D+"tempranillo.trx")),len(want or b""),len(l.out[2]),len(l.out[3]),1,1,1,0),l.prep); T(n+" flags cleared",l.done[2]&0xffffffff==0 and l.done[7]&255==0 and l.done[10]&255==0)
l=L([{k:v for k,v in full(nv[0])[1].items() if k in("Firmware","NVRAM")}]); T("files beside the firmware",l.rc==0 and l.out and l.out[2]==rd(D+"tempranillo.clmb") and l.out[3]==rd(D+"tempranillo.txcb") and l.prep[6]==-1,l.log)
l=L([{"Firmware":D+"none.trx","NVRAM":D+"none.txt"}]); T("missing firmware: exit 1, closed",l.rc==1 and l.calls==[("open",0x57694669),0,1,"close"],l.calls)
l=L(None); T("no file list: exit 1",l.rc==1 and l.calls[-1]=="close")
l=L(full(nv[0]),loaded=True); T("already loaded: exit 0, driver not opened",l.rc==0 and l.calls==[])
l=L(full(nv[0]),kr=0xe00002bc); T("driver refuses: exit 1, closed",l.rc==1 and l.calls[-2:]==[1,"close"],l.calls)
print("\n".join(L(full(nv[2])).log)); print(f"{ok} ok, {bad} failed"); sys.exit(bad>0)
