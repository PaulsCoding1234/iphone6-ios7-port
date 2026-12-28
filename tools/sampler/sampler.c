/* Diagnostic daemon for the iOS 7 port: writes the stacks of all threads to /var/log/sampler.txt. Reads only; changes no process. */
typedef unsigned int u32; typedef unsigned long ul;
int open(const char*,int,...); long write(int,const void*,ul); int fsync(int); void sync(void); unsigned sleep(unsigned); int getpid(void);
int snprintf(char*,ul,const char*,...); long time(long*);
int proc_listallpids(void*,int); int proc_name(int,void*,u32);
extern u32 mach_task_self_; int task_for_pid(u32,int,u32*); int task_threads(u32,u32**,u32*); int thread_get_state(u32,int,u32*,u32*); int task_info(u32,int,void*,u32*);
int vm_read_overwrite(u32,u32,u32,u32,u32*); int vm_deallocate(u32,u32,u32); int mach_port_deallocate(u32,u32); int thread_info(u32,int,void*,u32*);
static int eq(const char*a,const char*b){ while(*a&&*a==*b)a++,b++; return *a==*b; }
static int fd; static char ln[600];
#define P(...) do{ int n_=snprintf(ln,sizeof ln,__VA_ARGS__); if(n_>(int)sizeof ln-1)n_=sizeof ln-1; write(fd,ln,n_); }while(0)
static int rd(u32 t,u32 a,void*b,u32 n){ u32 got=0; return a>=0x1000 && !vm_read_overwrite(t,a,n,(u32)b,&got) && got==n; }
static void images(u32 t){ u32 d[5]={0},c=5; if(task_info(t,17,d,&c)){P(" no dyld info\n");return;}          /* TASK_DYLD_INFO: u64 addr */
  u32 h[3]; if(!rd(t,d[0],h,12)){P(" dyld info unreadable at %x\n",d[0]);return;}
  P(" images %u\n",h[1]); for(u32 i=0;i<h[1]&&i<600;i++){ u32 e[3]; if(!rd(t,h[2]+12*i,e,12))break; if(e[0]>=0x2c000000&&e[0]<0x40000000&&i>3)continue; char s[128]; s[0]=0; for(int k=0;k<127;k+=16){ if(!rd(t,e[1]+k,s+k,k==112?15:16)){s[k]=0;break;} s[k+15+(k!=112)]=0; } s[127]=0; P("  image %x %s\n",e[0],s); } }
static void sample(int pid,const char*name,int im){ u32 t=0; int k=task_for_pid(mach_task_self_,pid,&t); P("PROCESS %d %s kr %x\n",pid,name,k); if(k)return; if(im)images(t);
  u32*th,n=0; if(!task_threads(t,&th,&n)){ for(u32 i=0;i<n;i++){ u32 r[17]={0},c=17,b[10]={0},bc=10; k=thread_get_state(th[i],1,r,&c); thread_info(th[i],3,b,&bc);
      P(" thread %u kr %x state %u suspend %u cpu %u.%06us pc %x lr %x sp %x r7 %x r12 %x r0-6 %x %x %x %x %x %x %x cpsr %x\n  stack %x %x",i,k,b[6],b[8],b[0],b[1],r[15],r[14],r[13],r[7],r[12],r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[16],r[15],r[14]);
      u32 f=r[7],v[2]; for(int j=0;!k&&j<24&&f&&!(f&3)&&rd(t,f,v,8);j++){ P(" %x",v[1]); if(v[0]<=f)break; f=v[0]; } P("\n"); mach_port_deallocate(mach_task_self_,th[i]); }
    vm_deallocate(mach_task_self_,(u32)th,n*4); } mach_port_deallocate(mach_task_self_,t); }
int main(void){ static const int at[]={15,30,60,100,170}; fd=open("/var/log/sampler.txt",0x209,0644); long t0=time(0); int up=0; P("=== sampler start %ld pid %d\n",t0,getpid()); fsync(fd);
  for(u32 r=0;r<5;r++){ for(;up<at[r];up++) sleep(1);
    static int p[1024]; int n=proc_listallpids(p,sizeof p); P("=== round %u at +%d s, %d processes\n",r,at[r],n);
    for(int i=0;i<n&&i<1024;i++){ char nm[64]; nm[0]=0; proc_name(p[i],nm,sizeof nm); if(p[i]<=0||p[i]==getpid())continue; int k=eq(nm,"backboardd")||eq(nm,"SpringBoard"); if(k||r==1)sample(p[i],nm,k); }
    fsync(fd); sync(); }
  P("=== done\n"); fsync(fd); sync(); for(;;)sleep(3600); }
