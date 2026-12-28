import sys,bisect,capstone
sys.path.insert(0,"tools"); from dsc_abi import C
S=sys.argv[1]; A,B=(C(f"{S}/{m}/System/Library/Caches/com.apple.dyld/dyld_shared_cache_armv7s") for m in("mnt7","mnt8"))
T=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB);R=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
def show(c,img,n,k):
    try: sy=c.syms(img)
    except KeyError: return "no image"
    if n not in sy: return "absent"
    v,t=sy[n]; ad=sorted(set(x[0] for x in sy.values())); j=bisect.bisect_right(ad,v); e=min(ad[j] if j<len(ad) else v+300,v+500)
    return hex(v)+(" T | " if t else " A | ")+" ; ".join(f"{i.mnemonic} {i.op_str}" for i in list((T if t else R).disasm(c.b[c.o(v):c.o(v)+e-v],v))[:k])
for img,n,k in(("/usr/lib/system/libsystem_kernel.dylib","___gettimeofday",12),("/usr/lib/system/libmacho.dylib","_NXGetLocalArchInfo",40),
  ("/System/Library/PrivateFrameworks/IOMobileFramebuffer.framework/IOMobileFramebuffer","_IOMobileFramebufferGetVSyncRunLoopSource",40),
  ("/System/Library/PrivateFrameworks/IOMobileFramebuffer.framework/IOMobileFramebuffer","_IOMobileFramebufferEnableVSyncNotifications",20),
  ("/System/Library/Frameworks/IOKit.framework/Versions/A/IOKit","_IOServiceGetMatchingService",48),
  ("/System/Library/PrivateFrameworks/IOSurface.framework/IOSurface","_IOSurfaceClientGetSeed",10),
  ("/usr/lib/system/libsystem_sandbox.dylib","_sandbox_check",14),
  ("/usr/lib/system/libsystem_kernel.dylib","___workq_kernreturn",12),("/usr/lib/system/libsystem_kernel.dylib","___sandbox_ms",8)):
    print("##",n)
    for l,c in(("7",A),("8",B)): print("  iOS",l,show(c,img,n,k))
