"""Every IOConnectCall*Method call in IOMobileFramebuffer / IOSurface (iOS 7 vs 8), with selector and struct sizes. Follows stubs."""
import sys,struct,re,capstone
sys.path.insert(0,"tools"); from dsc_abi import C
S=sys.argv[1]; A,B=(C(f"{S}/{m}/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s") for m in("mnt7","mnt8"))
T=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); T.skipdata=True
R=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
def sects(c,p):
    h=c.o(c.i[p]); n=struct.unpack_from("<I",c.b,h+16)[0]; q=h+28; r=[]
    for _ in range(n):
        k,z=struct.unpack_from("<II",c.b,q)
        if k==1:
            for i in range(struct.unpack_from("<I",c.b,q+48)[0]):
                e=q+56+68*i; r.append((c.b[e:e+16].rstrip(b"\0").decode(),)+struct.unpack_from("<II",c.b,e+32))
        q+=z
    return r
def resolve(c,t):   # ARM stub: ldr ip,[pc,#4]; add ip,pc,ip; ldr pc,[ip]
    try:
        w=struct.unpack_from("<4I",c.b,c.o(t))
        if w[0]==0xe59fc004 and w[1]==0xe08fc00c: return struct.unpack_from("<I",c.b,c.o((w[3]+t+12)&0xffffffff))[0]&~1
        if w[0]==0xe59fc000: return w[2]&~1
    except Exception: pass
    return t&~1
for fw in("PrivateFrameworks/IOMobileFramebuffer.framework/IOMobileFramebuffer","PrivateFrameworks/IOSurface.framework/IOSurface"):
    for nm,c in(("iOS7",A),("iOS8",B)):
        io={v[0]:k for k,v in c.syms("/System/Library/Frameworks/IOKit.framework/Versions/A/IOKit").items() if k.startswith("_IOConnectCall")}
        p="/System/Library/"+fw; tx=[s for s in sects(c,p) if s[0]=="__text"][0]; regs={}; stk={}; out=[]
        for i in T.disasm(c.b[c.o(tx[1]):c.o(tx[1])+tx[2]],tx[1]):
            if i.mnemonic.startswith("push"): regs={};stk={}
            m=re.match(r"(\w+), #(0x[0-9a-f]+|\d+)$",i.op_str)
            if i.mnemonic in("movs","mov.w","movw","mov") and m: regs[m[1]]=int(m[2],0)
            elif i.mnemonic in("mov","ldr","ldr.w","add","adds","add.w") : regs.pop(i.op_str.split(",")[0],None)
            m=re.match(r"(\w+), \[sp(?:, #(0x[0-9a-f]+|\d+))?\]$",i.op_str)
            if i.mnemonic.startswith("str") and m: stk[int(m[2] or "0",0)]=regs.get(m[1])
            if i.mnemonic in("bl","blx") and i.op_str.startswith("#"):
                t=resolve(c,int(i.op_str[1:],16))
                if t in io: out.append((regs.get("r1"),io[t][14:],"r3=%s"%regs.get("r3"),"stk="+str([stk.get(k) for k in(0,4,8)])))
                for r in("r0","r1","r2","r3"): regs.pop(r,None)
        print("==",nm,fw.split("/")[-1],len(out),"calls")
        for o in sorted(out,key=lambda t:(t[0] is None,t[0] or 0)): 
            if "Struct" in o[1] or "Method"==o[1]: print("   sel",o[0],o[1],o[2],o[3])
