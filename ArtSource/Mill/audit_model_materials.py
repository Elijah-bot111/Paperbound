"""逐一核对项目网格的材质、纹理及关卡内实际使用的覆盖材质。"""
import unreal as u,json,sys
from pathlib import Path
root=Path(u.Paths.project_dir()).resolve();out=root/'Saved/TripoChecks/TextureReview.json'
ed=u.EditorAssetLibrary;reg=u.AssetRegistryHelpers.get_asset_registry();reg.search_all_assets(True)
static=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);actor_sub=u.get_editor_subsystem(u.EditorActorSubsystem)
materials={};rows=[];instances=[];issues=[];overrides={}
def mat_info(m):
    if not m:return None
    path=m.get_path_name()
    if path in materials:return path
    textures=[]
    if isinstance(m,u.Material):
        textures=[t for t in u.MaterialEditingLibrary.get_used_textures(m) if t]
    elif isinstance(m,u.MaterialInstanceConstant):
        parent=m.get_editor_property('parent')
        if parent:mat_info(parent)
        textures=[u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(m,n) for n in u.MaterialEditingLibrary.get_texture_parameter_names(m)]
        textures=[t for t in textures if t]
    record={'textures':[]}
    for t in textures:
        info={'path':t.get_path_name()}
        if isinstance(t,u.Texture2D):
            info['size']=[t.blueprint_get_size_x(),t.blueprint_get_size_y()]
            if min(info['size'])<=0:issues.append(['emptyTexture',path,info])
        record['textures'].append(info)
    materials[path]=record
    return path
def unresolved(slots):return [i for i,s in enumerate(slots) if not s or 'DefaultMaterial.' in s or 'WorldGridMaterial.' in s]
# 各章共用同一个磨坊场景，也核查运行时按章启用的三个房间资产。
level=u.get_editor_subsystem(u.LevelEditorSubsystem);assert level.load_level('/Game/Mill/BremenMill')
for a in actor_sub.get_all_level_actors():
    for c in a.get_components_by_class(u.StaticMeshComponent):
        mesh=c.get_editor_property('static_mesh')
        if not mesh:continue
        p=mesh.get_path_name();slots=[mat_info(m) for m in c.get_materials()]
        overrides.setdefault(p,[]).append(slots)
        instances.append({'actor':a.get_actor_label(),'mesh':p,'slots':slots})
        for i in unresolved(slots):issues.append(['sceneSlot',a.get_actor_label(),p,i])
for data in reg.get_assets_by_path('/Game',recursive=True):
    typ=str(data.asset_class_path.asset_name)
    if typ not in ('StaticMesh','SkeletalMesh'):continue
    obj=data.get_asset();p=obj.get_path_name();rec={'mesh':p,'type':typ}
    slots=[mat_info(s.get_editor_property('material_interface')) for s in obj.get_editor_property('static_materials' if typ=='StaticMesh' else 'materials')]
    rec['slots']=slots
    if typ=='StaticMesh':rec['uv']=static.get_num_uv_channels(obj,0)
    rec['scene_uses']=len(overrides.get(p,[]))
    for i in unresolved(slots):issues.append(['assetSlot',p,i])
    rows.append(rec)
out.write_text(json.dumps(dict(meshes=rows,instances=instances,materials=materials,issues=issues),ensure_ascii=False,indent=2),encoding='utf8')
u.log('TEXTURE_REVIEW '+str((len(rows),len(instances),len(materials),len(issues))))
