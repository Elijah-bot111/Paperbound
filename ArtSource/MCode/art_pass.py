"""一次性近景质感：天空、地表、草丛、树叶、提灯发光与点光、溪水。"""
import sys
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve()
sys.path.insert(0,str(root/'ArtSource'/'Mill'));sys.path.insert(0,str(root/'ArtSource'/'TripoAssets'))
ed=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();mel=u.MaterialEditingLibrary
actors=u.get_editor_subsystem(u.EditorActorSubsystem);levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
folder='/Game/Mill/Tripo'
def fresh(name):
    path=folder+'/'+name
    m=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True)
    m.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
    return m
def custom(m,kind,code,**inputs):
    s=mel.create_material_expression(m,u.MaterialExpressionCustom);args=[]
    for k in inputs:
        i=u.CustomInput();i.set_editor_property('input_name',k);args.append(i)
    s.set_editor_property('inputs',args);s.set_editor_property('output_type',kind);s.set_editor_property('code',code)
    for k,v in inputs.items():assert mel.connect_material_expressions(v,'',s,k),k
    return s
def finish(m):
    rough=mel.create_material_expression(m,u.MaterialExpressionConstant);rough.set_editor_property('r',.93)
    assert mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m);ed.save_loaded_asset(m);return m
def scaled(m,src,amount,out):
    mul=mel.create_material_expression(m,u.MaterialExpressionMultiply);mul.set_editor_property('const_b',amount)
    assert mel.connect_material_expressions(src,'',mul,'A') and mel.connect_material_property(mul,'',out)
    return mul

# 1) 天空：地平线暖桃、薰衣草中段、矢车菊蓝顶部，亮度压到泛光阈值之下。
from island_sky import build
build(folder,False)

# 2) 地表：重新导入烘好的石板草甸图，底色受光为主、自发光只托暗部。
name='T_MillRoadSurface'
task=u.AssetImportTask();task.filename=str(root/'ArtSource'/'TripoAssets'/(name+'.jpg'));task.destination_path=folder;task.destination_name=name
task.automated=True;task.save=True;task.replace_existing=True;task.replace_existing_settings=True
tools.import_asset_tasks([task]);turf=ed.load_asset(folder+'/'+name);assert turf
turf_m=fresh('M_PathField')
s=mel.create_material_expression(turf_m,u.MaterialExpressionTextureSample);s.texture=turf
s2=mel.create_material_expression(turf_m,u.MaterialExpressionTextureSample);s2.texture=turf
# 参考图里石径是暖桃驼色、草地是金绿；贴图烘出来偏粉偏蓝。抽掉三成饱和后把红提上来、蓝压下去。
turfc=custom(turf_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));return lerp(C,float3(lum,lum,lum),.30)*float3(1.04,.87,.52);',C=s2)
scaled(turf_m,turfc,.78,u.MaterialProperty.MP_BASE_COLOR);scaled(turf_m,turfc,.04,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(turf_m)

# 3) 草叶与野花：顶点色提亮并自发光，斜阳下不再是一撮撮深色尖刺。
tuft_m=fresh('M_MeadowTufts')
def vertex_tinted(m,amount,out):
    vc=mel.create_material_expression(m,u.MaterialExpressionVertexColor)
    tint=mel.create_material_expression(m,u.MaterialExpressionConstant3Vector);tint.set_editor_property('constant',u.LinearColor(amount[0],amount[1],amount[2],1))
    mul=mel.create_material_expression(m,u.MaterialExpressionMultiply)
    assert mel.connect_material_expressions(vc,'',mul,'A') and mel.connect_material_expressions(tint,'',mul,'B') and mel.connect_material_property(mul,'',out)
# 草叶在渲染里是近白的浅绿尖片；压暗并往绿里推，雏菊和黄花仍靠顶点色保持明亮。
vertex_tinted(tuft_m,(.96,1.06,.80),u.MaterialProperty.MP_BASE_COLOR)
vertex_tinted(tuft_m,(.04,.06,.03),u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(tuft_m)
tufts=ed.load_asset(folder+'/SM_LaneWaysideFlowers');assert tufts
tufts.set_material(0,tuft_m);ed.save_loaded_asset(tufts)

# 4) 树冠：逆光下透亮的黄绿，但贴图里的橙色过饱和，先抽掉三成饱和再往橄榄绿偏。
leaf=fresh('M_FieldLeaf')
ls=mel.create_material_expression(leaf,u.MaterialExpressionTextureSample);ls.texture=ed.load_asset(folder+'/T_OakSprig')
leaf.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED);leaf.set_editor_property('opacity_mask_clip_value',.33)
assert mel.connect_material_property(ls,'A',u.MaterialProperty.MP_OPACITY_MASK)
ls2=mel.create_material_expression(leaf,u.MaterialExpressionTextureSample);ls2.texture=ed.load_asset(folder+'/T_OakSprig')
leafc=custom(leaf,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));return lerp(C,float3(lum,lum,lum),.25)*float3(.98,1.05,1.00);',C=ls2)
scaled(leaf,leafc,1.32,u.MaterialProperty.MP_BASE_COLOR)
scaled(leaf,leafc,.14,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(leaf)

# 5) 提灯：只有贴图里明亮的灯罩带发光，木柱和铁件保持哑光；篱笆仍用原来的哑光材质。
lamp_m=fresh('M_GateLanternGlow')
lamp_tex=ed.load_asset(folder+'/T_GateLantern')
ts=mel.create_material_expression(lamp_m,u.MaterialExpressionTextureSample);ts.texture=lamp_tex
scaled(lamp_m,ts,.36,u.MaterialProperty.MP_BASE_COLOR)
ts2=mel.create_material_expression(lamp_m,u.MaterialExpressionTextureSample);ts2.texture=lamp_tex
em=custom(lamp_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));float glass=smoothstep(.40,.60,lum);return C*glass*float3(1.75,.70,.05)*2.8;',C=ts2)
assert mel.connect_material_property(em,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(lamp_m)
lantern=ed.load_asset(folder+'/SM_GateLantern');assert lantern
lantern.set_material(0,lamp_m);ed.save_loaded_asset(lantern)

# 6) 溪水：顺流浪花带与更亮的水色。
from stream_material import running_brook
running_brook(folder,ed.load_asset(folder+'/T_DuskClouds'))

# 7) 关卡里指定材质，并在提灯处补一盏暖色点光。
assert levels.load_level('/Game/Mill/BremenMill')
by={a.get_actor_label():a for a in actors.get_all_level_actors()}
by['GateLampPost'].static_mesh_component.set_material(0,lamp_m)
# 灯臂沿门房墙面方向（224°），不再以头顶高度横在通往门房的路中线上。
by['GateLampPost'].set_actor_rotation(u.Rotator(0,0,224),False)
by['WaysideFlowers'].static_mesh_component.set_material(0,tuft_m)
bounds=lantern.get_bounds();top=-1+(bounds.origin.z+bounds.box_extent.z)*.83
old=by.get('GateLampGlow')
if old:actors.destroy_actor(old)
# 点光放在灯实际悬挂的位置（灯臂末端），而不是灯柱脚下。
lamp=actors.spawn_actor_from_class(u.PointLight,u.Vector(59.9,267.1,top-24))
lamp.set_actor_label('GateLampGlow');lamp.tags=['MillAuthored','GateLampGlow']
lc=lamp.point_light_component
lc.set_mobility(u.ComponentMobility.MOVABLE);lc.set_light_color(u.LinearColor(1.,.70,.40,1));lc.set_intensity(2.4)
lc.set_editor_property('use_inverse_squared_falloff',False);lc.set_attenuation_radius(560.);lc.set_cast_shadows(False)

# 8) 卵石与溪石：顶点色偏冷，用暖色系数拉回灰褐。
stone_m=fresh('M_RiverStones')
sp=mel.create_material_expression(stone_m,u.MaterialExpressionWorldPosition)
sn=mel.create_material_expression(stone_m,u.MaterialExpressionPixelNormalWS)
sc=custom(stone_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float f=sin(P.x*.021+sin(P.y*.036))*cos(P.z*.027+P.y*.028)*.5+.5;float g=sin(P.x*.09+P.z*.11)*.5+.5;float3 c=lerp(float3(.19,.155,.125),float3(.34,.29,.235),f*.7+g*.3);float top=saturate(normalize(N).z*.9-.2);return lerp(c,float3(.15,.20,.09),top*.42);',P=sp,N=sn)
assert mel.connect_material_property(sc,'',u.MaterialProperty.MP_BASE_COLOR)
scaled(stone_m,sc,.03,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(stone_m)

# 9) 橡树皮：压掉贴图里过饱和的橙色，让树皮回到暖褐。
bark=fresh('M_FieldOakClosePaint')
bs=mel.create_material_expression(bark,u.MaterialExpressionTextureSample);bs.texture=ed.load_asset(folder+'/T_FieldOakTripo')
bt=mel.create_material_expression(bark,u.MaterialExpressionConstant3Vector);bt.set_editor_property('constant',u.LinearColor(.54,.76,.96,1))
bm=mel.create_material_expression(bark,u.MaterialExpressionMultiply)
assert mel.connect_material_expressions(bs,'',bm,'A') and mel.connect_material_expressions(bt,'',bm,'B')
assert mel.connect_material_property(bm,'',u.MaterialProperty.MP_BASE_COLOR)
scaled(bark,bm,.03,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(bark)

# 10) 远山：改成椭圆轮廓、四周沉入云海的起伏山丘。网格与坡上林带都用世界坐标，演员留在原点，
#     旧版"网格不挪、演员平移 2400"会让按未平移 X 算出的树高全部悬空。
#     材质是半透明无光照：按轮廓淡出边缘，不再出现硬边蓝灰板；颜色偏暖并保留受光起伏。
for label in ('DistantHills','FarGroves'):
    if label in by:by[label].set_actor_location(u.Vector(0,0,0),False,False)
ridge_task=u.AssetImportTask();ridge_task.filename=str(root/'ArtSource'/'TripoAssets'/'SM_PastureRidges.fbx')
ridge_task.destination_path=folder;ridge_task.destination_name='SM_PastureRidges'
ridge_task.automated=True;ridge_task.save=True;ridge_task.replace_existing=True;ridge_task.replace_existing_settings=True
ropt=u.FbxImportUI();ropt.automated_import_should_detect_type=False;ropt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
ropt.import_materials=False;ropt.import_textures=False;ropt.import_as_skeletal=False
rsm=ropt.static_mesh_import_data;rsm.combine_meshes=True;rsm.auto_generate_collision=False;rsm.generate_lightmap_u_vs=False
rsm.vertex_color_import_option=u.VertexColorImportOption.REPLACE
ridge_task.options=ropt;tools.import_asset_tasks([ridge_task])
ridge_mesh=ed.load_asset(folder+'/SM_PastureRidges');assert ridge_mesh
hills=fresh('M_FadingHills');hills.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
hills.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
hp=mel.create_material_expression(hills,u.MaterialExpressionWorldPosition)
hp2=mel.create_material_expression(hills,u.MaterialExpressionWorldPosition)
hn=mel.create_material_expression(hills,u.MaterialExpressionPixelNormalWS)
RIDGE_NOISE='struct Nz{float h(float2 p){p=frac(p*float2(.1031,.1030));p+=dot(p,p.yx+33.33);return frac((p.x+p.y)*p.x);}float n(float2 p){float2 a=floor(p),b=frac(p);b=b*b*(3.-2.*b);return lerp(lerp(h(a),h(a+float2(1,0)),b.x),lerp(h(a+float2(0,1)),h(a+float2(1,1)),b.x),b.y);}} g;'
hs=custom(hills,u.CustomMaterialOutputType.CMOT_FLOAT3,RIDGE_NOISE+'float3 n=normalize(N);float3 L=normalize(float3(.52,-.78,.32));float d=saturate((length(P.xy-float2(450.,25.))-3000.)/6200.);float h=saturate((P.z+200.)/1000.);float3 c=lerp(float3(.078,.070,.082),float3(.098,.098,.132),smoothstep(0.,1.,d));c*=lerp(.80,1.08,h);float lit=saturate(dot(n,L)*.5+.5);c*=lerp(.68,1.22,lit);float m=g.n(P.xy*.0045)*.6+g.n(P.xy*.011)*.3+g.n(P.xy*.027)*.1;c*=lerp(.82,1.18,m);float rim=saturate(1.-n.z*1.3)*saturate(dot(n,L)*1.5);c=lerp(c,c*float3(1.25,1.04,.82)+float3(.035,.022,.008),rim*.55);return c;',P=hp,N=hn)
assert mel.connect_material_property(hs,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
# 轮廓外沿淡出：椭圆半径 2800x7000，中心 (7000,0)，与 make_ridge.py 的几何一致。
ho=custom(hills,u.CustomMaterialOutputType.CMOT_FLOAT1,'float2 d=(P.xy-float2(7000.,0.))/float2(2800.,7000.);return 1.-smoothstep(.50,1.,length(d));',P=hp2)
assert mel.connect_material_property(ho,'',u.MaterialProperty.MP_OPACITY)
mel.recompile_material(hills);ed.save_loaded_asset(hills)
ridge_mesh.set_material(0,hills);ed.save_loaded_asset(ridge_mesh)
if 'DistantHills' in by:by['DistantHills'].static_mesh_component.set_material(0,hills)

# 11) 磨坊墙面：改成受场景光照的哑光材质，不再用无光照加自发光输出颜色。
from mill_wall_light import apply_mill_wall_light,bind_mill_wall
apply_mill_wall_light()
# 作坊檐口挂一盏暖灯：内壁、案台和门前地面由真实光源照亮，"亮着灯的磨坊"不再靠材质自发光。
wold=by.get('MillWorkshopGlow')
if wold:actors.destroy_actor(wold)
wlamp=actors.spawn_actor_from_class(u.PointLight,u.Vector(2065,46,330))
wlamp.set_actor_label('MillWorkshopGlow');wlamp.tags=['MillAuthored','MillWorkshopGlow']
wlc=wlamp.point_light_component
wlc.set_mobility(u.ComponentMobility.MOVABLE);wlc.set_light_color(u.LinearColor(1.,.70,.38,1));wlc.set_intensity(4.0)
wlc.set_editor_property('use_inverse_squared_falloff',False);wlc.set_attenuation_radius(480.);wlc.set_cast_shadows(False)

# 12) 老驴：贴图是淡奶油色，抽掉饱和后压成暖灰褐；围巾单独给足饱和度。
# 贴图里围巾的红绿差落在 .40~.48，耳内暖色与奶油色止于 .20，遮罩取 .22~.36 才不会把耳朵和嘴角一起染红。
# 院门边背阴，围巾只靠受光会压回毛色，所以再托一点自发光。
donkey_tex=ed.load_asset(folder+'/T_OldDonkey');assert donkey_tex
dm=fresh('M_OldDonkey')
ds=mel.create_material_expression(dm,u.MaterialExpressionTextureSample);ds.texture=donkey_tex
dc=custom(dm,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));float3 g=lerp(C,float3(lum,lum,lum),.35)*float3(.76,.58,.40);float strap=smoothstep(.22,.36,C.r-C.g);return lerp(g,float3(.83,.097,.032),strap);',C=ds)
de=custom(dm,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));float3 g=lerp(C,float3(lum,lum,lum),.35)*float3(.76,.58,.40);float strap=smoothstep(.22,.36,C.r-C.g);return lerp(g*.03,float3(.09,.006,.004),strap);',C=ds)
scaled(dm,dc,.60,u.MaterialProperty.MP_BASE_COLOR)
scaled(dm,de,1.,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(dm)

# 13) 阿禾：外套在贴图里是偏亮的卡其，只把橄榄色区域压成参考图的暗橄榄。
hero_m=ed.load_asset('/Game/Characters/Ahe/M_AheStory');assert hero_m
mel.delete_all_material_expressions(hero_m)
hero_m.set_editor_property('used_with_skeletal_mesh',True);hero_m.set_editor_property('two_sided',True)
hsamp=mel.create_material_expression(hero_m,u.MaterialExpressionTextureSample);hsamp.texture=ed.load_asset('/Game/Characters/Ahe/T_AheStory')
hcol=custom(hero_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));float olive=saturate((min(C.r,C.g)-C.b)*9.)*saturate((C.g-C.r*.82)*14.);float leather=saturate((C.r-C.g-.08)*8.)*saturate((.30-lum)*6.);float3 c=lerp(C,C*float3(.80,.58,.16),olive);return lerp(c,c*float3(1.55,1.25,1.05),leather);',C=hsamp)
scaled(hero_m,hcol,.28,u.MaterialProperty.MP_BASE_COLOR)
scaled(hero_m,hcol,.03,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(hero_m)

mesh=ed.load_asset(folder+'/SM_LaneRiverStones')
if mesh:
    mesh.set_material(0,stone_m);ed.save_loaded_asset(mesh)
    if 'RiverStones' in by:by['RiverStones'].static_mesh_component.set_material(0,stone_m)

# 8b) 路面石板：真实几何铺在步道上，逐块色差写在 UV.x 里，侧面按法线压暗。
pave_task=u.AssetImportTask();pave_task.filename=str(root/'ArtSource'/'TripoAssets'/'SM_LanePaving.fbx')
pave_task.destination_path=folder;pave_task.destination_name='SM_LanePaving'
pave_task.automated=True;pave_task.save=True;pave_task.replace_existing=True;pave_task.replace_existing_settings=True
popt=u.FbxImportUI();popt.automated_import_should_detect_type=False;popt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
popt.import_materials=False;popt.import_textures=False;popt.import_as_skeletal=False
psm=popt.static_mesh_import_data;psm.combine_meshes=True;psm.auto_generate_collision=False;psm.generate_lightmap_u_vs=False
psm.vertex_color_import_option=u.VertexColorImportOption.REPLACE
pave_task.options=popt;tools.import_asset_tasks([pave_task])
pave_mesh=ed.load_asset(folder+'/SM_LanePaving');assert pave_mesh
pave_m=fresh('M_LanePaving')
puv=mel.create_material_expression(pave_m,u.MaterialExpressionTextureCoordinate)
ppos=mel.create_material_expression(pave_m,u.MaterialExpressionWorldPosition)
pnorm=mel.create_material_expression(pave_m,u.MaterialExpressionPixelNormalWS)
pcol=custom(pave_m,u.CustomMaterialOutputType.CMOT_FLOAT3,
    'float g=sin(P.x*.11+sin(P.y*.07))*cos(P.y*.13+P.x*.05)*.5+.5;'
    'float h=sin(P.x*.47+P.y*.39)*.5+.5;'
    'float rim=saturate(UV.y);float side=saturate(UV.y-1.);'
    'float3 c=lerp(float3(.460,.294,.129),float3(.712,.450,.204),UV.x)*(.84+.22*g+.10*h);'
    'return c*lerp(1.,.76,rim*rim)*lerp(float3(1.,1.,1.),float3(.50,.45,.42),side);',UV=puv,P=ppos,N=pnorm)
assert mel.connect_material_property(pcol,'',u.MaterialProperty.MP_BASE_COLOR)
scaled(pave_m,pcol,.03,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(pave_m)
pave_mesh.set_material(0,pave_m);ed.save_loaded_asset(pave_mesh)
old_pave=by.get('LanePaving')
if old_pave:actors.destroy_actor(old_pave)
pave_actor=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,0))
pave_actor.set_actor_label('LanePaving');pave_actor.tags=['MillAuthored','LanePaving']
psc=pave_actor.static_mesh_component
psc.set_mobility(u.ComponentMobility.MOVABLE);psc.set_static_mesh(pave_mesh);psc.set_material(0,pave_m)
psc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)

# 溪底卵石自带手绘顶点色，仍用原来的材质。
peb=ed.load_asset(folder+'/SM_StreamPebbles');gouache=ed.load_asset('/Game/Mill/M_Gouache')
if peb and gouache:
    peb.set_material(0,gouache);ed.save_loaded_asset(peb)
    if 'StreamPebbles' in by:by['StreamPebbles'].static_mesh_component.set_material(0,gouache)
if 'FlourMill' in by:bind_mill_wall(by['FlourMill'])

# 14) 风车翼架：换上加长加宽的格栅翼面，翼宽约为翼长的四分之一。
sail_task=u.AssetImportTask();sail_task.filename=str(root/'ArtSource'/'Mill'/'Meshes'/'Sails.fbx')
sail_task.destination_path='/Game/Mill/Meshes';sail_task.destination_name='Sails'
sail_task.automated=True;sail_task.save=True;sail_task.replace_existing=True
opt=u.FbxImportUI();opt.automated_import_should_detect_type=False;opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
opt.import_materials=False;opt.import_textures=False;opt.import_as_skeletal=False
sm=opt.static_mesh_import_data;sm.combine_meshes=True;sm.auto_generate_collision=False;sm.generate_lightmap_u_vs=False
sm.vertex_color_import_option=u.VertexColorImportOption.REPLACE
sail_task.options=opt;tools.import_asset_tasks([sail_task])
sail_mesh=ed.load_asset('/Game/Mill/Meshes/Sails');assert sail_mesh
# 参考图里的帆布被天光照成淡薰衣草白，贴图给的却是暖黄木色，单独抽掉饱和再往冷白偏。
sail_m=fresh('M_SailCloth')
pal=ed.load_asset('/Game/Mill/GouachePalette');assert pal
sv=mel.create_material_expression(sail_m,u.MaterialExpressionTextureSample);sv.texture=pal
sailc=custom(sail_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));return lerp(C,float3(lum,lum,lum),.40)*float3(.80,.96,1.42);',C=sv)
scaled(sail_m,sailc,.82,u.MaterialProperty.MP_BASE_COLOR)
scaled(sail_m,sailc,.06,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(sail_m)
sail_mesh.set_material(0,sail_m);ed.save_loaded_asset(sail_mesh)
if 'Sails' in by:
    sail_actor=by['Sails']
    sail_actor.static_mesh_component.set_static_mesh(sail_mesh)
    # 作坊披檐比原叶片平面更靠前，轮毂外移并让风轴前倾，叶片下缘从披檐前方扫过。
    from mill_scale import sail_origin,sail_scale,sail_tilt
    sail_actor.set_actor_location(u.Vector(*sail_origin),False,False)
    sail_actor.set_actor_scale3d(u.Vector(*sail_scale))
    sail_actor.set_actor_rotation(u.Rotator(0,-sail_tilt,0),False)

# 15) 烟囱炊烟：半透明烟团随高度变淡，边缘按视线柔化，噪声缓慢上升。
smoke_task=u.AssetImportTask();smoke_task.filename=str(root/'ArtSource'/'Mill'/'Meshes'/'ChimneySmoke.fbx')
smoke_task.destination_path=folder;smoke_task.destination_name='SM_ChimneySmoke'
smoke_task.automated=True;smoke_task.save=True;smoke_task.replace_existing=True
sopt=u.FbxImportUI();sopt.automated_import_should_detect_type=False;sopt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
sopt.import_materials=False;sopt.import_textures=False;sopt.import_as_skeletal=False
ssm=sopt.static_mesh_import_data;ssm.combine_meshes=True;ssm.auto_generate_collision=False;ssm.generate_lightmap_u_vs=False
ssm.vertex_color_import_option=u.VertexColorImportOption.REPLACE
smoke_task.options=sopt;tools.import_asset_tasks([smoke_task])
smoke_mesh=ed.load_asset(folder+'/SM_ChimneySmoke');assert smoke_mesh
smoke_m=fresh('M_ChimneySmoke')
smoke_m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT);smoke_m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
NOISE='struct Nz{float h(float3 p){p=frac(p*.1031);p+=dot(p,p.yzx+33.33);return frac((p.x+p.y)*p.z);}float n(float3 p){float3 a=floor(p),b=frac(p);b=b*b*(3.-2.*b);return lerp(lerp(lerp(h(a),h(a+float3(1,0,0)),b.x),lerp(h(a+float3(0,1,0)),h(a+float3(1,1,0)),b.x),b.y),lerp(lerp(h(a+float3(0,0,1)),h(a+float3(1,0,1)),b.x),lerp(h(a+float3(0,1,1)),h(a+1),b.x),b.y),b.z);}} g;'
TOP=572.;HEIGHT=340.
def smoke_src():
    return dict(P=mel.create_material_expression(smoke_m,u.MaterialExpressionWorldPosition),
                N=mel.create_material_expression(smoke_m,u.MaterialExpressionPixelNormalWS),
                V=mel.create_material_expression(smoke_m,u.MaterialExpressionCameraVectorWS),
                T=mel.create_material_expression(smoke_m,u.MaterialExpressionTime))
sa=smoke_src()
sm_em=custom(smoke_m,u.CustomMaterialOutputType.CMOT_FLOAT3,(NOISE+'float age=saturate((P.z-TOP)/HEIGHT);float f=g.n(P*.011+float3(0.,0.,T*.05));return lerp(float3(.30,.26,.25),float3(.21,.17,.22),age)*(.84+.30*f);').replace('TOP',str(TOP)).replace('HEIGHT',str(HEIGHT)),**sa)
sb=smoke_src()
sm_op=custom(smoke_m,u.CustomMaterialOutputType.CMOT_FLOAT1,(NOISE+'float age=saturate((P.z-TOP)/HEIGHT);float rim=saturate(dot(normalize(N),normalize(V)));float f=g.n(P*.011+float3(0.,0.,T*.05));return saturate(rim*1.7-.3)*smoothstep(.28,.72,f)*.58*pow(1.-age,1.15);').replace('TOP',str(TOP)).replace('HEIGHT',str(HEIGHT)),**sb)
assert mel.connect_material_property(sm_em,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
assert mel.connect_material_property(sm_op,'',u.MaterialProperty.MP_OPACITY)
wpo=custom(smoke_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'return float3(sin(T*.7+P.z*.021)*6.,cos(T*.6+P.z*.017)*6.,sin(T*.9+P.x*.013)*4.);',
           P=mel.create_material_expression(smoke_m,u.MaterialExpressionWorldPosition),T=mel.create_material_expression(smoke_m,u.MaterialExpressionTime))
assert mel.connect_material_property(wpo,'',u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
mel.recompile_material(smoke_m);ed.save_loaded_asset(smoke_m)
old=by.get('ChimneySmoke')
if old:actors.destroy_actor(old)
smoke_actor=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(2299,206,572))
smoke_actor.set_actor_label('ChimneySmoke');smoke_actor.tags=['MillAuthored','ChimneySmoke']
sc=smoke_actor.static_mesh_component
sc.set_mobility(u.ComponentMobility.MOVABLE);sc.set_static_mesh(smoke_mesh);sc.set_material(0,smoke_m);sc.set_cast_shadow(False)
# 16) 门房：贴图里屋瓦是过亮的粉红、窗内是偏暗的橙黄，按颜色分别压暗屋瓦、提亮窗光。
gate_m=fresh('M_Gatehouse')
gate_tex=ed.load_asset(folder+'/T_Gatehouse');assert gate_tex
gs=mel.create_material_expression(gate_m,u.MaterialExpressionTextureSample);gs.texture=gate_tex
gs2=mel.create_material_expression(gate_m,u.MaterialExpressionTextureSample);gs2.texture=gate_tex
gn=mel.create_material_expression(gate_m,u.MaterialExpressionPixelNormalWS)
gp=mel.create_material_expression(gate_m,u.MaterialExpressionWorldPosition)
gc=custom(gate_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));float up=smoothstep(.05,.40,saturate(normalize(N).z))*smoothstep(215.,240.,P.z);float leaf=smoothstep(-.02,.10,C.g-C.r);float3 c=lerp(C,float3(lum,lum,lum),.28);c=lerp(c,c*float3(.20,.19,.26),leaf);return lerp(c*float3(1.18,.94,.76),c*float3(.14,.23,.13),up);',C=gs,N=gn,P=gp)
scaled(gate_m,gc,.88,u.MaterialProperty.MP_BASE_COLOR)
# 墙体不再整面自发光，只有窗内那点暖光留作光源；背光面交给天光与补光。
# 只有朝向屋内的那一面允许发光：窗内暖光保留，外墙和屋瓦上的暖色石纹不再被当成光源点亮。
ge=custom(gate_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float leaf=smoothstep(-.02,.10,C.g-C.r);float glow=smoothstep(.12,.30,C.g-C.b)*(1.-smoothstep(.10,.25,C.b))*(1.-leaf);float inside=smoothstep(0.,30.,dot(normalize(N),float3(112.9,488.8,163.)-P));return K*7.2*glow*inside*float3(1.,.62,.20);',C=gs2,K=gc,N=gn,P=gp)
assert mel.connect_material_property(ge,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(gate_m)
gate_mesh=ed.load_asset(folder+'/SM_GatehouseClose');assert gate_mesh
gate_mesh.set_material(0,gate_m);ed.save_loaded_asset(gate_mesh)
if 'Gatehouse' in by:by['Gatehouse'].static_mesh_component.set_material(0,gate_m)

# 17) 石拱桥：贴图偏红，参考图里是被天光染成暖灰的石头。
bridge_m=fresh('M_Bridge')
bridge_tex=ed.load_asset(folder+'/T_Bridge');assert bridge_tex
brs=mel.create_material_expression(bridge_m,u.MaterialExpressionTextureSample);brs.texture=bridge_tex
brc=custom(bridge_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));return lerp(C,float3(lum,lum,lum),.30)*float3(1.06,1.05,.98);',C=brs)
scaled(bridge_m,brc,.82,u.MaterialProperty.MP_BASE_COLOR)
scaled(bridge_m,brc,.08,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(bridge_m)
bridge_mesh=ed.load_asset(folder+'/SM_OriginalStoneBridge');assert bridge_mesh
bridge_mesh.set_material(0,bridge_m);ed.save_loaded_asset(bridge_mesh)
if 'KeystoneBridge' in by:by['KeystoneBridge'].static_mesh_component.set_material(0,bridge_m)

# 18) 猫与木门：贴图偏粉偏亮，参考图里是暖橘的猫和偏深的旧木。
cat_m=fresh('M_Cat')
cat_tex=ed.load_asset(folder+'/T_BakedCat');assert cat_tex
cts=mel.create_material_expression(cat_m,u.MaterialExpressionTextureSample);cts.texture=cat_tex
ctc=custom(cat_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));return lerp(C,float3(lum,lum,lum),.10)*float3(1.22,.62,.16);',C=cts)
scaled(cat_m,ctc,.69,u.MaterialProperty.MP_BASE_COLOR)
scaled(cat_m,ctc,.10,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(cat_m)
cat_mesh=ed.load_asset(folder+'/SM_PaintedCat');assert cat_mesh
cat_mesh.set_material(0,cat_m);ed.save_loaded_asset(cat_mesh)
if 'SillCat' in by:by['SillCat'].static_mesh_component.set_material(0,cat_m)

gl_m=fresh('M_GateLeaf')
gl_tex=ed.load_asset(folder+'/T_GateLeaf');assert gl_tex
gls=mel.create_material_expression(gl_m,u.MaterialExpressionTextureSample);gls.texture=gl_tex
glc=custom(gl_m,u.CustomMaterialOutputType.CMOT_FLOAT3,'float lum=dot(C,float3(.30,.59,.11));return lerp(C,float3(lum,lum,lum),.08)*float3(1.,.80,.56);',C=gls)
scaled(gl_m,glc,.44,u.MaterialProperty.MP_BASE_COLOR)
scaled(gl_m,glc,.06,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(gl_m)
gl_mesh=ed.load_asset(folder+'/SM_GateLeafClose');assert gl_mesh
gl_mesh.set_material(0,gl_m);ed.save_loaded_asset(gl_mesh)
if 'GateLeaf' in by:by['GateLeaf'].static_mesh_component.set_material(0,gl_m)

# 19) 坡上林带：枝干换成完整分叉的 SM_FieldOakFar。原先减面到 526 三角的树干被压成倒锥形，
#     近景是一棵深色漏斗、远景是红色倒锥，叶片卡片与植树点保持不变。
forest_tasks=[]
for suffix in ('ForestNear',):
    ft=u.AssetImportTask();ft.filename=str(root/'ArtSource'/'TripoAssets'/'HillTree'/('SM_Field'+suffix+'.fbx'))
    ft.destination_path=folder;ft.destination_name='SM_Field'+suffix
    ft.automated=True;ft.save=True;ft.replace_existing=True;ft.replace_existing_settings=True
    fopt=u.FbxImportUI();fopt.automated_import_should_detect_type=False;fopt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
    fopt.import_materials=False;fopt.import_textures=False;fopt.import_as_skeletal=False
    fsm=fopt.static_mesh_import_data;fsm.combine_meshes=True;fsm.auto_generate_collision=False;fsm.generate_lightmap_u_vs=False
    fsm.vertex_color_import_option=u.VertexColorImportOption.REPLACE
    ft.options=fopt;forest_tasks.append(ft)
tools.import_asset_tasks(forest_tasks)
# 远景林带（FarGroves）按要求整批删除：远山上那批树破碎且悬空，只留山体轮廓。
far_actor=by.get('FarGroves')
if far_actor:
    actors.destroy_actor(far_actor);u.log('FAR_GROVES_REMOVED')
if ed.does_asset_exist(folder+'/SM_FieldForestFar'):
    u.log('FAR_GROVES_ASSET_DELETED %s'%ed.delete_asset(folder+'/SM_FieldForestFar'))
near_model=ed.load_asset(folder+'/SM_FieldForestNear');assert near_model
near_model.set_material(0,bark);near_model.set_material(1,leaf);ed.save_loaded_asset(near_model)
if 'NearGroves' in by:
    comp=by['NearGroves'].static_mesh_component
    comp.set_material(0,bark);comp.set_material(1,leaf)

# 21) 阁楼独立家具：贴图第 0 行的前三格是 oak/dark/plank，直接用原色会比嵌入式木作亮近一倍。
#     只把这三格压成参考图的深色暖木，书皮、藤编、织物和灯罩保持原色。
af_path='/Game/Mill/Attic/M_AtticFurniture'
af=ed.load_asset(af_path) if ed.does_asset_exist(af_path) else tools.create_asset('M_AtticFurniture','/Game/Mill/Attic',u.Material,u.MaterialFactoryNew())
mel.delete_all_material_expressions(af);af.set_editor_property('two_sided',True)
af.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE);af.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
aa=mel.create_material_expression(af,u.MaterialExpressionTextureSample);aa.texture=ed.load_asset('/Game/Mill/Inquiry/T_InquiryPaint')
am=mel.create_material_expression(af,u.MaterialExpressionTextureSample);am.texture=ed.load_asset('/Game/Mill/Inquiry/T_InquirySurface');am.sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS
auv=mel.create_material_expression(af,u.MaterialExpressionTextureCoordinate)
# UE 导入 FBX 会翻转 V：Blender 的 v∈[.755,.995]（第 0 行木纹）在材质里是 1-v∈[.005,.245]。
ac=custom(af,u.CustomMaterialOutputType.CMOT_FLOAT3,'float wood=smoothstep(.74,.76,1.-UV.y)*step(UV.x,.75);return lerp(C*float3(1.,.96,.92),C*float3(.675,.445,.365),wood);',C=aa,UV=auv)
assert mel.connect_material_property(ac,'',u.MaterialProperty.MP_BASE_COLOR)
ae=custom(af,u.CustomMaterialOutputType.CMOT_FLOAT3,'return K*(.10+1.5*M.b);',K=ac,M=am)
assert mel.connect_material_property(ae,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
assert mel.connect_material_property(am,'R',u.MaterialProperty.MP_ROUGHNESS)
assert mel.connect_material_property(am,'G',u.MaterialProperty.MP_METALLIC)
mel.recompile_material(af);ed.save_loaded_asset(af)
attic_names=('BookcaseLeft','BookcaseRight','Bindery','WritingDesk','GrandmaVolume','VolumeL','VolumeR','LooseLeaf','ReadingLamp','WindowConsole','ScrollBasket')
attic_meshes=set()
for fname in attic_names:
    fm=ed.load_asset('/Game/Mill/Attic/SM_'+fname)
    if fm:
        fm.set_material(0,af);ed.save_loaded_asset(fm);attic_meshes.add(fm)
for a in actors.get_all_level_actors():
    comp=getattr(a,'static_mesh_component',None)
    if comp is not None and comp.static_mesh in attic_meshes:comp.set_material(0,af)

# 22) 阁楼真建模房间：墙梁窗受光后偏白发灰，把自发光托底压掉，颜色回到参考图的暖调。
room_m=ed.load_asset('/Game/Mill/Attic/M_AtticWoodAndLime');assert room_m
mel.delete_all_material_expressions(room_m);room_m.set_editor_property('two_sided',True)
rt=mel.create_material_expression(room_m,u.MaterialExpressionTextureSample);rt.texture=ed.load_asset('/Game/Mill/Attic/T_AtticPapers');assert rt
scaled(room_m,rt,.84,u.MaterialProperty.MP_BASE_COLOR);scaled(room_m,rt,.09,u.MaterialProperty.MP_EMISSIVE_COLOR)
finish(room_m)

# 23) 道具位置：与 mill_provision_layout.py 的新位置保持一致（门房木桶不再堵在门口）。
from mill_provision_layout import sites as provision_sites
from mill_lane import ground as lane_ground
for label,(sx,sy,syaw) in provision_sites.items():
    actor=by.get(label)
    if not actor: continue
    actor.set_actor_location(u.Vector(sx,sy,lane_ground(sx,sy)),False,False)
    u.log('PROVISION_MOVED %s -> (%.0f,%.0f,%.0f)'%(label,sx,sy,lane_ground(sx,sy)))

assert levels.save_current_level()
u.log('ART_PASS_READY top=%.1f'%top)
