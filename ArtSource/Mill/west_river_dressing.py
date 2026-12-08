"""导入西岸模型，或在已打开的磨坊关卡放入西路花摊、休憩椅和补网架。"""
from pathlib import Path
import sys
import unreal as u

project=Path(u.Paths.project_dir()).resolve()
source=project/'ArtSource/Mill'
sys.path[:0]=[str(source),str(project/'ArtSource/TripoAssets')]
from mill_lane import ground, grass_clearance, creek_profile
from west_river_sites import sites

folder='/Game/Mill/WestRiver'
ed=u.EditorAssetLibrary


def import_meshes():
    """只保存西岸的独立网格包；各零部件沿用已有的木纹、陶釉和织布图集。"""
    ed.make_directory(folder)
    paint=ed.load_asset('/Game/Mill/Inquiry/M_InquiryPaint')
    assert paint and u.MaterialEditingLibrary.get_used_textures(paint)
    for _,name,_ in sites:
        task=u.AssetImportTask()
        task.filename=str(source/'WestRiver'/(name+'.fbx'))
        task.destination_path=folder
        task.destination_name=name
        task.automated=True
        task.save=True
        task.replace_existing=ed.does_asset_exist(folder+'/'+name)
        opt=u.FbxImportUI()
        opt.automated_import_should_detect_type=False
        opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        opt.import_as_skeletal=False
        opt.import_materials=False
        opt.import_textures=False
        opt.static_mesh_import_data.combine_meshes=True
        opt.static_mesh_import_data.auto_generate_collision=False
        opt.static_mesh_import_data.generate_lightmap_u_vs=False
        task.options=opt
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh=ed.load_asset(folder+'/'+name)
        assert mesh and task.imported_object_paths,name
        mesh.set_material(0,paint)
        if name!='SM_WornApproach':
            mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        assert ed.save_loaded_asset(mesh,False)
        assert u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_num_uv_channels(mesh,0)>0
        assert mesh.get_material(0)==paint
        u.log('WEST_PROP_IMPORTED '+name+' '+str(mesh.get_bounds()))


def install(labels=None):
    """西岸布景的幂等入口。关卡写入由调用者统一进行。"""
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().split('.')[0]=='/Game/Mill/BremenMill',world.get_path_name()
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    required=[(label,folder+'/'+name,xy) for label,name,xy in sites]
    for label,name,xy in required:
        assert ed.does_asset_exist(name),name
    # 彩绘花材复用关卡已有的 Tripo 变体。小簇只落在陆地上，保持桥头与步道净宽。
    # 摊脚的花与货摊共用摆放原点，调整院口通道时一起移到路边。
    stall_x,stall_y=next(xy for label,_,xy in sites if label=='WestFlowerStall')
    for j,(kind,x,y,size) in enumerate((
        ('Sage',stall_x-58,stall_y-30,.31),('Daisies',stall_x-61,stall_y-44,.19),
        ('Daisies',stall_x+66,stall_y-36,.25),
        ('Lavender',-1323,-311,.27),('Daisies',-1320,-333,.21),('Daisies',-1123,-311,.22),
        ('Daisies',246,-939,.25),('Sage',239,-945,.23))):
        required.append(('WestDressingFlowers%02d'%j,'/Game/Mill/Tripo/SM_Painted'+kind,(x,y,size)))
    for j,(label,path,xy) in enumerate(required):
        if labels is not None and label not in labels:
            continue
        x,y=xy[:2];scale=xy[2] if len(xy)>2 else 1.
        foliage=len(xy)>2
        if foliage:
            brook,width,_=creek_profile(x)
            assert grass_clearance(x,y)>20 and abs(y-brook)>width*1.12+12,label
        mesh=ed.load_asset(path)
        assert mesh and mesh.get_material(0),path
        loc=u.Vector(x,y,ground(x,y)-(1.1 if foliage else 0.))
        a=by.get(label)
        if a is None:a=actors.spawn_actor_from_class(u.StaticMeshActor,loc)
        a.modify()
        a.set_actor_label(label)
        a.tags=['MillAuthored','WestRiverDressing',label]
        a.set_actor_location(loc,False,False)
        a.set_actor_rotation(u.Rotator(yaw=(j*117%360) if foliage else 0),False)
        a.set_actor_scale3d(u.Vector(scale,scale,scale))
        part=a.static_mesh_component
        part.set_static_mesh(mesh)
        part.set_material(0,mesh.get_material(0))
        solid=not foliage and label!='WestFordTraces'
        part.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
        part.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY if solid else u.CollisionEnabled.NO_COLLISION)
    u.log('WEST_RIVER_DRESSING_READY '+str(len(required) if labels is None else len(labels)))


if __name__=='__main__':
    import_meshes()
