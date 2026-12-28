"""Runs netprobe in an ARM emulator with a stand-in libSystem that has a small fake network. Checks the texts of both modes. usage: test_netprobe.py BINARY"""
import struct,sys,re
from unicorn import *; from unicorn.arm_const import *
b=open(sys.argv[1],"rb").read(); R=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3]
def go(mode,hang=()):
    seg=[]; q=28
    for _ in range(struct.unpack_from("<I",b,16)[0]):
        c,z=struct.unpack_from("<II",b,q)
        if c==1: seg.append(struct.unpack_from("<4I",b,q+24)+([struct.unpack_from("<9I",b,q+56+68*i+32) for i in range(struct.unpack_from("<I",b,q+48)[0])],))
        if c==2: so,_,st,_=struct.unpack_from("<4I",b,q+8)
        if c==11: ind=struct.unpack_from("<I",b,q+56)[0]
        if c==0x80000028: ent=struct.unpack_from("<Q",b,q+8)[0]
        q+=z
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM); u.reg_write(UC_ARM_REG_C1_C0_2,0xf<<20); u.reg_write(UC_ARM_REG_FPEXC,0x40000000); base=next(s[0] for s in seg if s[3] and s[2]==0)
    for va,vs,fo,fs,_ in seg:
        if fs or va: u.mem_map(va,(vs+0xfff)&~0xfff); u.mem_write(va,b[fo:fo+fs])
    H=0x700000; u.mem_map(H,0x2000); u.mem_write(H,struct.pack("<I",0xe12fff1e)*2048); names={}; byname={}
    def stub(n):
        if n not in byname:
            if n=="_pthread_create": a=H+0x1800
            elif n[1:] in hang: a=H+0x1880
            else: a=H+16*(len(names)+1); names[a]=n
            byname[n]=a
        return byname[n]
    u.mem_map(0x600000,0x40000); u.mem_map(0x800000,0x20000); u.mem_map(0x3A15A000,0x2000); u.mem_map(0x3823e000,0x1000)
    for s in seg:
        for x in s[4]:
            if x[6]&0xff in(6,7):
                for j in range(x[1]//4):
                    k=struct.unpack_from("<I",b,ind+4*(x[7]+j))[0]
                    if k>=0x40000000: continue
                    t=st+struct.unpack_from("<I",b,so+12*k)[0]; n=b[t:b.index(b"\0",t)].decode()
                    if n=="_mach_task_self_": u.mem_write(0x800f00,struct.pack("<I",0x103)); a=0x800f00
                    elif n=="_tcp_connection_create": a=0x3823e620; names[a]=n; u.mem_write(a,struct.pack("<I",0xe12fff1e))
                    else: a=stub(n)
                    u.mem_write(x[0]+4*j,struct.pack("<I",a))
    out=bytearray(); S=dict(ms=0,sock={},fd=10,resume=None,dead=False,end=False,kills=[]); W=lambda p,*v:u.mem_write(p,struct.pack("<%dI"%len(v),*[x&0xffffffff for x in v]))
    def cs(a):
        r=bytes(u.mem_read(a,600)); return r[:r.index(0)].decode("latin1")
    A=lambda a,*w:u.mem_write(a,struct.pack("<%dI"%len(w),*w)); TC,TH=H+0x1800,H+0x1880
    A(TC,0xe92d4ff0,0xe59f4018,0xe584d000,0xe24dd902,0xe1a00003,0xe12fff32,0xe59f4004,0xea000000,0,0x800e00,0xe594d000,0xe3a00000,0xe8bd8ff0)   # push; ldr r4,=save; str sp; sub sp,#0x8000; mov r0,r3; blx r2; ...
    A(TC+0x18,0xe59f4004,0xea000001,0,0x800e00,0xe594d000,0xe3a00000,0xe8bd8ff0)
    A(TC+4,0xe59f4018)
    A(TH,0xe59f4008,0xe594d000,0xe3a00000,0xe8bd8ff0,0x800e00)
    def h(uc,a,sz,_):
        n=names.get(a)
        if not n: return
        r=[uc.reg_read(x) for x in R]; sp=uc.reg_read(UC_ARM_REG_SP); sk=struct.unpack("<8I",uc.mem_read(sp,32)); n=n[1:]; v=0
        if n=="write": out.extend(uc.mem_read(r[1],r[2])); v=r[2]
        elif n=="open": v=3 if "log" in cs(r[0]) else 0xffffffff
        elif n=="snprintf":
            f=cs(r[2]); ar=[r[3]]+list(struct.unpack("<60I",uc.mem_read(sp,240))); k=[0]
            def sub(m):
                x=ar[k[0]]; k[0]+=1
                if m[0].endswith("s") and m[0]!="%06us": return cs(x)
                if m[0][-1] in "d" and x>>31: x-=1<<32
                return m[0].replace("l","")%x
            t=re.sub(r"%(?:06u|02x|ld|u|d|x|s)",sub,f).encode("latin1")
            if r[1]: uc.mem_write(r[0],t[:r[1]-1]+b"\0")
            v=len(t)
        elif n=="time": v=1000+S["ms"]//1000
        elif n=="gettimeofday": W(r[0],1000+S["ms"]//1000,S["ms"]%1000*1000)
        elif n=="sleep":
            S["ms"]+=1000*r[0]
            if S["ms"]>3000000: S["end"]=True; uc.emu_stop()
        elif n=="poll":
            if r[1]==0: S["ms"]+=max(r[2],1)
            else: fdn,ev=struct.unpack("<Ih",uc.mem_read(r[0],6)); uc.mem_write(r[0]+6,struct.pack("<h",ev)); v=1
        elif n=="getifaddrs":
            p=0x810000; uc.mem_write(p+0x200,b"en0\0"); uc.mem_write(p+0x210,bytes([16,2,0,0,192,168,178,89])); uc.mem_write(p+0x220,bytes([16,2,0,0,255,255,255,0])); W(p,0,p+0x200,0x8863,p+0x210,p+0x220,0,0); W(r[0],p if S["ms"]>=3000 else 0)
        elif n=="proc_listallpids": W(r[0],46,63,200 if S["ms"]<60000 else 0); v=3
        elif n=="proc_name": uc.mem_write(r[1],{46:b"mDNSResponder\0",200:b"MobileSafari\0"}.get(r[0],b"x\0"))
        elif n=="kill": S["kills"].append(r[:2])
        elif n=="socket": S["fd"]+=1; v=S["fd"]; S["sock"][v]=[r[1],None]
        elif n in("connect","connectx"): p=r[1] if n=="connect" else r[3]; S["sock"][r[0]][1]=bytes(uc.mem_read(p,8)); 
        elif n=="getsockopt": W(r[3],0)
        elif n=="send": S["last"]=bytes(uc.mem_read(r[1],r[2])); v=r[2]
        elif n=="recv":
            ty,ad=S["sock"][r[0]]
            if ty==2:
                assert ad[2:]==bytes([0,53,192,168,178,1]),ad; q_=S["last"]; d=q_[:2]+b"\x81\x80\0\1\0\2\0\0\0\0"+q_[12:]+b"\xc0\x0c\0\5\0\1\0\0\0\x10\0\2\xc0\x10"+b"\xc0\x0c\0\1\0\1\0\0\0\x10\0\4\x11\xfd\x90\x0a"
            else: assert ad[2:]==bytes([0,80,17,253,144,10]); d=b"HTTP/1.0 200 OK\r\n\r\n"
            uc.mem_write(r[1],d); v=len(d)
        elif n=="getaddrinfo": p=0x811000; uc.mem_write(p+0x40,bytes([16,2,0,80,17,253,144,10])); W(p,0,2,1,6,16,0,p+0x40,0); W(r[3],p)
        elif n=="tcp_connection_create": assert cs(r[0])=="www.apple.com" and r[1]==0x5000 and r[2]; v=0x812000
        elif n=="tcp_connection_get_error": v=0
        elif n=="dispatch_queue_create": v=0x812100
        elif n=="dlopen": v=1
        elif n=="dlsym": v=stub("_"+cs(r[1])) if cs(r[1])!="kCFHTTPVersion1_1" else 0x800f00
        elif n=="CFReadStreamRead": uc.mem_write(r[1],b"<HTML>Success"); v=13
        elif n=="CFReadStreamGetError": W(r[0],0,0)
        elif n.startswith(("CF","SCNetworkReachabilityCreate")): v=0x812200
        elif n=="SCNetworkReachabilityGetFlags": W(r[1],2); v=1
        elif n=="task_for_pid": W(r[2],0x500+r[1])
        elif n=="task_info": v=5
        elif n=="task_threads": W(0x801000,0x900); W(r[1],0x801000); W(r[2],1)
        elif n=="thread_get_state": W(r[2],*([0x10]*7+[0]+[0]*9))
        elif n=="getpid": v=99
        elif n in("fsync","sync","close","dup2","fcntl","freeifaddrs","mach_port_deallocate","vm_deallocate","thread_info","vm_read_overwrite","tcp_connection_set_event_handler_f","tcp_connection_start"): v=0
        elif n=="__error": W(0x812300,36); v=0x812300
        elif n=="main_end": S["end"]=True; uc.emu_stop(); return
        else: raise SystemExit("unexpected call "+n)
        uc.reg_write(R[0],v&0xffffffff)
    u.hook_add(UC_HOOK_CODE,h,begin=H,end=H+0x1fff); u.hook_add(UC_HOOK_CODE,h,begin=0x3823e620,end=0x3823e623)
    u.mem_write(0x813000,b"netprobe\0"); u.mem_write(0x813010,mode.encode()+b"\0"); W(0x813020,0x813000,0x813010,0); u.reg_write(R[0],2); u.reg_write(R[1],0x813020); u.reg_write(UC_ARM_REG_SP,0x620000); u.reg_write(UC_ARM_REG_LR,stub("_main_end")); u.emu_start(base+ent,0,timeout=40*1000000); assert S["end"],"did not finish"
    return out.decode("latin1"),S,u
bad=0
def T(n,c):
    global bad; bad+=not c; print("ok    " if c else "FAILED",n)
o,S,u=go("net"); print(o[:2300]); T("DNS reply read",o.count("code 0, 2 answers, address 17.253.144.10")==2); T("all 9 tests in both rounds",o.count("RESULT ")==18 and "=== done" in o); T("no test marked stuck","NO ANSWER" not in o)
T("HTTP read","HTTP/1.0 200 OK" in o); T("library log switched on",u.mem_read(0x3A15B088,1)==b"\1" and u.mem_read(0x3A15AF90,8)==b"\7"+b"\0"*7); T("DNS service: log on, state, log off",[k[1] for k in S["kills"]]==[30,29,30] and {k[0] for k in S["kills"]}=={46})
o,S,u=go("net",("getaddrinfo","CFReadStreamOpen")); T("stuck steps are reported and the rest still runs",o.count("NO ANSWER after 20 s")==2 and o.count("NO ANSWER after 35 s")==4 and o.count("RESULT ")==18 and "PROCESS 99 netprobe" in o)
o,S,u=go("watch"); T("Safari watched at 6, 12, 18 s","+6 s" in o and "+12 s" in o and "+18 s" in o and o.count("PROCESS 200 MobileSafari")==3 and o.count("PROCESS 46 mDNSResponder")==1); T("Safari's end noted","process 0" in o)
sys.exit(bad>0)
