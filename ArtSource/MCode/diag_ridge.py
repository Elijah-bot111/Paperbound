import unreal as u
ed=u.EditorAssetLibrary
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
levels.load_level('/Game/Mill/BremenMill')
want=('DistantHills','FarGroves','NearGroves','Gatehouse','FlourMill','MillMeadow','IsleSkyBowl','GateLampPost')
for a in actors.get_all_level_actors():
    lab=a.get_actor_label()
    comp=a.static_mesh_component if hasattr(a,'static_mesh_component') else None
    m=comp.static_mesh if comp else None
    nm=m.get_name() if m else ''
    if lab in want or 'Hill' in lab or 'Grove' in lab or 'Ridge' in nm or 'Meadow' in nm or 'SkyBowl' in nm:
        b=m.get_bounds() if m else None
        print('ACTOR',lab,'|loc',a.get_actor_location(),'|rot',a.get_actor_rotation(),'|scale',a.get_actor_scale3d(),'|mesh',nm,
              '|origin',(b.origin if b else None),'|extent',(b.box_extent if b else None),flush=True)
print('DIAG_DONE',flush=True)
