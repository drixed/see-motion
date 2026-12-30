"""Runs inside the game, started by look.ps1: the hero is led by his real keys and photographed."""
import json, math, os, traceback
import unreal

OUT, THING = os.environ['LOOK_OUT'], os.environ['LOOK_THING']
WALK, SHIELD = os.environ['LOOK_WALK'] == '1', os.environ['LOOK_SHIELD'] == '1'
G, V = unreal.GameplayStatics, unreal.Vector
IA = {n: unreal.load_asset('/Game/Combat/Input/IA_' + n) for n in ('Move', 'Walk', 'HeavyModifier', 'Crouch', 'AttackLight', 'AttackHeavy')}
IA.update({k: unreal.load_asset(f'/Game/Items/Input/IA_Quick{k}') for k in (1, 2, 3, 4)})
KEY = 1 if THING == 'Axe' else 3
RUN, BLOW, LOW, KNIFE, CHANGE, SLOPE, FOE = (os.environ['LOOK_' + n] == '1' for n in ('RUN', 'BLOW', 'LOW', 'KNIFE', 'CHANGE', 'SLOPE', 'FOE'))
ANGLE = float(os.environ.get('LOOK_ANGLE') or 0)
BONES = ['pelvis', 'spine_05', 'head'] + [f'{b}_{side}' for side in 'lr' for b in ('clavicle', 'upperarm', 'lowerarm', 'hand', 'middle_01', 'middle_03', 'thigh', 'calf', 'foot')]
TURNS = [f'{b}_{side}' for side in 'lr' for b in ('clavicle', 'upperarm', 'lowerarm', 'hand')]
# Another skeleton: say here what it calls them, {'hand_r': 'RightHand', ...}; HELD are the sockets of what he holds.
RIG = {}
HELD = {'weapon_l': 'l', 'weapon_r': 'r'}
PATHS = {}
s = dict(phase='wait', ticks=0, seen=0.0, yaw=180.0, cam=None)


def say(x): unreal.log('LOOK| ' + str(x))
def con(x): unreal.SystemLibrary.execute_console_command(s['w'], x, s['pc'])
def press(key, x=1.0, y=0.0): s['in'].inject_input_vector_for_action(IA[key], V(x, y, 0), [], [])


def wait(seconds):
    for _ in range(int(seconds * 30)):
        yield


def tap(key):
    press(key); yield
    press(key, 0.0); yield


def ground(x, y):
    hit = unreal.SystemLibrary.line_trace_single(s['w'], V(x, y, 3000), V(x, y, -3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [s['me']], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else 0.0


def place(x, y):
    s['me'].set_actor_location_and_rotation(V(x, y, ground(x, y) + 95), unreal.Rotator(roll=0, pitch=0, yaw=s['yaw']), False, True)


def give(slot, name):
    bag, side = s['me'].get_bag(), unreal.LHStoreSide.BAG
    item = unreal.load_asset('/Game/Items/DA_Item_' + name)
    bag.put(item, 1)
    at = [i for i, x in enumerate(bag.get_store().get_editor_property('places')) if x.get_editor_property('item') == item]
    if at and at[0] != slot:
        bag.move(side, at[-1], side, slot, 1)


def look_from(angle, away=310, up=0):
    """angle from his front; 90 is his left side"""
    if not s['cam']:
        con('EnableCheats'); con('summon /Script/Engine.CameraActor')
        s['cam'] = G.get_all_actors_of_class(s['w'], unreal.CameraActor)[-1]
        s['cam'].camera_component.set_field_of_view(42)
        s['cam'].camera_component.set_editor_property('constrain_aspect_ratio', False)
    who = s.get('who') or s['me']
    a, q = who.get_actor_location(), math.radians((who.get_actor_rotation().yaw if s.get('who') else s['yaw']) - angle - ANGLE)
    here = V(a.x + math.cos(q) * away, a.y + math.sin(q) * away, a.z + 20 + up)
    s['cam'].set_actor_location_and_rotation(here, unreal.MathLibrary.find_look_at_rotation(here, V(a.x, a.y, a.z + 8 + up)), False, True)
    s['pc'].set_view_target_with_blend(s['cam'], 0)


def note(name):
    """where his joints are and how they are turned, in his own space, what he holds, and his feet in the world"""
    me = s.get('who') or s['me']
    mesh = me.get_mesh() if hasattr(me, 'get_mesh') else me.get_editor_property('mesh')
    at = lambda b, space=unreal.RelativeTransformSpace.RTS_COMPONENT: mesh.get_socket_transform(RIG.get(b, b), space)
    short = lambda v: [round(x, 2) for x in v.to_tuple()]
    frame = {b: short(at(b).translation) for b in BONES}
    frame['turns'] = {b: [round(getattr(at(b).rotation, k), 5) for k in 'xyzw'] for b in TURNS}
    frame['feet'] = {q: short(at('foot_' + q, unreal.RelativeTransformSpace.RTS_WORLD).translation) for q in 'lr'}
    frame['floor'] = {}
    for q in 'lr':
        x, y, z = at('foot_' + q, unreal.RelativeTransformSpace.RTS_WORLD).translation.to_tuple()
        hit = unreal.SystemLibrary.line_trace_single(s['w'], V(x, y, z + 50), V(x, y, z - 150), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [me], unreal.DrawDebugTrace.NONE, True)
        frame['floor'][q] = round(z - hit.to_tuple()[4].z, 2) if hit else 150.0
    frame['held'], frame['worn'] = {}, {}
    his = mesh.get_world_transform()
    for part in me.get_components_by_class(unreal.StaticMeshComponent):
        hand = str(part.get_attach_socket_name())
        if not part.static_mesh or not part.is_visible(): continue
        if hand not in HELD and hand != 'pelvis': continue
        low, high = part.get_local_bounds()
        size = (high - low).to_tuple()
        long = size.index(max(size))
        ends = []
        for edge in (low, high):
            # Along its length, through the place it is held at: a blade on one side does not shift the haft.
            p = [0.0, 0.0, 0.0]; p[long] = edge.to_tuple()[long]
            there = unreal.MathLibrary.transform_location(part.get_world_transform(), V(*p))
            ends.append(short(unreal.MathLibrary.inverse_transform_location(his, there)))
        there = lambda p: unreal.MathLibrary.inverse_transform_location(his, unreal.MathLibrary.transform_location(part.get_world_transform(), p))
        middle, half = (low + high) * .5, []
        for axis in range(3):
            step = [0.0, 0.0, 0.0]; step[axis] = size[axis] / 2
            half.append(short(there(middle + V(*step)) - there(middle)))
        thing = dict(what=part.static_mesh.get_name(), ends=ends, box=[short(there(middle)), half])
        if hand in HELD: frame['held'][HELD[hand]] = thing
        else: frame['worn'][part.get_name()] = thing
    PATHS.setdefault(name, []).append(frame)


def blows():
    """light and heavy: standing, running, and begun from the crouch"""
    for name, action, run, low in (('light', 'AttackLight', 0, 0), ('heavy', 'AttackHeavy', 0, 0), ('light_run', 'AttackLight', 1, 0),
                                   ('heavy_run', 'AttackHeavy', 1, 0), ('heavy_low', 'AttackHeavy', 0, 1)):
        place(520, -680)
        yield from wait(1.5)
        if low:
            yield from tap('Crouch'); yield from wait(1)
        for i in range(-30 if run else 0, 60):
            if run: press('Move', 0.0, 1.0)
            if i == 0: press(action)
            if i == 2: press(action, 0.0)
            look_from(320, 430)
            if i >= 0:
                con(f'Shot -nosuffix filename="{OUT}/{name}_{i:03d}.jpg"')
                note(name)
            yield
        yield from wait(1)
        if low and s['me'].is_crouched:
            yield from tap('Crouch'); yield from wait(1)


def paces():
    """walk, run and sprint, one beside the other"""
    for pace in ('walk', 'run', 'sprint'):
        place(520, -680)
        yield from wait(.6)
        for i in range(36 + 44):
            press('Move', 0.0, 1.0)
            if pace == 'walk': press('Walk')
            if pace == 'sprint': press('HeavyModifier')
            look_from(300)
            if i >= 36:
                con(f'Shot -nosuffix filename="{OUT}/{pace}_{i - 36:03d}.jpg"')
                note(pace)
            yield
        yield from wait(.6)


def block(size, at, pitch=0.0):
    """a stone block to walk on"""
    con('summon /Script/Engine.StaticMeshActor')
    a = G.get_all_actors_of_class(s['w'], unreal.StaticMeshActor)[-1]
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    a.static_mesh_component.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'))
    a.static_mesh_component.set_collision_profile_name('BlockAll')
    a.set_actor_scale3d(V(*(v / 100 for v in size)))
    a.set_actor_location_and_rotation(V(*at), unreal.Rotator(roll=0, pitch=pitch, yaw=0), False, True)
    return a


def slopes():
    """up and down a slope of 20 degrees, running, and up and down stairs, walking"""
    con('EnableCheats')
    floor, tilt = ground(520, -680), math.radians(20)
    for kind in ('hill', 'stairs'):
        if kind == 'hill':
            long = 800
            stones = [block((long, 300, 20), (350 - long / 2 * math.cos(tilt), -680, floor + long / 2 * math.sin(tilt) - 10), -20)]
        else:
            stones = [block((40 if i < 14 else 300, 300, 18 * (i + 1)), (350 - 34 * i - (0 if i < 14 else 130), -680, floor + 9 * (i + 1))) for i in range(15)]
        yield from wait(.5)
        for way, yaw, x in (('up', 180.0, 470), ('down', 0.0, -270 if kind == 'hill' else -180)):
            s['yaw'] = yaw
            place(x, -680)
            yield from wait(.6)
            for i in range(60 if kind == 'hill' else 84):
                press('Move', 0.0, 1.0)
                if kind == 'stairs': press('Walk')
                look_from(300, 480, -35)
                con(f'Shot -nosuffix filename="{OUT}/{kind}_{way}_{i:03d}.jpg"')
                note(f'{kind}_{way}')
                yield
        s['yaw'] = 180.0
        place(520, -300); yield from wait(.3)
        for a in stones: a.destroy_actor()


def foe():
    """an enemy comes at him and fights: the camera and the numbers follow the enemy"""
    him = s['foe']
    # The hero goes to him: led away from his home, he only runs back.
    here, ahead = him.get_actor_location(), him.get_actor_forward_vector()
    s['yaw'] = him.get_actor_rotation().yaw + 180
    place(here.x + ahead.x * 380, here.y + ahead.y * 380)
    s['who'] = him
    for i in range(200):
        look_from(320, 430)
        con(f'Shot -nosuffix filename="{OUT}/foe_{i:03d}.jpg"')
        note('foe')
        yield
    s['who'] = None


def changes():
    """from one pace into another, where a movement breaks most easily"""
    # Seconds and what he does: walk, run, sprint, stand; low taps the crouch; back turns him about.
    for name, steps in (('faster', ((.4, 'stand'), (.8, 'walk'), (.8, 'run'), (.8, 'sprint'))),
                        ('stops', ((.8, 'sprint'), (1.2, 'stand'))),
                        ('down', ((.7, 'run'), (0, 'low'), (1.2, 'walk'), (0, 'low'), (1, 'run'))),
                        ('about', ((.8, 'run'), (0, 'back'), (1.2, 'run')))):
        s['yaw'] = 180.0
        place(520, -680)
        yield from wait(1)
        i = 0
        for seconds, what in steps:
            if what == 'back': s['yaw'] = 0.0
            for k in range(2 if what == 'low' else int(seconds * 30)):
                if what == 'low': press('Crouch', 1.0 - k)
                if what in ('walk', 'run', 'sprint', 'low'): press('Move', 0.0, 1.0)
                if what == 'walk': press('Walk')
                if what == 'sprint': press('HeavyModifier')
                look_from(300, 380)
                con(f'Shot -nosuffix filename="{OUT}/{name}_{i:03d}.jpg"')
                note(name); i += 1
                yield
        yield from wait(.6)
    s['yaw'] = 180.0


def part(view, angle, name, count, key=None):
    for i in range(count):
        if key and i == 0: press(key)
        if key and i == 2: press(key, 0.0)
        if WALK:
            press('Move', 0.0, 1.0); press('Walk')
        look_from(angle)
        con(f'Shot -nosuffix filename="{OUT}/{view}_{name}_{i:03d}.jpg"')
        if view == 'front': note(name)
        yield


def film():
    con('showhud'); con('DisableAllScreenMessages'); con('r.MotionBlurQuality 0')
    for kind in (unreal.LHCombatCharacter, unreal.LHEnemy):
        for a in G.get_all_actors_of_class(s['w'], kind):
            if FOE and isinstance(a, unreal.LHEnemy) and s.get('foe') in (None, a): s['foe'] = a
            elif a != s['me']: a.destroy_actor()
    yield from wait(1)
    if KEY == 3 and THING != 'Hands':
        s['me'].get_bag().drop(unreal.LHStoreSide.BAG, 2, 99); yield
        give(2, THING); yield from wait(.8)
        if KNIFE:
            give(3, 'Seax'); yield from wait(.8)
        say('quick: ' + ', '.join(str(x.get_editor_property('item') and x.get_editor_property('item').get_name()) for x in list(s['me'].get_bag().get_store().get_editor_property('places'))[:4]))
    if FOE:
        say('foe: ' + s['foe'].get_name() if s.get('foe') else 'ERROR no foe on this map')
        if s.get('foe'): yield from foe()
        return
    if RUN or CHANGE or SLOPE:
        if not SHIELD:
            yield from tap(2); yield from wait(2.2)
        if THING != 'Axe':
            yield from tap(1 if THING == 'Hands' else KEY); yield from wait(2.4)
        yield from (slopes() if SLOPE else changes() if CHANGE else paces())
        return
    if BLOW:
        if not SHIELD:
            yield from tap(2); yield from wait(2.2)
        if KNIFE:
            yield from tap(4); yield from wait(2.4)
        if THING != 'Axe':
            # A torch goes into the left hand and what is in the right one stays there.
            if THING != 'Torch' and not KNIFE:
                yield from tap(1); yield from wait(2.2)
            yield from tap(KEY); yield from wait(2.4)
        yield from blows()
        return
    for view, angle in (('front', -12), ('back', 215)):
        if WALK: place(520, -680)
        else: place(0, 0)
        # He begins with the axe and the shield in his hands, and takes the axe again when he has put the other thing away.
        if not SHIELD and view == 'front':
            yield from tap(2); yield from wait(2.2)
        if KNIFE:
            if view == 'front': yield from tap(4)
        elif KEY == 3 or view == 'front':
            yield from tap(1)
        if LOW and view == 'front':
            yield from tap('Crouch')
        yield from wait(2.2)
        yield from part(view, angle, 'out', 54, KEY)
        yield from part(view, angle, 'rest', 20)
        yield from part(view, angle, 'away', 54, KEY)
        yield from wait(1)


def step():
    s['ticks'] += 1
    if s['phase'] == 'wait':
        me = [a for a in unreal.ObjectIterator(unreal.LHHero) if a.get_world() and a.get_controller()]
        if not me or s['ticks'] < 300 or G.get_time_seconds(me[0].get_world()) < 5: return
        s.update(me=me[0], w=me[0].get_world(), pc=me[0].get_controller())
        s['in'] = [x for x in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem) if not x.get_name().startswith('Default__')][-1]
        s.update(phase='go', run=film()); return
    if s['phase'] == 'end':
        if s['ticks'] > 40: finish()
        return
    now = G.get_real_time_seconds(s['w'])
    if now - s['seen'] < 1e-6: return
    s['seen'] = now
    try: next(s['run'])
    except StopIteration:
        json.dump(PATHS, open(OUT + '/paths.json', 'w')); say('filmed'); s.update(phase='end', ticks=0); return
    s['pc'].set_control_rotation(unreal.Rotator(roll=0, pitch=-8, yaw=s['yaw']))


def finish():
    unreal.unregister_slate_post_tick_callback(handle)
    unreal.SystemLibrary.execute_console_command(s.get('w'), 'quit')


def tick(_):
    try: step()
    except Exception: say('ERROR ' + traceback.format_exc()); finish()


handle = unreal.register_slate_post_tick_callback(tick)
