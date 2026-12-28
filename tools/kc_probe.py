"""Compare n69 (A9) and n61 (A8) kernels: version, segments, TCR/page-size setup, size of the Skeuse patch runs per owner."""
import struct,sys,re,collections
def segs(b,base=0):
    n=struct.unpack_from("<I",b,base+16)[0]; o=base+32; r=[]
    for _ in range(n):
        c,s=struct.unpack_from("<II",b,o)
        if c==0x19:
            r.append((b[o+8:o+24].rstrip(b"\0").decode(),)+struct.unpack_from("<QQQQ",b,o+24))
        o+=s
    return r
for name,p in (("n69/A9",sys.argv[1]),("n61/A8",sys.argv[2])):
    b=open(p,"rb").read(); S=segs(b)
    print("==",name,len(b))
    m=re.search(rb"Darwin Kernel Version [^\0]{10,160}",b); print("  ",m.group(0).decode(errors="replace") if m else None)
    te=[s for s in S if s[0]=="__TEXT_EXEC"][0]; _,vm,vs,fo,fs=te
    w=struct.unpack_from("<%dI"%(fs//4),b,fo)
    # msr tcr_el1,xN = 0xd5182040|N ; show the movz/movk constants just before
    for i,x in enumerate(w):
        if x&~0x1f==0xd5182040:
            v=None; reg=x&31; val=0; seen=[]
            for j in range(max(0,i-24),i):
                y=w[j]
                if y&0x1f==reg and y&0xff800000 in(0xd2800000,0xf2800000):
                    sh=((y>>21)&3)*16; imm=(y>>5)&0xffff
                    val=(imm<<sh) if y>>23==0x1a5 else (val&~(0xffff<<sh))|(imm<<sh); seen.append(j)
            print("   msr tcr_el1 @%#x"%(vm+4*i), "const=%#x TG0=%d TG1=%d T0SZ=%d T1SZ=%d"%(val,(val>>14)&3,(val>>30)&3,val&63,(val>>16)&63) if seen else "(value not built from immediates)")
    c=collections.Counter()
    for x in w:
        if x&0xffc00000 in(0x92400000,): # and xd,xn,#mask low bits
            immr=(x>>16)&63; imms=(x>>10)&63
            if immr==0: c["and #%#x"%((1<<(imms+1))-1)]+=1
    print("   low-bit masks: 0xfff ->",c["and #0xfff"]," 0x3fff ->",c["and #0x3fff"])
print("\nTG0: 0=4K 2=16K; TG1: 2=4K 1=16K")
