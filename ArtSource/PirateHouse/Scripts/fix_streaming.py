import unreal

# 起点视角在翻页后头几秒房屋发暗：先看这几张贴图的流送设置，再把开局就能看到的贴图改成常驻。
paths = [
    '/Game/PirateHouse/Tripo/T_PirateHouse',
    '/Game/PirateHouse/Den/T_DenGround',
    '/Game/PirateHouse/Den/T_DenGrass',
    '/Game/PirateHouse/Den/T_PirateDen',
]
fix = {'/Game/PirateHouse/Tripo/T_PirateHouse', '/Game/PirateHouse/Den/T_DenGround', '/Game/PirateHouse/Den/T_PirateDen'}
for p in paths:
    t = unreal.load_asset(p)
    if not t:
        print('STREAM missing', p)
        continue
    info = {
        'vt': t.get_editor_property('virtual_texture_streaming'),
        'never': t.get_editor_property('never_stream'),
        'mipgen': t.get_editor_property('mip_gen_settings'),
        'comp': t.get_editor_property('compression_settings'),
        'lod': t.get_editor_property('lod_group'),
    }
    try:
        info['size'] = (t.blueprint_get_size_x(), t.blueprint_get_size_y())
    except Exception as e:
        info['size'] = str(e)
    print('STREAM', p, info)
    if p in fix and not info['never']:
        t.set_editor_property('never_stream', True)
        unreal.EditorAssetLibrary.save_loaded_asset(t)
        print('STREAM fixed', p, 'never_stream ->', t.get_editor_property('never_stream'))

for p in ['/Game/PirateHouse/Tripo/SM_PirateHouse', '/Game/PirateHouse/Den/SM_PirateDen']:
    m = unreal.load_asset(p)
    if not m:
        print('STREAM missing', p)
        continue
    try:
        nanite = m.get_editor_property('nanite_settings').enabled
    except Exception as e:
        nanite = 'n/a ' + str(e)
    try:
        lods = m.get_num_lods()
    except Exception as e:
        lods = 'n/a'
    print('STREAM', p, 'nanite=', nanite, 'lods=', lods)
print('STREAM DONE')
