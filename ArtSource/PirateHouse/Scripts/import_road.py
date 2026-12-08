from pathlib import Path
import unreal as u

# 强盗屋院子泥土地面的延迟贴花材质：按世界坐标取样，贴花盒的朝向不影响贴图方向。
root = Path(u.Paths.project_dir()).resolve()
src = root / 'ArtSource' / 'PirateHouse' / 'Den'
folder = '/Game/PirateHouse/Den'
ed = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()

# 与 DenLayout.h 的锚点和 make_road.py 的覆盖范围一致
ANCHOR_X, ANCHOR_Y = -2200., 0.
X0, X1, Y0, Y1 = -480., 1120., -520., 640.


def log(msg):
    u.log('ROADIMPORT ' + msg)


task = u.AssetImportTask()
task.filename = str(src / 'T_DenRoad.png')
task.destination_path = folder
task.destination_name = 'T_DenRoad'
task.replace_existing = True
task.automated = True
task.save = True
tools.import_asset_tasks([task])
tex = ed.load_asset(folder + '/T_DenRoad')
assert tex, 'T_DenRoad'
tex.set_editor_property('never_stream', True)
tex.set_editor_property('address_x',u.TextureAddress.TA_CLAMP)
tex.set_editor_property('address_y',u.TextureAddress.TA_CLAMP)
assert ed.save_loaded_asset(tex, False)
log('TEXTURE T_DenRoad %dx%d' % (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()))

path = folder + '/M_DenRoad'
mat = ed.load_asset(path) if ed.does_asset_exist(path) else tools.create_asset('M_DenRoad', folder, u.Material, u.MaterialFactoryNew())
mel.delete_all_material_expressions(mat)
mat.set_editor_property('material_domain', u.MaterialDomain.MD_DEFERRED_DECAL)
mat.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)

wp = mel.create_material_expression(mat, u.MaterialExpressionWorldPosition)
corner = mel.create_material_expression(mat, u.MaterialExpressionConstant2Vector)
corner.set_editor_property('r', ANCHOR_X + X0)
corner.set_editor_property('g', ANCHOR_Y + Y0)
sub = mel.create_material_expression(mat, u.MaterialExpressionSubtract)
if not mel.connect_material_expressions(wp, 'XY', sub, 'A'):
    mask = mel.create_material_expression(mat, u.MaterialExpressionComponentMask)
    mask.set_editor_property('r', True)
    mask.set_editor_property('g', True)
    mask.set_editor_property('b', False)
    mask.set_editor_property('a', False)
    assert mel.connect_material_expressions(wp, '', mask, '')
    assert mel.connect_material_expressions(mask, '', sub, 'A')
assert mel.connect_material_expressions(corner, '', sub, 'B')


def axis(du, dv):
    node = mel.create_material_expression(mat, u.MaterialExpressionConstant2Vector)
    node.set_editor_property('r', du)
    node.set_editor_property('g', dv)
    dot = mel.create_material_expression(mat, u.MaterialExpressionDotProduct)
    assert mel.connect_material_expressions(sub, '', dot, 'A')
    assert mel.connect_material_expressions(node, '', dot, 'B')
    return dot


app = mel.create_material_expression(mat, u.MaterialExpressionAppendVector)
assert mel.connect_material_expressions(axis(1. / (X1 - X0), 0.), '', app, 'A')
assert mel.connect_material_expressions(axis(0., 1. / (Y1 - Y0)), '', app, 'B')

sample = mel.create_material_expression(mat, u.MaterialExpressionTextureSample)
sample.set_editor_property('texture', tex)
assert mel.connect_material_expressions(app, '', sample, 'UVs') or mel.connect_material_expressions(app, '', sample, 'Coordinates')
assert mel.connect_material_property(sample, 'RGB', u.MaterialProperty.MP_BASE_COLOR)
assert mel.connect_material_property(sample, 'A', u.MaterialProperty.MP_OPACITY)
rough = mel.create_material_expression(mat, u.MaterialExpressionConstant)
rough.set_editor_property('r', .95)
assert mel.connect_material_property(rough, '', u.MaterialProperty.MP_ROUGHNESS)
spec = mel.create_material_expression(mat, u.MaterialExpressionConstant)
spec.set_editor_property('r', .25)
assert mel.connect_material_property(spec, '', u.MaterialProperty.MP_SPECULAR)
mel.recompile_material(mat)
assert ed.save_loaded_asset(mat, False)
log('ROAD_IMPORT_DONE')
