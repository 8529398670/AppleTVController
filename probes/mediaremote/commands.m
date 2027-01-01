// List the playback commands with the framework's own numbers, which are not always the ones sent.
// macOS only: it uses Apple's own frameworks, and sends nothing. See README.md.
#import <Foundation/Foundation.h>
#import <dlfcn.h>
int main(){ @autoreleasepool {
 void*h=dlopen("/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote",RTLD_NOW); if(!h){puts(dlerror());return 1;}
 CFStringRef(*cd)(int)=dlsym(h,"MRMediaRemoteCopyCommandDescription"); if(!cd){puts("not found");return 1;}
 for(int i=0;i<200;i++){ NSString*s=(__bridge_transfer NSString*)cd(i); if(s.length&&![s hasPrefix:@"<Unrecognized"]) printf("CMD %d %s\n",i,s.UTF8String); }
}}
