#import <Foundation/Foundation.h>
#import <CoreText/CoreText.h>
#import <ImageIO/ImageIO.h>

int main(int argc, const char **argv) { @autoreleasepool {
    if (argc != 4) return 2;
    NSString *fontPath = @(argv[1]);
    NSString *wordPath = @(argv[2]);
    NSString *outPath = @(argv[3]);
    NSArray *words = [NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:wordPath] options:0 error:nil];
    CGDataProviderRef fp = CGDataProviderCreateWithFilename(fontPath.UTF8String);
    CGFontRef gf = CGFontCreateWithDataProvider(fp);
    CTFontRef font = CTFontCreateWithGraphicsFont(gf, 32, NULL, NULL);
    NSDictionary *attrs = @{(id)kCTFontAttributeName:(__bridge id)font,
        (id)kCTForegroundColorAttributeName:(__bridge id)CGColorGetConstantColor(kCGColorWhite)};
    NSMutableDictionary *buckets = [NSMutableDictionary dictionary];
    NSMutableDictionary *result = [NSMutableDictionary dictionary];
    int code = 0xF0000;
    for (NSString *word in words) {
        NSAttributedString *s = [[NSAttributedString alloc] initWithString:word attributes:attrs];
        CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)s);
        CGRect b = CTLineGetBoundsWithOptions(line, kCTLineBoundsUseGlyphPathBounds);
        int width = 32;
        while(width < ceil(b.size.width + fabs(b.origin.x) + 4)) width *= 2;
        NSNumber *key = @(width);
        if (!buckets[key]) buckets[key] = [NSMutableArray array];
        [buckets[key] addObject:@{ @"word":word, @"code":@(code++), @"left":@(b.origin.x), @"bounds":NSStringFromRect(NSRectFromCGRect(b)) }];
        CFRelease(line);
    }
    NSMutableArray *atlases = [NSMutableArray array];
    NSArray *widths = [[buckets allKeys] sortedArrayUsingSelector:@selector(compare:)];
    int atlasNumber=0;
    for (NSNumber *kw in widths) {
        NSArray *all = buckets[kw];
        int cw=kw.intValue, ch=52, cols=MIN(16,2048/cw), maxItems=cols*32;
        for (int start=0; start<all.count; start+=maxItems) {
            int count=MIN(maxItems,(int)all.count-start), rows=(count+cols-1)/cols;
            int w=cw*cols,h=ch*rows;
            CGColorSpaceRef cs=CGColorSpaceCreateDeviceRGB();
            CGContextRef ctx=CGBitmapContextCreate(NULL,w,h,8,w*4,cs,kCGImageAlphaPremultipliedLast);
            CGContextSetShouldAntialias(ctx,true);
            CGContextSetAllowsFontSmoothing(ctx,false);
            NSMutableArray *chars=[NSMutableArray array];
            for(int row=0;row<rows;row++) {
                NSMutableString *rowChars=[NSMutableString string];
                for(int col=0;col<cols;col++) {
                    int i=row*cols+col;
                    if(i>=count) { unichar zero=0; [rowChars appendString:[NSString stringWithCharacters:&zero length:1]]; continue; }
                    NSDictionary *entry=all[start+i]; NSString *word=entry[@"word"];
                    UTF32Char cp=[entry[@"code"] unsignedIntValue];
                    NSString *character=[[NSString alloc] initWithBytes:&cp length:4 encoding:NSUTF32LittleEndianStringEncoding];
                    [rowChars appendString:character]; result[word]=character;
                    NSAttributedString *s=[[NSAttributedString alloc] initWithString:word attributes:attrs];
                    CTLineRef line=CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)s);
                    CGFloat x=col*cw+2-MIN(0,[entry[@"left"] doubleValue]);
                    CGFloat y=h-(row+1)*ch+15;
                    CGContextSetTextPosition(ctx,x,y); CTLineDraw(line,ctx); CFRelease(line);
                }
                [chars addObject:rowChars];
            }
            NSString *name=[NSString stringWithFormat:@"words-%03d.png",atlasNumber++];
            NSURL *url=[NSURL fileURLWithPath:[outPath stringByAppendingPathComponent:name]];
            CGImageRef img=CGBitmapContextCreateImage(ctx);
            CGImageDestinationRef dst=CGImageDestinationCreateWithURL((__bridge CFURLRef)url,CFSTR("public.png"),1,NULL);
            CGImageDestinationAddImage(dst,img,NULL); CGImageDestinationFinalize(dst);
            [atlases addObject:@{@"file":name,@"chars":chars,@"height":@13,@"ascent":@10}];
            CFRelease(dst);CGImageRelease(img);CGContextRelease(ctx);CGColorSpaceRelease(cs);
        }
    }
    NSDictionary *out=@{@"map":result,@"atlases":atlases};
    [[NSJSONSerialization dataWithJSONObject:out options:NSJSONWritingPrettyPrinted error:nil] writeToFile:[outPath stringByAppendingPathComponent:@"mapping.json"] atomically:YES];
    printf("Rendered %lu words in %lu atlases\n",words.count,atlases.count);
    CFRelease(font);CGFontRelease(gf);CGDataProviderRelease(fp);
    return 0;
} }
