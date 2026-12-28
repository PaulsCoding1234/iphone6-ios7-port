"""iOS 7's sandbox profiles list their rules by operation number, and iOS 8 numbers the operations differently: the 8.4.1 kernel reads, for example,
network-outbound (72) where iOS 7 stored something else, and denies the network to Maps, geod, mediaserverd and others.
This rewrites the 114-entry table at the start of each of the 63 built-in profiles of iOS 7's sandboxd into the kernel's order. The rules themselves stay.
usage: patch_sandboxd7.py KERNEL.raw SANDBOXD7 SANDBOXD8 OUT"""
import struct,sys,re
def profiles(d):
    w=struct.unpack_from("<I",d,0)[0]==0xfeedfacf; P,B,f=(8,0x100000000,"<Q") if w else (4,0x1000,"<I"); g=lambda o:struct.unpack_from(f,d,o)[0]
    def s(p):
        a=p-B
        if not 0<a<len(d) or d[a-1]: return None
        t=d[a:d.index(b"\0",a)]; return t.decode() if 2<len(t)<60 and t.isascii() else None
    a=d.find(struct.pack(f,B+d.index(b"\0container\0")+1))
    while s(g(a-P)): a-=P
    n=0; r={}
    while s(g(a+P*n)): n+=1
    for k in range(n):
        p=g(a+P*(n+1+k))-B; x,y=g(p),g(p+P)
        q,l=(x,y) if B<x<B+len(d) and 0<y<0x40000 else (y,x&0xffffffff)
        assert B<q<B+len(d) and 0<l<0x40000; r[s(g(a+P*k))]=(q-B,l)
    return r
def orders(k):
    i=max((m.start() for m in re.finditer(rb"default\0appleevent-send\0",k)),default=-1); assert i>=0; o8=[x.decode("latin1") for x in k[i:i+6000].split(b"\0") if x][:114]; assert o8[72]=="network-outbound" and o8[113]=="system-write-bootstrap"
    o7=[]
    for x in o8:
        if x=="process*": o7+=["priv*","priv-1","priv-2","priv-3"]      # group that iOS 8 dropped
        if x not in NEW: o7.append(x)
    assert len(o7)==113; return o8,o7+["last"]
NEW=("load-unsigned-code","mach-per-user-lookup","process-exec-interpreter","system-fsctl","system-privilege")   # not in iOS 7
LIKE={"load-unsigned-code":"default","mach-per-user-lookup":"mach-lookup","process-exec-interpreter":"process-exec*","system-fsctl":"default","system-privilege":"priv*"}
def cls(x,i): n=x[8*i:8*i+8]; return "rule" if n[0]==0 else "deny" if n[2]&5 else "allow"
def table(x): return list(struct.unpack_from("<114H",x,6))
if __name__=="__main__":
    k,a,b=(open(p,"rb").read() for p in sys.argv[1:4]); out=bytearray(a); o8,o7=orders(k); A,B=profiles(a),profiles(b)
    for n,(o,l) in A.items():
        t=table(a[o:o+l]); new=[t[o7.index(x if x not in NEW else LIKE[x])] for x in o8]; struct.pack_into("<114H",out,o+6,*new)
    open(sys.argv[4],"wb").write(out)
    d=[i for i in range(len(a)) if a[i]!=out[i]]; print(len(A),"profiles;",len(d),"bytes changed, all inside the tables:",all(any(o+6<=i<o+6+228 for o,_ in A.values()) for i in d))
    both=sorted(set(A)&set(B))
    for nm,z in(("before",a),("after",bytes(out))):
        same=tot=0
        for n in both:
            x=z[A[n][0]:sum(A[n])]; y=b[B[n][0]:sum(B[n])]
            for i in range(114): tot+=1; same+=cls(x,table(x)[i])==cls(y,table(y)[i])
        print(nm,": agrees with Apple's iOS 8 profiles in",same,"of",tot)
