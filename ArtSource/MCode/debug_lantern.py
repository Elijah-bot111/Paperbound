import unreal as u
ed=u.EditorAssetLibrary;mel=u.MaterialEditingLibrary
m=ed.load_asset('/Game/Mill/Tripo/M_GateLanternGlow')
print('MAT',m, m.get_editor_property('shading_model'), m.get_editor_property('blend_mode'))
print('NUM',mel.get_num_material_expressions(m))
for e in mel.get_material_expressions(m) if hasattr(mel,'get_material_expressions') else []:
    print('EXPR',e.get_class().get_name())
t=ed.load_asset('/Game/Mill/Tripo/T_GateLantern')
print('TEX',t,t.get_editor_property('srgb') if t else None,t.get_editor_property('compression_settings') if t else None)
mesh=ed.load_asset('/Game/Mill/Tripo/SM_GateLantern')
print('MESH_MAT',mesh.get_material(0))
actors=u.get_editor_subsystem(u.EditorActorSubsystem);levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
levels.load_level('/Game/Mill/BremenMill')
for a in actors.get_all_level_actors():
    if a.get_actor_label()=='GateLampPost':
        c=a.static_mesh_component
        print('ACTOR',c.static_mesh,c.get_material(0),c.get_num_materials(),c.get_editor_property('override_materials'))
u.log('DEBUG_DONE')
