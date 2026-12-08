"""把挡住磨坊视线的两棵小林斑树移到坡地两侧，并隐藏与新天空冲突的彩绘背景筒。"""
import unreal as u
sub=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert sub.load_level('/Game/Mill/BremenMill')
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
moves={'Copse13':((1880,520,178.95),(4.6265,4.87,4.4804)),'Copse18':((1650,-430,132.82),(2.318,2.44,2.2448))}
done=set()
for a in actors.get_all_level_actors():
    label=a.get_actor_label()
    for key,(loc,scale) in moves.items():
        if label in (key+'Trunk','CopseLeaves_'+key[-2:]):
            a.set_actor_location(u.Vector(*loc),False,False);a.set_actor_scale3d(u.Vector(*scale));done.add(label)
    if label=='PaintedHorizon':
        a.set_actor_hidden_in_game(True);a.tags=['MillAuthored','RetiredScenery']
assert len(done)==4,done
assert sub.save_current_level()
u.log('TREE_PASS_READY')
