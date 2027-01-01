// Build the promising messages with Apple's classes and print their bytes. The identifiers are new each time.
// macOS only: it uses Apple's own frameworks, and sends nothing. See README.md.
#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <objc/message.h>
#import <dlfcn.h>
static const char*hx(NSData*d){NSMutableString*s=[NSMutableString string];const unsigned char*b=d.bytes;for(int i=0;i<d.length;i++)[s appendFormat:@"%02x",b[i]];return s.UTF8String;}
static void out(const char*n,id m){ id u=((id(*)(id,SEL))objc_msgSend)(m,sel_registerName("underlyingCodableMessage")); NSData*d=((id(*)(id,SEL))objc_msgSend)(m,sel_registerName("protobufData")); printf("%s\n  %s\n",n,hx(d));}
#define A(c) [objc_getClass(c) alloc]
#define S sel_registerName
int main(){ dlopen("/System/Library/PrivateFrameworks/MediaRemote.framework/MediaRemote",RTLD_NOW); id U=@"UID";
 @try{out("GetVolume",((id(*)(id,SEL,id))objc_msgSend)(A("MRGetVolumeMessage"),S("initWithOutputDeviceUID:"),U));}@catch(id e){NSLog(@"%@",e);}
 @try{out("GetVolumeMuted",((id(*)(id,SEL,id))objc_msgSend)(A("MRGetVolumeMutedMessage"),S("initWithOutputDeviceUID:"),U));}@catch(id e){NSLog(@"%@",e);}
 @try{out("GetCaps",((id(*)(id,SEL,id))objc_msgSend)(A("MRGetVolumeControlCapabilitiesMessage"),S("initWithOutputDeviceUID:"),U));}@catch(id e){NSLog(@"%@",e);}
 @try{out("SetListeningMode",((id(*)(id,SEL,id,id))objc_msgSend)(A("MRSetListeningModeMessage"),S("initWithListeningMode:outputDeviceUID:"),@"MODE",U));}@catch(id e){NSLog(@"%@",e);}
 @try{out("Mute",((id(*)(id,SEL,char,id,id))objc_msgSend)(A("MRMuteVolumeMessage"),S("initWithMuted:outputDeviceUID:details:"),1,U,nil));}@catch(id e){NSLog(@"%@",e);}
 for(long k=0;k<5;k++)@try{out("Adjust",((id(*)(id,SEL,long,id,id))objc_msgSend)(A("MRAdjustVolumeMessage"),S("initWithAdjustment:outputDeviceUID:details:"),k,U,nil));}@catch(id e){NSLog(@"%@",e);}
 @try{out("ConvDetect",((id(*)(id,SEL,id,char))objc_msgSend)(A("MRSetConversationDetectionEnabledMessage"),S("initWithOutputDeviceUID:enabled:"),U,1));}@catch(id e){NSLog(@"%@",e);}
 id o=[objc_getClass("_MRCommandOptionsProtobuf") new]; 
 ((void(*)(id,SEL,double))objc_msgSend)(o,S("setSleepTimerTime:"),1.0);((void(*)(id,SEL,int))objc_msgSend)(o,S("setSleepTimerStopMode:"),1); printf("sleep opts %s\n",[((id(*)(id,SEL))objc_msgSend)(o,S("data")) description].UTF8String);
 id d=[objc_getClass("_MRAVOutputDeviceDescriptorProtobuf") new]; for(NSString*k in @[@"volumeMuted",@"supportsConversationDetection",@"conversationDetectionEnabled"]){ d=[objc_getClass("_MRAVOutputDeviceDescriptorProtobuf") new]; [d setValue:@YES forKey:k]; printf("%s %s\n",k.UTF8String,[((id(*)(id,SEL))objc_msgSend)(d,S("data")) description].UTF8String);}
}
