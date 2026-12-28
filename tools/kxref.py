"""Find code in the unpacked arm64 kernelcache that references a string, via ADR or ADRP+ADD, and dump the function around it."""
import struct,sys,capstone
b=open("build/kc841/kc.raw","rb").read()
segs=[];o=32
for _ in range(struct.unpack_from("<I",b,16)[0]):
    c,z=struct.unpack_from("<II",b,o)
    if c==0x19: segs.append(struct.unpack_from("<QQQQ",b,o+24))
    o+=z
def f2v(x):
    for v,vs,f,fs in segs:
        if f<=x<f+fs: return v+x-f
def v2f(x):
    for v,vs,f,fs in segs:
        if v<=x<v+fs: return f+x-v
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM); md.skipdata=True
def sx(v,n): return v-(1<<n) if v>>(n-1)&1 else v
def refs(tg,span=0x200000):
    r=[]; lo=max(v2f(tg)-span,0)&~3; hi=min(v2f(tg)+span,len(b)-4); pg={}
    for i in range(lo,hi,4):
        w=struct.unpack_from("<I",b,i)[0]; pc=f2v(i)
        if pc is None: continue
        if w&0x1f000000==0x10000000:
            imm=sx((w>>5&0x7ffff)<<2|(w>>29&3),21)
            if w>>31: pg[w&31]=((pc&~0xfff)+(imm<<12),pc)
            elif pc+imm==tg: r.append(pc)
        elif w&0xff800000==0x91000000:
            q=pg.get(w>>5&31)
            if q and pc-q[1]<0x80 and q[0]+(w>>10&0xfff)==tg: r.append(pc)
    return r
def cstr(v):
    f=v2f(v)
    if f is None: return None
    e=b.find(b"\0",f,f+200)
    s=b[f:e]
    return s.decode() if len(s)>3 and all(9<=c<127 for c in s) else None
def start(pc):
    # walk back to a prologue that saves x29,x30, then to the first stp of the group
    f=v2f(pc)
    for k in range(f,f-0x4000,-4):
        w=struct.unpack_from("<I",b,k)[0]
        if w&0xffc003e0==0x910003e0 and w&31==29:      # add x29,sp,#n
            j=k
            while struct.unpack_from("<I",b,j-4)[0]&0xffc003e0 in(0xa98003e0,0xa90003e0,0x6d8003e0,0xd10003e0) or struct.unpack_from("<I",b,j-4)[0]&0x7e4003e0==0x280003e0: j-=4
            return f2v(j)
def dump(a,n):
    for i in md.disasm(b[v2f(a):v2f(a)+n],a):
        t=""
        if i.mnemonic=="adr":
            s=cstr(int(i.op_str.split("#")[1],16)); t=f'   ; "{s}"' if s else ""
        print(f"  {i.address:#x} {i.mnemonic:7} {i.op_str}{t}")
if __name__=="__main__":
    if sys.argv[1]=="d": dump(int(sys.argv[2],16),int(sys.argv[3],16)); sys.exit()
    for s in sys.argv[1:]:
        i=-1
        while (i:=b.find(s.encode(),i+1))>=0:
            st=b.rfind(b"\0",0,i)+1; v=f2v(st)
            print(repr(cstr(v)),hex(v),"refs:",[(hex(x),"fn "+hex(start(x) or 0)) for x in refs(v)])
