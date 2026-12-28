"""Compare how the iOS 7.1.2 and iOS 8.4.1 armv7s libraries talk to the kernel: IOConnectCall* selectors and struct sizes.
Walks cache images' exports, disassembles each function, and records r1 (selector) and size constants before IOConnectCall*."""
import struct,sys,re,capstone,mmap
def uleb(b,p):
    r=s=0
    while 1:
        c=b[p]; p+=1; r|=(c&127)<<s; s+=7
        if c<128: return r,p
class C:
    def __init__(s,p):
        s.f=open(p,"rb"); s.b=mmap.mmap(s.f.fileno(),0,access=mmap.ACCESS_READ)
        mo,mc,io,ic=struct.unpack_from("<IIII",s.b,16); s.m=[struct.unpack_from("<QQQ",s.b,mo+32*i) for i in range(mc)]
        s.i={}
        for k in range(ic):
            a,_,_,po,_=struct.unpack_from("<QQQII",s.b,io+32*k); e=s.b.find(b"\0",po); s.i[s.b[po:e].decode()]=a
    def o(s,v):
        for a,z,f in s.m:
            if a<=v<a+z: return f+v-a
    def syms(s,path):
        h=s.o(s.i[path]); n=struct.unpack_from("<I",s.b,h+16)[0]; p=h+28; r={}
        for _ in range(n):
            c,z=struct.unpack_from("<II",s.b,p)
            if c==2:
                so,ns,st,_=struct.unpack_from("<IIII",s.b,p+8)
                for k in range(ns):
                    x,t,_,d,v=struct.unpack_from("<IBBHI",s.b,so+12*k)
                    if t&0xe==0xe and v:
                        q=s.b[st+x:s.b.find(b"\0",st+x)].decode("latin1"); r[q]=(v&~1,bool(d&8) or bool(v&1))
            p+=z
        return r
if __name__=="__main__":
    S=sys.argv[1]; a,b=(C(f"{S}/{m}/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s") for m in("mnt7","mnt8"))
    print("images",len(a.i),len(b.i))
    for fw in("PrivateFrameworks/IOMobileFramebuffer.framework/IOMobileFramebuffer","PrivateFrameworks/IOSurface.framework/IOSurface","PrivateFrameworks/IOSurfaceAccelerator.framework/IOSurfaceAccelerator","PrivateFrameworks/MobileKeyBag.framework/MobileKeyBag"):
        p="/System/Library/"+fw; out=[]
        for c in(a,b):
            if p not in c.i: out.append(None); continue
            sy=c.syms(p); io=c.syms("/System/Library/Frameworks/IOKit.framework/Versions/A/IOKit"); tg={v[0]:k for k,v in io.items() if k.startswith("_IOConnectCall")}
            md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); d={}; ad=sorted(set(v[0] for v in sy.values()))
            import bisect
            for n,(v,t) in sy.items():
                j=bisect.bisect_right(ad,v); e=min(ad[j] if j<len(ad) else v+512,v+2048); regs={}; calls=[]
                for ins in md.disasm(c.b[c.o(v):c.o(v)+e-v],v):
                    m=re.match(r"(r\d+), #(0x[0-9a-f]+|\d+)$",ins.op_str)
                    if ins.mnemonic in("movs","mov.w","movw","mov") and m: regs[m[1]]=int(m[2],0)
                    if ins.mnemonic in("bl","blx") and ins.op_str.startswith("#"):
                        calls.append((int(ins.op_str[1:],16),regs.get("r1"),regs.get("r3"),regs.get("r2")))
                d[n]=[(tg.get(x&~1,"?"),r1,r3) for x,r1,r3,_ in calls if (x&~1) in tg] or [("stub",r1,r3) for x,r1,r3,_ in calls if r1 is not None and r1<200][:2]
            out.append(d)
        if None in out: print("==",fw,"missing in",["iOS7","iOS8"][out.index(None)]); continue
        A,B=out; print("==",fw.split("/")[-1],len(A),len(B)); same=diff=0
        for n in sorted(set(A)&set(B)):
            if A[n] and B[n]:
                if A[n]==B[n]: same+=1
                else: diff+=1; print("   DIFF",n,A[n][:2],"->",B[n][:2])
        print("   same",same,"diff",diff,"| only iOS7:",[n for n in A if n not in B and A[n]][:12])
