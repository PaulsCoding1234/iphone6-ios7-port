#!/usr/bin/env python3
"""resign_container_apps.py IOS7_ROOT OUT : re-signs the iOS 7 programs that demand an app container.
The 8.4.1 kernel kills them: their container path (/private/var/mobile/Applications/UUID) is shorter than any iOS 8 one.
Same idea as Skeuse's step [4k], plus platform-application, because this kernel only honours no-container for platform apps."""
import os,plistlib,re,shutil,subprocess,sys
R,O=sys.argv[1:3]; K="com.apple.private.security."; A="Applications/"
FILES=[A+f"{x}.app/{x}" for x in("Calculator","DDActionsService","MobileMail","MobileSafari","StoreKitUIService","Weather","Web","WebContentAnalysisUI","WebViewService")]+[A+"MobileSafari.app/safarifetcherd",A+"MobileSafari.app/webbookmarksd",
 "System/Library/PrivateFrameworks/WebUI.framework/XPCServices/com.apple.Safari.SocialHelper.xpc/com.apple.Safari.SocialHelper"]
ents=lambda p:plistlib.loads(subprocess.run(["ldid","-e",p],check=True,capture_output=True).stdout)
def ident(p): return re.search(r"^Identifier=(.*)$",subprocess.run(["codesign","-dv",p],capture_output=True,text=True).stderr,re.M)[1]
shutil.rmtree(O,ignore_errors=True)
for f in FILES:
    s,d=os.path.join(R,f),os.path.join(O,f); os.makedirs(os.path.dirname(d),exist_ok=True); shutil.copyfile(s,d); os.chmod(d,0o755)
    e=ents(s); assert e.pop(K+"container-required") in(True,"com.apple.mobilesafari"); e[K+"no-container"]=True; e["platform-application"]=True
    x=d+".ent"; plistlib.dump(e,open(x,"wb")); subprocess.run(["ldid","-Hsha1","-S"+x,"-I"+ident(s),d],check=True); os.remove(x)
    assert ents(d)==e and ident(d)==ident(s),f
    print("ok",ident(d),os.path.getsize(d))
print(len(FILES),"programs re-signed")
