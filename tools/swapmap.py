"""Which offsets of the IOMFB object (swap struct lives at this+0x10) does each kern_Swap* function touch? iOS 7 vs 8."""
import sys,struct,re,capstone
sys.path.insert(0,"tools"); from dsc_abi import C
import abi4sects as Z
S=sys.argv[1]; T=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); T.skipdata=True
p="/System/Library/PrivateFrameworks/IOMobileFramebuffer.framework/IOMobileFramebuffer"
for nm,m in(("iOS7","mnt7"),("iOS8","mnt8")):
    c=C(f"{S}/{m}/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s"); sy=c.syms(p)
    pub={}
    for n,(v,t) in sy.items():
        if "Swap" not in n: continue
        off=None
        for i in list(T.disasm(c.b[c.o(v):c.o(v)+40],v))[:10]:
            q=re.match(r"\w+, \[r0, #(0x[0-9a-f]+)\]",i.op_str)
            if i.mnemonic.startswith("ldr") and q and int(q[1],16)>=0x150: off=int(q[1],16); break
        pub[n]=off
    print("==",nm); 
    for n,o in sorted(pub.items(),key=lambda t:t[1] or 0): print("  vt",hex(o) if o else None,n)
    tx=[s for s in Z.sects(c,p) if s[0]=="__text"][0]; code=c.b[c.o(tx[1]):c.o(tx[1])+tx[2]]
    fn=[];cur=None
    for i in T.disasm(code,tx[1]):
        if i.mnemonic.startswith("push") and "lr" in i.op_str: cur=[i.address,[]]; fn.append(cur)
        if cur: cur[1].append(i)
    for a,L in fn:
        w=sorted({(i.mnemonic,int(q[2],16)) for i in L for q in [re.search(r"\[(\w+), #(0x[0-9a-f]+)\]",i.op_str)] if q and i.mnemonic.startswith(("str","vst")) and 0x10<=int(q[2],16)<0x160 and q[1] not in("sp","r7")})
        ad=sorted({int(q[1],16) for i in L if i.mnemonic in("add.w","adds","addw") for q in [re.search(r", #(0x[0-9a-f]+)$",i.op_str)] if q and 0x10<=int(q[1],16)<0x160 and "sp" not in i.op_str and "r7" not in i.op_str})
        if len(w)>=2 or (w and ad): print("   fn",hex(a),"stores",[f"{k}@{o-0x10:#x}" for k,o in w][:26],"adds",[hex(x-0x10) for x in ad][:12])
