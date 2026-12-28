"""Ask a USB iPhone in normal mode for its version through macOS's usbmuxd. Prints no identifiers."""
import socket,struct,plistlib
def mux(s,d):
    b=plistlib.dumps(d); s.sendall(struct.pack("<4I",16+len(b),1,8,1)+b); h=rx(s,16); return plistlib.loads(rx(s,struct.unpack("<I",h[:4])[0]-16))
def rx(s,n):
    b=b""
    while len(b)<n:
        c=s.recv(n-len(b))
        if not c: raise EOFError("connection closed")
        b+=c
    return b
def new(): s=socket.socket(socket.AF_UNIX); s.settimeout(8); s.connect("/var/run/usbmuxd"); return s
base=dict(ClientVersionString="p",ProgName="p",kLibUSBMuxVersion=3)
devs=[d for d in mux(new(),dict(base,MessageType="ListDevices"))["DeviceList"] if d["Properties"].get("ConnectionType")=="USB"]
print("USB devices:",len(devs))
for d in devs:
    s=new(); r=mux(s,dict(base,MessageType="Connect",DeviceID=d["DeviceID"],PortNumber=socket.htons(62078))); print("connect:",r.get("Number"))
    for k in("ProductVersion","BuildVersion","ProductType","HardwareModel","ActivationState"):
        b=plistlib.dumps(dict(Label="p",Request="GetValue",Key=k)); s.sendall(struct.pack(">I",len(b))+b); a=plistlib.loads(rx(s,struct.unpack(">I",rx(s,4))[0])); print(" ",k,"=",a.get("Value",a.get("Error")))
