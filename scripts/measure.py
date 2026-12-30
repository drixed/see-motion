"""Turns the recorded joints into numbers and compares them with those of the movement the owner accepted.
measure.py <folder> <approved.json> [approve]. Exit code 2: something differs from the accepted movement."""
import json, math, os, sys

folder, approved = sys.argv[1:3]
paths = json.load(open(os.path.join(folder, 'paths.json')))
# How much a number may differ from the accepted one before it is worth a look.
SLACK = {'cm': 3.0, 'deg': 8.0, 'jerks': 0.5, 'cm/s': 15.0}

sub = lambda a, b: [x - y for x, y in zip(a, b)]
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
size = lambda a: math.sqrt(dot(a, a))
angle = lambda a, b: math.degrees(math.acos(max(-1, min(1, dot(a, b) / max(size(a) * size(b), 1e-6)))))


def roll(parent, child):
    """how far the child is rolled about its own length against its parent, degrees; bones lie along X"""
    px, py, pz, pw = parent; x, y, z, w = child
    rx = pw * x - px * w - py * z + pz * y
    rw = pw * w + px * x + py * y + pz * z
    return math.degrees(2 * math.atan2(rx, rw))


def unwrap(angles):
    out = angles[:1]
    for a in angles[1:]:
        out.append(out[-1] + (a - out[-1] + 180) % 360 - 180)
    return out


def near(point, a, b):
    """distance from a point to a segment"""
    ab = sub(b, a)
    t = max(0, min(1, dot(sub(point, a), ab) / max(dot(ab, ab), 1e-6)))
    return size(sub(point, [p + t * d for p, d in zip(a, ab)]))


# His body as rounded sticks: from joint, to joint, thickness in cm.
BODY = [('pelvis', 'spine_05', 13), ('spine_05', 'head', 7)] + [
    (f'{a}_{q}', f'{b}_{q}', thick) for q in 'lr' for a, b, thick in (('upperarm', 'lowerarm', 5), ('lowerarm', 'hand', 4), ('thigh', 'calf', 8), ('calf', 'foot', 5))]


def between(a, b, count):
    return [[x + (y - x) * i / (count - 1) for x, y in zip(a, b)] for i in range(count)]


def out_of(box, p):
    """how far a point is outside a round shield; its thinnest side is the way it faces"""
    d, (thin, _, wide) = sub(p, box[0]), sorted(box[1], key=size)
    off = dot(d, thin) / max(size(thin), 1e-6)
    aside = math.sqrt(max(0, dot(d, d) - off * off))
    # Only the board counts, not the boss: 2 cm thick at most.
    return size([max(0, abs(off) - min(size(thin), 2)), max(0, aside - size(wide))])


def into_body(f, q):
    """how deep what he holds in this hand goes into him, and where"""
    held, other = f['held'][q], 'l' if q == 'r' else 'r'
    fists = [f['middle_01_' + k] for k in 'lr']
    deep = (0, '')
    for a, b, thick in BODY:
        # The arm that holds it touches it, of course.
        if a in ('upperarm_' + q, 'lowerarm_' + q): continue
        if 'Shield' in held['what']:
            gap = min(out_of(held['box'], p) for p in between(f[a], f[b], 7))
        else:
            points = [p for p in between(*held['ends'], 25) if min(size(sub(p, k)) for k in fists) > 15]
            gap = min((near(p, f[a], f[b]) for p in points), default=99)
        deep = max(deep, (thick - gap, a))
    return deep


def whole_body(n, frames, point):
    """trunk, head, hips, knees and feet; ahead is Y, up is Z"""
    def spread(what, values):
        n[f'{what}, least, deg'], n[f'{what}, most, deg'] = min(values), max(values)

    flat = lambda f, a, b: math.degrees(math.atan2(f[b][1] - f[a][1], f[b][0] - f[a][0]))
    trunk = [sub(f['spine_05'], f['pelvis']) for f in frames]
    spread('trunk leans ahead', [math.degrees(math.atan2(v[1], v[2])) for v in trunk])
    spread('trunk leans to his left', [math.degrees(math.atan2(v[0], v[2])) for v in trunk])
    neck = [angle(sub(f['head'], f['spine_05']), t) for f, t in zip(frames, trunk)]
    n['head bends off the trunk, deg'] = max(neck)
    point('head off the trunk, deg', neck, 50)
    twist = [abs((flat(f, 'upperarm_l', 'upperarm_r') - flat(f, 'thigh_l', 'thigh_r') + 180) % 360 - 180) for f in frames]
    n['shoulders turn against the hips, deg'] = max(twist)
    point('shoulders against hips, deg', twist, 60)
    height = [f['pelvis'][2] for f in frames]
    n['hips go up and down, cm'] = max(height) - min(height)
    for joint, word in (('pelvis', 'hips'), ('head', 'head'), ('foot_r', 'right foot'), ('foot_l', 'left foot')):
        v = [size(sub(b[joint], a[joint])) * 30 for a, b in zip(frames, frames[1:])]
        jumps = [0] + [v[i] if min(v[i] - v[i - 1], v[i] - v[i + 1]) > max(100, .35 * v[i]) else 0 for i in range(1, len(v) - 1)]
        n[f'{word}, jerks'] = sum(x > 0 for x in jumps)
        point(f'{word} jerks, cm/s', jumps)
    for q, side in (('r', 'right'), ('l', 'left')):
        bend = [angle(sub(f['calf_' + q], f['thigh_' + q]), sub(f['foot_' + q], f['calf_' + q])) for f in frames]
        spread(f'{side} knee bends', bend)
        # Which way it bends: the knee lies ahead of the line from hip to ankle, seen the way the hips look.
        wrong, inward = [], []
        for f in frames:
            hip, knee, foot = f['thigh_' + q], f['calf_' + q], f['foot_' + q]
            line = sub(foot, hip)
            off = sub(sub(knee, hip), [x * dot(sub(knee, hip), line) / max(dot(line, line), 1e-6) for x in line])
            across = sub(f['thigh_l'], f['thigh_r'])
            across = [x / max(size(across), 1e-6) for x in across]
            # Square to the leg and to the hips: where a knee may go.
            ahead = [line[1] * across[2] - line[2] * across[1], line[2] * across[0] - line[0] * across[2], line[0] * across[1] - line[1] * across[0]]
            wrong.append(dot(off, ahead) / max(size(ahead), 1e-6))
            inward.append(dot(off, across) * (1 if q == 'r' else -1))
        n[f'{side} knee the wrong way, cm'] = max(0, max(wrong))
        n[f'{side} knee falls inward, cm'] = max(0, max(inward))
        point(f'{side} knee the wrong way, cm', wrong, 2)
        point(f'{side} knee inward, cm', inward, 10)
    legs = [10 - min(near(p, f['calf_l'], f['foot_l']) for p in between(f['calf_r'], f['foot_r'], 9)) for f in frames]
    n['shins into each other, cm'] = max(0, max(legs))
    point('shins into each other, cm', legs, 2)


def numbers(name, frames, worst):
    n = {}

    def point(what, values, floor=0):
        """remember the frame where it is worst"""
        i = max(range(len(values)), key=values.__getitem__)
        if values[i] > floor: worst.append((i, f'{what} {values[i]:.0f}'))

    lines = [sub(f['upperarm_r'], f['upperarm_l']) for f in frames]
    chest = unwrap([math.degrees(math.atan2(v[1], v[0])) for v in lines])
    n['chest turns, deg'] = max(chest) - min(chest)
    for q, side in (('r', 'right'), ('l', 'left')):
        n[f'{side} elbow behind the shoulder, cm'] = max(f['upperarm_' + q][1] - f['lowerarm_' + q][1] for f in frames)
        n[f'{side} fist lowest, cm'] = min(f['hand_' + q][2] for f in frames)
        n[f'{side} fist highest, cm'] = max(f['hand_' + q][2] for f in frames)
        n[f'{side} wrist bends, deg'] = max(angle(sub(f['hand_' + q], f['lowerarm_' + q]), sub(f['middle_01_' + q], f['hand_' + q])) for f in frames)
        for bone, parent, word in (('hand', 'lowerarm', 'forearm'), ('upperarm', 'clavicle', 'upper arm')):
            a = unwrap([roll(f['turns'][f'{parent}_{q}'], f['turns'][f'{bone}_{q}']) for f in frames])
            n[f'{side} {word} rolls, deg'] = max(a) - min(a)
        v = [size(sub(b['hand_' + q], a['hand_' + q])) * 30 for a, b in zip(frames, frames[1:])]
        point(f'{side} elbow behind, cm', [f['upperarm_' + q][1] - f['lowerarm_' + q][1] for f in frames], 18)
        point(f'{side} wrist, deg', [angle(sub(f['hand_' + q], f['lowerarm_' + q]), sub(f['middle_01_' + q], f['hand_' + q])) for f in frames], 45)
        jumps = [0] + [v[i] if min(v[i] - v[i - 1], v[i] - v[i + 1]) > max(100, .35 * v[i]) else 0 for i in range(1, len(v) - 1)]
        point(f'{side} fist jerks, cm/s', jumps)
        if all(q in f['held'] and 'box' in f['held'][q] for f in frames[len(frames) // 2:len(frames) // 2 + 1]):
            deep = [into_body(f, q) if q in f['held'] else (0, '') for f in frames]
            n[f'{side} thing into the body, cm'] = max(deep)[0]
            i = deep.index(max(deep))
            if deep[i][1]: point(f"{frames[i]['held'][q]['what']} into {deep[i][1]}, cm", [d[0] for d in deep], 1)
        n[f'{side} fist, jerks'] = sum(min(v[i] - v[i - 1], v[i] - v[i + 1]) > max(100, .35 * v[i]) for i in range(1, len(v) - 1))
        gaps, flame, falls, off = [], [], [], []
        for f in frames:
            held = f['held'].get(q)
            if not held or 'Shield' in held['what']: continue
            a, b = held['ends']
            head = [x + d for x, d in zip(f['head'], (0, 4, 9))]
            gaps.append(near(head, a, b) - 11)
            palm = [(x + y) / 2 for x, y in zip(f['middle_01_' + q], f['middle_03_' + q])]
            off.append(near(palm, a, b))
            if 'Torch' in held['what']:
                foot, top = sorted((a, b), key=lambda e: size(sub(e, f['hand_' + q])))
                flame.append(size(sub(top, head)) - 11)
                falls.append(angle(sub(top, foot), (0, 0, 1)))
        if gaps:
            n[f'{side} thing from the head, cm'] = min(gaps)
            n[f'{side} thing off the fist, cm'] = max(off)
            other = 'l' if q == 'r' else 'r'
            n[f'{side} thing, nearest to the other hand, cm'] = min(near([(x + y) / 2 for x, y in zip(f['middle_01_' + other], f['middle_03_' + other])], *f['held'][q]['ends']) for f in frames if q in f['held'])
        if flame:
            n['flame from the head, cm'] = min(flame)
            n['torch leans, deg'] = max(falls)
    whole_body(n, frames, point)
    worn = {k for f in frames for k in f.get('worn', {})}
    if worn:
        legs, hands = [], []
        for f in frames:
            at = {k: between(*t['ends'], 15) for k, t in f['worn'].items()}
            legs.append(max(((8 - min(near(p, f['thigh_' + q], f['calf_' + q]) for p in line), f['worn'][k]['what']) for k, line in at.items() for q in 'lr'), default=(0, '')))
            hands.append(max(((4 - near([(x + y) / 2 for x, y in zip(f['middle_01_' + q], f['middle_03_' + q])], line[0], line[-1]), f['worn'][k]['what']) for k, line in at.items() for q in 'lr'), default=(0, '')))
        for what, deep in (('belt things into the legs, cm', legs), ('fists into belt things, cm', hands)):
            n[what] = max(0, max(deep)[0])
            point(f'{max(deep)[1]}: {what}', [d[0] for d in deep], 1)
    if 'floor' in frames[0]:
        # A foot stands when it hardly moves over the ground from one frame to the next, before and after.
        stood = []
        for q in 'lr':
            at = [f['feet'][q] for f in frames]
            go = [size(sub(b[:2], a[:2])) * 30 for a, b in zip(at, at[1:])]
            stood += [(frames[i]['floor'][q], i) for i in range(1, len(go)) if max(go[i - 1], go[i]) < 25]
        if stood:
            n['standing ankle lowest, cm'], n['standing ankle highest, cm'] = min(stood)[0], max(stood)[0]
            if max(stood)[0] - min(stood)[0] > 8:
                worst += [(min(stood)[1], f'foot lowest over the ground, cm {min(stood)[0]:.0f}'), (max(stood)[1], f'standing foot highest, cm {max(stood)[0]:.0f}')]
    if name in ('walk', 'run', 'sprint'):
        slides = []
        for q in 'lr':
            at = [f['feet'][q] for f in frames]
            floor = min(p[2] for p in at)
            slides += [size(sub(b[:2], a[:2])) * 30 for a, b in zip(at, at[1:]) if max(a[2], b[2]) < floor + 1.5]
        if slides: n['standing foot slides, cm/s'] = sorted(slides)[len(slides) // 2]
    return {k: round(v, 1) for k, v in n.items()}


worst = {name: [] for name in paths}
now = {name: numbers(name, frames, worst[name]) for name, frames in paths.items()}
json.dump(worst, open(os.path.join(folder, 'worst.json'), 'w'), indent=1)
json.dump(now, open(os.path.join(folder, 'numbers.json'), 'w'), indent=1)
for name, n in now.items():
    print(f'{name}: ' + '; '.join(f'{k} {v:g}' for k, v in n.items()))
if sys.argv[3:] == ['approve']:
    os.makedirs(os.path.dirname(approved), exist_ok=True)
    json.dump(now, open(approved, 'w', newline='\n'), indent=1)
    print('APPROVED:', approved)
elif not os.path.exists(approved):
    print('COMPARED: nothing, no accepted numbers for this yet')
else:
    was, bad = json.load(open(approved)), 0
    for name in sorted(set(was) | set(now)):
        a, b = was.get(name, {}), now.get(name, {})
        for k in sorted(set(a) | set(b)):
            # A number that was not measured yet when he was accepted says nothing.
            if a and b and k not in a: continue
            if k in a and k in b and abs(a[k] - b[k]) <= SLACK[k.rsplit(', ')[-1]]: continue
            bad += 1
            print(f'DIFFERS: {name}: {k}: accepted {a.get(k)}, now {b.get(k)}')
    print(f'COMPARED: {bad} numbers differ from the accepted movement')
    sys.exit(2 if bad else 0)
