"""列出关卡里每个静态网格材质是否接了自发光通道，以及使用它的演员。"""
import unreal as u
mel=u.MaterialEditingLibrary
levels=u.get_editor_subsystem(u.LevelEditorSubsystem); actors=u.get_editor_subsystem(u.EditorActorSubsystem)
assert levels.load_level('/Game/Mill/BremenMill')
rows={}
for a in actors.get_all_level_actors():
    comp=a.get_component_by_class(u.StaticMeshComponent)
    if not comp or not comp.static_mesh: continue
    label=a.get_actor_label()
    for i in range(comp.get_num_materials()):
        m=comp.get_material(i)
        if not m: continue
        row=rows.setdefault(m.get_name(),{'actors':set(),'shading':'?','emissive':False,'base':False})
        row['actors'].add(label)
        try: row['shading']=str(m.get_editor_property('shading_model')).split('.')[-1]
        except Exception as e: row['shading']='n/a'
        try: row['emissive']=mel.get_material_property_input_node(m,u.MaterialProperty.MP_EMISSIVE_COLOR) is not None
        except Exception as e: pass
        try: row['base']=mel.get_material_property_input_node(m,u.MaterialProperty.MP_BASE_COLOR) is not None
        except Exception as e: pass
for name in sorted(rows):
    r=rows[name]
    print('EMISSIVE_AUDIT %-24s shading=%-14s emissive=%-5s base=%-5s actors=%s'%(name,r['shading'],r['emissive'],r['base'],','.join(sorted(r['actors'])[:8])))
