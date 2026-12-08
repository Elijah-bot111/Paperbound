"""导出 /Game/Mill/BremenMill 的全部演员（位置、朝向、缩放、标签、网格与材质），用于机位设计与改动基线。
用法：UnrealEditor-Cmd.exe <uproject> -ExecutePythonScript=<本文件> -unattended -nop4 -nosplash -NoSound -RenderOffscreen
"""
import json
import unreal as u


def linear_rgb(c):
    """兼容 FColor(0-255) 与 FLinearColor(0-1) 两种返回。"""
    if hasattr(c, 'to_linear'):
        return [round(v, 3) for v in c.to_linear()]
    return [round(c.r / 255.0, 3), round(c.g / 255.0, 3), round(c.b / 255.0, 3)]


def main():
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    assert levels.load_level('/Game/Mill/BremenMill'), '无法载入不来梅关卡'
    rows = []
    for a in actors.get_all_level_actors():
        loc = a.get_actor_location()
        rot = a.get_actor_rotation()
        scale = a.get_actor_scale3d()
        row = {
            'label': a.get_actor_label(),
            'class': a.get_class().get_name(),
            'path': a.get_path_name(),
            'loc': [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)],
            'rot': [round(rot.pitch, 1), round(rot.yaw, 1), round(rot.roll, 1)],
            'scale': [round(scale.x, 3), round(scale.y, 3), round(scale.z, 3)],
            'tags': [str(t) for t in a.tags],
            'hidden': bool(a.get_editor_property('bHidden')),
            'editor_only': bool(a.get_editor_property('is_editor_only_actor')),
        }
        comps = a.get_components_by_class(u.StaticMeshComponent)
        if comps:
            c = comps[0]
            mesh = c.get_editor_property('static_mesh')
            row['mesh'] = mesh.get_path_name() if mesh else None
            row['tris'] = mesh.get_num_triangles(0) if mesh else 0
            mats = []
            for i in range(c.get_num_materials()):
                m = c.get_material(i)
                mats.append(m.get_path_name() if m else None)
            row['materials'] = mats
            row['cast_shadow'] = bool(c.get_editor_property('cast_shadow'))
            row['mobility'] = str(c.get_editor_property('mobility'))
        light = a.get_component_by_class(u.LightComponent)
        if light:
            row['light'] = {
                'class': light.get_class().get_name(),
                'intensity': light.get_editor_property('intensity'),
                'color': linear_rgb(light.get_editor_property('light_color')),
                'cast_shadows': bool(light.get_editor_property('cast_shadows')),
            }
        cam = a.get_component_by_class(u.CameraComponent)
        if cam:
            row['camera'] = {'fov': cam.get_editor_property('field_of_view')}
        rows.append(row)
    out = u.Paths.project_dir() + 'Saved/MCode/level_actors.json'
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    u.log('MCODE_DUMP_WRITTEN %s actors=%d' % (out, len(rows)))


if __name__ == '__main__':
    main()
