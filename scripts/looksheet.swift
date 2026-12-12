import AppKit
let dir=CommandLine.arguments[1]
let cfg=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:dir+"/look.json"))) as! [String:Any]
let ms=cfg["materials"] as! [String],ls=cfg["lights"] as! [String]
let names=["paint":"金属车漆","piano":"钢琴黑","aluminium":"拉丝铝","chrome":"镀铬","carbon":"碳纤维纹","matte":"磨砂塑料","white":"白棚","dark":"暗棚","blue":"蓝光","rim":"轮廓光"]
let W=180+ms.count*370,H=224+ls.count*224
let img=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:W,pixelsHigh:H,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:img)
NSColor(calibratedWhite:0.075,alpha:1).setFill()
NSRect(x:0,y:0,width:W,height:H).fill()
let accent=NSColor(calibratedRed:0.96,green:0.56,blue:0.25,alpha:1)
func label(_ str:String,_ x:Int,_ y:Int,_ size:CGFloat,_ color:NSColor = .white){
(str as NSString).draw(at:NSPoint(x:x,y:H-y),withAttributes:[.foregroundColor:color,.font:NSFont.systemFont(ofSize:size,weight:.medium)])}
label("01.3    /    材质与灯光对照",32,80,42)
label("BLENDER    /    CYCLES",W-325,68,21,accent)
for (i,k) in ms.enumerated(){
label(names[k]!,158+i*370,158,28);label(k.uppercased(),308+i*370,154,17,.lightGray)}
for (j,l) in ls.enumerated(){
label(names[l]!,28,284+j*224,26);label(l.uppercased(),28,315+j*224,17,accent)
for (i,k) in ms.enumerated(){
let pic=NSImage(contentsOfFile:dir+"/"+k+"-"+l+".png")!
pic.draw(in:NSRect(x:158+i*370,y:H-386-j*224,width:352,height:198))}}
label("固定机位   /   56 mm      ·      同一把手，仅更换正面材质      ·      每行使用同一套灯光",30,H-21,18,.lightGray)
NSGraphicsContext.current=nil
try img.representation(using:.png,properties:[:])!.write(to:URL(fileURLWithPath:dir+"/matrix.png"))
