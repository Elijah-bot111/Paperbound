"""核对关卡里的点光与磨坊材质当前状态。"""
import unreal as u
mel=u.MaterialEditingLibrary
levels=u.get_editor_subsystem(u.LevelEditorSubsystem); actors=u.get_editor_subsystem(u.EditorActorSubsystem)
assert levels.load_level('/Game/Mill/BremenMill')
for a in actors.get_all_level_actors():
    if isinstance(a,u.PointLight):
        c=a.point_light_component
        print('POINTLIGHT %-20s loc=(%.0f,%.0f,%.0f) intensity=%.2f radius=%.0f shadows=%s invsq=%s' % (
            a.get_actor_label(), a.get_actor_location().x, a.get_actor_location().y, a.get_actor_location().z,
            c.get_editor_property('intensity'), c.get_editor_property('attenuation_radius'),
            c.get_editor_property('cast_shadows'), c.get_editor_property('use_inverse_squared_falloff')))
m=u.EditorAssetLibrary.load_asset('/Game/Mill/Tripo/M_TripoMill')
print('MILLMAT shading=%s tag=%s' % (m.get_editor_property('shading_model'),
      u.EditorAssetLibrary.get_metadata_tag(m,'MillWallLighting')))
for name,prop in [('BASE',u.MaterialProperty.MP_BASE_COLOR),('EMISSIVE',u.MaterialProperty.MP_EMISSIVE_COLOR),
                  ('ROUGH',u.MaterialProperty.MP_ROUGHNESS),('SPEC',u.MaterialProperty.MP_SPECULAR)]:
    node=mel.get_material_property_input_node(m,prop)
    extra=''
    if node is not None:
        try: extra=' const_b=%s' % node.get_editor_property('const_b')
        except Exception: pass
    print('MILLMAT %-8s node=%s%s' % (name, type(node).__name__ if node else None, extra))
g=u.EditorAssetLibrary.load_asset('/Game/Mill/Tripo/M_Gatehouse')
for name,prop in [('BASE',u.MaterialProperty.MP_BASE_COLOR),('EMISSIVE',u.MaterialProperty.MP_EMISSIVE_COLOR)]:
    node=mel.get_material_property_input_node(g,prop)
    print('GATEMAT %-8s node=%s' % (name, type(node).__name__ if node else None))
