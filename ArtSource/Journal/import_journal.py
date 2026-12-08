"""将绘本底图和不来梅纪事插画按 UI 纹理导入，保留原色和纸张肌理。"""
from pathlib import Path
import unreal as u

root = Path(u.Paths.project_dir()).resolve()
for name, folder in (("T_GrandmasBook", "/Game/Paint"), ("T_BremenChronicle", "/Game/Story")):
    task = u.AssetImportTask()
    task.filename = str(root / "ArtSource" / "Journal" / (name + ".png"))
    task.destination_path = folder
    task.automated = True
    task.save = True
    task.replace_existing = True
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = u.EditorAssetLibrary.load_asset(f"{folder}/{name}")
    assert texture and task.imported_object_paths, name
    texture.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_EDITOR_ICON)
    texture.set_editor_property("mip_gen_settings", u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    texture.set_editor_property("lod_group", u.TextureGroup.TEXTUREGROUP_UI)
    texture.set_editor_property("srgb", True)
    texture.set_editor_property("never_stream", True)
    assert u.EditorAssetLibrary.save_loaded_asset(texture, False)
u.log("JOURNAL_ART_READY")
