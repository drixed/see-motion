"""Records an animation of any armature in Blender into the same paths.json that film.py writes, 30 frames a second.
blender -b [file.blend] --python-exit-code 1 --python blender_note.py -- <folder> [animation.fbx] [rig.json] [name]
Things he holds are found when they are parented to a hand or finger bone; name a shield so that it has 'Shield' in it, a torch 'Torch'.
rig.json: {"hand_r": "RightHand", ...}, what this armature calls the bones; Mixamo is known already.
The character has to stand upright (Z up) and look along -Y, as an imported FBX does."""
import json, os, sys
import bpy
from mathutils import Quaternion, Vector

args = sys.argv[sys.argv.index('--') + 1:] + [''] * 3
folder, fbx, rig, name = args[:4]
if fbx:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx)
MIXAMO = {'pelvis': 'Hips', 'spine_05': 'Spine2', 'head': 'Head'}
for q, side in (('l', 'Left'), ('r', 'Right')):
    MIXAMO |= {f'clavicle_{q}': side + 'Shoulder', f'upperarm_{q}': side + 'Arm', f'lowerarm_{q}': side + 'ForeArm', f'hand_{q}': side + 'Hand',
               f'middle_01_{q}': side + 'HandMiddle1', f'middle_03_{q}': side + 'HandMiddle3', f'thigh_{q}': side + 'UpLeg', f'calf_{q}': side + 'Leg', f'foot_{q}': side + 'Foot'}
names = json.load(open(rig)) if rig else MIXAMO
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o.animation_data and o.animation_data.action)
bones = {}
for k, want in names.items():
    bones[k] = next((b for b in arm.pose.bones if b.name.split(':')[-1] == want), None)
lost = [f'{k} ({names[k]})' for k, b in bones.items() if not b]
if lost: raise SystemExit('No such bones: ' + ', '.join(lost) + '. Give a rig.json. It has: ' + ', '.join(b.name for b in arm.pose.bones))
scene = bpy.context.scene
# What he holds: meshes fastened to a hand or a finger bone.
held = {}
for q in 'lr':
    hand = bones['hand_' + q]
    fingers = {hand.name} | {b.name for b in hand.children_recursive}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.parent == arm and o.parent_type == 'BONE' and o.parent_bone in fingers:
            held[q] = o
first, last = arm.animation_data.action.frame_range
step = scene.render.fps / scene.render.fps_base / 30
size = 100 * scene.unit_settings.scale_length  # centimetres
along = Quaternion((0, 0, 1), 1.5707963)       # Blender's bones lie along Y, those of the numbers along X
frames, at = [], first
while at <= last:
    scene.frame_set(int(at), subframe=at % 1)
    world = {k: arm.matrix_world @ b.matrix for k, b in bones.items()}
    root = world['pelvis'].translation
    # To his left, ahead, up; the pelvis stays over the origin, the feet are also kept in the world.
    put = lambda v, o=(0, 0): [round((v.x - o[0]) * size, 2), round(-(v.y - o[1]) * size, 2), round(v.z * size, 2)]
    frame = {k: put(m.translation, root) for k, m in world.items()}
    turn = lambda m: (lambda r: [round(x, 5) for x in (-r.x, r.y, -r.z, r.w)])(m.to_quaternion() @ along)
    frame['turns'] = {k: turn(m) for k, m in world.items() if k[:-2] in ('clavicle', 'upperarm', 'lowerarm', 'hand')}
    frame['feet'] = {q: put(world['foot_' + q].translation) for q in 'lr'}
    frame['held'] = {}
    for q, o in held.items():
        corners = [Vector(c) for c in o.bound_box]
        low, high = (Vector(f(c[i] for c in corners) for i in range(3)) for f in (min, max))
        at_ = lambda p: Vector(put(o.matrix_world @ p, root))
        middle, half, ends = (low + high) / 2, [], []
        for i in range(3):
            step_ = Vector(); step_[i] = (high[i] - low[i]) / 2
            half.append(list(at_(middle + step_) - at_(middle)))
        # The line of the thing goes through its origin: set the origin where he grips it.
        long = max(range(3), key=lambda i: Vector(half[i]).length)
        for edge in (low, high):
            p = Vector(); p[long] = edge[long]
            ends.append(list(at_(p)))
        frame['held'][q] = {'what': o.name, 'ends': ends, 'box': [list(at_(middle)), half]}
    frames.append(frame); at += step
os.makedirs(folder, exist_ok=True)
json.dump({name or 'move': frames}, open(os.path.join(folder, 'paths.json'), 'w'))
print('RECORDED', len(frames), 'frames')
