#!/usr/bin/env python3
# GPL-2.0-or-later. Builds on Skeuse's tools/port_kernel_n71.py (KiwiOnGit).
"""Port the Skeuse iOS 7 kernel patch (n69, A9) to the iPhone 6 (n61, A8).
Skeuse's porter relocates whole runs with one shift. A8 code generation differs inside runs, so split every run into its
actual changes, map each by its own context, and verify the replaced instructions."""
import sys,struct,re,types
sys.path.insert(0,sys.argv[1]); import port_kernel_n71 as P
import capstone
SRC,TGT,DELTA,OUT=sys.argv[2:6]
S=open(SRC,"rb").read(); T=open(TGT,"rb").read()
runs=P.runs(open(DELTA,"rb").read())
X=bytearray(S)
for o,x in runs: X[o:o+len(x)]=x
GAP=32
small=[]
for o,x in runs:
    if len(x)>=16 and S[o:o+len(x)].count(0)>=.9*len(x): small.append((o,x)); continue
    ch=[i for i in range(o,o+len(x)) if X[i]!=S[i]]
    if not ch: continue
    a=p=ch[0]
    for i in ch[1:]+[None]:
        if i is None or i-p>GAP:
            lo,hi=a&~3,(p&~3)+4
            small.append((lo,bytes(X[lo:hi]))) if hi-lo>4 or True else None
            a=i
        p=i
print(f"{len(runs)} runs -> {len(small)} separate changes")
sS,sT=P.segments(S),P.segments(T); _,oS=P.kext_map(S); _,oT=P.kext_map(T)
def loc(segs,f):
    for n,vm,vs,fo,fs in segs:
        if fs and fo<=f<fo+fs: return n,vm+f-fo
    return "?",0
wS,mS=P.masked(S); wT,mT=P.masked(T); dm=P.build_map(mS,mT)
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
def dis(b,o,n,segs):
    v=loc(segs,o)[1]; return [f"{i.mnemonic} {i.op_str}" for i in md.disasm(b[o:o+n],v)]
# exact per-change check on masked words: 12 words each side
import numpy as np
keep=[];rej=[]
for o,x in small:
    seg=loc(sS,o)[0]; cave=len(x)>=16 and S[o:o+len(x)].count(0)>=.9*len(x)
    if cave or "EXEC" not in seg: keep.append((o,x)); continue
    w=o//4; n=len(x)//4; C=12; best=None
    cand={}
    for r in(16,32,64,128,256,512):
        d,_=P.local_delta(dm,w,r)
        if d is not None: cand[d]=1
    # exhaustive: every place where the stock masked words (change + 4 around) occur
    pat=mS[w-4:w+n+4]
    idx=np.flatnonzero(mT[:len(mT)-len(pat)]==pat[0])
    for i in idx:
        if (mT[i:i+len(pat)]==pat).all(): cand[int(i)+4-w]=1
    for d in cand:
        i=w+d
        if i<C or i+n+C>len(mT): continue
        core=(mS[w:w+n]==mT[i:i+n]).mean(); ctx=(mS[w-C:w+n+C]==mT[i-C:i+n+C]).mean()
        own=P.owner(oS,o)[0]==P.owner(oT,i*4)[0]
        sc=(core,own,ctx)
        if best is None or sc>best[0]: best=(sc,d,sum(1 for _ in cand))
    if best and best[0][0]==1 and best[0][1] and best[0][2]>=.6: keep.append((o,x))
    else: rej.append((o,x,best))
print(f"accepted {len(keep)}, rejected {len(rej)}")
for o,x,b in rej:
    seg,v=loc(sS,o); print(f"\nREJECT {len(x)}B {seg} {v:#x} {P.owner(oS,o)[0]} best={b and tuple(round(float(q),2) for q in b[0])}")
    print("   n69 stock :"," ; ".join(dis(S,o-8,len(x)+16,sS))[:400]); print("   n69 patch :"," ; ".join(dis(bytes(X),o,len(x),sS))[:300])
    if b: print("   n61 there :"," ; ".join(dis(T,o+4*b[1]-8,len(x)+16,sT))[:400])
