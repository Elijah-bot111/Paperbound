"""给土地、橡树树皮和叶簇建立独立原生材质，纹理固定在三维场景中。"""
import unreal as u
def create_surface_materials(root,folder):
    assets=u.AssetToolsHelpers.get_asset_tools();ed=u.EditorAssetLibrary;mel=u.MaterialEditingLibrary
    result={}
    for key in ['MeadowWash','OakSpray','OakBark']:
        task=u.AssetImportTask();task.filename=str(root/(key+'.png'));task.destination_path=folder;task.automated=True;task.replace_existing=True;task.save=True
        assets.import_asset_tasks([task]); tex=ed.load_asset(folder+'/'+key)
        name='M_'+key
        m=ed.load_asset(folder+'/'+name) if ed.does_asset_exist(folder+'/'+name) else assets.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
        m.set_editor_property('two_sided',True);mel.delete_all_material_expressions(m)
        def node(klass):return mel.create_material_expression(m,klass)
        sample=node(u.MaterialExpressionTextureSample);sample.set_editor_property('texture',tex)
        if key=='OakSpray':
            m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
            m.set_editor_property('opacity_mask_clip_value',.4)
            mel.connect_material_property(sample,'A',u.MaterialProperty.MP_OPACITY_MASK)
        def tint(amount,pin):
            mult=node(u.MaterialExpressionMultiply);mult.set_editor_property('const_b',amount);mel.connect_material_expressions(sample,'RGB',mult,'A');mel.connect_material_property(mult,'',pin)
        tint(.59 if key=='MeadowWash' else .68,u.MaterialProperty.MP_BASE_COLOR)
        tint(.43 if key=='MeadowWash' else .49,u.MaterialProperty.MP_EMISSIVE_COLOR)
        rough=node(u.MaterialExpressionConstant);rough.set_editor_property('r',.94);mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
        mel.recompile_material(m);ed.save_loaded_asset(m,False);result[key]=m
    return result
