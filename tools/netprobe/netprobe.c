/* Diagnostic program for the iOS 7 port, started by launchd in two copies. Changes nothing on the phone except its own two log files.
   netprobe net    waits for a Wi-Fi address, then tries every step of a web request separately          -> /var/log/netprobe.txt
   netprobe watch  records the stacks of Safari (and the services it asks) 6, 12 and 18 s after it starts -> /var/log/safariwatch.txt */
#define main sampler_main
#include "../sampler/sampler.c"
#undef main
typedef unsigned short u16; typedef unsigned char u8;
int close(int); int dup2(int,int); long read(int,void*,ul); int kill(int,int); int fcntl(int,int,...); int* __error(void);
void*memset(void*d,int c,ul n){ volatile unsigned char*p=d; while(n--)*p++=c; return d; }
void*memcpy(void*d,const void*q,ul n){ volatile unsigned char*p=d; const unsigned char*s=q; while(n--)*p++=*s++; return d; }
int socket(int,int,int); int connect(int,const void*,u32); int getsockopt(int,int,int,void*,u32*); long send(int,const void*,ul,int); long recv(int,void*,ul,int);
struct pfd{int fd;short ev,re;}; int poll(struct pfd*,u32,int); int connectx(int,void*,u32,void*,u32,u32,u32,u32*);
struct ifa{struct ifa*next;char*name;u32 flags;u8*addr;u8*mask;u8*dst;void*data;}; int getifaddrs(struct ifa**); void freeifaddrs(struct ifa*);
struct ai{int flags,family,type,proto;u32 len;char*canon;u8*addr;struct ai*next;}; int getaddrinfo(const char*,const char*,const struct ai*,struct ai**);
int pthread_create(void**,void*,void*(*)(void*),void*); int gettimeofday(void*,void*); void*dlopen(const char*,int); void*dlsym(void*,const char*);
void*dispatch_queue_create(const char*,void*); void*tcp_connection_create(const char*,u16,void*); void tcp_connection_set_event_handler_f(void*,void*,void(*)(void*,int,void*)); void tcp_connection_start(void*); int tcp_connection_get_error(void*);
#define E (*__error())
static u32 ns,web; static volatile int stage;      /* DNS server, address of the web server (network order) */
static u32 ms(void){ int t[2]; gettimeofday(t,0); return (u32)t[0]*1000u+t[1]/1000; }
struct T{ const char*name; void(*fn)(struct T*); int limit; volatile int done; char r[400]; };
#define R(...) snprintf(t->r,sizeof t->r,__VA_ARGS__)
#define IP(a) (a)&255,(a)>>8&255,(a)>>16&255,(a)>>24
static void sa(u8*s,u32 ip,int port){ memset(s,0,16); s[0]=16; s[1]=2; s[2]=port>>8; s[3]=port; *(u32*)(s+4)=ip; }
static int ready(int s,int ev,int wait){ struct pfd p={s,ev,0}; int k=poll(&p,1,wait); return k>0?p.re:k; }
static int tcp(struct T*t,u32 ip,int port,int x){ u8 a[16]; sa(a,ip,port); int s=socket(2,1,0); if(s<0){R("socket: error %d",E);return -1;} fcntl(s,4,4); u32 cid=0;
  int k=x?connectx(s,0,0,a,16,0,0,&cid):connect(s,a,16),e=k?E:0; if(k&&e!=36){R("call failed at once: error %d",e);close(s);return -1;}
  k=ready(s,4,8000); int so=-1; u32 l=4; getsockopt(s,0xffff,0x1007,&so,&l); if(k<=0||so){R("not connected: poll %x, socket error %d",k,so);close(s);return -1;} R("connected to %d.%d.%d.%d:%d (poll %x)",IP(ip),port,k); return s; }
static void t_gw(struct T*t){ int s=tcp(t,ns,53,0); if(s>=0)close(s); }
static void t_gwx(struct T*t){ int s=tcp(t,ns,53,1); if(s>=0)close(s); }
static void t_dns(struct T*t){ static const u8 q[]="\x12\x34\1\0\0\1\0\0\0\0\0\0\3www\5apple\3com\0\0\1\0\1"; u8 a[16],b[600]; sa(a,ns,53); int s=socket(2,2,0); if(s<0||connect(s,a,16)){R("socket/connect: error %d",E);return;}
  long k=send(s,q,sizeof q-1,0); if(k<0){R("send: error %d",E);close(s);return;} int p=ready(s,1,5000); if(p<=0){R("sent %ld bytes, no reply: poll %x",k,p);close(s);return;} k=recv(s,b,sizeof b,0); close(s); if(k<12){R("recv %ld error %d",k,E);return;}
  int n=b[6]<<8|b[7],o=sizeof q-1; for(int i=0;i<n&&o+12<k;i++){ if(b[o]<0xc0)break; int ty=b[o+2]<<8|b[o+3],ln=b[o+10]<<8|b[o+11]; if(ty==1&&ln==4&&o+16<=k){ web=b[o+12]|b[o+13]<<8|b[o+14]<<16|(u32)b[o+15]<<24; break; } o+=12+ln; }
  R("reply %ld bytes, code %d, %d answers, address %d.%d.%d.%d",k,b[3]&15,n,IP(web)); }
static void t_http(struct T*t){ if(!web){R("skipped: no address");return;} int s=tcp(t,web,80,0); if(s<0)return; static const char q[]="GET /library/test/success.html HTTP/1.0\r\nHost: www.apple.com\r\n\r\n"; char b[80]; memset(b,0,80);
  long k=send(s,q,sizeof q-1,0); int p=ready(s,1,8000); long g=p>0?recv(s,b,60,0):-1; for(int i=0;i<60;i++)if(b[i]<32)b[i]=b[i]?' ':0; R("sent %ld, poll %x, got %ld: %s",k,p,g,b); close(s); }
static void t_gai(struct T*t){ struct ai h={0},*r=0; h.type=1; int k=getaddrinfo("www.apple.com","80",&h,&r),n=0; char f[80]; f[0]=0; for(struct ai*i=r;i&&n<4;i=i->next,n++){ if(i->family==2){u32 a=*(u32*)(i->addr+4); snprintf(f,80,"%d.%d.%d.%d",IP(a));} } R("result %d, %d addresses, IPv4 %s",k,n,f[0]?f:"none"); }
static volatile int ev[16],nev; static void on(void*c,int e,void*d){ if(nev<16)ev[nev++]=e; }
static void t_tc(struct T*t){ nev=0; void*c=tcp_connection_create("www.apple.com",0x5000,dispatch_queue_create("netprobe",0)); if(!c){R("create returned nothing");return;} tcp_connection_set_event_handler_f(c,0,on); tcp_connection_start(c);
  for(int i=0;i<20&&nev<2;i++)sleep(1); R("%d events: %d %d %d %d, error %d",nev,ev[0],ev[1],ev[2],ev[3],tcp_connection_get_error(c)); }
struct cferr{long domain;int error;};
static void cf(struct T*t,const char*url){ void*h=dlopen("/System/Library/Frameworks/CFNetwork.framework/CFNetwork",1),*g=dlopen("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation",1); if(!h||!g){R("libraries not loaded");return;}
#define F(l,r,n,...) r(*n)(__VA_ARGS__)=(r(*)(__VA_ARGS__))dlsym(l,#n); if(!n){R("missing " #n);return;}
  F(g,void*,CFStringCreateWithCString,void*,const char*,u32) F(g,void*,CFURLCreateWithString,void*,void*,void*) F(h,void*,CFHTTPMessageCreateRequest,void*,void*,void*,void*) F(h,void*,CFReadStreamCreateForHTTPRequest,void*,void*)
  F(g,u8,CFReadStreamOpen,void*) F(g,long,CFReadStreamRead,void*,void*,long) F(g,struct cferr,CFReadStreamGetError,void*) void**v=dlsym(h,"kCFHTTPVersion1_1"); if(!v){R("missing version");return;}
  void*m=CFHTTPMessageCreateRequest(0,CFStringCreateWithCString(0,"GET",0x600),CFURLCreateWithString(0,CFStringCreateWithCString(0,url,0x600),0),*v),*s=CFReadStreamCreateForHTTPRequest(0,m); u8 o=CFReadStreamOpen(s); char b[64]; memset(b,0,64); long k=CFReadStreamRead(s,b,60);
  struct cferr e=CFReadStreamGetError(s); for(int i=0;i<60;i++)if((u8)b[i]<32||(u8)b[i]>126)b[i]=b[i]?' ':0; R("open %d, read %ld, error domain %ld code %d: %s",o,k,e.domain,e.error,b); }
static void t_cf(struct T*t){ cf(t,"http://www.apple.com/library/test/success.html"); }
static void t_cfs(struct T*t){ cf(t,"https://www.apple.com/library/test/success.html"); }
static void t_sc(struct T*t){ void*h=dlopen("/System/Library/Frameworks/SystemConfiguration.framework/SystemConfiguration",1); if(!h){R("library not loaded");return;} F(h,void*,SCNetworkReachabilityCreateWithName,void*,const char*) F(h,u8,SCNetworkReachabilityGetFlags,void*,u32*)
  u32 f=0; u8 k=SCNetworkReachabilityGetFlags(SCNetworkReachabilityCreateWithName(0,"www.apple.com"),&f); R("result %d, flags %x",k,f); }
static struct T tests[]={{"DNS question sent directly",t_dns,12},{"TCP to the router, connect",t_gw,12},{"TCP to the router, connectx",t_gwx,12},{"HTTP by address, plain sockets",t_http,20},{"name lookup through mDNSResponder",t_gai,20},
  {"network check (SCNetworkReachability)",t_sc,20},{"tcp_connection (libsystem_network)",t_tc,25},{"HTTP through CFNetwork",t_cf,35},{"HTTPS through CFNetwork",t_cfs,35}};
static void*run(void*p){ struct T*t=p; t->fn(t); t->done=1; return 0; }
static u32 address(int log){ struct ifa*l=0; u32 r=0; if(getifaddrs(&l)){ if(log)P("getifaddrs: error %d\n",E); return 0; } for(struct ifa*i=l;i;i=i->next){ if(!i->addr)continue; if(i->addr[1]==2){ u32 a=*(u32*)(i->addr+4),m=i->mask?*(u32*)(i->mask+4):0; if(log)P("  %s flags %x IPv4 %d.%d.%d.%d mask %x\n",i->name,i->flags,IP(a),m);
      if(eq(i->name,"en0")&&(a&0xffff)!=0xfea9){ r=a; if(!ns)ns=(a&m)|0x01000000; } } else if(log&&i->addr[1]==30)P("  %s flags %x IPv6 starting %02x%02x\n",i->name,i->flags,i->addr[8],i->addr[9]); } freeifaddrs(l); return r; }
static void resolv(void){ char b[500]; int f=open("/var/run/resolv.conf",0); if(f<0){P("no resolv.conf (error %d); using the router as DNS server\n",E);return;} long k=read(f,b,499); close(f); if(k<0)k=0; b[k]=0; P("resolv.conf:\n%s\n",b); }
static int net(void){ fd=open("/var/log/netprobe.txt",0x209,0644); dup2(fd,2); P("=== netprobe start %ld\n",time(0)); for(int i=0;i<1800&&!address(0);i++)sleep(1);
  u32 z=(u32)tcp_connection_create&~1; *(volatile u8*)(z-0x3823e620+0x3A15B088)=1; { volatile u32*q=(u32*)(z-0x3823e620+0x3A15AF90); q[0]=7; q[1]=0; }      /* iOS 7.1.2 (11D257, armv7s cache): connection log to stderr, level 7 */
  int p[1024],n=proc_listallpids(p,sizeof p); for(int i=0;i<n&&i<1024;i++){ char m[64]; m[0]=0; proc_name(p[i],m,64); if(p[i]>0&&eq(m,"mDNSResponder")){ kill(p[i],30); P("mDNSResponder %d: detailed log on\n",p[i]); } }
  for(int r=0;r<2;r++){ sleep(r?60:5); P("=== round %d at %ld\n",r,time(0)); address(1); resolv(); for(u32 i=0;i<sizeof tests/sizeof*tests;i++){ struct T c=tests[i]; static struct T k[32]; struct T*t=&k[stage++&31]; *t=c; void*th; u32 a=ms(); P("--- %s\n",t->name); fsync(fd);
      if(pthread_create(&th,0,run,t)){P("no thread\n");continue;} while(!t->done&&ms()-a<(u32)t->limit*1000)poll(0,0,20); if(t->done)P("RESULT %s: %s [%u ms]\n",t->name,t->r,ms()-a); else { P("RESULT %s: NO ANSWER after %d s\n",t->name,t->limit); sample(getpid(),"netprobe",1); } fsync(fd); } }
  for(int i=0;i<n&&i<1024;i++){ char m[64]; m[0]=0; proc_name(p[i],m,64); if(p[i]>0&&eq(m,"mDNSResponder")){ kill(p[i],29); kill(p[i],30); } } P("=== done\n"); fsync(fd); sync(); return 0; }
static int watch(void){ fd=open("/var/log/safariwatch.txt",0x209,0644); P("=== watch start %ld\n",time(0)); int cur=0,age=0,shots=0; static const char*const with[]={"MobileSafari","mDNSResponder","networkd","configd","securityd","backboardd","itunesstored","profiled"};
  while(shots<12){ sleep(1); static int p[1024]; int n=proc_listallpids(p,sizeof p),s=0; for(int i=0;i<n&&i<1024;i++){ char m[64]; m[0]=0; if(p[i]>0)proc_name(p[i],m,64); if(eq(m,"MobileSafari"))s=p[i]; } if(s!=cur){ cur=s; age=0; P("Safari is now process %d at %ld\n",s,time(0)); fsync(fd); } if(!s)continue; age++;
    if(age==6||age==12||age==18){ shots++; P("=== round %d at +%d s, %d processes\n",shots,age,n); for(int i=0;i<n&&i<1024;i++){ char m[64]; m[0]=0; if(p[i]<=0)continue; proc_name(p[i],m,64); for(u32 k=0;k<sizeof with/sizeof*with;k++)if(eq(m,with[k])&&(k==0||age==12)){ sample(p[i],m,k==0); } } fsync(fd); sync(); } }
  P("=== done\n"); fsync(fd); sync(); return 0; }
int main(int c,char**v){ return c>1&&eq(v[1],"watch")?watch():net(); }
