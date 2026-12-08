"""安装磨坊、门房的生产道具。批量安装时调用 install(by)，由调用方统一保存当前地图。"""
from pathlib import Path
import hashlib,sys
import unreal as u

root=Path(u.Paths.project_dir()).resolve()
sys.path.insert(0,str(root/'ArtSource/TripoAssets'))
from mill_provision_layout import sites,location

def install(by):
    ed=u.EditorAssetLibrary
    assets=u.AssetToolsHelpers.get_asset_tools()
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    folder='/Game/Mill/Provisions'
    ed.make_directory(folder)
    paint=ed.load_asset('/Game/Mill/Inquiry/M_InquiryPaint')
    assert paint,'缺少谷物道具共用的彩绘材质'
    for name,(_x,_y,yaw) in sites.items():
        source=root/'ArtSource/Mill/Provisions'/('SM_'+name+'.fbx')
        digest=hashlib.sha256(source.read_bytes()).hexdigest()
        path=folder+'/'+source.stem
        mesh=ed.load_asset(path) if ed.does_asset_exist(path) else None
        if not mesh or ed.get_metadata_tag(mesh,'SourceDigest')!=digest:
            opt=u.FbxImportUI()
            opt.automated_import_should_detect_type=False
            opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
            opt.import_as_skeletal=False
            opt.import_materials=False
            opt.import_textures=False
            data=opt.static_mesh_import_data
            data.combine_meshes=True;data.auto_generate_collision=False;data.generate_lightmap_u_vs=False
            task=u.AssetImportTask()
            task.filename=str(source);task.destination_path=folder;task.destination_name=source.stem
            task.options=opt;task.automated=True;task.save=True
            task.replace_existing=bool(mesh);task.replace_existing_settings=bool(mesh)
            assets.import_asset_tasks([task])
            mesh=ed.load_asset(path)
            assert mesh and task.imported_object_paths,name
            ed.set_metadata_tag(mesh,'SourceDigest',digest)
            mesh.set_material(0,paint)
            mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            assert ed.save_loaded_asset(mesh,False)
        pos=u.Vector(*location(name));rot=u.Rotator(yaw=yaw)
        actor=by.get(name)
        if not actor:
            actor=actors.spawn_actor_from_class(u.StaticMeshActor,pos,rot)
            actor.set_actor_label(name);by[name]=actor
        actor.tags=['MillAuthored',name]
        actor.set_actor_location(pos,False,False)
        actor.set_actor_rotation(rot,False)
        actor.set_actor_scale3d(u.Vector(1,1,1))
        part=actor.static_mesh_component
        part.set_static_mesh(mesh)
        part.set_material(0,paint)
        part.set_collision_profile_name('BlockAll')
        part.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
        assert part.get_material(0)==paint
        u.log('MILL_PROVISION '+name+' '+str(pos))

if __name__=='__main__':
    levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    assert levels.load_level('/Game/Mill/BremenMill')
    install({a.get_actor_label():a for a in actors.get_all_level_actors()})
    assert levels.save_current_level()
    u.log('MILL_PROVISIONS_SAVED')
