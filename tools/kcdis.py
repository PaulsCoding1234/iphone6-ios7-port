"""kcdis.py KC va[:n[:back]]... : disassemble the 8.4.1 kernelcache"""
import sys,struct,capstone
b=open(sys.argv[1],"rb").read(); md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM); md.skipdata=True
segs=[];o=32
for _ in range(struct.unpack_from("<I",b,16)[0]):
    c,z=struct.unpack_from("<II",b,o)
    if c==0x19: segs.append(struct.unpack_from("<QQQQ",b,o+24))
    o+=z
for a in sys.argv[2:]:
    p=a.split(":"); va=int(p[0],16); n=int(p[1],0) if len(p)>1 else 64; k=int(p[2]) if len(p)>2 else 0
    print("--",hex(va))
    for v,vs,f,fs in segs:
        if v<=va<v+fs:
            for i in md.disasm(b[f+va-v-k:f+va-v+n],va-k): print("  %#x %-7s %s"%(i.address,i.mnemonic,i.op_str))
