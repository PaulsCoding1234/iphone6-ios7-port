"""List the code-signature hash types and page sizes of Mach-O files (iOS 8 needs a SHA-1 CodeDirectory)."""
import sys,struct
def cds(p):
    b=open(p,"rb").read()
    if b[:4]==b"\xca\xfe\xba\xbe":
        n=struct.unpack(">I",b[4:8])[0]; o=[struct.unpack(">5I",b[8+20*i:28+20*i]) for i in range(n)]; a=[x for x in o if x[0]==0x100000c] or o; b=b[a[0][2]:a[0][2]+a[0][3]]
    if b[:4]!=b"\xcf\xfa\xed\xfe": return None
    n=struct.unpack_from("<I",b,16)[0]; q=32; r=[]
    for _ in range(n):
        c,l=struct.unpack_from("<2I",b,q)
        if c==0x1d:
            o,_z=struct.unpack_from("<2I",b,q+8); k=struct.unpack_from(">I",b,o+8)[0]
            for i in range(k):
                t,w=struct.unpack_from(">2I",b,o+12+8*i)
                if struct.unpack_from(">I",b,o+w)[0]==0xfade0c02: r.append((hex(t),{1:"sha1",2:"sha256"}.get(b[o+w+37],b[o+w+37]),1<<b[o+w+39],hex(struct.unpack_from(">I",b,o+w+8)[0])))
        q+=l
    return r
for p in sys.argv[1:]:
    r=cds(p)
    if r is not None: print(("ok   " if any(x[1]=="sha1" for x in r) else "NO-SHA1 "),p.split("/r8/")[-1],r)
