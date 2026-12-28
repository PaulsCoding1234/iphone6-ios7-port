"""Names the addresses in sampler.txt. usage: symbolize.py sampler.txt CACHE ROOTFS [process|all] [round]"""
import sys,re,struct,bisect,os; sys.path.insert(0,"tools"); from dsc_abi import C
def machsyms(b,off,slide,link=None):
    n=struct.unpack_from("<I",b,off+16)[0]; q=off+28; r=[]; tx=0
    for _ in range(n):
        c,z=struct.unpack_from("<II",b,q)
        if c==1 and b[q+8:q+14]==b"__TEXT": tx=struct.unpack_from("<I",b,q+24)[0]; te=tx+struct.unpack_from("<I",b,q+28)[0]
        if c==2:
            so,ns,st,_=struct.unpack_from("<4I",b,q+8)
            for k in range(ns):
                x,t,_,d,v=struct.unpack_from("<IBBHI",b,so+12*k)
                if t&0xe==0xe and v and not t&0xe0: e=b.find(b"\0",st+x); r.append((v&~1,b[st+x:e].decode("latin1")))
        q+=z
    return tx,te,r
class Sym:
    def __init__(s,cache):
        s.c=C(cache); b=s.c.b; s.im=sorted((a,p) for p,a in s.c.i.items()); s.ia=[a for a,_ in s.im]; s.t={}; s.loc={}
        lo,ls=struct.unpack_from("<QQ",b,0x48) if struct.unpack_from("<I",b,16)[0]>=0x58 else (0,0)
        if lo:
            nl,nc,st,ss,en,ec=struct.unpack_from("<6I",b,lo)
            hd={s.c.o(a):a for a,_ in s.im}
            for k in range(ec):
                do,f,c=struct.unpack_from("<3I",b,lo+en+12*k)
                s.loc[hd.get(do)]=(lo+nl+12*f,c,lo+st)
    def tab(s,a):
        if a not in s.t:
            _,_,r=machsyms(s.c.b,s.c.o(a),0)
            if a in s.loc:
                o,c,st=s.loc[a]; b=s.c.b
                for k in range(c):
                    x,t,_,d,v=struct.unpack_from("<IBBHI",b,o+12*k)
                    if v: n=b[st+x:b.find(b"\0",st+x)].decode("latin1"); r.append((v&~1,n))
            r=[x for x in r if x[1]!="<redacted>"]; r.sort(); s.t[a]=([v for v,_ in r],[n for _,n in r])
        return s.t[a]
    def name(s,v):
        v&=~1; j=bisect.bisect_right(s.ia,v)-1
        if j<0 or v>=0x40000000: return None
        a,p=s.im[j]; ks,ns=s.tab(a); i=bisect.bisect_right(ks,v)-1
        return f"{p.split('/')[-1]}`{ns[i]}+{v-ks[i]:#x}" if i>=0 else f"{p.split('/')[-1]}+{v-a:#x}"
if __name__=="__main__":
    f,cache,root=sys.argv[1:4]; want=sys.argv[4] if len(sys.argv)>4 else "backboardd"; rnd=sys.argv[5] if len(sys.argv)>5 else None
    Y=Sym(cache); on=rok=False; imgs=[]
    def nm(h):
        v=int(h,16)
        if v<0x1000 or v==0xffffffff: return h
        n=Y.name(v-SL)
        if n and 0x2c000000<=v: return f"{h} {n}"
        for a,p in sorted(imgs,reverse=True):
            if v>=a and v-a<0x2000000: return f"{h} {p.split('/')[-1]}+{(v&~1)-a:#x}"
        return h
    # the shared region is shifted by a random slide per boot: any recorded cache image gives it
    SL=None
    for l in open(f,errors="replace"):
        m=re.match(r"  image (\w+) (.*)",l)
        if m and m[2].strip() in Y.c.i and int(m[1],16)>=0x2c000000: SL=int(m[1],16)-Y.c.i[m[2].strip()]; break
    if SL is None: raise SystemExit("no cache image recorded: slide unknown")
    print("cache slide",hex(SL))
    for l in open(f,errors="replace"):
        l=l.rstrip("\n")
        if l.startswith("==="): m=re.match(r"=== round (\d)",l); rok=not m or rnd is None or m[1]==rnd; print(l) if rok else None; on=False; continue
        if l.startswith("PROCESS"): on=rok and (want=="all" or l.split()[2]==want); imgs=[]; 
        if not on: continue
        m=re.match(r"  image (\w+) (.*)",l)
        if m: imgs.append((int(m[1],16),m[2]))
        if l.startswith("  stack"):
            for h in l.split()[1:]: print("     ",nm(h))
        elif not m: print(l)
