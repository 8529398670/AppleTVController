// Print the HEX lines of a capture with Apple's own field names, including those pyatv skips.
// macOS only: it uses Apple's own frameworks, and sends nothing. See README.md.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <objc/message.h>
#import <dlfcn.h>
int main(int c,char**v){ @autoreleasepool{ dlopen("/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote",RTLD_NOW);
 char*l=0;size_t z=0; while(getline(&l,&z,stdin)>0){ if(strncmp(l,"HEX ",4))continue; NSMutableData*d=[NSMutableData data]; for(char*p=l+4;p[0]>' '&&p[1]>' ';p+=2){unsigned x;sscanf(p,"%2x",&x);unsigned char b=x;[d appendBytes:&b length:1];}
 id m=((id(*)(id,SEL,id))objc_msgSend)([objc_getClass("_MRMediaRemoteMessageProtobuf") alloc],sel_registerName("initWithData:"),d);
 printf("##### %s\n",[[((id(*)(id,SEL))objc_msgSend)(m,sel_registerName("dictionaryRepresentation")) description] UTF8String]); }}}
