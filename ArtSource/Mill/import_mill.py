"""将 Blender 网格烘焙为 UE 原生资产，并保存可在编辑器中单独打开的关卡。"""
import unreal as u, json
from pathlib import Path
root=Path(u.Paths.project_dir()).resolve()/'ArtSource'/'Mill'
folder='/Game/Mill'
ed=u.EditorAssetLibrary
assets=u.AssetToolsHelpers.get_asset_tools()
mel=u.MaterialEditingLibrary
ed.make_directory(folder+'/Meshes')
tex_task=u.AssetImportTask();tex_task.filename=str(root/'GouachePalette.png');tex_task.destination_path=folder;tex_task.automated=True;tex_task.replace_existing=True;tex_task.save=True
if not ed.does_asset_exist(folder+'/GouachePalette') or '-MillPalette' in u.SystemLibrary.get_command_line():
    assets.import_asset_tasks([tex_task])
palette=ed.load_asset(folder+'/GouachePalette')
palette.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS);palette.set_editor_property('filter',u.TextureFilter.TF_NEAREST);ed.save_loaded_asset(palette)
def material(name,sky=False):
    m=ed.load_asset(folder+'/'+name) if ed.does_asset_exist(folder+'/'+name) else assets.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)
    make=lambda typ:mel.create_material_expression(m,typ)
    m.set_editor_property('two_sided',True)
    if not sky:m.set_editor_property('used_with_skeletal_mesh',True)
    if sky:
        m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
        pos=make(u.MaterialExpressionWorldPosition)
        shade=make(u.MaterialExpressionCustom);pin=u.CustomInput();pin.set_editor_property('input_name','P');shade.set_editor_property('inputs',[pin])
        shade.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
        shade.set_editor_property('code','float t=smoothstep(-230,1300,P.z); float2 q=float2(atan2(P.y,P.x)*10,P.z*.003); float f=sin(q.x+sin(q.y*1.7))*.45+sin(q.x*2.25-q.y*2.1)*.25+sin(q.x*4.8+q.y*3.4)*.1; float cloud=smoothstep(.12,.64,f)*smoothstep(0,.18,t); return lerp(lerp(float3(1.05,.74,.64),float3(.42,.32,.68),t),float3(1.0,.70,.61),cloud*.89);')
        mel.connect_material_expressions(pos,'',shade,'P');mel.connect_material_property(shade,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        vc=make(u.MaterialExpressionTextureSample);vc.set_editor_property("texture",palette)
        wp=make(u.MaterialExpressionWorldPosition)
        shade=make(u.MaterialExpressionCustom);pin=u.CustomInput();pin.set_editor_property('input_name','P');shade.set_editor_property('inputs',[pin]);shade.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT1)
        shade.set_editor_property('code','float3 q=P*0.078; float f=sin(q.x+sin(q.y*0.54))*cos(q.z+q.y*0.43);return 0.72+0.05*f+0.018*sin(q.x*8+q.z*4);')
        mel.connect_material_expressions(wp,'',shade,'P')
        mult=make(u.MaterialExpressionMultiply);mel.connect_material_expressions(shade,'',mult,'A');mel.connect_material_expressions(vc,'RGB',mult,'B');mel.connect_material_property(mult,'',u.MaterialProperty.MP_BASE_COLOR)
        ambient=make(u.MaterialExpressionMultiply);ambient.set_editor_property('const_b',.12);mel.connect_material_expressions(mult,'',ambient,'A');mel.connect_material_property(ambient,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
        rough=make(u.MaterialExpressionConstant);rough.set_editor_property('r',.94);mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m);ed.save_loaded_asset(m);return m
paint=material('M_Gouache');sky=material('M_EveningSky',True)
import sys
sys.path.insert(0,str(root))
from mill_materials import create_surface_materials
surfaces=create_surface_materials(root,folder)
from architecture_material import building_material
building=building_material(root,folder,palette)
layout=json.loads((root/'Layout.json').read_text())
sub=u.get_editor_subsystem(u.LevelEditorSubsystem)
# 始终从新的空世界开始。重建时覆盖本工具自己的地图，不操作其他关卡。
dest=folder+'/BremenMill'
if ed.does_asset_exist(dest):
    sub.load_level(dest)
    actor_sub=u.get_editor_subsystem(u.EditorActorSubsystem)
    for actor in actor_sub.get_all_level_actors():
        if 'MillAuthored' in [str(t) for t in actor.tags]:actor_sub.destroy_actor(actor)
else:
    assert sub.new_level(dest)
actor_sub=u.get_editor_subsystem(u.EditorActorSubsystem)
def place(cls,loc,rot=(0,0,0)):
    a=actor_sub.spawn_actor_from_class(cls,u.Vector(*loc),u.Rotator(roll=rot[0],pitch=rot[1],yaw=rot[2]))
    a.tags=['MillAuthored'];return a
for item in layout+[dict(name='OldDonkey',position=[116,108,0])]:
    name=item['name'];path=folder+'/Meshes/'+name
    if not ed.does_asset_exist(path) or '-MillReimport' in u.SystemLibrary.get_command_line():
        task=u.AssetImportTask();task.filename=str(root/'Meshes'/(name+'.fbx'));task.destination_path=folder+'/Meshes';task.destination_name=name
        task.automated=True;task.replace_existing=True;task.save=True
        opt=u.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        opt.import_materials=False;opt.import_textures=False;opt.import_as_skeletal=False
        sm=opt.static_mesh_import_data;sm.combine_meshes=True;sm.auto_generate_collision=False;sm.generate_lightmap_u_vs=False
        sm.vertex_color_import_option=u.VertexColorImportOption.REPLACE
        task.options=opt;assets.import_asset_tasks([task])
    mesh=ed.load_asset(path)
    assert mesh,name
    overrides={'Meadow':surfaces['MeadowWash'],'Footpaths':surfaces['MeadowWash'],'LaneOak':surfaces['OakBark'],'OakSprays':surfaces['OakSpray'],'PaintedHorizon':sky}
    mesh.set_material(0,overrides.get(name,building if name in ('FlourMill','MillerHouse','Gatehouse','KeystoneBridge','GateLeaf','OrchardFence','RiverStones','Sails') else paint))
    ed.save_loaded_asset(mesh)
    a=place(u.StaticMeshActor,item['position']);a.set_actor_label(name);a.tags=['MillAuthored',name]
    c=a.static_mesh_component
    if name in ('Sails','GateLeaf'):c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_static_mesh(mesh)
    if name=='OldDonkey':
        a.set_actor_rotation(u.Rotator(yaw=-120),False);a.set_editor_property('is_editor_only_actor',True)
    if name in ('PaintedHorizon','DistantHills'):c.set_cast_shadow(False)
    u.log('MILL_BOUNDS '+name+' '+str(mesh.get_bounding_box()))
# 编辑器用的灯光仅服务于场景编辑；游戏由章节灯光接管。
# 远坡的橡树共享同一套网格和贴图；不同角度下能看见枝冠之间的空隙。
for index,(x,y,size,angle) in enumerate([(1630,-1100,.58,23),(1470,-730,.43,102),(1900,-380,.50,250),(1660,-38,.34,38),(1770,745,.59,211),(1380,854,.34,75),(1590,1250,.67,234)]):
    for piece in ('LaneOak','OakSprays'):
        a=place(u.StaticMeshActor,[x,y,166+26*__import__('math').sin(y/320)],(0,0,angle))
        a.set_actor_label('FarOak%d_%s'%(index,piece));a.static_mesh_component.set_static_mesh(ed.load_asset(folder+'/Meshes/'+piece))
        a.set_actor_scale3d(u.Vector(size,size,size))
for rot,tint,power in [((0,-48,45),u.LinearColor(1,.78,.57),2.6),((0,-22,-145),u.LinearColor(.75,.82,1),1.45)]:
    a=place(u.DirectionalLight,(0,0,500),rot);a.set_editor_property('is_editor_only_actor',True)
    lc=a.get_component_by_class(u.DirectionalLightComponent);lc.set_editor_property('intensity',power);lc.set_light_color(tint)
    a.tags=['MillAuthored','PreviewLight'];lc.set_editor_property('cast_shadows',power>2);a.set_actor_label('PreviewLight')
for label,loc,angle in [('StoryCamera',(-840,0,246),(0,-7,0)),('SideCamera',(-735,125,198),(0,-6,-10)),('PlanCamera',(365,-55,2400),(0,-83,0))]:
    a=place(u.CameraActor,loc,angle);a.set_actor_label(label);a.camera_component.set_field_of_view(70 if label=='PlanCamera' else 58)
    pp=a.camera_component.get_editor_property('post_process_settings');pp.set_editor_property('override_auto_exposure_bias',True);pp.set_editor_property('auto_exposure_bias',.1);a.camera_component.set_editor_property('post_process_settings',pp)
    a.tags=['MillAuthored',label]
u.get_editor_subsystem(u.UnrealEditorSubsystem).set_level_viewport_camera_info(u.Vector(-840,0,246),u.Rotator(pitch=-7,yaw=0,roll=0))
from install_tripo_set import apply
apply()
assert sub.save_current_level()
u.log('MILL_IMPORT_COMPLETE')
