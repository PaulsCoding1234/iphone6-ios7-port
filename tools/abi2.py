"""iOS 7.1.2 vs 8.4.1 armv7s: commpage addresses used, posix_spawn descriptor sizes, wqthread / bsdthread_register."""
import sys,struct,re,collections,capstone,bisect
sys.path.insert(0,"tools"); from dsc_abi import C
S=sys.argv[1]; A,B=(C(f"{S}/{m}/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s") for m in("mnt7","mnt8"))
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); mda=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
L="/usr/lib/system/"
def fn(c,img,n):
    sy=c.syms(img)
    if n not in sy: return None
    v,t=sy[n]; ad=sorted(set(x[0] for x in sy.values())); j=bisect.bisect_right(ad,v); e=min(ad[j] if j<len(ad) else v+600,v+1400)
    return v,t,list((md if t else mda).disasm(c.b[c.o(v):c.o(v)+e-v],v))
def consts(ins):
    lo={};r=[]
    for i in ins:
        m=re.match(r"(\w+), #(0x[0-9a-f]+|\d+)$",i.op_str)
        if not m: continue
        x=int(m[2],0)
        if i.mnemonic.startswith("movt"): r.append(x<<16|(lo.get(m[1],0)&0xffff))
        elif i.mnemonic.startswith("mov"): lo[m[1]]=x; r.append(x)
    return r
for name,c in(("iOS7",A),("iOS8",B)):
    use=collections.Counter()
    for img in("libsystem_kernel.dylib","libsystem_platform.dylib","libsystem_c.dylib","libsystem_pthread.dylib","libsystem_malloc.dylib"):
        for n,(v,t) in c.syms(L+img).items():
            f=fn(c,L+img,n) if use is not None and len(n)<60 else None
            if f:
                for x in consts(f[2]):
                    if x>=0xffff0000: use[hex(x&~0xfff)]+=1
        if img=="libsystem_c.dylib": pass
    print(name,"commpage pages referenced:",dict(use))
for sym,img in(("_posix_spawn","libsystem_kernel.dylib"),("_posix_spawnattr_init","libsystem_kernel.dylib"),("___bsdthread_register","libsystem_kernel.dylib"),("___pthread_init","libsystem_pthread.dylib"),("__pthread_wqthread","libsystem_pthread.dylib"),("_pthread_workqueue_addthreads_np","libsystem_pthread.dylib"),("_start_wqthread","libsystem_pthread.dylib")):
    for name,c in(("iOS7",A),("iOS8",B)):
        f=fn(c,L+img,sym)
        print(f"\n## {sym} {name}", "absent" if not f else f"{f[0]:#x} {len(f[2])} instrs")
        if f and sym!="_posix_spawn": print("   "+" ; ".join(f"{i.mnemonic} {i.op_str}" for i in f[2][:46]))
        elif f: print("   consts",[hex(x) for x in consts(f[2])])
