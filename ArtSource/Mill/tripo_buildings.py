"""安装带有原始颜色贴图的 Tripo 磨坊，保留关卡里独立旋转的风叶。"""
from pathlib import Path
import sys
import unreal as u

def apply_mill(root):
    lib = u.EditorAssetLibrary
    folder = '/Game/Mill/Tripo'
    src = Path(root) / 'TripoMill'
    lib.make_directory(folder)
    tools = u.AssetToolsHelpers.get_asset_tools()

    def import_asset(name, ext, options=None):
        path = folder + '/' + name
        task = u.AssetImportTask()
        task.filename = str(src / (name + ext))
        task.destination_path = folder
        task.destination_name = name
        task.automated = True
        task.save = True
        task.replace_existing = True
        if options:
            task.options = options
        tools.import_asset_tasks([task])
        asset = lib.load_asset(path)
        if not asset or not task.imported_object_paths:
            raise RuntimeError('导入失败 ' + path)
        return asset

    mesh_path = folder + '/SM_TripoMill'
    mat_path = folder + '/M_TripoMill'
    if lib.does_asset_exist(mesh_path) and lib.does_asset_exist(mat_path):
        mesh = lib.load_asset(mesh_path)
    else:
        opt = u.FbxImportUI()
        opt.automated_import_should_detect_type = False
        opt.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        opt.import_as_skeletal = False
        opt.import_materials = False
        opt.import_textures = False
        settings = opt.static_mesh_import_data
        settings.combine_meshes = True
        settings.generate_lightmap_u_vs = False
        settings.auto_generate_collision = False
        mesh = import_asset('SM_TripoMill', '.fbx', opt)
        import_asset('T_MillBaseColor', '.jpg')
        mat = lib.load_asset(mat_path) if lib.does_asset_exist(mat_path) else tools.create_asset('M_TripoMill', folder, u.Material, u.MaterialFactoryNew())
        mesh.set_material(0, mat)
        lib.save_loaded_asset(mat)
        lib.save_loaded_asset(mesh)
    bounds = mesh.get_bounding_box()
    if not 335 < bounds.max.z - bounds.min.z < 350:
        raise RuntimeError('磨坊高度异常 ' + str(bounds))
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    lookup = {a.get_actor_label(): a for a in actors.get_all_level_actors()}
    tower, sails = lookup['FlourMill'], lookup['Sails']
    fitted=lib.load_asset(folder+'/SM_MillFacade') if lib.does_asset_exist(folder+'/SM_MillFacade') else None
    tower.static_mesh_component.set_static_mesh(fitted or mesh)
    from mill_wall_light import bind_mill_wall
    bind_mill_wall(tower)
    if fitted:
        # 已建成的关卡继续沿门槛和风轴对齐，单独重导原始网格也不会重置尺寸。
        sys.path.insert(0,str(Path(root).parent/'TripoAssets'))
        from mill_scale import mill_origin,mill_unit,sail_origin,sail_scale
        tower.set_actor_location(u.Vector(*mill_origin),False,False)
        tower.set_actor_scale3d(u.Vector(mill_unit,mill_unit,mill_unit))
        sails.set_actor_location(u.Vector(*sail_origin),False,False)
        sails.set_actor_scale3d(u.Vector(*sail_scale))
    else:
        # 首次从空工程引入时只有 Tripo 原始网格，下一步安装已配准的立面。
        tower.set_actor_location(u.Vector(1350,216,179),False,False)
        sails.set_actor_location(u.Vector(1350-99.7,216+22.5,179+268.25),False,False)
    # 新网格自带右侧作坊，两栋房在同一地块上会重叠。
    if 'MillerHouse' in lookup:
        actors.destroy_actor(lookup['MillerHouse'])
    u.log('TRIPO_MILL_PLACED ' + str(bounds) + ' ' + mesh.get_path_name())

