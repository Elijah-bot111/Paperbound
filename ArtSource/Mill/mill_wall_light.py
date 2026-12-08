"""让磨坊墙面受场景光照：哑光水粉质感，不再用无光照材质加自发光通道输出颜色。"""
import unreal as u


def apply_mill_wall_light():
    lib=u.EditorAssetLibrary
    edit=u.MaterialEditingLibrary
    folder='/Game/Mill/Tripo/'
    material=lib.load_asset(folder+'M_TripoMill')
    atlas=lib.load_asset(folder+'T_MillBaseColor')
    if not material or not atlas:
        raise RuntimeError('磨坊材质或原始颜色图缺失')
    prop=u.MaterialProperty
    version='LitPigment_2'
    if (lib.get_metadata_tag(material,'MillWallLighting')==version
            and material.get_editor_property('shading_model')==u.MaterialShadingModel.MSM_DEFAULT_LIT
            and atlas in edit.get_used_textures(material)
            and edit.get_material_property_input_node(material,prop.MP_BASE_COLOR) is not None
            and edit.get_material_property_input_node(material,prop.MP_EMISSIVE_COLOR) is None):
        return material

    edit.delete_all_material_expressions(material)
    material.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
    def node(cls,x,y):
        return edit.create_material_expression(material,cls,x,y)
    def connect(a,b,name,channel=''):
        if not edit.connect_material_expressions(a,channel,b,name):
            raise RuntimeError('无法连接磨坊材质 '+name)

    pigment=node(u.MaterialExpressionTextureSample,-670,-210)
    pigment.texture=atlas
    # 谷仓内壁和亮窗在贴图里是过饱和的纯黄：高光压膝并抽掉一部分饱和，回到参考图的暖橙。
    tone=node(u.MaterialExpressionCustom,-360,-210)
    pin=u.CustomInput();pin.set_editor_property('input_name','C')
    tone.set_editor_property('inputs',[pin]);tone.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    tone.set_editor_property('code','float m=max(C.r,max(C.g,C.b));float3 c=C/max(1.,m/.78);float lum=dot(c,float3(.30,.59,.11));c=lerp(c,float3(lum,lum,lum),.10);return lerp(c,float3(lum,lum,lum),saturate((m-.45)*1.6)*.45);')
    connect(pigment,tone,'C','RGB')
    # 颜色只进底色通道：朝阳面、屋檐投影和叶片影子都由场景灯光给出，背光面自然转暗。
    base=node(u.MaterialExpressionMultiply,-120,-210)
    base.set_editor_property('const_b',1.15)
    connect(tone,base,'A')
    if not edit.connect_material_property(base,'',prop.MP_BASE_COLOR):
        raise RuntimeError('无法连接磨坊底色')
    # 水粉墙面不反光：粗糙度拉满、镜面反射压到很低，斜阳不会在石头上打出塑料高光。
    rough=node(u.MaterialExpressionConstant,-120,40);rough.set_editor_property('r',.93)
    spec=node(u.MaterialExpressionConstant,-120,120);spec.set_editor_property('r',.18)
    if not edit.connect_material_property(rough,'',prop.MP_ROUGHNESS):
        raise RuntimeError('无法连接磨坊粗糙度')
    if not edit.connect_material_property(spec,'',prop.MP_SPECULAR):
        raise RuntimeError('无法连接磨坊镜面反射')
    edit.recompile_material(material)
    lib.set_metadata_tag(material,'MillWallLighting',version)
    if not lib.save_loaded_asset(material,False):
        raise RuntimeError('磨坊材质保存失败')
    return material


def bind_mill_wall(actor):
    """写入实际网格槽并清除旧演员覆盖，避免重导后读到旧材质。"""
    mat=apply_mill_wall_light()
    part=actor.static_mesh_component
    mesh=part.static_mesh
    if mesh.get_material(0)!=mat:
        mesh.set_material(0,mat)
        u.EditorAssetLibrary.save_loaded_asset(mesh,False)
    if part.get_editor_property('override_materials'):
        part.set_editor_property('override_materials',[])
    assert part.get_material(0)==mat
    return mat


def update_saved_wall():
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    assert levels.load_level('/Game/Mill/BremenMill')
    tower=next(a for a in actors.get_all_level_actors() if a.get_actor_label()=='FlourMill')
    changed_override=bool(tower.static_mesh_component.get_editor_property('override_materials'))
    bind_mill_wall(tower)
    if changed_override:
        assert levels.save_current_level()
    u.log('MILL_COLORED_HEMISPHERE_BOUND '+tower.static_mesh_component.get_material(0).get_path_name())


if __name__=='__main__':
    update_saved_wall()
