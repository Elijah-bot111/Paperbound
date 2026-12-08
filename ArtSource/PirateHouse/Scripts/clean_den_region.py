import unreal as u

# 强盗屋落在磨坊岛西平原后，岛上原有的一小丛树正好立在房屋占地里：把它们从关卡中删掉。
ed = u.EditorLevelLibrary
ed.load_level('/Game/Mill/BremenMill')
NAMES = {'Copse81Trunk', 'CopseLeaves_81', 'Copse82Trunk', 'CopseLeaves_82', 'Copse83Trunk', 'CopseLeaves_83'}


def log(msg):
    u.log('DENCLEAN ' + msg)


killed = 0
for a in ed.get_all_level_actors():
    label = a.get_actor_label()
    if label in NAMES:
        loc = a.get_actor_location()
        log('remove %s (%.0f,%.0f,%.0f)' % (label, loc.x, loc.y, loc.z))
        ed.destroy_actor(a)
        killed += 1
# 第一个参数是 save_map_packages：必须为 True，否则关卡根本不会写盘。
u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
saved = u.EditorLoadingAndSavingUtils.save_current_level()
log('SAVED %s' % saved)
log('DONE removed=%d' % killed)
