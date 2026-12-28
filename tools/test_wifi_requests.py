"""Runs iOS 7's own Wi-Fi request code (from wifid) through the patched ioctl() of the shared cache, against a stand-in for the system call that
applies the 8.4.1 kernel's size rules (read from the kernel's handler tables). usage: IOS7_ROOT=... test_wifi_requests.py CACHE"""
import sys,struct,re,os; sys.path[:0]=["tools","tools/wifi"]; CACHE=sys.argv[1]; sys.argv=sys.argv[:1]
import kxref as k; from wifid_emu import E; from unicorn import *; from unicorn.arm_const import *
ok=bad=0
def T(n,c,extra=""):
    global ok,bad; ok+=bool(c); bad+=not c
    if not c: print("FAILED",n,extra)
q=lambda v: struct.unpack_from("<Q",k.b,k.v2f(v))[0]; dd=lambda v: struct.unpack_from("<I",k.b,k.v2f(v))[0]
def table(t,c):   # number -> set of sizes the handler compares with (empty: no fixed size); None: not supported
    r={}
    for i in range(1,dd(c)+1):
        h=q(t+8*(i-1))
        if not h: continue
        ln=set(); req={"x3"}; s=set(); consts={}; first=True; stub=False
        for x in k.md.disasm(k.b[k.v2f(h):k.v2f(h)+0x700],h):
            m,o=x.mnemonic,x.op_str; a=o.split(", ")
            if first: stub=m=="mov" and o=="w0, #0x66"; first=False
            if m=="mov" and len(a)==2:
                if a[1] in req: req.add(a[0])
                if a[1][0]=="#": consts[a[0]]=int(a[1][1:],0)
            g=re.match(r"(w\d+), \[(x\d+), #0x18\]$",o)
            if m=="ldr" and g and g[2] in req: ln.add(g[1]); continue
            if m=="cmp" and a[0] in ln: s.add(int(a[1][1:],0) if a[1][0]=="#" else consts.get(a[1]))
            if m in("ldr","mov") and a[0] in ln: ln.discard(a[0])
            if m=="ret": break
        r[i]=None if stub else s
    return r
GET=table(0xffffff8002911e20,0xffffff8002912530); SET=table(0xffffff8002912538,0xffffff8002912c48)
GET[11]={0x90}; GET[69]=SET[69]={0x70}; GET[85]=SET[85]={0x18}; SET[24]=SET[25]={0x1e0}   # sizes for 32-bit callers
AT_MOST={("G",12),("G",40),("S",1),("S",51),("G",43),("G",44),("G",48),("G",1),("G",9),("G",42)}   # handler accepts other sizes (caps the copy)
class W(E):
    def __init__(s):
        super().__init__(); u=s.u; f=open(CACHE,"rb"); h=f.read(0x1000); mo,mc=struct.unpack_from("<II",h,16); M=[struct.unpack_from("<QQQ",h,mo+32*i) for i in range(mc)]
        lo,hi=0x381d0000,0x38210000; o=next(lo-a+y for a,z,y in M if a<=lo<a+z); f.seek(o); u.mem_map(lo,hi-lo); u.mem_write(lo,f.read(hi-lo))
        u.mem_map(0x3a000000,0x100000)
        i=s.names.index("_ioctl"); u.mem_write(0x40000000+16*(i+1),bytes.fromhex("04f01fe5")+struct.pack("<I",0x381f2cdd))   # ldr pc,[pc,#-4]
        u.hook_add(UC_HOOK_INTR,s.svc); s.sys=[]; s.kern=None
    def do(s,n,r): return None if n=="_ioctl" else super().do(n,r)
    def svc(s,u,no,_):
        g=lambda r:u.reg_read(r); c=g(UC_ARM_REG_R1); p=g(UC_ARM_REG_R2); num=g(UC_ARM_REG_R12); assert num==54,num
        z=c>>16&0x1fff; b=bytearray(u.mem_read(p,z)); s.sys.append((c,bytes(b),s.copyin(b,c))); e=s.kernel(c,b)
        if not e and c>>30&1: u.mem_write(p,bytes(b))
        u.reg_write(UC_ARM_REG_R0,e and 0xffffffff or 0); cp=u.reg_read(UC_ARM_REG_CPSR); u.reg_write(UC_ARM_REG_CPSR,cp&~(1<<29))   # errors returned as -1 directly
        s.last=e
    def copyin(s,b,c):
        if c&0xffff not in(0x69c8,0x69c9) or len(b)<0x24: return None
        t,v,l,p,hi=struct.unpack_from("<5I",b,16); return bytes(s.u.mem_read(p,l)) if p and l and not hi else None
    def kernel(s,c,b):
        if c not in(0x802469c8,0xc02469c9): return 22 if c&0xffff in(0x69c8,0x69c9) else 0
        t,v,l,p,hi=struct.unpack_from("<5I",b,16); d,tab=("G",GET) if c>>30==3 else ("S",SET)
        if hi: return 14
        if tab.get(t) is None: return 102
        if tab[t] and l not in tab[t] and (d,t) not in AT_MOST: s.why=(d,t,hex(l),tab[t]); return 22
        return s.kern(d,t,b,p,l) if s.kern else 0
w=W(); u=w.u; ref=0x20390000; u.mem_write(ref,struct.pack("<I",3)+b"en0\0"); buf=0x203a0000
KNOWN={("G",115):"0x118 -> 0x290, statistics only",("S",120):"0x18 -> 0x20, AWDL only"}   # refused, as they are without the translator
seen={}
def go(f,*a,**kw):
    w.sys=[]; w.why=None; r=w.run(f,*a,**kw)
    for c,b,_ in w.sys:
        if c&0xffff in(0x69c8,0x69c9): t=struct.unpack_from("<I",b,16)[0]; seen.setdefault(("G" if c>>30==3 else "S",t),[]).append((c,w.last,w.why))
    return r
for t in range(1,225):
    for f in(0x606d8,0x657ac): go(f,ref,t,buf,buf+0x100,0x100,buf+0x200)
    if t<162:
        for l in(0,4,0x94,0x100): go(0x60ba4,ref,t,1,buf,l)
for (d,t),v in sorted(seen.items()):
    if (d,t) in KNOWN: continue
    T(f"request {d}{t}",any(e in(0,102) for _,e,_ in v) and all(c in(0x802469c8,0xc02469c9) for c,_,_ in v),str(v[:2]))
print("different requests checked:",len(seen),"| unsupported by the driver:",[f"{d}{t}" for (d,t),v in sorted(seen.items()) if all(e==102 for _,e,_ in v)])
# raw requests through ioctl()
def req(c,t,v,data,n=None):
    p=0x20350000; u.mem_write(p,b"en0".ljust(16,b"\0")+struct.pack("<4I",t,v,len(data) if n is None else n,p+0x100 if data else 0)+b"\xaa"*0xe0+data); w.sys=[]; w.why=None
    for r,x in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2),(3,c,p)): u.reg_write(r,x)
    for r in(UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R8,UC_ARM_REG_R10,UC_ARM_REG_R11): u.reg_write(r,0x1234567)
    u.reg_write(UC_ARM_REG_SP,0x500f0000); u.reg_write(UC_ARM_REG_LR,0x4007fff0); u.reg_write(UC_ARM_REG_CPSR,0x1f3); u.emu_start(0x381f2cdd,0,count=100000)
    T("registers and stack kept",all(u.reg_read(r)==0x1234567 for r in(UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R8,UC_ARM_REG_R10,UC_ARM_REG_R11)) and u.reg_read(UC_ARM_REG_SP)==0x500f0000)
    return u.reg_read(UC_ARM_REG_R0),bytes(u.mem_read(p,0x20)),bytes(u.mem_read(p+0x100,len(data) or 1)),bytes(u.mem_read(p+0x20,0xe0))
S7,G7=0x802069c8,0xc02069c9
hdr=bytes((i*7+3)&255 for i in range(0x650)); ent=[bytes((i*16+j)&255 for j in range(0x34)) for i in range(16)]
r=req(S7,10,0,hdr+struct.pack("<I",16)+b"".join(ent)); d=w.sys[0][2]
T("scan request accepted",r[0]==0,str(w.why)); T("scan request size and header",len(d)==0x9d4 and d[:0x650]==hdr and d[0x650:0x654]==b"\x10\0\0\0")
T("scan request entries",all(d[0x654+0x38*i:][:0x38]==ent[i]+b"\0\0\0\0" for i in range(16)))
def net(d_,t,b,p,l):
    x=bytes(u.mem_read(p,l)); n=struct.unpack_from("<H",x,0x8a)[0]; ie,hi=struct.unpack_from("<II",x,0x90); assert hi==0
    m=b"\x30\x14abcdefgh"; u.mem_write(ie,m[:n]); u.mem_write(p,bytes(range(0x8a))+struct.pack("<H",len(m))+b"\0"*4+x[0x90:]); return 0
w.kern=net; r=req(G7,103,0,bytes(0x8a)+struct.pack("<HI",0x400,0x20360000)); T("current network",r[0]==0 and r[2][:0x8a]==bytes(range(0x8a)) and r[2][0x8a:0x8c]==b"\x0a\0" and r[2][0x8c:]==struct.pack("<I",0x20360000),str(w.why))
T("current network length kept",struct.unpack_from("<I",r[1],24)[0]==0x90); T("current network elements",bytes(u.mem_read(0x20360000,10))==b"\x30\x14abcdefgh")
def val(d_,t,b,p,l): struct.pack_into("<I",b,20,77); return 0
w.kern=val; r=req(G7,5,0,b""); T("value comes back",r[0]==0 and struct.unpack_from("<I",r[1],20)[0]==77); T("nothing written after the 32-byte request",r[3]==b"\xaa"*0xe0)
w.kern=None
for c,t,n,want in((S7,191,0x514,197),(G7,203,0xd8,209),(G7,204,0x10,210)):
    r=req(c,t,0,bytes(n)); T(f"renumbered {t}->{want}",r[0]==0 and struct.unpack_from("<I",w.sys[0][1],16)[0]==want,str(w.why)); T("caller still sees its own number",struct.unpack_from("<I",r[1],16)[0]==t)
w.kern=lambda *a:5; r=req(G7,11,0,bytes(0x90)); T("errors pass through",r[0]==0xffffffff and struct.unpack_from("<I",r[1],24)[0]==0x90); w.kern=None
r=req(0xc0206933,0,0,b""); T("other requests untouched",w.sys[0][0]==0xc0206933 and w.sys[0][1][:16]==b"en0".ljust(16,b"\0"))
print(f"{ok} ok, {bad} failed"); sys.exit(bad>0)
