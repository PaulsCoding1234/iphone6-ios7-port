import struct
def sects(c,p):
    h=c.o(c.i[p]); n=struct.unpack_from("<I",c.b,h+16)[0]; q=h+28; r=[]
    for _ in range(n):
        k,z=struct.unpack_from("<II",c.b,q)
        if k==1:
            for i in range(struct.unpack_from("<I",c.b,q+48)[0]):
                e=q+56+68*i; r.append((c.b[e:e+16].rstrip(b"\0").decode(),)+struct.unpack_from("<II",c.b,e+32))
        q+=z
    return r
