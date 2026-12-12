import AppKit
let names = ["dolly_in":"推进","dolly_out":"拉远","orbit":"环绕","truck":"横移","pedestal":"升降","crane":"摇臂","tracking":"跟随","fpv":"俯冲","macro":"微距","rack_focus":"焦点转移","dolly_zoom":"变焦推拉","bezier":"贝塞尔曲线"]
let folder=CommandLine.arguments[1]
let rows=try String(contentsOfFile:folder+"/camera.csv",encoding:.utf8).split(whereSeparator:{$0.isNewline}).dropFirst().map{$0.split(separator:",").map(String.init)}
let n=Int(CommandLine.arguments[2])!
for (i,row) in rows.enumerated(){
 try autoreleasepool{
 let name=String(format:"%04d.png",i+1)
 let input=NSImage(contentsOfFile:folder+"/frames/"+name)!
 let w=input.size.width,h=input.size.height
 let scale=w/480
 let strip=CGFloat(2*Int(22*scale))
 let img=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:Int(w),pixelsHigh:Int(h+strip),bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
 NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:img)
 NSColor(calibratedWhite:0.055,alpha:1).setFill()
 NSRect(x:0,y:0,width:w,height:h+strip).fill()
 input.draw(in:NSRect(x:0,y:0,width:w,height:h))
 let blue=NSColor(calibratedRed:0.36,green:0.84,blue:1,alpha:1)
 func label(_ str:String,_ x:CGFloat,_ y:CGFloat,_ size:CGFloat,_ color:NSColor){
 (str as NSString).draw(at:NSPoint(x:x*scale,y:h+y*scale),withAttributes:[.foregroundColor:color,.font:NSFont.systemFont(ofSize:size*scale,weight:.semibold)])
 }
 label(String(format:"%02d",i/n+1),14,11,17,blue)
 label(names[row[1]]!,49,11,16,.white)
 label(row[1].replacingOccurrences(of:"_",with:" ").uppercased(),143,13,12,.lightGray)
 let focus=row[9]=="1" ? String(format:"%.0f mm",Double(row[10])!*1000) : "—"
 label("FOCUS  "+focus,292,14,10,blue)
 label(String(format:"%.1f mm",Double(row[8])!),401,12,13,.white)
 blue.setFill(); NSRect(x:0,y:h,width:w*CGFloat(i%n+1)/CGFloat(n),height:2*scale).fill()
 NSGraphicsContext.current=nil
 try img.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:folder+"/labels/"+name))
 }
}
