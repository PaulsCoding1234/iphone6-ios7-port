"""test_container.py ROOT... : runs the 8.4.1 kernel's own sandbox exec check (0xffffff8002c29cc4..) with each program's real entitlements and an iOS 7 container path."""
import os,plistlib,subprocess,sys; sys.path.insert(0,"tools"); sys.argv,roots=["x"],sys.argv[1:]
exec(open("tools/kxref.py").read().split("def start(pc)")[0])
from unicorn import *; from unicorn.arm64_const import *
B=0xffffff8002c00000; X=[UC_ARM64_REG_X0+i for i in range(29)]; PATH=b"/private/var/mobile/Applications/A7D9A374-F9EF-4C04-B33C-0650AD4C9CD3"
def run(e,exe,mapped,path=PATH):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM); u.mem_map(B,0x100000); u.mem_write(B,b"".join(b[v2f(p):v2f(p)+0x1000] if v2f(p) is not None else bytes(0x1000) for p in range(B,B+0x100000,0x1000)))
    ST=0x10000000; u.mem_map(ST,0x100000); fp=ST+0x80000; sp=fp-0x50-0x230+0x50; u.reg_write(UC_ARM64_REG_SP,sp); u.reg_write(UC_ARM64_REG_X29,fp+0x50-0x0)
    u.reg_write(UC_ARM64_REG_X29,sp+0x230); S=ST+0x1000; u.mem_write(S,path+b"\0"); u.mem_write(S+0x800,exe+b"\0"); need=bool(e.get("com.apple.private.security.container-required")); plat=e.get("platform-application") is True
    u.reg_write(UC_ARM64_REG_X19,len(e.get("seatbelt-profiles",[]))); u.reg_write(UC_ARM64_REG_X20,S+0x800); u.reg_write(UC_ARM64_REG_X27,sp+0xb0); u.reg_write(UC_ARM64_REG_X0,0)   # x0 = i_can_has_debugger: no
    w=lambda a,v,n:u.mem_write(a,v.to_bytes(n,"little")); w(sp+0x84,int(plat),4); w(sp+0x74,len(exe),4); res=[]
    st=lambda a:bytes(u.mem_read(a,256)).split(b"\0")[0]
    def h(uc,a,s,d):
        r=lambda i:uc.reg_read(X[i])
        def ret(v): uc.reg_write(X[0],v); uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_LR))
        if a==0xffffff8002c2aa2c:   # container lookup: "required" flag, and the path installd registered
            uc.mem_write(r(3),bytes([need])); 
            if mapped: w(r(1),S,8); w(r(2),len(path),8)
            ret(int(mapped))
        elif a==0xffffff8002c2a930: ret(1 if e.get(st(r(2)).decode()) is True else 0)
        elif a==0xffffff8002c2bc84: ret(r(0))
        elif a==0xffffff8002c2bb3c: ret(0)
        elif a==0xffffff8002c26574: ret(0)
        elif a==0xffffff8002c2c2d4: ret(len(st(r(0))))
        elif a==0xffffff8002c2c2e0: ret(int(st(r(0))[:r(2)]!=st(r(1))[:r(2)]))
        elif a==0xffffff8002c1db08: ret(0)
        elif a==0xffffff8002c2a5f4: res.append("KILLED: "+cstr(r(23))); uc.emu_stop()
        elif a==0xffffff8002c2a184: v=int.from_bytes(uc.mem_read(sp+0x58,8),"little"); res.append("starts, sandbox: "+(st(v).decode() if v else "none")); uc.emu_stop()
        elif a>=0xffffff8002c2bb00: raise SystemExit(f"unhandled call {a:#x}")
    u.hook_add(UC_HOOK_CODE,h); u.mem_write(sp+0x20+0x230,bytes(16)); u.emu_start(0xffffff8002c29cc4,0,count=5000); return res[0]
print("control, an iOS 8 path:",run({"com.apple.private.security.container-required":True},b"/x",True,b"/private/var/mobile/Containers/Data/Application/A7D9A374-F9EF-4C04-B33C-0650AD4C9CD3"))
bad=0
for R in roots:
    print("==",R)
    for d,_,fs in sorted(os.walk("build/apps7")):
        for f in fs:
            p=os.path.join(R,os.path.relpath(os.path.join(d,f),"build/apps7")); e=plistlib.loads(subprocess.run(["ldid","-e",p],capture_output=True).stdout)
            r=[run(e,("/"+os.path.relpath(os.path.join(d,f),"build/apps7")).encode(),m) for m in(True,False)]; bad+=R.endswith("apps7") and any("KILLED" in x for x in r); print(f"{f:32} container known: {r[0]:45} not known: {r[1]}")
print("new files: ALL START" if not bad else f"{bad} still killed"); sys.exit(bool(bad))
