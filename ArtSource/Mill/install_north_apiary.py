"""直接执行仅导入资产。地图装配器可调用 install(by)，由装配器统一保存关卡。"""
import hashlib
import sys
from pathlib import Path
import unreal as u

here=Path(u.Paths.project_dir()).resolve()/'ArtSource/Mill'
sys.path.insert(0,str(here))
from mill_apiary_sites import origin, sites
from mill_lane import ground

folder='/Game/Mill/Apiary'
ed=u.EditorAssetLibrary

def prepare_assets():
    ed.make_directory(folder)
    paint=ed.load_asset('/Game/Mill/Inquiry/M_InquiryPaint')
    assert paint,'北坡蜂场需要共用彩绘材质'
    meshes={}
    for name in sites:
        file=here/'Apiary'/('SM_'+name+'.fbx')
        digest=hashlib.sha256(file.read_bytes()).hexdigest()
        dest=folder+'/'+file.stem
        mesh=ed.load_asset(dest) if ed.does_asset_exist(dest) else None
        if not mesh or ed.get_metadata_tag(mesh,'SourceDigest')!=digest:
            opt=u.FbxImportUI()
            opt.automated_import_should_detect_type=False
            opt.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
            opt.import_as_skeletal=False
            opt.import_materials=False
            opt.import_textures=False
            data=opt.static_mesh_import_data
            data.combine_meshes=True
            data.auto_generate_collision=False
            data.generate_lightmap_u_vs=False
            task=u.AssetImportTask()
            task.filename=str(file);task.destination_path=folder;task.destination_name=file.stem
            task.options=opt;task.automated=True;task.save=True
            task.replace_existing=bool(mesh);task.replace_existing_settings=bool(mesh)
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            mesh=ed.load_asset(dest)
            assert mesh and task.imported_object_paths,name
            mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            ed.set_metadata_tag(mesh,'SourceDigest',digest)
            mesh.set_material(0,paint)
            assert ed.save_loaded_asset(mesh,False)
        assert mesh.get_material(0)==paint
        bounds=mesh.get_bounding_box()
        assert 73<bounds.max.z<120 and bounds.min.z<1,(name,bounds)
        u.log('NORTH_APIARY_ASSET '+name+' bounds='+str(bounds)+' xyz='+str(origin(name)))
        meshes[name]=mesh
    return meshes

def install(by):
    subsystem=u.get_editor_subsystem(u.EditorActorSubsystem)
    def place(name,mesh,material,xyz,yaw,size,solid):
        loc=u.Vector(*xyz);rot=u.Rotator(yaw=yaw)
        actor=by.get(name)
        if not actor:
            actor=subsystem.spawn_actor_from_class(u.StaticMeshActor,loc,rot)
            actor.set_actor_label(name)
            by[name]=actor
        actor.tags=['MillAuthored',name]
        actor.set_actor_location(loc,False,False);actor.set_actor_rotation(rot,False)
        actor.set_actor_scale3d(u.Vector(size,size,size))
        part=actor.static_mesh_component
        part.set_static_mesh(mesh);part.set_material(0,material)
        part.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
        part.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY if solid else u.CollisionEnabled.NO_COLLISION)
    for name,mesh in prepare_assets().items():
        place(name,mesh,mesh.get_material(0),origin(name),sites[name][2],1.,True)
    # 花沿顺着蜂箱外侧延伸，留白的中间通道不种植物。复用磨坊小路原有的紫花和白花。
    flowers=(
        ('CedarLavender','Lavender',-504.,1429.,.23,31.),
        ('CedarFieldDaisies','Daisies',-519.,1438.,.15,125.),
        ('LacedLavender','Lavender',-444.,1694.,.21,74.),
        ('LacedFieldDaisies','Daisies',-463.,1684.,.15,183.),
        ('HeatherFieldDaisies','Daisies',-225.,1411.,.13,257.),
    )
    for label,kind,x,y,size,yaw in flowers:
        tag='Apiary'+label
        mesh=ed.load_asset('/Game/Mill/Tripo/SM_Painted'+kind)
        assert mesh,kind
        mat=ed.load_asset('/Game/Mill/Tripo/M_'+kind)
        assert mat,kind
        place(tag,mesh,mat,(x,y,ground(x,y)-.75),yaw,size,False)

if __name__=='__main__':
    prepare_assets()
    u.log('NORTH_APIARY_IMPORTED_NO_MAP_EDITS')
