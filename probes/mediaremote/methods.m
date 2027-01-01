// List the methods of the classes named as arguments.
// macOS only: it uses Apple's own frameworks, and sends nothing. See README.md.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <dlfcn.h>
int main(int c,char**v){ dlopen("/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote",RTLD_NOW);
 for(int i=1;i<c;i++){ printf("== %s : %s\n",v[i],class_getName(class_getSuperclass(objc_getClass(v[i])))); for(int k=0;k<2;k++){ Class x=objc_getClass(v[i]); if(k)x=object_getClass(x); unsigned n; Method*ms=class_copyMethodList(x,&n); for(unsigned j=0;j<n;j++) printf("  %c %s %s\n",k?'+':'-',sel_getName(method_getName(ms[j])),method_getTypeEncoding(ms[j])); } } }
