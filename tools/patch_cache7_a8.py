#!/usr/bin/env python3
# GPL-2.0-or-later. Derived in part from Skeuse tools/patch_dyld_cache7.py (KiwiOnGit); sites marked [S] are Skeuse's.
"""iOS 7.1.2 dyld_shared_cache_armv7s (iPhone5,1 11D257) -> iOS 8.4.1 arm64 kernel of the iPhone 6 (n61, A8, 4K pages).
usage: patch_cache7_a8.py CACHE [--check]"""
import struct,subprocess,sys,tempfile,os
def asm(src):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["clang","-target","armv7s-apple-ios7.0","-x","assembler","-c","-","-o",d+"/o"],input=(".syntax unified\n.thumb\n.text\n"+src).encode(),check=True,stderr=subprocess.DEVNULL)
        b=open(d+"/o","rb").read(); q=28
        for _ in range(struct.unpack_from("<I",b,16)[0]):
            c,z=struct.unpack_from("<II",b,q)
            if c==1:
                a=struct.unpack_from("<II",b,q+56+36); return b[a[1]:a[1]+a[0]]
            q+=z
def _t(src,dst,kind):   # b.w / blx (to ARM)
    o=dst-((src+4)&~3 if kind=="blx" else src+4); assert -(1<<24)<=o<(1<<24)
    s=(o>>24)&1;i1=(o>>23)&1;i2=(o>>22)&1;j1=(i1^s)^1;j2=(i2^s)^1
    return struct.pack("<HH",0xF000|s<<10|(o>>12)&0x3ff,({"b":0x9000,"blx":0xC000}[kind])|j1<<13|j2<<11|((o>>1)&0x7fe if kind=="blx" else (o>>1)&0x7ff))
MARK=bytes.fromhex("afF300800abe".replace("F","f"))  # nop.w ; bkpt 0x0a : replaced by a 4-byte branch + nop
# ___posix_spawn(pid,path,desc,argv,[sp]=envp). desc={attr_size,attr,...}. iOS 7 attr 0x50 -> iOS 8 attr 0x60.
SPAWN="""
 push {r4-r7,lr}
 ldr r4,[sp,#20]
 sub sp,#0x64
 str r4,[sp]
 cbz r2,1f
 ldr r5,[r2]
 cmp r5,#0x50
 bne 1f
 ldr r5,[r2,#4]
 cbz r5,1f
 add r6,sp,#4
 str r6,[r2,#4]
 movs r4,#0x60
 str r4,[r2]
 movs r7,#14
2: ldr r4,[r5],#4
 str r4,[r6],#4
 subs r7,#1
 bne 2b
 movs r4,#0
 str r4,[r6],#4
 str r4,[r6],#4
 movs r7,#4
3: ldr r4,[r5],#4
 str r4,[r6],#4
 subs r7,#1
 bne 3b
 movs r4,#0
 str r4,[r6],#4
 str r4,[r6],#4
 ldrd r4,r7,[r5]
 strd r4,r7,[r6]
1: nop.w
 bkpt #10
 add sp,#0x64
 pop {r4-r7,pc}
"""
# IOConnectCallStructMethod(conn,5,in,312,[sp]=out,[sp+4]=outsz) -> 336-byte IOMFBSwap.
# The arm64 kernel checks for exactly 0x150 (0xffffff8002b9419c); 0x14c is the armv7 sizeof, the arm64 one is padded to 8.
SWAP="""
 push {r4-r7,lr}
 ldrd r4,r5,[sp,#20]
 sub sp,#0x15c
 strd r4,r5,[sp]
 add r6,sp,#8
 mov r5,r2
 movs r7,#75
1: ldr r4,[r5],#4
 str r4,[r6],#4
 subs r7,#1
 bne 1b
 ldr r5,[r5]
 movs r7,#4
2: uxtb r4,r5
 lsls r4,r4,#2
 orr r4,r4,r4,lsr #8
 orr r4,r4,r4,lsl #16
 str r4,[r6],#4
 lsrs r5,r5,#8
 subs r7,#1
 bne 2b
 movs r4,#0
 str r4,[r6],#4
 str r4,[r6],#4
 str r4,[r6],#4
 str r4,[r6],#4
 str r4,[r6],#4
 add r2,sp,#8
 mov.w r3,#0x150
 nop.w
 bkpt #10
 add sp,#0x15c
 pop {r4-r7,pc}
"""
# Selector 3 (default framebuffer surface, allocated on first use): iOS 7 passes no inputs, the 8.4.1 kernel wants (width,height)
# and uses the panel's own size when either is 0 (0xffffff8002b8cc50). Tail-jumps to the ARM stub; lr and the stack args are untouched.
def fbsurf(a,stub): return asm(f"""
 adr.w r2,9f
 movs r3,#2
 nop
 movw ip,#{(stub-(a+20))&0xffff}
 movt ip,#{(stub-(a+20))>>16&0xffff}
 add ip,pc
 bx ip
 .align 2
9: .long 0,0,0,0
""")
# QoS class -> legacy priority index [S, same mapping]
WQ="""
 uxth r1,r5
 cmp r1,#4
 blo 9f
 cmp r1,#0x19
 bhs 1f
 cmp r1,#0x15
 beq 2f
 cmp r1,#0x11
 beq 3f
 movs r1,#3
 b 9f
1: movs r1,#0
 b 9f
2: movs r1,#1
 b 9f
3: movs r1,#2
9: .short 0xf2c0,0x10ef
 nop.w
 bkpt #10
"""
# iOS 7 request (priority 0..3, option bit 0 = overcommit) -> iOS 8 request (class bit in 8..13 | 0xff, overcommit = bit 31).
# Without it the 8.4.1 kernel treats every request as "default, not overcommit", so most dispatch queues never get a thread.
RQ="""
 uxth.w r3,r9
 cmp r3,#3
 bhi 1f
 movs r0,#0x10
 lsrs r0,r3
 b 2f
1: movs r0,#4
2: lsls r0,r0,#8
 orr r3,r0,#0xff
 tst.w r1,#1
 it ne
 orrne r3,r3,#0x80000000
 nop.w
 bkpt #10
"""
# Key store stand-in. The kernel's AppleKeyStore waits for the Secure Enclave, which never gets its firmware here, so every open blocks for ever.
# IOServiceOpen on class "AppleKeyStore" returns a made-up connection name; IOConnectCallMethod on that name is answered locally [S idea and answers].
KSCONN=0x0ae50f03
def _bl(src,dst): n=_t(src,dst,"b"); return n[:2]+struct.pack("<H",struct.unpack("<H",n[2:])[0]|0x4000)
def _marks(code,va,*kinds):   # replaces each MARK, in order, by the given 4-byte branch + nop
    for k,dst in kinds: i=code.index(MARK); code=code[:i]+(_bl if k=="bl" else lambda a,b:_t(a,b,"b"))(va+i,dst)+b"\x00\xbf"+code[i+6:]
    assert MARK not in code; return code
KSOPEN=f"""
 push {{r0-r4,r7,lr}}
 add r7,sp,#20
 sub sp,#132
 mov r1,sp
 nop.w
 bkpt #10
 cbnz r0,3f
 mov r0,sp
 adr.w r1,8f
 movs r3,#14
1: ldrb r2,[r0],#1
 ldrb r4,[r1],#1
 cmp r2,r4
 bne 3f
 subs r3,#1
 bne 1b
 ldr r3,[sp,#144]
 movw r0,#{KSCONN&0xffff}
 movt r0,#{KSCONN>>16}
 str r0,[r3]
 movs r0,#0
 add sp,#148
 pop {{r4,r7,pc}}
3: add sp,#132
 pop.w {{r0-r4,r7,lr}}
 push {{r4,r7,lr}}
 add r7,sp,#4
 nop.w
 bkpt #10
 .align 2
8: .asciz "AppleKeyStore"
 .align 2
"""
KSCALL=f"""
 movw ip,#{KSCONN&0xffff}
 movt ip,#{KSCONN>>16}
 cmp r0,ip
 beq 1f
 push {{r4-r7,lr}}
 add r7,sp,#12
 nop.w
 bkpt #10
1: nop.w
 bkpt #10
"""
def standin():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["clang","-target","armv7s-apple-ios7.0","-isysroot","/var/empty","-ffreestanding","-fno-builtin","-fno-stack-protector","-mno-implicit-float","-fno-vectorize","-fno-jump-tables","-Oz","-c",os.path.join(os.path.dirname(os.path.abspath(__file__)),"keystore_standin.c"),"-o",d+"/o"],check=True)
        b=open(d+"/o","rb").read(); q=28; t=None
        for _ in range(struct.unpack_from("<I",b,16)[0]):
            c,z=struct.unpack_from("<II",b,q)
            if c==1:
                for i in range(struct.unpack_from("<I",b,q+48)[0]):
                    e=q+56+68*i; n=b[e:e+16].rstrip(b"\0"); a,sz,off,al,ro,nr=struct.unpack_from("<6I",b,e+32)
                    if n==b"__text": assert nr==0,"stand-in has relocations"; t=b[off:off+sz]
                    else: assert sz==0 or n.startswith(b"__compact"),n
            q+=z
        return t+b"\0"*(-len(t)%4)
def wlan(va):   # tools/wifi/wlan_ioctl.c, placed at va; its raw() calls ___ioctl
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["clang","-target","armv7s-apple-ios7.0","-isysroot","/var/empty","-ffreestanding","-fno-builtin","-fno-stack-protector","-mno-implicit-float","-fno-vectorize","-fno-jump-tables","-Oz","-c",os.path.join(os.path.dirname(os.path.abspath(__file__)),"wifi/wlan_ioctl.c"),"-o",d+"/o"],check=True)
        b=open(d+"/o","rb").read(); q=28; t=None
        for _ in range(struct.unpack_from("<I",b,16)[0]):
            c,z=struct.unpack_from("<II",b,q)
            if c==1:
                for i in range(struct.unpack_from("<I",b,q+48)[0]):
                    e=q+56+68*i; n=b[e:e+16].rstrip(b"\0"); a,sz,off,al,ro,nr=struct.unpack_from("<6I",b,e+32)
                    if n==b"__text":
                        for r in range(nr): assert struct.unpack_from("<I",b,ro+8*r+4)[0]>>28&7==6 and struct.unpack_from("<I",b,ro+8*r+4)[0]>>24&1,"translator has relocations other than local calls"
                        t=b[off:off+sz]
                    else: assert sz==0 or n.startswith(b"__compact"),n
            if c==2: so,ns,st,_=struct.unpack_from("<4I",b,q+8); sym={b[st+x:b.find(b"\0",st+x)]:v for x,ty,s_,ds,v in(struct.unpack_from("<IBBHI",b,so+12*i) for i in range(ns))}; assert sym[b"_wlan_ioctl"]==0
            q+=z
        t+=b"\0"*(-len(t)%4); assert t.count(MARK)==1; i=t.index(MARK); return t[:i]+_t(va+i,0x38201650,"blx")+b"\x00\xbf"+t[i+6:]
def cave(src,va,dst,kind):
    c=asm(src); assert c.count(MARK)==1; i=c.index(MARK); return c[:i]+_t(va+i,dst,kind)+b"\x00\xbf"+c[i+6:]
class Cache:
    def __init__(s,p):
        s.f=open(p,"r+b" if os.access(p,os.W_OK) else "rb"); h=s.f.read(0x1000); mo,mc=struct.unpack_from("<II",h,16); s.m=[struct.unpack_from("<QQQ",h,mo+32*i) for i in range(mc)]; s.n=0
    def o(s,v): return next(v-a+f for a,z,f in s.m if a<=v<a+z)
    def rd(s,v,n): s.f.seek(s.o(v)); return s.f.read(n)
    def wr(s,v,b): s.f.seek(s.o(v)); s.f.write(b)
    def site(s,v,old,new,d):
        old,new=(bytes.fromhex(q) if isinstance(q,str) else q for q in(old,new)); assert len(old)==len(new),d
        cur=s.rd(v,len(old))
        if cur==new: print("already ",d); return
        if cur!=old: raise SystemExit(f"{d} @{v:#x}: unexpected {cur.hex()}")
        s.wr(v,new); s.n+=1; print(f"applied  {d} @{v:#x}")
    def cave(s,v,code,d): s.site(v,b"\0"*len(code),code,d+f" cave ({len(code)} B)")
N61=bytes.fromhex("172a43569a472d69a2e455635e5592b4c42ab4d1")
def patch(p):
    c=Cache(p); R="00207047"
    for v,o,n in((0x3826e088,"80b56f46","sandbox_init"),(0x3826dd94,"f0b503af","sandbox_init_with_parameters"),(0x3826e878,"f0b503af","sandbox_init_with_extensions")): c.site(v,o,R,n+" -> 0 [S]")
    c.site(0x3826e09c,"81b090b5",R,"sandbox_check -> 0 [S]")
    c.site(0x37393a80,"c5db7c0802ca6f9def4cf4d699f78dde1cf41c66",N61,"MobileGestalt board entry -> iPhone 6 [S site]")
    c.site(0x2d98846c,"f0b503af","14207047","CoreLocation hardware -> N41 [S]"); c.site(0x2da825c0,"f0b503af","14207047","CoreMotion hardware -> N41 [S]")
    a=0x381ef440; c.cave(a,cave(SPAWN,a,0x38201d9c,"blx"),"posix_spawn attr 0x50->0x60")
    old=c.rd(0x382006b6,4); new=_t(0x382006b6,a,"b"); new=struct.pack("<HH",struct.unpack("<H",new[:2])[0],struct.unpack("<H",new[2:])[0]|0x4000)  # bl
    c.site(0x382006b6,_t(0x382006b6,0x38201d9c,"blx"),new,"posix_spawn call -> translator")
    a=0x32778680; c.cave(a,cave(SWAP,a,0x3277eaec,"blx"),"IOMFB swap 312->336")
    new=_t(0x3277a852,a,"b"); new=new[:2]+struct.pack("<H",struct.unpack("<H",new[2:])[0]|0x4000)
    c.site(0x3277a852,"04f04ce9",new,"IOMFB swap call -> translator")
    a=0x32778700; c.cave(a,fbsurf(a,0x3277eadc),"default framebuffer inputs")
    new=_t(0x32779c6c,a,"b"); new=new[:2]+struct.pack("<H",struct.unpack("<H",new[2:])[0]|0x4000)
    c.site(0x32779c6c,_t(0x32779c6c,0x3277eadc,"blx"),new,"default framebuffer call -> shim")
    c.site(0x3277ac7a,"3121","3221","SetBrightnessCorrection selector 49->50")
    a=0x38267600; c.cave(a,cave(WQ,a,0x38267c04,"b"),"wqthread QoS->priority [S]")
    c.site(0x38267bfe,"a9b2c0f2ef10",_t(0x38267bfe,a,"b")+b"\x00\xbf","wqthread hook [S]")
    a=0x38267640; q=cave(RQ,a,0x38267aac,"b")
    c.cave(a,q,"thread request priority->QoS")
    c.site(0x38267a9e,"1ffa89f311f0010f18bf43f48033",_t(0x38267a9e,a,"b")+b"\x00\xbf"*5,"thread request hook")
    a=0x2e19b640; k=standin(); b=(a+len(k)+15)&~15; c.cave(a,k,"key store stand-in")
    q=_marks(asm(KSCALL),b,("b",0x2e19eb54),("b",a)); c.cave(b,q,"IOConnectCallMethod filter")
    c.site(0x2e19eb50,"f0b503af",_t(0x2e19eb50,b,"b"),"IOConnectCallMethod hook")
    b=(b+len(q)+15)&~15; q=_marks(asm(KSOPEN),b,("bl",0x2e19dce8),("b",0x2e19ea98)); c.cave(b,q,"IOServiceOpen filter"); assert b+len(q)<0x2e19bb88
    c.site(0x2e19ea94,"90b501af",_t(0x2e19ea94,b,"b"),"IOServiceOpen hook")
    a=0x381d6900; k=wlan(a); assert a+len(k)<0x381d7240; c.cave(a,k,"Wi-Fi request translator")
    c.site(0x381f2cdc,"82b080b5",_t(0x381f2cdc,a,"b"),"ioctl hook -> Wi-Fi request translator")
    # Screen names: iOS 7 only ships "-568h" files. On 375x667 points it would ask for "-375w-667h", find nothing and letterbox the app.
    F=lambda x:struct.pack("<f",x)
    c.site(0x345df932,"1fd0","1fe0","SpringBoard image suffix: no width part")
    c.site(0x345df974,"9ded040a","9fed170a","SpringBoard image suffix: fixed height"); c.site(0x345df9d4,F(1024),F(568),"SpringBoard image suffix: 568 (was the iPad constant)")
    c.site(0x2ff71116,"f7eec80a","dfed350b","UIKit image suffix: fixed height"); c.site(0x2ff711ec,F(132)+bytes.fromhex("c046c046"),struct.pack("<d",568),"UIKit image suffix: 568 (was iPad constant + padding)")
    c.site(0x33e2bc6c,F(1136)+F(640),F(1334)+F(750),"Photos: tall screen is 750x1334")
    # CI_NO_ACCEL() is only asked by +[CIContext contextWithOptions:]. There is no iOS 7 GL driver for the A8, and CoreImage crashes on the missing context.
    c.site(0x2d8eee00,"90b5","0120","CoreImage: always software (1/2)"); c.site(0x2d8eee02,c.rd(0x2d8eee02,2) if c.rd(0x2d8eee02,2)!=bytes.fromhex("7047") else "7047","7047","CoreImage: always software (2/2)")
    # Web requests (PROCESS.md, "Web requests time out"): networkd registers with fseventsd at start and never gets the answer, so it never
    # serves anyone; every CFNetwork connection then waits for ever in its "is this interface cellular?" question.
    c.site(0x2ed03b6e,c.rd(0x2ed03b6e,4),_t(0x2ed03b6e,0x2ed03c34,"b"),"FSEventStreamStart: started without registering (1/2)")
    c.site(0x2ed03c4a,c.rd(0x2ed03c4a,4),_t(0x2ed03c4a,0x2ed03cd8,"b"),"FSEventStreamStart: started without registering (2/2)")
    c.site(0x38242980,"f0b503af","00207047","net_helper_interface_is_cellular -> no (there is no cellular service)")
    c.site(0x2fca3af0,"f0b503af","704700bf","SCNetworkReachability: no cellular fallback to wait for")
    print("changes:",c.n); return c
if __name__=="__main__": patch(sys.argv[1])
