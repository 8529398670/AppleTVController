#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <dlfcn.h>
#import <mach/mach.h>
// stdin: dyld_info disassembly. Adds the constant a rip-relative leaq or movq points at.
static BOOL rd(uintptr_t a, void*o, size_t n){ vm_size_t g=0; return vm_read_overwrite(mach_task_self(),a,n,(vm_address_t)o,&g)==0&&g==n; }
int main(int c,char**v){ dlopen(v[1],RTLD_NOW); Class k=objc_getClass(v[2]); intptr_t slide=(intptr_t)class_getMethodImplementation(k,sel_registerName(v[3]))-(intptr_t)strtoull(v[4],0,16);
 uintptr_t cs=(uintptr_t)object_getClass(@"x"); char b[4096];
 while(fgets(b,sizeof b,stdin)){ b[strcspn(b,"\n")]=0; unsigned long long ip; char op[32]; char*r=strstr(b,"(%rip)");
  if(r&&sscanf(b,"0x%llX %31s",&ip,op)==2&&(strstr(op,"lea")||strstr(op,"mov"))&&!strstr(b,"string literal")){ char*p=r; while(p>b&&*(p-1)!=' '&&*(p-1)!='\t')p--; long long d=strtoll(p,0,16);
   for(int len=7;len<=8;len++){ uintptr_t t=ip+len+d+slide,x=0; if(strstr(op,"mov")) { uintptr_t q=0; if(!rd(t,&q,8))continue; if(rd(q,&x,8)&&x==cs){printf("%s   ## @\"%s\"\n",b,[(__bridge id)(void*)q UTF8String]);goto next;} char s[100]={0}; if(rd(q,s,90)&&strlen(s)>2&&strspn(s,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:_.")==strlen(s)){printf("%s   ## sel %s\n",b,s);goto next;} }
    else if(rd(t,&x,8)&&x==cs){printf("%s   ## @\"%s\"\n",b,[(__bridge id)(void*)t UTF8String]);goto next;} } }
  printf("%s\n",b); next:; } }
