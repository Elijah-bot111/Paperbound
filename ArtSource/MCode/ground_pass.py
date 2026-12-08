"""把重新烘焙的地表图导入并刷新草甸材质。"""
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve()
ed=u.EditorAssetLibrary;tools=u.AssetToolsHelpers.get_asset_tools();mel=u.MaterialEditingLibrary
folder='/Game/Mill/Tripo';name='T_MillRoadSurface'
task=u.AssetImportTask();task.filename=str(root/'ArtSource'/'TripoAssets'/(name+'.jpg'));task.destination_path=folder;task.destination_name=name
task.automated=True;task.save=True;task.replace_existing=True;task.replace_existing_settings=True
tools.import_asset_tasks([task]);tex=ed.load_asset(folder+'/'+name);assert tex
m=ed.load_asset(folder+'/M_PathField')
mel.delete_all_material_expressions(m);m.set_editor_property('two_sided',True)
sample=mel.create_material_expression(m,u.MaterialExpressionTextureSample);sample.texture=tex
for amount,out in [(.65,u.MaterialProperty.MP_BASE_COLOR),(.34,u.MaterialProperty.MP_EMISSIVE_COLOR)]:
    mul=mel.create_material_expression(m,u.MaterialExpressionMultiply)
    value=mel.create_material_expression(m,u.MaterialExpressionConstant);value.set_editor_property('r',amount)
    mel.connect_material_expressions(value,'',mul,'B');mel.connect_material_expressions(sample,'',mul,'A');mel.connect_material_property(mul,'',out)
rough=mel.create_material_expression(m,u.MaterialExpressionConstant);rough.r=.93;mel.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(m);ed.save_loaded_asset(m)
u.log('GROUND_PASS_READY')
