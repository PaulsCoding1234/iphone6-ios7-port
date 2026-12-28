"""Every IOConnect* call in a library, with constants for selector (r1), r2, r3, in iOS 7.1.2 vs 8.4.1 (armv7s). Stubs are resolved through the lazy pointer table names."""
import sys,re,struct,bisect,capstone; sys.path.insert(0,"tools"); from dsc_abi import C; import abi4sects as Z
S=sys.argv[1]; T=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); T.skipdata=True
def stubs(c,p):
    # indirect symbol table -> names of the stub entries
    h=c.o(c.i[p]); n=struct.unpack_from("<I",c.b,h+16)[0]; q=h+28; sec=[]
    for _ in range(n):
        k,z=struct.unpack_from("<II",c.b,q)
        if k==1:
            for i in range(struct.unpack_from("<I",c.b,q+48)[0]):
                e=q+56+68*i; a,s,_,_,_,_,fl,r1,r2=struct.unpack_from("<9I",c.b,e+32); sec.append((a,s,fl&255,r1,r2))
        if k==2: so,_,st,_=struct.unpack_from("<4I",c.b,q+8)
        if k==11: ind=struct.unpack_from("<I",c.b,q+56)[0]
        q+=z
    m={}
    for a,s,ty,r1,r2 in sec:
        if ty==8:
            for j in range(s//r2):
                x=struct.unpack_from("<I",c.b,ind+4*(r1+j))[0]
                if x<0x40000000: t=st+struct.unpack_from("<I",c.b,so+12*x)[0]; m[a+j*r2]=c.b[t:c.b.find(b"\0",t)].decode()
    return m
def calls(c,p):
    st=stubs(c,p); t=[s for s in Z.sects(c,p) if s[0]=="__text"][0]; I=list(T.disasm(c.b[c.o(t[1]):c.o(t[1])+t[2]],t[1])); r=[]
    sy=sorted((v[0],n) for n,v in c.syms(p).items() if t[1]<=v[0]<t[1]+t[2]); ks=[v for v,_ in sy]
    for k,x in enumerate(I):
        if x.mnemonic in("blx","bl","b.w") and x.op_str.startswith("#"):
            n=st.get(int(x.op_str[1:],0),"")
            if not n.startswith(("_IOConnect","_IORegister","_IOServiceOpen")): continue
            g={}
            for y in I[max(0,k-24):k][::-1]:
                if y.mnemonic in("bl","blx","pop"): break
                q=re.match(r"(r[0-3]), (.*)$",y.op_str)
                if q and q[1] not in g and not y.mnemonic.startswith(("str","cmp","cb","tst")): g[q[1]]=q[2] if y.mnemonic.startswith("mov") and q[2].startswith("#") else "var"
            j=bisect.bisect_right(ks,x.address)-1
            r.append((sy[j][1] if j>=0 else "?",n,g.get("r1"),g.get("r2"),g.get("r3"),hex(x.address)))
    return r
if __name__=="__main__":
    a,b=(C(f"{S}/{m}/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s") for m in("mnt7","mnt8"))
    for p in sys.argv[2:]:
        A,B=(calls(c,p) if p in c.i else [] for c in(a,b)); print("=====",p.split("/")[-1],len(A),len(B))
        from collections import defaultdict
        D=[defaultdict(list),defaultdict(list)]
        for d,L in zip(D,(A,B)):
            for q in L: d[q[0]].append(q[1:5])
        for f in sorted(D[0]):
            if D[0][f]!=D[1].get(f): print("  DIFF" if f in D[1] else "  only7",f,"\n     7:",[(q[-1],)+q[1:5] for q in A if q[0]==f],"\n     8:",D[1].get(f))
        print("  same:",sum(D[0][f]==D[1].get(f) for f in D[0]))
