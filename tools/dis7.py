"""dis7.py va[:n]... : disassemble Thumb code from the stock iOS 7 cache (S/mnt7) or, with -p, the patched one"""
import sys,struct,capstone
p="build/cache7/dyld_shared_cache_armv7s" if sys.argv[1]=="-p" else sys.argv[1]
f=open(p,"rb"); h=f.read(0x1000); mo,mc=struct.unpack_from("<II",h,16); m=[struct.unpack_from("<QQQ",h,mo+32*i) for i in range(mc)]
md=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_THUMB); md.skipdata=True
for a in sys.argv[2:]:
    v,_,n=a.partition(":"); v=int(v,16); n=int(n or "64",0); o=next(v-x+y for x,z,y in m if x<=v<x+z); f.seek(o); print("--",hex(v))
    for i in md.disasm(f.read(n),v): print("  %#x %-8s %s"%(i.address,i.mnemonic,i.op_str))
