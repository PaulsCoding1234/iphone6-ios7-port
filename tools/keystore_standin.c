/* GPL-2.0-or-later. Answers follow Skeuse tools/ondevice/ios7/skeuse_akoff.c (KiwiOnGit). Position-independent, no calls, no data.
 * Stands in for the kernel's AppleKeyStore, which blocks for ever because no Secure Enclave firmware is loaded.
 * Same arguments as IOConnectCallMethod. NOT encryption: "wrapped" keys are the plain key plus an 8-byte tag. */
typedef unsigned int u32; typedef unsigned long long u64; typedef unsigned char u8;
#define UNSUPPORTED 0xe00002c7u
#define BADARG 0xe00002c2u
#define NOSPACE 0xe00002beu
#define T0 0x37534f69u   /* "iOS7" */
#define T1 0x3159454bu   /* "KEY1" */
static inline __attribute__((always_inline)) u8 tag(u32 i){ return (u8)((i<4?T0:T1)>>(8*(i&3))); }
u32 standin(u32 conn,u32 sel,const u64*in,u32 inc,const u8*is,u32 isz,u64*out,u32*outc,u8*os,u32*osz){
  u32 room=outc?*outc:0; (void)conn;
  if(sel==10||sel==11){                                    /* wrap / unwrap a key: scalars {bag, class} */
    if(!is||!os||!osz) return BADARG;
    u32 n;
    if(sel==10) n=isz+8; else { if(isz<8) return BADARG; n=isz-8; u32 bad=0; for(u32 i=0;i<8;i++) bad|=is[n+i]^tag(i); if(bad) return BADARG; }
    if(*osz<n){ *osz=n; return NOSPACE; }
    u32 k=sel==10?isz:n; for(volatile u32 i=0;i<k;i++) os[i]=is[i];
    if(sel==10) for(u32 i=0;i<8;i++) os[k+i]=tag(i);
    *osz=n; if(outc){ u32 w=0; if(sel==10&&out&&room>=1&&in&&inc>=2){ out[0]=in[1]; w=1; } *outc=w; }
    return 0; }
  if(osz) *osz=0;
  if(sel==17||sel==35){ if(outc){ *outc=0; if(out&&room>=1){ out[0]=3; *outc=1; } } return 0; }   /* lock state 3: no passcode set */
  if(outc) *outc=0;
  return sel==0?0:UNSUPPORTED; }
