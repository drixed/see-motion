"""Draws how his arms move, not only where they are: trail.py <folder> <picture.jpg>
A row for each movement: pictures, the paths of fists and elbows from his right side and from above, and their speed.
Dots are 1/30 s apart, so far apart means fast; blue is the beginning, red the end. The skeleton is that of the middle."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

folder, picture = sys.argv[1:3]
paths = json.load(open(os.path.join(folder, 'paths.json')))
NAMES = {'out': 'достаёт', 'rest': 'держит', 'away': 'убирает', 'walk': 'ходьба', 'run': 'бег', 'sprint': 'быстрый бег',
         'light': 'лёгкий удар', 'heavy': 'тяжёлый удар', 'light_run': 'лёгкий на бегу', 'heavy_run': 'тяжёлый на бегу', 'heavy_low': 'тяжёлый из приседа',
         'faster': 'шаг, бег, быстрый бег', 'stops': 'остановка', 'down': 'в присед и обратно', 'about': 'разворот на бегу',
         'hill_up': 'в гору', 'hill_down': 'с горы', 'stairs_up': 'вверх по ступеням', 'stairs_down': 'вниз по ступеням', 'foe': 'враг'}
paces, blows, change = 'walk' in paths, 'light' in paths, bool({'faster', 'hill_up', 'foe'} & set(paths))
H, P, S, TOP, SCALE = 520, 330, 460, 30, 1.2 if blows else 2.7
M = 18 if blows else 45
font, small = (ImageFont.truetype('C:/Windows/Fonts/arial.ttf', n) for n in (19, 14))
rows = [n for n in NAMES if n in paths and n != 'rest'] + [n for n in paths if n not in NAMES]
W = 4 * 200 + 2 * P + 2 * S
page = Image.new('RGB', (W, (H + TOP) * len(rows)), (24, 24, 24))
draw = ImageDraw.Draw(page)


def body(p):
    """ahead, to his right, up"""
    return p[1], -p[0], p[2]


def tip(f):
    """the far end of what is in his right hand"""
    held = f.get('held', {}).get('r')
    return held and max(held['ends'], key=lambda e: sum((a - b) ** 2 for a, b in zip(e, f['hand_r'])))


def speeds(frames, bone):
    a = [body(f[bone]) for f in frames]
    return [sum((u - v) ** 2 for u, v in zip(p, q)) ** .5 * 30 for p, q in zip(a[1:], a)]


for r, name in enumerate(rows):
    frames, y = paths[name], r * (H + TOP)
    last = len(frames) - 1
    draw.text((6, y + 4), NAMES.get(name, name), font=font, fill=(255, 225, 150))
    for c in range(4):
        i = [2, 7, 12, 17][c] if paces else [last * (c + 1) // 5 for c in range(4)][c] if change else [8, 15, 22, 32][c] if blows else [6, 12, 18, 26][c]
        file = os.path.join(folder, f'{name}_{i:03d}.jpg' if paces or blows or change else f'front_{name}_{i:03d}.jpg')
        if not os.path.exists(file): continue
        shot = Image.open(file).convert('RGB')
        w, h = shot.size
        page.paste(shot.crop((int(w * .2), 0, int(w * .8), h)).resize((196, 326)), (c * 200, y + TOP))
    # From his right side, then from above. Ahead is to the right in both.
    for k, (title, up) in enumerate((('справа, вперёд →', 2), ('сверху, вперёд →', 1))):
        left = 800 + k * P
        middle, floor = left + P * .45, y + TOP + (H - 20 if up == 2 else H * .5)
        at = lambda p: (middle + body(p)[0] * SCALE, floor - body(p)[2] * SCALE) if up == 2 else (middle + body(p)[0] * SCALE, floor + body(p)[1] * SCALE)
        draw.text((left + 4, y + 6), title, font=small, fill=(170, 170, 170))
        pose = frames[last // 2]
        chains = [('head', 'spine_05', 'pelvis')] + [(f'upperarm_{q}', f'lowerarm_{q}', f'hand_{q}') for q in 'lr'] + ([(f'thigh_{q}', f'calf_{q}', f'foot_{q}') for q in 'lr'] if up == 2 else [])
        for chain in chains:
            draw.line([at(pose[b]) for b in chain], fill=(85, 85, 85), width=4)
        if blows and all(tip(f) for f in frames):
            draw.line([at(tip(f)) for f in frames], fill=(230, 230, 230), width=1)
        for bone, size in ((('foot_l', 1), ('foot_r', 2)) if up == 2 else ()) + (('lowerarm_l', 1.5), ('hand_l', 2), ('lowerarm_r', 2.5), ('hand_r', 4)):
            for i, f in enumerate(frames):
                px, py = at(f[bone])
                t = i / last
                colour = (int(70 + 185 * t), 110, int(255 - 185 * t))
                if bone.endswith('_l'): colour = tuple(v // 2 + 20 for v in colour)
                draw.ellipse((px - size, py - size, px + size, py + size), fill=colour)
    # Speed.
    for k, side in enumerate('rl'):
        left, base = 800 + 2 * P + k * S + 34, y + TOP + H - 130
        draw.text((left, y + 6), ('правая' if side == 'r' else 'левая') + ': скорость кулака (жёлтый) и локтя (голубой), м/с', font=small, fill=(170, 170, 170))
        for metres in ((0, 5, 10, 15) if blows else (0, 2, 4, 6)):
            draw.line((left, base - metres * M, left + S - 50, base - metres * M), fill=(60, 60, 60))
            draw.text((left - 18, base - metres * M - 8), str(metres), font=small, fill=(130, 130, 130))
        for bone, colour in ((f'lowerarm_{side}', (110, 200, 255)), (f'hand_{side}', (255, 210, 80))):
            v = speeds(frames, bone)
            points = [(left + i * (S - 50) / (len(v) - 1), base - min(u / 100 * M, 338)) for i, u in enumerate(v)]
            draw.line(points, fill=colour, width=2)
            for i in range(1, len(v) - 1):
                # One frame that stands out from both its neighbours: he does not go there smoothly.
                if min(v[i] - v[i - 1], v[i] - v[i + 1]) > max(100, .35 * v[i]):
                    px, py = points[i]
                    draw.ellipse((px - 7, py - 7, px + 7, py + 7), outline=(255, 60, 60), width=3)
        fist = [body(f[f'hand_{side}']) for f in frames]
        elbow = [body(f[f'lowerarm_{side}']) for f in frames]
        shoulder = [body(f[f'upperarm_{side}']) for f in frames]
        back = max(q[0] - p[0] for p, q in zip(elbow, shoulder))
        lines = [f'локоть позади плеча: до {back:.0f} см',
                 f'кулак вперёд-назад: {min(p[0] for p in fist):.0f}..{max(p[0] for p in fist):.0f} см',
                 f'кулак над землёй: {min(p[2] for p in fist):.0f}..{max(p[2] for p in fist):.0f} см']
        for i, text in enumerate(lines):
            draw.text((left, base + 22 + i * 24), text, font=font, fill=(235, 235, 235))
page.save(picture, quality=90)
