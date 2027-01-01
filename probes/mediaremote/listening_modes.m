// Print the names of the AirPods listening modes, from AVFoundation.
// macOS only: it uses Apple's own frameworks, and sends nothing. See README.md.
#import <Foundation/Foundation.h>
#import <dlfcn.h>
int main(){ dlopen("/System/Library/Frameworks/AVFoundation.framework/AVFoundation",RTLD_NOW); dlopen("/System/Library/PrivateFrameworks/AVFCore.framework/AVFCore",RTLD_NOW); dlopen("/System/Library/Frameworks/AVRouting.framework/AVRouting",RTLD_NOW);
 for(NSString*s in @[@"Normal",@"ActiveNoiseCancellation",@"AudioTransparency",@"Automatic",@"Adaptive"]){ NSString*n=[@"AVOutputDeviceBluetoothListeningMode" stringByAppendingString:s]; id __unsafe_unretained*p=(void*)dlsym(RTLD_DEFAULT,n.UTF8String); printf("%s = %s\n",n.UTF8String,p?[*p UTF8String]:"(none)"); } }
