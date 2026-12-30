"""The pictures of look.ps1 on one sheet: sheet.py <folder> <sheet.jpg>"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

folder, sheet = sys.argv[1:3]
W, H, TOP = 330, 370, 30
OUT = [2, 6, 10, 14, 18, 24, 32, 44]
AWAY = [2, 5, 8, 11, 14, 17, 20, 23]  # later he may already be taking the axe again
font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 19)
rows = [('front', 'out', 'СПЕРЕДИ: достаёт'), ('front', 'away', 'СПЕРЕДИ: убирает'), ('back', 'out', 'СЗАДИ: достаёт'), ('back', 'away', 'СЗАДИ: убирает')]
page = Image.new('RGB', (W * 9, (H + TOP) * len(rows)), (20, 20, 20))
draw = ImageDraw.Draw(page)
for r, (view, part, title) in enumerate(rows):
    y = r * (H + TOP)
    shots = [(part, i) for i in (OUT if part == 'out' else AWAY)]
    shots = shots + [('rest', 15)] if part == 'out' else [('rest', 18)] + shots
    for c, (name, i) in enumerate(shots):
        picture = Image.open(os.path.join(folder, f'{view}_{name}_{i:03d}.jpg')).convert('RGB')
        w, h = picture.size
        picture = picture.crop((int(w * .06), 0, int(w * .94), int(h * .987))).resize((W - 4, H))
        page.paste(picture, (c * W + 2, y + TOP))
        words = 'держит' if name == 'rest' else f'{i / 30:.2f} с'
        draw.text((c * W + 6, y + 4), f'{title}, {words}' if c == 0 else words, font=font, fill=(235, 225, 190))
page.save(sheet, quality=88)
