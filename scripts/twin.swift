import AppKit
let out=CommandLine.arguments[1],src=CommandLine.arguments[2]
func load(_ file:String)throws->Any {try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:file)))}
let all=try load(out+"/projection.json") as! [String:Any]
let plan=try load(out+"/plan.json") as! [[String:Any]]
let options=try load(out+"/twin.json") as! [String:Any]
let alpha=options["xray_alpha"] as! Double
let band=options["scan_width"] as! Double
let W:CGFloat=720,H:CGFloat=404
func color(_ hex:Int,_ a:Double=1)->NSColor {
 NSColor(srgbRed:Double((hex>>16)&255)/255,green:Double((hex>>8)&255)/255,blue:Double(hex&255)/255,alpha:a)
}
func p(_ v:[Double])->NSPoint{NSPoint(x:v[0],y:v[1])}
func line(_ pts:[NSPoint],_ c:NSColor,_ lw:CGFloat=1,_ close:Bool=false,_ fill:NSColor?=nil){
 let path=NSBezierPath();path.move(to:pts[0])
 for v in pts.dropFirst(){path.line(to:v)}
 if close{path.close()}
 if let f=fill{f.setFill();path.fill()}
 c.setStroke();path.lineWidth=lw;path.lineJoinStyle = .round;path.stroke()
}
func box(_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ h:CGFloat,_ c:NSColor){c.setFill();NSRect(x:x,y:y,width:w,height:h).fill()}
func text(_ t:String,_ x:CGFloat,_ y:CGFloat,_ size:CGFloat,_ c:NSColor,_ mono:Bool=false){
 let font=mono ? NSFont.monospacedSystemFont(ofSize:size,weight:.medium) : NSFont.systemFont(ofSize:size,weight:.semibold)
 (t as NSString).draw(at:NSPoint(x:x,y:y),withAttributes:[.foregroundColor:c,.font:font])
}
let cyan=color(0x78e6ff),gold=color(0xffbb58)
let ids=["drive","gear","link","slide"]
let labels=["主动齿轮","从动齿轮","连杆中心距","滑块行程"]
let spots=[NSPoint(x:17,y:338),NSPoint(x:551,y:338),NSPoint(x:17,y:17),NSPoint(x:551,y:17)]
let chosen=Set(CommandLine.arguments.dropFirst(3).compactMap{Int($0)})
for (j,row) in plan.enumerated(){
 if !chosen.isEmpty && !chosen.contains(j+1){continue}
 try autoreleasepool{
 let phase=row["phase"] as! String, f=row["source"] as! Int, t=row["u"] as! Double
 let input=src+String(format:"/frames/%04d.png",f),output=out+String(format:"/frames/%04d.png",j+1)
 if phase=="real" || (phase=="scan" && t==0) || (phase=="restore" && t==1){
    try FileManager.default.copyItem(atPath:input,toPath:output);return
 }
 let key=String(f),frame=all[all[key] as? String ?? key] as! [String:Any]
 let arr=frame["shapes"] as! [[String:Any]],anchors=frame["anchors"] as! [[Double]]
 let active=ids.contains(phase)
 let scan=phase=="scan" || phase=="restore"
 let xr=phase=="xray" ? t : (active || phase=="restore" ? 1.0 : 0.0)
 let img=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:1440,pixelsHigh:808,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
 NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:img)
 let ctx=NSGraphicsContext.current!.cgContext
 ctx.scaleBy(x:2,y:2)
 let x=(phase=="restore" ? 1-t : t)*W
 if scan{NSImage(contentsOfFile:input)!.draw(in:NSRect(x:0,y:0,width:W,height:H))}
 ctx.saveGState()
 if scan{ctx.clip(to:CGRect(x:0,y:0,width:x,height:H))}
 box(0,0,W,H,color(0x041225))
 for k in 0..<37{
    let c=color(0x4085bf,k%5==0 ? 0.23:0.09)
    box(CGFloat(k*20),0,0.55,H,c);box(0,CGFloat(k*20),W,0.55,c)
 }
 for a in arr {
    let name=a["name"] as! String,group=a["group"] as! String
    let hi=phase==group,base=group=="base"
    let pts=(a["xy"] as! [[Double]]).map(p),n=pts.count/2
    let front=Array(pts.prefix(n)),back=Array(pts.suffix(n))
    let amount=base ? 0.19 : (hi ? 0.85 : (0.93*(1-xr)+alpha*xr))
    let ink=hi ? 0xffab3d : (base ? 0x306799 : 0x38bfff)
    let fill=hi ? 0xa8490d : (base ? 0x081a33 : 0x0b3c6f)
    let edge=hi ? gold : color(ink,base ? 0.6 : (active ? 0.75 : 0.98))
    line(back,color(ink,0.24+xr*0.22),0.52,true)
    let strideBy=n<10 ? 1 : (n>160 ? 9 : 6)
    for k in stride(from:0,to:n,by:strideBy){line([front[k],back[k]],color(ink,0.48),0.52)}
    if hi || name.hasPrefix("Gear"){line(front,color(ink,0.13),3.0,true)}
    line(front,edge,hi ? 1.12 : 0.72,true,color(fill,amount))
 }
 ctx.restoreGState()
 if scan && x>0 && x<W {
    let r=band*W
    for i in 0..<Int(r*2){
        let u=CGFloat(i)/r-1
        box(x+CGFloat(i)-r,0,1,H,color(0x25dfff,0.6*exp(-5*abs(u))))
    }
    box(x-0.9,0,1.8,H,color(0xeaffff))
 }
 if active {
   let i=ids.firstIndex(of:phase)!,a=p(anchors[i==3 ? 7:i]),o=spots[i],left=i%2==0
   let note=row["note"] as! String
   if i==2 || i==3 {
      let a0=p(anchors[i==2 ? 4:6]),b0=p(anchors[i==2 ? 5:7])
      let dy:CGFloat=i==2 ? 49 : -24
      let aa=NSPoint(x:a0.x,y:a0.y+dy),bb=NSPoint(x:b0.x,y:b0.y+dy)
      line([a0,aa,bb,b0],color(0x021121),2.6)
      line([a0,aa,bb,b0],gold,0.95)
      for v in [aa,bb]{line([NSPoint(x:v.x-3,y:v.y-5),NSPoint(x:v.x+3,y:v.y+5)],gold,1.5)}
      if i==2 {
         let tx=(aa.x+bb.x)/2-39,ty=(aa.y+bb.y)/2-10
         box(tx,ty,78,21,color(0x021122))
         text(note,tx+7,ty+3,12,gold,true)
      }
   }
   let start=NSPoint(x:o.x+(left ? 152:0),y:o.y+24)
   let knee=NSPoint(x:a.x+(left ? -26:26),y:start.y)
   line([start,knee,a],color(0x041225),3);line([start,knee,a],gold,1)
   let dot=NSBezierPath(ovalIn:NSRect(x:a.x-4,y:a.y-4,width:8,height:8));gold.setFill();dot.fill()
   box(o.x,o.y,152,49,color(0x07121e,0.97));box(o.x,o.y,2,49,gold)
   text(labels[i],o.x+10,o.y+26,13,gold)
   text(i==2 ? "L   /   FIXED" : note,o.x+10,o.y+6,13,.white,true)
   let rx:CGFloat=left ? 530 : 22
   box(rx-5,338,158,49,color(0x041225,0.96))
   text("01.5   /   KINEMATICS",rx,366,11,cyan,true)
   text(row["travel"] as! String,rx,344,14,.white,true)
 }
 NSGraphicsContext.current=nil
 let dst=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:720,pixelsHigh:404,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
 NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:dst)
 let dc=NSGraphicsContext.current!.cgContext
 dc.interpolationQuality = .high
 dc.draw(img.cgImage!,in:CGRect(x:0,y:0,width:720,height:404))
 NSGraphicsContext.current=nil
 try dst.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:output))
 }
}
