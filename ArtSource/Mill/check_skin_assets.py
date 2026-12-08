import unreal as u
ed=u.EditorAssetLibrary
m=ed.load_asset('/Game/Characters/Ahe/SK_Ahe')
paint=ed.load_asset('/Game/Mill/M_Gouache')
paint.set_editor_property('used_with_skeletal_mesh',True);u.MaterialEditingLibrary.recompile_material(paint);ed.save_loaded_asset(paint,False)
mats=list(m.get_editor_property('materials'))
for i,slot in enumerate(mats):
    slot.set_editor_property('material_interface',paint)
    mats[i]=slot
m.set_editor_property('materials',mats)
assert m.get_editor_property('materials')[0].get_editor_property('material_interface')
ed.save_loaded_asset(m,False)

for sm in m.get_editor_property('materials'):
    mat=sm.get_editor_property('material_interface')
    u.log('SKIN_SLOT '+str(sm.get_editor_property('material_slot_name'))+' '+str(mat.get_path_name() if mat else 'None'))
material=ed.load_asset('/Game/Mill/M_Gouache');u.log('SKIN_USAGE '+str(material.get_editor_property('used_with_skeletal_mesh')))
sk=m.get_editor_property('skeleton')
modifier=u.SkeletonModifier();modifier.set_skeletal_mesh(m)
u.log('SKIN_BONES '+str(modifier.get_all_bone_names()))
