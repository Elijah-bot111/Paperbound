"""近景质感：树叶提亮、提灯发光并加一盏暖色点光、溪水加浪花。"""
import sys
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve()
sys.path.insert(0,str(root/'ArtSource'/'Mill'))
ed=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();mel=u.MaterialEditingLibrary
actors=u.get_editor_subsystem(u.EditorActorSubsystem);levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
folder='/Game/Mill/Tripo'
def tinted(name,tex,base,em,mask=False,color=(1,1,1)):
    path=folder+'/'+name
    m=ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True)
    sample=mel.create_material_expression(m,u.MaterialExpressionTextureSample);sample.texture=tex
    if mask:
        m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED);m.set_editor_property('opacity_mask_clip_value',.33)
        assert mel.connect_material_property(sample,'A',u.MaterialProperty.MP_OPACITY_MASK)
    for amount,out in [(base,u.MaterialProperty.MP_BASE_COLOR),(em,u.MaterialProperty.MP_EMISSIVE_COLOR)]:
        mul=mel.create_material_expression(m,u.MaterialExpressionMultiply);mul.set_editor_property('const_b',amount)
        tint=mel.create_material_expression(m,u.MaterialExpressionConstant3Vector)
        tint.set_editor_property('constant',u.LinearColor(color[0],color[1],color[2],1))
        mul2=mel.create_material_expression(m,u.MaterialExpressionMultiply)
        assert mel.connect_material_expressions(sample,'',mul,'A') and mel.connect_material_expressions(mul,'',mul2,'A')
        assert mel.connect_material_expressions(tint,'',mul2,'B') and mel.connect_material_property(mul2,'',out)
    rough=mel.create_material_expression(m,u.MaterialExpressionConstant);rough.r=.93;mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    mel.recompile_material(m);ed.save_loaded_asset(m);return m
# 树冠在逆光下要有透亮的黄绿，而不是一团深橄榄色。
tinted('M_FieldLeaf',ed.load_asset(folder+'/T_OakSprig'),.86,.33,True,(1.10,1.06,.84))
# 提灯单独一份发光材质，篱笆继续用原来的哑光版本。
glow=tinted('M_GateLanternGlow',ed.load_asset(folder+'/T_GateLantern'),.53,2.7,False,(1.,.86,.62))
lantern=ed.load_asset(folder+'/SM_GateLantern');lantern.set_material(0,glow);ed.save_loaded_asset(lantern)
from stream_material import running_brook
running_brook(folder,ed.load_asset(folder+'/T_DuskClouds'))
assert levels.load_level('/Game/Mill/BremenMill')
by={a.get_actor_label():a for a in actors.get_all_level_actors()}
by['GateLampPost'].static_mesh_component.set_material(0,glow)
bounds=lantern.get_bounds();top=bounds.origin.z+bounds.extent.z
old=by.get('GateLampGlow')
if old:actors.destroy_actor(old)
lamp=actors.spawn_actor_from_class(u.PointLight,u.Vector(37,304,top-52))
lamp.set_actor_label('GateLampGlow');lamp.tags=['MillAuthored','GateLampGlow']
lc=lamp.point_light_component
lc.set_mobility(u.ComponentMobility.MOVABLE);lc.set_light_color(u.LinearColor(1.,.70,.40,1));lc.set_intensity(2.4)
lc.set_editor_property('use_inverse_squared_falloff',False);lc.set_attenuation_radius(560.);lc.set_cast_shadows(False)
assert levels.save_current_level()
u.log('LOOK_PASS_READY')
