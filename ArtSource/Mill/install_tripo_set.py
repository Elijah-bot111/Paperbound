"""将已核对的 Tripo 资产安装到磨坊场景，保留任务演员、铰链和过桥路线。"""
from pathlib import Path
import hashlib, math, random, sys, unreal as u
root=Path(u.Paths.project_dir()).resolve()
art=root/'ArtSource'/'TripoAssets'
folder='/Game/Mill/Tripo'
ed=u.EditorAssetLibrary; tools=u.AssetToolsHelpers.get_asset_tools();mel=u.MaterialEditingLibrary
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
def asset_file(path):
 name=path.stem;dst=folder+'/'+name
 tracked=path.parent.name=='Musicians' or name.startswith(('SM_Field','T_FieldOak','SM_Isle','T_IslePaint')) or name in {'T_OakSprig','SM_OriginalStoneBridge','SM_PastureRidges'} or name in {'SM_MillStream','SM_StreamPebbles','SM_MillFacade','T_MillRoadSurface','SM_UnifiedMeadow','SM_MillEntryFence','SM_LaneRiverStones','SM_LaneWaysideFlowers','SM_YardGateRails','SM_StreamRiffleGravel'}
 tracked=tracked or name.startswith('SM_GardenLatch')
 digest=hashlib.sha256(path.read_bytes()).hexdigest() if tracked else ''
 existing=ed.load_asset(dst) if ed.does_asset_exist(dst) else None
 if existing and (not tracked or ed.get_metadata_tag(existing,'SourceDigest')==digest):return existing
 task=u.AssetImportTask();task.filename=str(path);task.destination_path=folder;task.destination_name=name;task.automated=True;task.save=True
 task.replace_existing=bool(existing);task.replace_existing_settings=bool(existing)
 if path.suffix=='.fbx':
  opt=u.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH;opt.import_as_skeletal=False;opt.import_materials=False;opt.import_textures=False
  sm=opt.static_mesh_import_data;sm.combine_meshes=True;sm.auto_generate_collision=False;sm.generate_lightmap_u_vs=False;sm.vertex_color_import_option=u.VertexColorImportOption.REPLACE;task.options=opt
 tools.import_asset_tasks([task]);a=ed.load_asset(dst);assert a and task.imported_object_paths,name
 if tracked:ed.set_metadata_tag(a,'SourceDigest',digest);ed.save_loaded_asset(a,False)
 return a
def tint_material(name,tex=None,base=.67,em=.20,mask=False):
 path=folder+'/'+name;m=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
 mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True)
 sample=mel.create_material_expression(m,u.MaterialExpressionTextureSample if tex else u.MaterialExpressionVertexColor)
 if tex:sample.texture=tex
 if mask:
  m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED);m.set_editor_property('opacity_mask_clip_value',.33)
  assert mel.connect_material_property(sample,'A',u.MaterialProperty.MP_OPACITY_MASK)
 for amount,out in [(base,u.MaterialProperty.MP_BASE_COLOR),(em,u.MaterialProperty.MP_EMISSIVE_COLOR)]:
  mul=mel.create_material_expression(m,u.MaterialExpressionMultiply)
  value=mel.create_material_expression(m,u.MaterialExpressionConstant);value.set_editor_property('r',amount)
  assert mel.connect_material_expressions(value,'',mul,'B')
  assert mel.connect_material_expressions(sample,'',mul,'A')
  assert mel.connect_material_property(mul,'',out)
 rough=mel.create_material_expression(m,u.MaterialExpressionConstant);rough.r=.93;mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
 mel.recompile_material(m);ed.save_loaded_asset(m);return m

def atmosphere(name,sky,texture=None):
 path=folder+'/'+name
 m=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
 mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True)
 m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
 pos=mel.create_material_expression(m,u.MaterialExpressionWorldPosition)
 shader=mel.create_material_expression(m,u.MaterialExpressionCustom)
 pin=u.CustomInput();pin.set_editor_property('input_name','P');shader.set_editor_property('inputs',[pin])
 if sky:
  shader.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT2)
  shader.set_editor_property('code','return float2(frac(0.56+3.0*atan2(P.y,P.x)/6.2831853),clamp(1-(P.z+250)/2400,0.02,0.98));')
  sample=mel.create_material_expression(m,u.MaterialExpressionTextureSample);sample.texture=texture
  assert mel.connect_material_expressions(shader,'',sample,'UVs');source=sample
 else:
  shader.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
  shader.set_editor_property('code','float f=sin(P.y*.027+P.z*.03)*.45 + sin(P.y*.076-P.z*.034)*.28 + sin(P.z*.12+P.x*.09)*.14; float t=saturate((P.x-1400)/1900); return lerp(float3(.20,.235,.16),float3(.43,.36,.39),t)+f*.021;')
  source=shader
 assert mel.connect_material_expressions(pos,'',shader,'P');assert mel.connect_material_property(source,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
 mel.recompile_material(m);ed.save_loaded_asset(m);return m
def tree_paint():
 tex=asset_file(art/'T_GoldenHill.jpg');name='M_SlopeFoliage';path=folder+'/'+name
 m=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
 mel.delete_all_material_expressions(m);m.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE)
 m.set_editor_property('two_sided',True)
 m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
 sam=mel.create_material_expression(m,u.MaterialExpressionTextureSample);sam.texture=tex
 pos=mel.create_material_expression(m,u.MaterialExpressionWorldPosition);shade=mel.create_material_expression(m,u.MaterialExpressionCustom)
 args=[]
 for n in ['C','P','N']:
  pin=u.CustomInput();pin.set_editor_property('input_name',n);args.append(pin)
 shade.set_editor_property('inputs',args);shade.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
 shade.set_editor_property('code','float t=smoothstep(1300,4300,P.x); float h=saturate((P.z-130)/290); float sun=saturate(dot(normalize(N),normalize(float3(-.51,-.48,.70))));float3 lit=C*(.55+.36*h+.53*sun)*float3(1.03,1.0,.94);return lerp(lit,float3(.37,.34,.42),.035+.40*t);')
 assert mel.connect_material_expressions(sam,'RGB',shade,'C') and mel.connect_material_expressions(pos,'',shade,'P')
 assert mel.connect_material_expressions(mel.create_material_expression(m,u.MaterialExpressionPixelNormalWS),'',shade,'N') and mel.connect_material_property(shade,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
 mel.recompile_material(m);ed.save_loaded_asset(m);return m

def apply():
 ed.make_directory(folder)
 sys.path.insert(0,str(root/'ArtSource/Mill'));from tripo_buildings import apply_mill
 apply_mill(root/'ArtSource/Mill')
 by={a.get_actor_label():a for a in actors.get_all_level_actors()}
 meshes={}
 for name in ('LaneHound','LaneRooster','OldDonkey'):
  model=asset_file(art/'Musicians'/('SM_'+name+'.fbx'))
  coat=tint_material('M_'+name,asset_file(art/'Musicians'/('T_'+name+'.png')),.84,.18)
  model.set_material(0,coat);ed.save_loaded_asset(model)
 for key in ['Gatehouse','GateLeaf','Daisies','Sage','Lavender','Cat']:
  d=art/key
  painted=key in ('Oak','Daisies','Sage','Lavender','Cat')
  mesh=asset_file(d/(('SM_OakTimber' if key=='Oak' else 'SM_Painted'+key if painted else 'SM_'+key+'Close')+'.fbx'))
  texpath=d/('T_OakBarkFinal.png' if key=='Oak' else 'T_Baked'+key+'.png' if painted else 'T_'+key+'.jpg')
  m=tint_material('M_'+key,asset_file(texpath),.69,.36 if painted else .03)
  mesh.set_material(0,m);ed.save_loaded_asset(mesh);meshes[key]=mesh
 def put(name,mesh,loc=None,scale=None,yaw=None):
  a=by.get(name)
  if a is None:
   a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,0));a.set_actor_label(name);a.tags=['MillAuthored',name];by[name]=a
  a.static_mesh_component.set_static_mesh(mesh)
  if loc is not None:a.set_actor_location(u.Vector(*loc),False,False)
  if scale:a.set_actor_scale3d(u.Vector(*scale))
  if yaw is not None:a.set_actor_rotation(u.Rotator(yaw=yaw),False)
  return a
 tower,sails=by['FlourMill'],by['Sails']
 sys.path.insert(0,str(art))
 from mill_scale import mill_origin,mill_unit,sail_origin,sail_scale,gatehouse_origin,gatehouse_scale
 unit=mill_unit;tx,ty,tz=mill_origin
 mill=asset_file(art/'SM_MillFacade.fbx');mill.set_material(0,ed.load_asset('/Game/Mill/Tripo/M_TripoMill'))
 ed.save_loaded_asset(mill);tower.static_mesh_component.set_static_mesh(mill)
 from mill_wall_light import bind_mill_wall
 bind_mill_wall(tower)
 tower.set_actor_location(u.Vector(tx,ty,tz),False,False);tower.set_actor_scale3d(u.Vector(unit,unit,unit))
 sails.set_actor_location(u.Vector(*sail_origin),False,False);sails.set_actor_scale3d(u.Vector(*sail_scale))
 put('GateLeaf',meshes['GateLeaf'])

 put('Gatehouse',meshes['Gatehouse'],gatehouse_origin,gatehouse_scale,-148)
 lantern=asset_file(art/'SM_GateLantern.fbx')
 lantern.set_material(0,tint_material('M_GateLantern',asset_file(art/'T_GateLantern.png'),.53,.81));ed.save_loaded_asset(lantern)
 put('GateLampPost',lantern,(37,304,-1),(.83,.83,.83),224)
 splitrail=asset_file(art/'SM_MillEntryFence.fbx');splitrail.set_material(0,lantern.get_material(0));ed.save_loaded_asset(splitrail)
 put('MillPastureFence',splitrail,(0,0,0),(1,1,1),0)
 from install_original_bridge import restore
 restore(by,asset_file)
 # 猫站在门房窗下的石阶上，四足落在同一块石板内。
 ang=math.radians(-148);x=94+(.395*math.cos(ang)+.05*math.sin(ang))*328;y=480+(.395*math.sin(ang)-.05*math.cos(ang))*328
 put('SillCat',meshes['Cat'],(x,y,24.3),(.33,.33,.33),-88)
 sys.path.insert(0,str(art));from mill_lane import oak_position,oak_scale,dry_site,ground,creek_profile,tree_base,building_margin
 close_paint=tint_material('M_FieldOakClosePaint',asset_file(art/'HillTree/T_FieldOakTripo.jpg'),.73,.23)
 fine_leaf=tint_material('M_FieldLeaf',asset_file(art/'HillTree/T_OakSprig.png'),.68,.19,True)
 fine_mesh=asset_file(art/'HillTree/SM_FieldLeafClose.fbx');mid_mesh=asset_file(art/'HillTree/SM_FieldLeafMiddle.fbx')
 for obj in [fine_mesh,mid_mesh]:
  obj.set_material(0,fine_leaf);ed.save_loaded_asset(obj)
 tree_models={}
 for suffix in ['Oak','OakFar','ForestNear','ForestFar']:
  model=asset_file(art/'HillTree'/('SM_Field'+suffix+'.fbx'))
  model.set_material(0,close_paint)
  if suffix.startswith('Forest'):model.set_material(1,fine_leaf)
  ed.save_loaded_asset(model);tree_models[suffix]=model
 for label,kind in [('NearGroves','ForestNear'),('FarGroves','ForestFar')]:
  instance=put(label,tree_models[kind],(0,0,0),(1,1,1),0).static_mesh_component
  instance.set_material(0,close_paint);instance.set_material(1,fine_leaf)
 put('LaneOak',tree_models['Oak'],oak_position,oak_scale,0).static_mesh_component.set_material(0,close_paint)
 put('LaneOakLeafTips',fine_mesh,oak_position,oak_scale,0).static_mesh_component.set_material(0,fine_leaf)
 for label in ['OakSprays','LowOakBranchLeaves']:
  old=by.pop(label,None)
  if old:actors.destroy_actor(old)
 sys.path.insert(0,str(art));from hillside import ridge_height
 from mill_trees import groups
 far_sites,copse_sites=groups()
 for j,(x,y,h,t) in enumerate(far_sites):
  tree=put('FarOak%d_LaneOak'%j,tree_models['OakFar'],(x,y,tree_base(x,y,h)),(h*(.86+.11*t),h*1.03,h),j*71)
  tree.static_mesh_component.set_material(0,close_paint)
  put('FarOakLeaf_%02d'%j,mid_mesh,(x,y,tree_base(x,y,h)),(h*(.86+.11*t),h*1.03,h),j*71).static_mesh_component.set_material(0,fine_leaf)
  old=by.pop('FarOak%d_OakSprays'%j,None)
  if old:actors.destroy_actor(old)
 # 共用模型的实例。原画中的白花沿路分布，紫色穗花集中在门房脚边。
 from mill_lane import ground as terrain,grass_clearance
 def ground_uv(u0,v0,lift):
  s,c=math.sin(math.radians(7)),math.cos(math.radians(7));a=(u0-.5)*2*math.tan(math.radians(29));b=(.5-v0)*2*math.tan(math.radians(29))*9/16
  dx,dy,dz=c+b*s,a,-s+b*c;lo,hi=10,3000
  for j in range(30):
   t=(lo+hi)/2;x,y=-840+t*dx,t*dy
   if 246+t*dz-terrain(x,y)-lift>0:lo=t
   else:hi=t
  x,y=-840+hi*dx,hi*dy;x,y=dry_site(x,y,5);return (x,y,terrain(x,y)-1)
 groups={'Daisies':[(.063,.711,16),(.105,.781,18),(.165,.745,16),(.222,.69,12),(.718,.803,15),(.874,.92,19)],'Sage':[(.916,.845,26),(.977,.875,29)],'Lavender':[(.947,.842,28),(.875,.852,23)]}
 for k,plants in groups.items():
  for j,(uu,vv,h) in enumerate(plants):
   v=h/100.;put(k+'Clump'+str(j),meshes[k],ground_uv(uu,vv,h),(v,v,v),j*103+21)
 rng=random.Random(771)
 for cluster,(cx,cy,rad) in enumerate([(155,-255,85),(-105,-228,47),(370,-322,95),(586,-670,62),(599,-367,71),(460,340,90),(850,180,115),(735,-135,90),(1110,231,113),(1090,-160,145),(1310,509,90)]):
  for j in range(4):
   x=cx+rng.uniform(-rad,rad);y=cy+rng.uniform(-rad,rad);v=rng.uniform(.09,.20)
   x,y=dry_site(x,y,8)
   for step in range(24):
    if grass_clearance(x,y)>9:break
    y+=8 if grass_clearance(x,y+8)>grass_clearance(x,y-8) else -8
   k='Lavender' if cluster%3==1 and j%2==0 else 'Daisies'
   label='Verge_%02d_%02d'%(cluster,j)
   if building_margin(x,y)<18:
    old=by.pop(label,None)
    if old:actors.destroy_actor(old)
    continue
   put('Verge_%02d_%02d'%(cluster,j),meshes[k],(x,y,terrain(x,y)-.8),(v,v,v),rng.uniform(-180,180))
 for i,(x,y,s) in enumerate(copse_sites):
  tree=put('Copse%02dTrunk'%i,tree_models['OakFar'],(x,y,tree_base(x,y,s)),(s*.95,s,s*.92),i*137)
  tree.static_mesh_component.set_material(0,close_paint)
  put('CopseLeaves_%02d'%i,mid_mesh,(x,y,tree_base(x,y,s)),(s*.95,s,s*.92),i*137).static_mesh_component.set_material(0,fine_leaf)
  old=by.pop('Copse%02dCrown'%i,None)
  if old:actors.destroy_actor(old)
 turf=tint_material('M_PathField',asset_file(art/'T_MillRoadSurface.jpg'),.65,.34)
 meadow=put('Meadow',asset_file(art/'SM_UnifiedMeadow.fbx'),(0,0,0),(1,1,1),0);meadow.static_mesh_component.set_material(0,turf)
 for label in ['WaysideFlowers']:
  mesh=asset_file(art/('SM_Lane'+label+'.fbx'));mesh.set_material(0,ed.load_asset('/Game/Mill/M_Gouache'));ed.save_loaded_asset(mesh)
  put(label,mesh,(0,0,0),(1,1,1),0)
 for label in ['MillFoundations','Footpaths']:
  old=by.pop(label,None)
  if old:actors.destroy_actor(old)
 by['PaintedHorizon'].static_mesh_component.set_material(0,atmosphere('M_MillClouds',True,asset_file(art/'T_DuskClouds.jpg')))
 hills=put('DistantHills',asset_file(art/'SM_PastureRidges.fbx'),(0,0,0),(1,1,1),0);hills.static_mesh_component.set_material(0,atmosphere('M_FadingHills',False))
 # 岛缘、远岛和环岛式天空随章节进入。原连续大陆林带撤出，避免出现无根树。
 # 彩绘背景筒与按方向生成的天空重复，撤出；远山与坡上林带保留，作为岛外的层叠背景。
 for label in ('PaintedHorizon',):
  old=by.get(label)
  if old:old.set_actor_hidden_in_game(True);old.tags=['MillAuthored','RetiredScenery']
 tex=asset_file(art/'T_IslePaint.png')
 tex.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS);tex.set_editor_property('filter',u.TextureFilter.TF_NEAREST);ed.save_loaded_asset(tex)
 pigment=tint_material('M_IslePigment',tex,.80,.20)
 remote=by.pop('IslandSkyGardens',None)
 if remote:actors.destroy_actor(remote)
 for key in ('MillCliffs',):
  mesh=asset_file(art/('SM_Isle'+key+'.fbx'))
  mesh.set_material(0,pigment);ed.save_loaded_asset(mesh)
  put('Island'+key,mesh,(0,0,0),(1,1,1),0)
 for key in ('AtticLining','SkyBowl'):
  mesh=asset_file(art/('SM_Isle'+key+'.fbx'))
  mesh.set_material(0,ed.load_asset(folder+'/M_IslePigment'));ed.save_loaded_asset(mesh)
 from island_sky import build
 build(folder,False)
 from island_sky import cascade
 fall=put('IslandWaterfall',asset_file(art/'SM_IsleCascade.fbx'),(0,0,0),(1,1,1),0);fall.static_mesh_component.set_material(0,cascade(folder));fall.static_mesh_component.set_cast_shadow(False)
 for actor in by.values():
  label=actor.get_actor_label()
  if label in ('FlourMill','Gatehouse','LaneOak','GateLeaf','OrchardFence','MillPastureFence') or label.startswith('Copse') and label.endswith('Trunk'):
   comp=actor.static_mesh_component
   comp.set_collision_profile_name('BlockAll');comp.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
   if label in ('FlourMill','Gatehouse','GateLeaf'):
    model=comp.static_mesh;body=model.get_editor_property('body_setup')
    if body:
     body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
     ed.save_loaded_asset(model,False)
 from stream_material import running_brook
 brook=put('Brook',asset_file(art/'SM_MillStream.fbx'),(0,0,0),(1,1,1),0)
 brook.static_mesh_component.set_material(0,running_brook(folder,asset_file(art/'T_DuskClouds.jpg')))
 pebbles=put('StreamPebbles',asset_file(art/'SM_StreamPebbles.fbx'),(0,0,0),(1,1,1),0)
 pebbles.static_mesh_component.set_material(0,ed.load_asset('/Game/Mill/M_Gouache'))
 # 正面和侧面使用两条不同的视线，俯拍保留桥、门房和磨坊的完整轮廓。
 for k,pt,pit,yaw,fov in [('StoryCamera',(-928,0,246),-2.4,0,62),('SideCamera',(-741,269,199),.9,-13.4,61),('PlanCamera',(-190,-10,1940),-64,0,65)]:
  a=by[k];a.set_actor_location(u.Vector(*pt),False,False);a.set_actor_rotation(u.Rotator(pitch=pit,yaw=yaw),False);a.camera_component.set_field_of_view(fov)
 for k,c1,c2 in [('Attic',.17,.50),('Shop',.15,.49)]:
  m=tint_material('M_'+k+'RoomPaint',ed.load_asset('/Game/Paint/'+k),c1,c2)
  room=ed.load_asset('/Game/Mill/Rooms/'+k+'Room');room.set_material(0,m);ed.save_loaded_asset(room)
 # 旧版本仅给场景实例指定材质。编辑器单独预览和其他关卡复用同一模型时也应取到正确贴图。
 for component in (meadow.static_mesh_component,brook.static_mesh_component,hills.static_mesh_component,pebbles.static_mesh_component,fall.static_mesh_component):
  model=component.static_mesh;model.set_material(0,component.get_material(0));ed.save_loaded_asset(model)
 bank=ed.load_asset(folder+'/SM_MillBank')
 if bank:bank.set_material(0,turf);ed.save_loaded_asset(bank)
 from install_yard_trail import install as install_yard_trail
 install_yard_trail(by)
 assert levels.save_current_level();u.log('TRIPO_SCENE_READY')
if __name__=='__main__':
 assert levels.load_level('/Game/Mill/BremenMill')
 apply()

