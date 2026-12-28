"""Refresh the SHA-1 page hashes of a dyld shared cache's embedded code directory after patching."""
import struct,hashlib,sys
f=open(sys.argv[1],"r+b"); f.seek(0x28); so=struct.unpack("<Q",f.read(8))[0]; f.seek(so); b=f.read(); n=struct.unpack_from(">I",b,8)[0]; done=0
for i in range(n):
    o=struct.unpack_from(">I",b,16+8*i)[0]
    if struct.unpack_from(">I",b,o)[0]!=0xfade0c02: continue
    ho,_,_,nc,cl=struct.unpack_from(">5I",b,o+16); hs,ht,_,ps=struct.unpack_from("4B",b,o+36); assert (hs,ht)==(20,1)
    for k in range(nc):
        f.seek(k<<ps); h=hashlib.sha1(f.read(min(1<<ps,cl-(k<<ps)))).digest(); a=so+o+ho+20*k
        if h!=b[o+ho+20*k:o+ho+20*k+20]: f.seek(a); f.write(h); done+=1
print("page hashes refreshed:",done)
