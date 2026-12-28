"""Independent check of the auto-ported n61 delta: for every run, disassemble the STOCK code being replaced on n69 and n61
and compare it with address operands normalised. A patch is only safe if the replaced code is the same."""
import struct,sys,re
import capstone
sys.path.insert(0,sys.argv[1]); import port_kernel_n71 as P
S=open("build/kernel/n69.raw","rb").read(); T=open("build/kernel/n61.raw","rb").read()
rs=P.runs(open("firmware/skeuse_v1.3.1/skeuse-kernel-ios7.delta","rb").read())
rt=P.runs(open("build/kernel/skeuse-kernel-ios7-n61.auto.delta","rb").read())
sS,sT=P.segments(S),P.segments(T)
def loc(segs,f):
    for n,vm,vs,fo,fs in segs:
        if fs and fo<=f<fo+fs: return n,vm+f-fo
_,oS=P.kext_map(S); _,oT=P.kext_map(T)
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
def norm(b,va):
    out=[]
    for i in range(0,len(b)&~3,4):
        ins=next(md.disasm(b[i:i+4],va+i),None)
        if ins is None: out.append(".word"); continue
        op=ins.op_str
        if ins.mnemonic in("b","bl","adr","adrp","cbz","cbnz","tbz","tbnz","ldr") or ins.mnemonic.startswith("b."): op=re.sub(r"#0x[0-9a-f]{6,}","#ADDR",op)
        out.append(ins.mnemonic+" "+op)
    return out
bad=0
print(f"{len(rs)} source runs, {len(rt)} target runs")
for (o,x),(p,y) in zip(rs,rt):
    ns,vs=loc(sS,o); nt,vt=loc(sT,p); L=len(x)
    a,b=S[o:o+L],T[p:p+L]
    zero=a.count(0)>=.9*L
    tag="cave" if zero else "code" if "EXEC" in ns else "data"
    if tag=="cave": ok=b.count(0)==L; info="target zero" if ok else f"TARGET USED ({L-b.count(0)} nonzero)"
    elif tag=="code":
        c=16; q,r=(o&~3)-c,(p&~3)-c; n1=norm(S[q:q+L+2*c],vs-c-(o&3)); n2=norm(T[r:r+L+2*c],vt-c-(p&3))
        d=[(i,u,v) for i,(u,v) in enumerate(zip(n1,n2)) if u!=v]; ok=not d; info=f"{len(d)} of {len(n1)} instrs differ"+("  e.g. "+" | ".join(f"{u} -> {v}" for _,u,v in d[:3]) if d else "")
    else: ok=(a==b); info="same bytes" if ok else "stock data differs (pointers relocate)"
    same_owner=P.owner(oS,o)[0]==P.owner(oT,p)[0]
    if not ok or not same_owner: bad+=1
    print(f"{'ok ' if ok and same_owner else '?? '} {tag} {L:5d}B {ns} {vs:#x} -> {vt:#x} {P.owner(oS,o)[0].split('.')[-1]}{'' if same_owner else ' OWNER->'+P.owner(oT,p)[0]} : {info}")
print("needs review:",bad)
