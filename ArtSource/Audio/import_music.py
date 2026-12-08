import os
import unreal

root = unreal.Paths.project_dir()
src = os.path.join(root, 'ArtSource', 'Audio', 'Loops')
names = ['M_Title', 'M_Attic', 'M_Mill', 'M_Ending']
tasks = []
for n in names:
    path = os.path.join(src, n + '.wav')
    if not os.path.exists(path):
        print('MUSIC_SKIP_MISSING', n)
        continue
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = '/Game/Audio/Music'
    t.destination_name = n
    t.replace_existing = True
    t.automated = True
    t.save = True
    tasks.append(t)
if tasks:
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for n in names:
    w = unreal.load_asset('/Game/Audio/Music/' + n)
    if not w:
        continue
    # PCM needs no decoder; the editor build has no BINKA decoder under -NoSound and logs an ensure.
    try:
        current = w.get_editor_property('compression_settings')
        print('MUSIC_COMPRESSION_BEFORE', n, current, type(current).__name__)
        for candidate in ('PCM',):
            if hasattr(type(current), candidate):
                w.set_editor_property('compression_settings', getattr(type(current), candidate))
                break
    except Exception as error:
        print('MUSIC_COMPRESSION_PROBE_FAILED', n, error)
    w.set_editor_property('looping', True)
    unreal.EditorAssetLibrary.save_asset('/Game/Audio/Music/' + n)
    print('MUSIC_IMPORTED', n, w.get_editor_property('duration'), w.get_editor_property('looping'))
print('MUSIC_IMPORT_DONE')
