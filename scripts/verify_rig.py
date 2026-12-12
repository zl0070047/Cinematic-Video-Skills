"""Open a saved 01.4 file with Blender -b. Verify actual joint locations, then test travel stops in memory."""
import bpy as b,math,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mechanism_core import solve,require
s=b.context.scene;p=Path(b.data.filepath).parent;c=json.loads((p/'cycle.json').read_text())
root=s.objects['Command (degrees)'];pin=s.objects['Crank pin'];slide=s.objects['Carriage'];end=s.objects['Rod end']
def read():
    b.context.view_layer.update()
    v=lambda o:o.matrix_world.translation
    require((v(slide)-v(end)).length<.0001,'closure')
    require(abs((v(slide)-v(pin)).length-c['rod_mm'])<.0001,'length')
    return v(slide).x-c['rod_mm']+c['radius_mm']
for row in solve(c):
    s.frame_set(row['frame']);require(abs(read()-row['travel_mm'])<.0001,'position')
root.animation_data_clear()
for command in (-50,0,123,720):
    root['angle']=float(command);root.update_tag();v=read()
    require(-.0001<=v<=c['slide_limits_mm'][1]+.0001,'limit')
    print('COMMAND',command,'mm',v)
    if command<0:require(abs(v)<.0001,'low')
    if command==720 and c['shaft_limits_deg']==[0,360] and c['teeth']==[18,36]:require(abs(v-c['slide_limits_mm'][1])<.0001,'high')
print('REOPEN PASS')
