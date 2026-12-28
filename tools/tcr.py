import struct,capstone,sys
sys.path.insert(0,sys.argv[1]); import port_kernel_n71 as P
md=capstone.Cs(capstone.CS_ARCH_ARM64,capstone.CS_MODE_ARM)
for name in("n69","n61"):
    b=open(f"build/kernel/{name}.raw","rb").read(); s=P.segments(b); _,vm,vs,fo,fs=[x for x in s if x[0]=="__TEXT_EXEC"][0]
    def rd(va,n):
        for _,v,vz,f,z in s:
            if v<=va<v+z: return b[f+va-v:f+va-v+n]
    for i in range(0,fs,4):
        w=struct.unpack_from("<I",b,fo+i)[0]
        if w&~31==0xd5182040:
            print("==",name,hex(vm+i))
            for ins in md.disasm(b[fo+i-32:fo+i+4],vm+i-32):
                print("  ",hex(ins.address),ins.mnemonic,ins.op_str)
                if ins.mnemonic=="ldr" and "#0xfffffff" in ins.op_str:
                    a=int(ins.op_str.split("#")[1],16); v=struct.unpack("<Q",rd(a,8))[0]
                    print("      literal %#x TG0=%d TG1=%d T0SZ=%d T1SZ=%d"%(v,(v>>14)&3,(v>>30)&3,v&63,(v>>16)&63))
print("TG0: 0=4K 2=16K | TG1: 2=4K 1=16K")
