// Replacement body for ioctl() in iOS 7's libsystem_kernel: translates iOS 7's Wi-Fi requests for the iOS 8.4.1 driver family.
// Everything that is not a Wi-Fi request goes straight to the system call. Compiled into the shared cache by tools/patch_cache7_a8.py (no relocations allowed).
typedef unsigned int u32; typedef unsigned short u16; typedef unsigned char u8;
#define SET7 0x802069c8u            // iOS 7: 32-byte request {name[16], type, value, length, data}
#define GET7 0xc02069c9u
#define SET8 0x802469c8u            // iOS 8, 32-bit caller: the same with a 64-bit data pointer
#define GET8 0xc02469c9u
struct req { u32 name[4], type, value, len, data, data_hi; };
__attribute__((naked,noinline)) static int raw(int fd,u32 cmd,void *p) { __asm__("push {r7,lr}\n nop.w\n bkpt #10\n pop {r7,pc}"); }   // the patcher turns the nop+bkpt into a call to the system call stub ___ioctl
__attribute__((always_inline)) static inline void copy(void *d,const void *s,u32 words) { volatile u32 *a=d; const volatile u32 *b=s; while(words--) *a++=*b++; }

// SCAN_REQ (10): the list of up to 16 networks at 0x654 grew from 0x34 to 0x38 bytes per entry (new last field)
__attribute__((noinline)) static int scan(int fd,u32 cmd,struct req *r) {
    u32 b[0x9d4/4]; const u32 *s=(const u32 *)r->data; copy(b,s,0x654/4);
    for(u32 i=0;i<16;i++) { copy((u8 *)b+0x654+i*0x38,(const u8 *)s+0x654+i*0x34,0x34/4); *(volatile u32 *)((u8 *)b+0x654+i*0x38+0x34)=0; }
    r->data=(u32)b; r->len=sizeof b; return raw(fd,cmd,r);
}
// CURRENT_NETWORK (103): same 0x8c bytes, then the pointer to the information elements, which is 64-bit and aligned to 8 in the driver
__attribute__((noinline)) static int network(int fd,u32 cmd,struct req *r) {
    u32 b[0x98/4]; u32 *u=(u32 *)r->data; copy(b,u,0x8c/4); b[0x8c/4]=0; b[0x90/4]=u[0x8c/4]; b[0x94/4]=0;
    r->data=(u32)b; r->len=sizeof b; int e=raw(fd,cmd,r); if(!e) copy(u,b,0x8c/4); r->len=0x90; return e;
}
int wlan_ioctl(int fd,u32 cmd,u32 *u) {
    if((cmd!=SET7&&cmd!=GET7)||!u) return raw(fd,cmd,u);
    struct req r; copy(&r,u,8); r.data_hi=0; cmd=cmd==SET7?SET8:GET8; u32 t=r.type,n=r.len; int e;
    if((t==191&&n==0x514)||(t==203&&n==0xd8)||(t==204&&n==0x10)) r.type=t+6;   // same requests, renumbered in iOS 8
    if(t==10&&n==0x994&&r.data&&cmd==SET8) e=scan(fd,cmd,&r);
    else if(t==103&&n==0x90&&r.data&&cmd==GET8) e=network(fd,cmd,&r);
    else e=raw(fd,cmd,&r);
    if(!e&&cmd==GET8) { u[5]=r.value; u[6]=r.len; }
    return e;
}
