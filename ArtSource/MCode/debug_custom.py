import unreal as u
ed=u.EditorAssetLibrary;mel=u.MaterialEditingLibrary
folder='/Game/Mill/Tripo';name='M_DebugCustom';path=folder+'/'+name
m=ed.load_asset(path) if ed.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew())
mel.delete_all_material_expressions(m)
def dump(tag,node):
    names=[str(n) for n in mel.get_material_expression_input_names(node)]
    linked=mel.get_inputs_for_material_expression(m,node)
    u.log('DBG %s names=%s linked=%d'%(tag,names,len(linked)))
def src():return mel.create_material_expression(m,u.MaterialExpressionWorldPosition)
def custom(tag,keys):
    s=mel.create_material_expression(m,u.MaterialExpressionCustom);pins=[]
    for k in keys:
        i=u.CustomInput();i.set_editor_property('input_name',k);pins.append(i)
    s.set_editor_property('inputs',pins);s.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3);s.set_editor_property('code','return P;')
    dump(tag+' start',s)
    for k in keys:
        mel.connect_material_expressions(src(),'',s,k)
        dump(tag+' after '+k,s)
    return s
a=custom('A',['P'])
b=custom('B',['P','Q'])
dump('A final',a);dump('B final',b)
mel.connect_material_property(a,'',u.MaterialProperty.MP_BASE_COLOR)
dump('A after prop',a)
mel.recompile_material(m)
u.log('DBG_DONE')
