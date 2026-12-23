"""Read cameras from each editor. No scene edits, no file writes."""
import math


def blender(camera_names, points_m):
    """Call inside Blender. Return rig, anchors and transfer parameters for the active frame."""
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    s=bpy.context.scene
    r=s.render
    if (r.pixel_aspect_x!=r.pixel_aspect_y or r.use_border or r.resolution_percentage!=100
            or abs(s.unit_settings.scale_length-1)>1e-6):
        raise ValueError('Expected square pixels, full gate, 100% and metre scale')
    w,h=r.resolution_x,r.resolution_y
    rig={};anchors={};settings={}
    deps=bpy.context.evaluated_depsgraph_get()
    for name in camera_names:
        obj=s.objects[name].evaluated_get(deps)
        d=obj.data
        if d.type!='PERSP' or not (d.sensor_fit=='HORIZONTAL' or (d.sensor_fit=='AUTO' and w>=h)):
            raise ValueError('Unsupported projection or sensor fit')
        m=obj.matrix_world
        q=m.to_quaternion()
        film=[d.sensor_width,d.sensor_width*h/w]
        shift=[d.shift_x,d.shift_y]
        hf,vf=[math.degrees(2*math.atan(dim/(2*d.lens))) for dim in film]
        rig[name]=dict(eye=list(m.translation),forward=list(q@Vector((0,0,-1))),
                       up=list(q@Vector((0,1,0))),lens=d.lens,shift=shift,hfov=hf,vfov=vf)
        anchors[name]=[]
        for pt in points_m:
            uv=world_to_camera_view(s,obj,Vector(pt))
            if uv.z<=0:
                raise ValueError('Point behind camera '+name)
            anchors[name].append([list(pt),[w*uv.x,h*(1-uv.y)]])
        settings[name]=dict(film=film,offset=[d.sensor_width*x for x in shift])
    return dict(rig=rig,anchors=anchors,settings=settings,width=w,height=h,frame=s.frame_current)


def unreal_cameras(labels):
    """Inside UE. Map each source camera key to an exact, unique editor actor label."""
    import unreal as u
    actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    def vec(v):
        return [v.x,v.y,v.z]
    out={}
    for key,label in labels.items():
        matches=[a for a in actors if isinstance(a,u.CineCameraActor) and a.get_actor_label()==label]
        if len(matches)!=1:
            raise ValueError('Missing or duplicate CineCameraActor: '+label)
        c=matches[0].get_cine_camera_component()
        fb=c.filmback
        out[key]=dict(eye=vec(c.get_world_location()),forward=vec(c.get_forward_vector()),
                      up=vec(c.get_up_vector()),right=vec(c.get_right_vector()),
                      lens=c.current_focal_length,hfov=c.get_horizontal_field_of_view(),
                      vfov=c.get_vertical_field_of_view(),film=[fb.sensor_width,fb.sensor_height],
                      offset=[fb.sensor_horizontal_offset,fb.sensor_vertical_offset])
    return out
