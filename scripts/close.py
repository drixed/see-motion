"""The worst moments, large, each with its reason: close.py <folder> <picture.jpg>. measure.py has written them to worst.json."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

folder, picture = sys.argv[1:3]
worst = json.load(open(os.path.join(folder, 'worst.json')))
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 17) if os.name == 'nt' else ImageFont.load_default()
sides = sorted(d for d in os.listdir(folder) if d.startswith('turned'))
S, COLUMNS, shots = 460, 3 * (len(sides) + 1) if sides else 5, []
if sides: S = 340
for name, moments in worst.items():
    for frame, why in moments:
        for file in (f'{name}_{frame:03d}.jpg', f'front_{name}_{frame:03d}.jpg'):
            if os.path.exists(os.path.join(folder, file)):
                shots.append((f'{name} {frame}', why, os.path.join(folder, file)))
                # The same instant from other sides: look.ps1 -Around.
                shots += [('', 'the same instant', os.path.join(folder, side, file)) for side in sides if os.path.exists(os.path.join(folder, side, file))]
if not shots:
    print('no pictures of the frames'); sys.exit(0)
page = Image.new('RGB', (S * COLUMNS, (S + 48) * -(-len(shots) // COLUMNS)), (24, 24, 24))
draw = ImageDraw.Draw(page)
for i, (title, why, file) in enumerate(shots):
    x, y = i % COLUMNS * S, i // COLUMNS * (S + 48)
    page.paste(Image.open(file).convert('RGB').resize((S - 6, S)), (x, y + 46))
    draw.text((x + 4, y + 3), title, font=font, fill=(255, 225, 150))
    draw.text((x + 4, y + 23), why, font=font, fill=(235, 235, 235))
page.save(picture, quality=88)
