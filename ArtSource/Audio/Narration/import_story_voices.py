import os
import unreal
from pathlib import Path
root=Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))/'ArtSource/Audio/Narration/Mandarin'
tasks=[]
for path in sorted(root.glob('VO_*.wav')):
    task=unreal.AssetImportTask()
    task.filename=str(path)
    task.destination_path='/Game/Audio/Voices'
    task.destination_name=path.stem
    task.automated=True;task.replace_existing=True;task.save=True
    tasks.append(task)
assert len(tasks)==37,len(tasks)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for task in tasks:
    name='/Game/Audio/Voices/'+task.destination_name
    clip=unreal.load_asset(name)
    assert clip and clip.get_editor_property('duration')>.1,name
    compression=clip.get_editor_property('sound_asset_compression_type')
    if hasattr(type(compression),'PCM'):
        clip.set_editor_property('sound_asset_compression_type',type(compression).PCM)
    clip.set_editor_property('looping',False)
    unreal.EditorAssetLibrary.save_asset(name)
unreal.log('PAPERBOUND_VOICES_IMPORTED '+str(len(tasks)))
