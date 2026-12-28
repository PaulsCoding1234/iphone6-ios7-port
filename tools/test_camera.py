"""Runs the 32-bit camera plug-in in an ARM emulator against a stand-in for the iOS 8.4.1 camera driver.
The stand-in refuses every call whose number or argument sizes differ from the kernel's table, needs the same order (firmware, set files, power,
sensor power, configuration, buffers, start) and hands back finished frames. Symbols that iOS 7's cache lacks are reported as missing.
usage: test_camera.py IOS7_CACHE TBD_DIR   (after tools/camera/build.sh)"""
import sys,struct,subprocess,os
sys.path.insert(0,"tools"); from dsc_abi import C
from unicorn import *; from unicorn.arm_const import *
B="build/camera"; BASE=0x10000000
subprocess.run(["xcrun","ld","-arch","armv7s","-dylib","-platform_version","ios","6.0","6.0","-image_base",hex(BASE),"-exported_symbol","_H6ISPCaptureDeviceCreate",
  "-undefined","dynamic_lookup","-o",B+"/test.dylib",B+"/h6isp_mediacapture.o",sys.argv[2]+"/libSystem.tbd"],check=True,stderr=subprocess.DEVNULL)
c=C(sys.argv[1]); IMG=["CoreFoundation","IOKit","IOSurface","CoreMedia","CoreVideo","MediaToolbox","Celestial","libsystem_c.dylib","libsystem_kernel.dylib","libsystem_pthread.dylib",
  "libsystem_malloc.dylib","libsystem_platform.dylib","libdyld.dylib","libsystem_asl.dylib","libmacho.dylib","libcompiler_rt.dylib"]
EXP={"_memset","_memcmp"}   # chosen at run time by libSystem, so not in the plain lists; SpringBoard imports both
for p in c.i:
    if p.split("/")[-1] in IMG: EXP|=set(c.syms(p))
# driver table: number -> (scalars in, struct in, scalars out, struct out); None = checked separately
TAB={0:(1,0,0,0),1:(0,0,0,0),4:(0,0,1,0),8:(3,0,0,0),9:(3,0,0,0),11:(4,0,0,0),12:(1,0,0,0),13:(1,0,0,0),15:(0,0,0,0x5cc),23:(3,0,0,0),30:(1,0,1,0),36:(2,0,0,0x70),39:(1,0,0,0)}
CMD={0x107:0x10,0x901:0x14,0x900:0x1c,0x801:0x1c,0xb01:0x2c,0x10e:0x10,0x10f:0xc,0x11b:0x10,0x100:0xc,0x200:0xc,0x201:0xc,0x300:0xc,0x301:0xc,0x840f:0x10,0x603:0x10,0x602:0xc,0x101:0xc,0x104:0xc}
class Bad(Exception): pass
class Obj:
    def __init__(s,k,v=None,**a): s.k=k; s.v=v; s.rc=1; s.__dict__.update(a)
class Sim:
    def __init__(s,sensors,firmware_loaded=False,files=()):
        s.sensors=sensors; s.fw=firmware_loaded; s.files=set(files); s.log=[]; s.cmds=[]; s.calls=[]; s.setfiles={}; s.owner=set(); s.sent=[]; s.sensor=set(); s.missing=[]; s.fs={}; s.fds={}
        s.running=set(); s.notes=[]; s.O={}; s.nh=0x70000000; s.queues={}
        u=s.u=Uc(UC_ARCH_ARM,UC_MODE_ARM); u.reg_write(UC_ARM_REG_C1_C0_2,0xf<<20); u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
        b=open(B+"/test.dylib","rb").read(); u.mem_map(BASE,0x100000); u.mem_map(0x20000000,0x10000000); u.mem_map(0x40000000,0x100000); u.mem_map(0x50000000,0x100000)
        s.heap=0x20000000; s.stub={}; s.names=[]; s.nstack=0
        n=struct.unpack_from("<I",b,16)[0]; o=28; secs=[]
        for _ in range(n):
            t,z=struct.unpack_from("<II",b,o)
            if t==1:
                va,vs,fo,fs,_,_,ns=struct.unpack_from("<7I",b,o+24); u.mem_write(va,b[fo:fo+fs])
                for k in range(ns): secs.append(struct.unpack_from("<9I",b,o+56+68*k+32))
            if t==2: so,_,st,_=struct.unpack_from("<4I",b,o+8)
            if t==11: ind=struct.unpack_from("<I",b,o+56)[0]
            o+=z
        for a,sz,_,_,_,_,fl,r1,_ in secs:
            if fl&0xff in(6,7):
                for j in range(sz//4):
                    i=struct.unpack_from("<I",b,ind+4*(r1+j))[0]
                    if i>=0x40000000: continue
                    x=struct.unpack_from("<I",b,so+12*i)[0]; nm=b[st+x:b.find(b"\0",st+x)].decode()
                    ty=b[so+12*i+4]
                    if ty&0xe==0xe: continue
                    if nm not in EXP and nm not in("dyld_stub_binder",): s.missing.append(nm)
                    s.w32(a+4*j,s.data(0x103) if nm=="_mach_task_self_" else s.fn(nm[1:]))
            nm=None
        syms=subprocess.run(["xcrun","nm",B+"/test.dylib"],capture_output=True,text=True).stdout.split("\n"); s.sym={l.split()[-1]:int(l.split()[0],16) for l in syms if len(l.split())==3}
        u.hook_add(UC_HOOK_CODE,s.hit,None,0x40000000,0x400fffff)
    # memory
    def alloc(s,n): p=s.heap; s.heap+=(n+63)&~63; assert s.heap<0x30000000; return p
    def w32(s,a,v): s.u.mem_write(a,struct.pack("<I",v&0xffffffff))
    def r32(s,a): return struct.unpack("<I",s.u.mem_read(a,4))[0]
    def r64s(s,a,n): return list(struct.unpack("<%dQ"%n,s.u.mem_read(a,8*n))) if n else []
    def cs(s,a):
        r=b""
        while (x:=bytes(s.u.mem_read(a+len(r),1)))!=b"\0": r+=x
        return r.decode("latin1")
    def data(s,v): p=s.alloc(4); s.w32(p,v); return p
    def fn(s,n):
        if n not in s.stub: a=0x40000000+16*(len(s.names)+1); s.names.append(n); s.stub[n]=a; s.u.mem_write(a,b"\x1e\xff\x2f\xe1")
        return s.stub[n]
    def new(s,k,v=None,**a): s.nh+=0x10; s.O[s.nh]=Obj(k,v,**a); return s.nh
    def hit(s,u,a,sz,_): s.pend=(a-0x40000000)//16-1; u.emu_stop()
    def call(s,f,*args,stop=None):
        u=s.u; ctx=u.context_save(); s.nstack+=1; sp=0x50100000-0x20000*(s.nstack-1)-0x100
        for i,x in enumerate(args[4:]): s.w32(sp+4*i,x)
        for r,x in zip((UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3),args): u.reg_write(r,x&0xffffffff)
        u.reg_write(UC_ARM_REG_SP,sp); u.reg_write(UC_ARM_REG_LR,0x40000000+16*0xff0); s.u.mem_write(0x40000000+16*0xff0,b"\x1e\xff\x2f\xe1"); pc=f
        while 1:
            s.pend=None; u.emu_start(pc|(u.reg_read(UC_ARM_REG_CPSR)>>5&1),0xfffffff0,count=0)
            if s.pend==0xff0-1: r=u.reg_read(UC_ARM_REG_R0); break
            n=s.names[s.pend]; g=[u.reg_read(x) for x in(UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]; q=u.reg_read(UC_ARM_REG_SP); lr=u.reg_read(UC_ARM_REG_LR)
            if n==stop: r=None; break
            v=s.do(n,g+[s.r32(q+4*i) for i in range(12)],q)
            if v is not None: u.reg_write(UC_ARM_REG_R0,int(v)&0xffffffff)
            u.reg_write(UC_ARM_REG_CPSR,u.reg_read(UC_ARM_REG_CPSR)&~0x20|(0x20 if lr&1 else 0)); pc=lr&~1
        s.nstack-=1; u.context_restore(ctx); return r
    def fmt(s,f,ap):
        import re; out="";i=0
        for m in re.finditer(r"%([-0-9.*]*)(ll|l|z)?([%a-zA-Z])",f):
            out+=f[i:m.start()]; i=m.end(); t=m[3]
            if t=="%": out+="%"; continue
            if m[2]=="ll" or t in "fg": v=struct.unpack("<Q",s.u.mem_read(ap,8))[0]; ap+=8
            else: v=s.r32(ap); ap+=4
            if t=="s": out+=s.cs(v)
            elif t=="f": out+="%f"%struct.unpack("<d",struct.pack("<Q",v))[0]
            elif t=="d": out+=str(v-(1<<32) if v>>31 and m[2]!="ll" else v)
            elif t=="p": out+=hex(v)
            elif t=="c": out+=chr(v&255)
            else: out+=("%"+m[1]+t)%v
        return out+f[i:]
    def do(s,n,a,sp):
        f=getattr(s,"f_"+n,None)
        if f is None: raise Bad("plug-in called something the test does not know: "+n)
        return f(a,sp)
    # C library
    def f_malloc(s,a,q): return s.alloc(a[0])
    def f_calloc(s,a,q): p=s.alloc(a[0]*a[1]); s.u.mem_write(p,bytes(a[0]*a[1])); return p
    def f_free(s,a,q): return 0
    def f_memcpy(s,a,q): s.u.mem_write(a[0],bytes(s.u.mem_read(a[1],a[2]))); return a[0]
    def f_memset(s,a,q): s.u.mem_write(a[0],bytes([a[1]&255])*a[2]); return a[0]
    def f_bzero(s,a,q): s.u.mem_write(a[0],bytes(a[1])); return 0
    def f_strcmp(s,a,q): return 0 if s.cs(a[0])==s.cs(a[1]) else 1
    def put(s,p,n,t): t=t.encode("latin1"); s.u.mem_write(p,t[:n-1]+b"\0"); return len(t)
    def f_snprintf(s,a,q): s.w32(0x50000000,a[3]); s.u.mem_write(0x50000004,bytes(s.u.mem_read(q,64))); return s.put(a[0],a[1],s.fmt(s.cs(a[2]),0x50000000))
    def f_vsnprintf(s,a,q): return s.put(a[0],a[1],s.fmt(s.cs(a[2]),a[3]))
    def f_syslog(s,a,q): s.log.append(s.cs(a[2]).rstrip("\n")); return 0
    def f_open(s,a,q):
        p=s.cs(a[0]); k=len(s.fds)+3
        if p.startswith("/private/var/log"):
            if not a[1]&0x200 and p not in s.fs: return -1
            if a[1]&0x400 or p not in s.fs or p.endswith(".guard") and a[1]&1: s.fs[p]=b""
            s.fds[k]=[p,None,0]; return k
        l=B+"/H6ISP/"+p.split("/H6ISP/")[-1]
        if not os.path.exists(l): return -1
        s.fds[k]=[p,open(l,"rb").read(),0]; return k
    def f_close(s,a,q): return 0
    def f_fsync(s,a,q): return 0
    def f_unlink(s,a,q): s.fs.pop(s.cs(a[0]),None); return 0
    def f_access(s,a,q): return 0 if s.cs(a[0]).split("/")[-1] in s.files else -1
    def f_lseek(s,a,q):   # 64-bit offset in r1:r2, whence r3
        d=s.fds[a[0]]; L=len(d[1]); d[2]=a[1] if a[3]==0 else L; s.u.reg_write(UC_ARM_REG_R1,0); return d[2]
    def f_read(s,a,q): d=s.fds[a[0]]; x=(d[1] if d[1] is not None else s.fs[d[0]])[d[2]:d[2]+a[2]]; d[2]+=len(x); s.u.mem_write(a[1],x); return len(x)
    def f_write(s,a,q): p=s.fds[a[0]][0]; s.fs[p]+=bytes(s.u.mem_read(a[1],a[2])); return a[2]
    def f___udivdi3(s,a,q): v=(a[0]|a[1]<<32)//(a[2]|a[3]<<32); s.u.reg_write(UC_ARM_REG_R1,v>>32); return v
    def f_usleep(s,a,q): return 0
    def f_dlopen(s,a,q): return 1
    def f___error(s,a,q): return s.data(2)
    def f_dlsym(s,a,q):
        n=s.cs(a[1])
        if "_"+n not in EXP: s.missing.append("_"+n); return 0
        if n[0]=="k":
            if not hasattr(s,"K"): s.K={}
            if n not in s.K:
                p=s.K[n]=s.alloc(64)
                if n=="kCMTimeInvalid" or "CallBacks" in n: pass
                elif n=="kIOMasterPortDefault": s.w32(p,0)
                elif n in("kCFBooleanTrue","kCFBooleanFalse"): s.w32(p,s.new("bool",n[-4:]=="True"))
                else: s.w32(p,s.new("str",n))
            return s.K[n]
        return s.fn(n)
    def f_mach_absolute_time(s,a,q): s.t=getattr(s,"t",0)+40000000; s.u.reg_write(UC_ARM_REG_R1,0); return s.t
    def f_pthread_mutex_init(s,a,q): return 0
    f_pthread_mutex_destroy=f_pthread_detach=f_pthread_mutex_init
    def f_pthread_mutex_lock(s,a,q):
        s.L=getattr(s,"L",{}); 
        if s.L.get(a[0]): raise Bad("deadlock: mutex taken twice")
        s.L[a[0]]=1; return 0
    def f_pthread_mutex_unlock(s,a,q):
        if not s.L.get(a[0]): raise Bad("unlock without lock")
        s.L[a[0]]=0; return 0
    def f_pthread_create(s,a,q): s.call(a[2],a[3],stop="CFRunLoopRunInMode"); return 0
    def f_pthread_join(s,a,q): return 0
    # CoreFoundation
    def f_CFRetain(s,a,q): s.O[a[0]].rc+=1; return a[0]
    def f_CFRelease(s,a,q):
        o=s.O[a[0]]; o.rc-=1
        if o.rc<0: raise Bad("released too often: %s %s"%(o.k,o.v))
        if o.rc==0:
            if o.k=="fig" and o.vt: 
                fin=s.r32(s.r32(o.vt+4)+12); s.call(fin,a[0]) if fin else 0
            for x in getattr(o,"kids",[]): s.f_CFRelease([x],q)
        return 0
    def f_CFGetRetainCount(s,a,q): return s.O[a[0]].rc
    def f_CFEqual(s,a,q): x,y=s.O[a[0]],s.O[a[1]]; return x is y or (x.k==y.k=="str" and x.v==y.v)
    def f_CFGetTypeID(s,a,q): return {"num":1,"bool":2,"dict":3,"str":4,"data":5}.get(s.O[a[0]].k,9)
    def f_CFNumberGetTypeID(s,a,q): return 1
    def f_CFBooleanGetTypeID(s,a,q): return 2
    def f_CFDictionaryGetTypeID(s,a,q): return 3
    def f_CFStringGetTypeID(s,a,q): return 4
    def f_CFDataGetTypeID(s,a,q): return 5
    def f_CFDataGetBytePtr(s,a,q): return s.O[a[0]].v
    def f_CFBooleanGetValue(s,a,q): return s.O[a[0]].v
    def f_CFStringCreateWithCString(s,a,q): return s.new("str",s.cs(a[1]))
    def f_CFStringGetCString(s,a,q): s.put(a[1],a[2],s.O[a[0]].v); return 1
    def f_CFNumberCreate(s,a,q): return s.new("num",struct.unpack({3:"<i",5:"<f",6:"<d"}[a[1]],s.u.mem_read(a[2],{3:4,5:4,6:8}[a[1]]))[0])
    def f_CFNumberGetValue(s,a,q): s.u.mem_write(a[2],struct.pack({3:"<i",5:"<f"}[a[1]],{3:int,5:float}[a[1]](s.O[a[0]].v))); return 1
    def f_CFDictionaryCreateMutable(s,a,q): return s.new("dict",{},kids=[])
    def f_CFDictionarySetValue(s,a,q): d=s.O[a[0]]; d.v[s.O[a[1]].v]=a[2]; s.O[a[1]].rc+=1; s.O[a[2]].rc+=1; d.kids+=[a[1],a[2]]; return 0
    def f_CFDictionaryGetValue(s,a,q): return s.O[a[0]].v.get(s.O[a[1]].v,0)
    def f_CFArrayCreateMutable(s,a,q): return s.new("array",[],kids=[])
    def f_CFArrayAppendValue(s,a,q): d=s.O[a[0]]; d.v.append(a[1]); d.kids.append(a[1]); s.O[a[1]].rc+=1; return 0
    def f_CFRunLoopGetCurrent(s,a,q): return 0x111
    def f_CFRunLoopAddSource(s,a,q): return 0
    f_CFRunLoopStop=f_CFRunLoopAddSource
    # IOKit
    def f_IOServiceMatching(s,a,q): assert s.cs(a[0])=="AppleH6CamIn"; return 5
    def f_IOServiceGetMatchingService(s,a,q): return 0x1103
    def f_IOServiceOpen(s,a,q):
        if a[1]!=0x103 or a[2]!=0x2a: raise Bad("open with type %#x"%a[2])
        s.w32(a[3],0x2203); return 0
    def f_IOServiceClose(s,a,q): return 0
    f_IOObjectRelease=f_IOServiceClose
    def f_IORegistryEntrySearchCFProperty(s,a,q): p=s.alloc(4); s.u.mem_write(p,b"\x2a\0\0\0"); assert s.cs(a[1])=="IOService" and s.O[a[2]].v=="sensor-type" and a[4]==3; return s.new("data",p)
    def f_IONotificationPortCreate(s,a,q): return 0x3303
    def f_IONotificationPortGetMachPort(s,a,q): return 0x4403
    def f_IONotificationPortGetRunLoopSource(s,a,q): return 0x5503
    def f_IONotificationPortDestroy(s,a,q): return 0
    def f_IOConnectCallScalarMethod(s,a,q): return s.kern(a[1],s.r64s(a[2],a[3]),b"",a[4],a[5],0,0)
    def f_IOConnectCallMethod(s,a,q): return s.kern(a[1],s.r64s(a[2],a[3]),bytes(s.u.mem_read(a[4],a[5])) if a[5] else b"",a[6],a[7],a[8],a[9])
    def f_IOConnectCallAsyncMethod(s,a,q):
        # conn,sel,port,ref,refcnt,in,incnt,ins,inslen,out..
        d=bytes(s.u.mem_read(a[7],a[8]))
        if a[1]!=5 or a[2]!=0x4403 or a[4]!=8 or a[6] or len(d)%0x28 or not d: raise Bad("bad SendBuffers")
        if not s.powered(): return 0xe00002d8
        for i in range(0,len(d),0x28):
            cb,ref,sid,w,h,fm,pool,z=struct.unpack_from("<QQ6I",d,i); o=next((o for o in s.O.values() if o.k=="surf" and o.v==sid),None)
            if o is None or (o.w,o.h)!=(w,h) or fm or z or pool not in(0x21,0x31): raise Bad("bad buffer %s"%[sid,w,h,fm,pool])
            s.sent.append((cb,ref,sid,pool>>4)); 
        return 0
    def powered(s): return bool(s.owner) and s.fw
    def kern(s,n,si,sti,so,soc,sto,stoc):
        if n not in TAB: raise Bad("driver call %d is not in the plan"%n)
        w=TAB[n]; ol=s.r32(stoc) if stoc else 0; on=s.r32(soc) if soc else 0
        if (len(si),len(sti),on,ol)!=w: raise Bad("driver call %d: sizes %s, kernel wants %s"%(n,(len(si),len(sti),on,ol),w))
        s.calls.append((n,tuple(si) if n not in(8,9,11) else ()))
        if n in(0,1): return 0
        if n==4: s.u.mem_write(so,struct.pack("<Q",s.powered())); return 0
        if n==8:
            d=bytes(s.u.mem_read(si[0],si[1])); assert len(d)==2629640 and b"H6ISP-06.46" in d and si[2]==0x2a; s.fw=True; return 0
        if n==9: s.setfiles[si[2]]=bytes(s.u.mem_read(si[0],si[1])); return 0
        if n==12:
            if si[0]>1: return 0xe00002c2
            if not s.fw: return 0xe00002e4
            s.owner.add(si[0]); return 0
        if n==13: s.owner.discard(si[0]); return 0
        if n==15:
            d=bytearray(0x5cc)
            for ch,(sn,md) in enumerate(s.sensors): d[4+ch]=1 if sn else 0; struct.pack_into("<H",d,6+2*ch,sn); struct.pack_into("<H",d,0xe+2*ch,md)
            s.u.mem_write(sto,bytes(d)); return 0
        if not s.powered(): raise Bad("driver call %d without power"%n)
        if n==23: (s.sensor.add if si[1] else s.sensor.discard)(si[0]); return 0
        if n==30: s.u.mem_write(so,struct.pack("<Q",1)); return 0
        if n==36: d=bytearray(0x70); struct.pack_into("<HH",d,0,1280,960); struct.pack_into("<H",d,0xc,30<<8); struct.pack_into("<I",d,0x10,0x21+0x10*si[0]); s.u.mem_write(sto,bytes(d)); return 0
        if n==11:
            d=bytes(s.u.mem_read(si[0],si[1])); op=struct.unpack_from("<H",d,4)[0]
            if op not in CMD or CMD[op]!=len(d) or si[2]: raise Bad("command %#x, %#x bytes"%(op,len(d)))
            if d[:4]!=bytes(4) or si[3]!=(3 if op==0x101 else 0xffffffff): raise Bad("command %#x header"%op)
            ch=struct.unpack_from("<I",d,8)[0]
            if op==0x100 and not(ch in s.sensor and any(x[3]==2+ch for x in s.sent)): raise Bad("start without sensor power or buffers")
            if op==0x100: s.running.add(ch)
            if op==0x101: s.running.discard(ch)
            s.cmds.append((op,struct.unpack("<%dI"%((len(d)-8)//4),d[8:]))); return 0
        return 0
    # pictures
    def f_CVPixelBufferCreate(s,a,q):
        w,h,pf=a[1:4]; bgra=pf==0x42475241; st=((w*(4 if bgra else 1))+63)&~63; p=s.alloc(st*h if bgra else st*h+st*((h+1)//2)); s.sid=getattr(s,"sid",100)+1
        if not bgra and pf!=0x34323066: raise Bad("pixel format %x"%pf)
        f=s.new("surf",s.sid,w=w,h=h,st=st,p=p,bgra=bgra); s.w32(a[5],s.new("pb",None,surf=f)); return 0
    def f_CVPixelBufferGetIOSurface(s,a,q): return s.O[a[0]].surf
    def f_CVBufferSetAttachment(s,a,q): return 0
    def f_IOSurfaceGetID(s,a,q): return s.O[a[0]].v
    def f_IOSurfaceLock(s,a,q): return 0
    f_IOSurfaceUnlock=f_IOSurfaceLock
    def f_IOSurfaceGetBaseAddress(s,a,q): return s.O[a[0]].p
    def f_IOSurfaceGetBaseAddressOfPlane(s,a,q): o=s.O[a[0]]; return o.p+(o.st*o.h if a[1] else 0)
    def f_IOSurfaceGetBytesPerRow(s,a,q): return s.O[a[0]].st
    f_IOSurfaceGetBytesPerRowOfPlane=f_IOSurfaceGetBytesPerRow
    def f_IOSurfaceGetWidthOfPlane(s,a,q): return s.O[a[0]].w>>a[1]
    def f_IOSurfaceGetHeightOfPlane(s,a,q): return s.O[a[0]].h>>a[1]
    # CoreMedia
    def f_CMDerivedObjectCreate(s,a,q):
        vt=a[1]; bc=s.r32(vt+4); assert s.r32(bc)==1; n=s.r32(bc+4); p=s.alloc(n); s.u.mem_write(p,b"\xaa"*n); s.w32(a[3],s.new("fig",a[2],vt=vt,st=p)); return 0
    def f_CMBaseObjectGetDerivedStorage(s,a,q): return s.O[a[0]].st
    def f_FigCaptureDeviceGetClassID(s,a,q): return 1
    def f_FigCaptureStreamGetClassID(s,a,q): return 2
    def f_FigCaptureDeviceGetNotificationCenter(s,a,q): return 0x99
    def f_CMNotificationCenterPostNotification(s,a,q): s.notes.append(s.O[a[1]].v); return 0
    def f_CMClockGetHostTimeClock(s,a,q): s.ck=getattr(s,"ck",0) or s.new("clock"); return s.ck
    def f_CMBufferQueueGetCallbacksForUnsortedSampleBuffers(s,a,q): return 1
    def f_CMBufferQueueCreate(s,a,q): s.w32(a[3],s.new("queue",[],kids=[])); return 0
    def f_CMBufferQueueGetBufferCount(s,a,q): return len(s.O[a[0]].v)
    def f_CMBufferQueueReset(s,a,q):
        for x in s.O[a[0]].v: s.f_CFRelease([x],q)
        s.O[a[0]].v=[]; return 0
    def f_CMBufferQueueEnqueue(s,a,q): s.O[a[0]].v.append(a[1]); s.O[a[1]].rc+=1; return 0
    def f_CMVideoFormatDescriptionCreate(s,a,q): s.w32(a[5],s.new("fd",(a[1],a[2],a[3]))); return 0
    def f_CMVideoFormatDescriptionCreateForImageBuffer(s,a,q): o=s.O[s.O[a[1]].surf]; s.w32(a[2],s.new("fd",(0x42475241 if o.bgra else 0,o.w,o.h))); return 0
    def f_CMSampleBufferCreateForImageBuffer(s,a,q): s.O[a[1]].rc+=1; s.w32(a[7],s.new("sb",a[1],kids=[a[1]])); return 0
    def f_CMSetAttachment(s,a,q): s.O[a[0]].meta=1; return 0
    def f_FigHostTimeToNanoseconds(s,a,q): s.u.reg_write(UC_ARM_REG_R1,a[1]); return a[0]
    def f_CMTimeMake(s,a,q): s.u.mem_write(a[0],struct.pack("<IIiIq",a[1],a[2],a[3],1,0)); return a[0]
    # what Celestial does
    def create(s):
        o=s.alloc(4); r=s.call(s.sym["_H6ISPCaptureDeviceCreate"],0,0,o); return r,s.r32(o)
    def prop(s,obj,key,set=None):
        vt=s.O[obj].vt; bc=s.r32(vt+4); k=s.r32(s.K[key]) if key in s.K else s.new("str",key)
        if set is not None: return s.call(s.r32(bc+28),obj,k,set)
        o=s.alloc(4); r=s.call(s.r32(bc+24),obj,k,0,o); return r,s.r32(o)
    def vcall(s,obj,i): return s.call(s.r32(s.r32(s.O[obj].vt+8)+4+4*i),obj)
    def frame(s,ch,count=1,result=0):   # the driver returns `count` buffers in one message
        l=[x for x in s.sent if x[3]==2+ch][:count]
        for x in l: s.sent.remove(x)
        for x in l:
            o=next(o for o in s.O.values() if o.k=="surf" and o.v==x[2]); n=o.st*o.h; s.u.mem_write(o.p,bytes([200])*n+bytes([90,170])*(o.st*((o.h+1)//2)//2)); s.u.mem_write(o.p,b"\x10")
        p=s.alloc(64); s.u.mem_write(p,struct.pack("<%dI"%(2+len(l)),7,8,*[x[2] for x in l])); s.call(l[0][0],l[0][1],result,p,2+len(l)); return l
fails=0
def ck(n,ok,x=""):
    global fails; fails+=not ok; print(("ok    " if ok else "FAIL  ")+n,x if not ok or x and len(str(x))<90 else "")
H=open("tools/camera/h6_tables.h").read(); import re
ROW=[tuple(int(x,0) for x in m.split(",")) for m in re.findall(r"^    \{(0x\w+,[^}]*)\},$",H,re.M) if m.count(",")==14]
def session(sn,front,w,h,alt=None,**kw):
    s=Sim([(sn,0x21),(front,0x31)],**kw); r,dev=s.create(); assert r==0,(hex(r),s.log[-3:])
    r,arr=s.prop(dev,"kFigCaptureDeviceProperty_StreamArray"); return s,dev,s.O[arr].v
try:
    s,dev,st=session(0x237,0x9760,0,0)
    ck("every symbol the plug-in needs is in iOS 7",not s.missing,s.missing)
    ck("device has two cameras",len(st)==2); ck("creating the device does not touch the hardware",not s.calls)
    r,f=s.prop(st[0],"kFigCaptureStreamProperty_SupportedFormatsArray"); fm=[]
    for d in s.O[f].v:
        v=s.O[d].v; g=lambda k:s.O[v[k]].v; fm.append(g("kFigSupportedFormat_FormatDescription")+(g("kFigSupportedFormat_VideoMaxFrameRate"),))
    ck("Camera's 720p format (420v, 60 and 120 per second) is offered",(0x34323076,1280,720,120) in fm)
except (Bad,AssertionError,UcError) as e: ck("create",False,repr(e)); sys.exit(1)
FR=(0x9760,0x9762,0x190); RE=(0x164,0x229,0x237,0x149,0x192,0x5690)
def one(ch,sn,idx,alt,W,Hh):
    n="%s sensor %#x %dx%d"%(("rear","front")[ch],sn,W,Hh)
    try:
        s,dev,st=session(sn if ch==0 else 0x237,sn if ch else 0x9760,0,0)
        s.prop(st[ch],"kFigCaptureStreamProperty_FormatIndex",set=s.new("num",idx))
        if alt: s.prop(st[ch],"kFigCaptureStreamProperty_AlternateOutputSize",set=s.new("dict",{"kFigCaptureStreamPropertyValue_OutputWidth":s.new("num",W),"kFigCaptureStreamPropertyValue_OutputHeight":s.new("num",Hh)},kids=[]))
        r=s.vcall(st[ch],0); 
        if r: raise Bad("start returned %#x: %s"%(r,s.log[-4:]))
        C1=[x for x in s.cmds]; ops=[x[0] for x in C1]; want=[0x107]+([0x901,0x900] if 0x901 in ops else [])+[0x801,0xb01,0x10e,0x10f,0x11b,0x100,0x200,0x300]+([0x840f] if ch==0 else [])
        if ops!=want: raise Bad("order "+str([hex(x) for x in ops]))
        d=dict(C1); cfg=d[0x107][1]; crop=d[0x801][1:]; fes=d.get(0x900); row=[x for x in ROW if x[0]==sn and x[3]==cfg and x[4:8]==crop and x[8]==(fes is not None)]
        if not row: raise Bad("no such mode in iOS 8: cfg %d crop %s"%(cfg,crop))
        ow,oh=d[0xb01][1:3]; asp=lambda a,b:a/b
        if abs(asp(ow,oh)/asp(crop[2]*(1),crop[3])-1)>0.035: raise Bad("picture would be stretched: %s from %s"%((ow,oh),crop))
        if ow>crop[2] or oh>crop[3]: raise Bad("enlarged: %s from %s"%((ow,oh),crop))
        if any(x[1][0]!=ch for x in C1) or d[0xb01][3:]!=(1,0,(ow+63)&~63,(ow+63)&~63,0,0): raise Bad("output format %s"%(d[0xb01],))
        q=s.prop(st[ch],"kFigCaptureStreamProperty_BufferQueue")[1]
        for i in range(3): s.frame(ch,1+(i==1))
        got=s.O[q].v
        if len(got)!=3 or not s.O[got[0]].meta: raise Bad("%d pictures delivered"%len(got))
        o=s.O[s.O[s.O[got[0]].v].surf]; px=bytes(s.u.mem_read(o.p,8)); y,u,v=200,90-128,170-128; e=bytes([max(0,min(255,x)) for x in(y+(454*u>>8),y+((-88*u-183*v)>>8),y+(359*v>>8))])+b"\xff"
        if px[4:8]!=e or px[0:4]==e: raise Bad("colours %s, want %s"%(px.hex(),e.hex()))
        sn0=len(s.sent); s.frame(ch,1)      # the rest comes back when the app lets go
        s.prop(st[ch],"kFigCaptureStreamProperty_StillImageCaptureNow",set=s.new("dict",{},kids=[])); s.frame(ch,1); k=s.prop(st[ch],"kFigCaptureStreamProperty_StillImageBufferQueue")[1]
        if len(s.O[k].v)!=1: raise Bad("no still picture")
        if [v for k,v in s.fs.items() if k.endswith(".guard")]!=[b"0"]: raise Bad("crash counter not reset")
        ref=s.sent[0]; s.vcall(st[ch],1)
        if [x[0] for x in s.cmds[-2:]]!=[0x101,0x104] or ch in s.sensor or ch in s.running: raise Bad("stop")
        s.call(ref[0],ref[1],0xe00002eb,s.alloc(64),3)   # buffers returned after the stop
        s.vcall(st[ch],0); s.frame(ch); s.vcall(st[ch],1)      # and once more
        s.call(s.r32(s.r32(s.O[dev].vt+4)+12),dev)
        if s.owner: raise Bad("camera left switched on")
        leak=[o for o in s.O.values() if o.k=="pb" and o.rc>0 ]
        if len(leak)>12: raise Bad("%d pictures not freed"%len(leak))
        return n,None,(ow,oh,cfg)
    except (Bad,AssertionError,UcError,KeyError,StopIteration) as e: return n,"%s | %s"%(repr(e),s.log[-2:]),None
if __name__=="__main__":
    import multiprocessing as mp
    J=[(0,sn,i,a,w,h) for sn in RE for i,a,w,h in((0,0,640,480),(1,0,960,540),(2,0,1280,720),(3,0,1920,1080),(4,0,3264,2448),(3,1,1136,640),(4,1,1136,852),(4,1,852,640))]
    J+=[(1,sn,i,a,w,h) for sn in FR for i,a,w,h in((0,0,640,480),(1,0,352,288),(2,0,960,540),(3,0,1280,720),(4,0,1280,960),(3,1,1136,640),(4,1,852,640))]
    with mp.get_context("fork").Pool(min(6,os.cpu_count())) as P: R=P.starmap(one,J)
    for n,e,o in R: ck(n,e is None,e or "-> %dx%d, sensor mode %d"%o)
    # set files, second start with the driver's firmware still loaded, missing sensor, crash guard, rotation
    s,dev,st=session(0x237,0x9760,0,0); s.vcall(st[0],0)
    ck("firmware and the right set files are loaded once",s.setfiles.get(0,b"")[:2].hex()=="8422" and s.setfiles.get(1,b"")[:2].hex()=="4441" and [c[0] for c in s.calls].count(8)==1,{k:v[:2].hex() for k,v in s.setfiles.items()})
    s,dev,st=session(0x237,0x9760,0,0,firmware_loaded=True); r=s.vcall(st[0],0); ck("starts when the driver already has the firmware",r==0 and not s.setfiles)
    s,dev,st=session(0,0x9760,0,0); r=s.vcall(st[0],0); ck("a missing camera gives an error, not a crash",r!=0 and s.sensor==set(),hex(r))
    s,dev,st=session(0x237,0x9760,0,0); s.fs["/private/var/logs/mediaserverd/h6isp.guard"]=b"3"; r=s.vcall(st[0],0); ck("stays off after three crashes",r!=0 and not s.calls)
    s,dev,st=session(0x237,0x9760,0,0,files=("rotate-rear",)); s.vcall(st[0],0); s.frame(0); q=s.prop(st[0],"kFigCaptureStreamProperty_BufferQueue")[1]; o=s.O[s.O[s.O[s.O[q].v[0]].v].surf]
    ck("rotate-rear turns the picture",bytes(s.u.mem_read(o.p,4))==bytes(s.u.mem_read(o.p+4,4))!=bytes(s.u.mem_read(o.p+o.st*(o.h-1)+4*(o.w-1),4)))
    print("FAILED" if fails else "all passed"); sys.exit(bool(fails))
