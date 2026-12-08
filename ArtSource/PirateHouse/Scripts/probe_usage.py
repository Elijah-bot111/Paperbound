"""探查程序化网格材质用法标记的设置方式。"""
import unreal as u

mel = u.MaterialEditingLibrary
ed = u.EditorAssetLibrary
tools = u.AssetToolsHelpers.get_asset_tools()


def log(msg):
    u.log('USAGEPROBE ' + msg)


log('MEL ' + ','.join(sorted(n for n in dir(mel) if 'usage' in n.lower())))
log('MAT ' + ','.join(sorted(n for n in dir(u.Material) if 'procedural' in n.lower())))
try:
    log('ENUM ' + ','.join(n for n in dir(u.MaterialUsage) if n.startswith('MATUSAGE')))
except Exception as ex:
    log('NOENUM ' + str(ex)[:160])

mat = tools.create_asset('M_TmpProbe', '/Game/PirateHouse/Den', u.Material, u.MaterialFactoryNew())
names = ['used_with_procedural_mesh', 'b_used_with_procedural_mesh', 'used_with_procedural_meshes']
for name in names:
    try:
        log('GET %s = %s' % (name, mat.get_editor_property(name)))
    except Exception as ex:
        log('GETFAIL %s :: %s' % (name, str(ex)[:140]))
if hasattr(mel, 'set_material_usage'):
    for enum_name in ['MATUSAGE_PROCEDURAL_MESH', 'MATUSAGE_PROCEDURAL_MESHES']:
        try:
            usage = getattr(u.MaterialUsage, enum_name)
            ok = mel.set_material_usage(mat, usage)
            log('SETUSAGE %s -> %s' % (enum_name, ok))
        except Exception as ex:
            log('SETUSAGEFAIL %s :: %s' % (enum_name, str(ex)[:160]))
else:
    log('NO set_material_usage')
for name in names:
    try:
        log('AFTER %s = %s' % (name, mat.get_editor_property(name)))
    except Exception as ex:
        pass

clay = ed.load_asset('/Game/Paint/StoryClay')
if clay:
    for name in names:
        try:
            log('CLAY %s = %s' % (name, clay.get_editor_property(name)))
        except Exception as ex:
            log('CLAYFAIL %s :: %s' % (name, str(ex)[:100]))
ed.delete_asset('/Game/PirateHouse/Den/M_TmpProbe')
log('PROBE_DONE')
