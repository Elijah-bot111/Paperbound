import bpy, sys, os, traceback, addon_utils

print("PROBE_START")
print("VERSION", bpy.app.version_string)
print("BACKGROUND", bpy.app.background)
print("ADDONS", sorted(bpy.context.preferences.addons.keys()))
mods = [m.__name__ for m in addon_utils.modules()]
print("RIG_MODULES", [m for m in mods if 'rig' in m.lower()])
print("HAS_ARP_OP", hasattr(bpy.ops.arp, 'append_arp'))

if not hasattr(bpy.ops.arp, 'append_arp'):
    for name in [m for m in mods if 'auto_rig' in m]:
        try:
            addon_utils.enable(name, default_set=False)
            print("ENABLED", name)
        except Exception as e:
            print("ENABLE_FAIL", name, e)
    print("HAS_ARP_OP_AFTER", hasattr(bpy.ops.arp, 'append_arp'))

try:
    r = bpy.ops.arp.append_arp(rig_preset='human', preset_description='Humanoid armature')
    print("APPEND_RESULT", r)
except Exception as e:
    print("APPEND_FAIL", type(e).__name__, e)
    traceback.print_exc()

arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
print("ARMATURES", [o.name for o in arms])
for o in arms:
    print("BONE_COUNT", o.name, len(o.data.bones))
    print("REF_SAMPLE", [b.name for b in o.data.bones][:40])
print("PROBE_DONE")
