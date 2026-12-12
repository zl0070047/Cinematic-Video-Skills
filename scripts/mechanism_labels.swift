import AppKit
let dir=CommandLine.arguments[1]
let cfg=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:dir+"/cycle.json"))) as! [String:Any]
let maxTravel=(cfg["slide_limits_mm"] as! [Double])[1]
let rows=try String(contentsOfFile:dir+"/measured.csv",encoding:.utf8).split(whereSeparator:{$0.isNewline}).dropFirst().map{$0.split(separator:",").map(String.init)}
let names=["idle":"待机","extend":"伸出","hold":"保持","reset":"自动复位","settle":"归零"]
for (i,row) in rows.enumerated(){
 try autoreleasepool{
 let file=String(format:"%04d.png",i+1)
 let input=NSImage(contentsOfFile:dir+"/frames/"+file)!
 let w=input.size.width,h=input.size.height,scale=w/720
 let strip=CGFloat(2*Int(36*scale))
 let img=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:Int(w),pixelsHigh:Int(h+strip),bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
 NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:img)
 NSColor(calibratedRed:0.045,green:0.075,blue:0.12,alpha:1).setFill()
 NSRect(x:0,y:0,width:w,height:h+strip).fill()
 input.draw(in:NSRect(x:0,y:strip,width:w,height:h))
 let blue=NSColor(calibratedRed:0.38,green:0.85,blue:1,alpha:1)
 let gold=NSColor(calibratedRed:1,green:0.62,blue:0.28,alpha:1)
 func text(_ str:String,_ x:CGFloat,_ y:CGFloat,_ size:CGFloat,_ color:NSColor){
 (str as NSString).draw(at:NSPoint(x:x*scale,y:y*scale),withAttributes:[.foregroundColor:color,.font:NSFont.systemFont(ofSize:size,weight:.medium)])}
 let travel=max(0,Double(row[11])!-Double(rows[0][11])!)
 text("01.4    /    PHASE",22,45,12,.lightGray)
 text(names[row[1]] ?? row[1],22,10,23,.white)
 text("主动轴",200,44,14,gold);text(String(format:"%.1f°",Double(row[9])!),200,10,22,.white)
 text("从动轴转角",350,44,14,blue);text(String(format:"%.1f°",Double(row[8])!-Double(rows[0][8])!),350,10,22,.white)
 text("滑块行程",535,44,14,gold);text(String(format:"%.2f mm",travel),535,10,22,.white)
 gold.setFill(); NSRect(x:0,y:strip-3*scale,width:w*CGFloat(travel/maxTravel),height:3*scale).fill()
 NSGraphicsContext.current=nil
 try img.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:dir+"/labels/"+file))
 }
}
