// List Apple's MRP message types, commands and the fields of each message.
// macOS only: it uses Apple's own frameworks, and sends nothing. See README.md.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <objc/message.h>
#import <dlfcn.h>
int main(){ @autoreleasepool {
 dlopen("/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote",RTLD_NOW);
 unsigned n=0; Class*cs=objc_copyClassList(&n);
 for(unsigned i=0;i<n;i++){ const char*nm=class_getName(cs[i]); const char*im=class_getImageName(cs[i]); if(!im||!strstr(im,"MediaRemote.framework"))continue;
  Class s=class_getSuperclass(cs[i]); BOOL msg=NO; while(s){ if(!strcmp(class_getName(s),"MRProtocolMessage"))msg=YES; s=class_getSuperclass(s);}
  if(msg){ unsigned long t=999; @try{ id o=class_createInstance(cs[i],0); t=((unsigned long(*)(id,SEL))objc_msgSend)(o,sel_registerName("type")); CFBridgingRetain(o);}@catch(id e){} printf("MSG %lu %s\n",t,nm);}
  BOOL ty=class_getInstanceMethod(cs[i],sel_registerName("typeAsString:"))!=0, cm=class_getInstanceMethod(cs[i],sel_registerName("commandAsString:"))!=0;
  if(ty||cm) printf("HAS %s type=%d command=%d\n",nm,ty,cm);
  if(cm||(ty&&strstr(nm,"ProtocolMessage"))){ SEL q=sel_registerName(cm?"commandAsString:":"typeAsString:"); id o=[cs[i] new]; for(int k=0;k<260;k++){ NSString*x=((NSString*(*)(id,SEL,int))objc_msgSend)(o,q,k); if(x&&![x hasPrefix:@"(unknown"]) printf("ENUM %s %d %s\n",nm,k,x.UTF8String);} }
  if(strstr(nm,"Protobuf")){ printf("CLASS %s:",nm); unsigned m=0; objc_property_t*ps=class_copyPropertyList(cs[i],&m);
   for(unsigned j=0;j<m;j++){ const char*p=property_getName(ps[j]); if(!strncmp(p,"has",3)||!strcmp(p,"superclass")||strstr(p,"escription")&&!strncmp(p,"d",1))continue; char*t=property_copyAttributeValue(ps[j],"T"); printf(" %s<%s>",p,t);} puts(""); }
 }}}
