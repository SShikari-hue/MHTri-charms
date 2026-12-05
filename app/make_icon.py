#!/usr/bin/env python3
"""Draws the app icon (a charm pendant) -> icon.png (AppImage, window) and icon.ico (Windows). Needs Pillow."""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1024
img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((40, 40, S - 40, S - 40), radius=200, fill='#15201e')
gold, dark, sea = '#eac54f', '#a8851f', '#5cbcb2'
d.line([(290, 150), (500, 318)], fill=dark, width=22)                     # cord
d.line([(734, 150), (524, 318)], fill=dark, width=22)
d.ellipse((470, 300, 554, 384), outline=gold, width=22)                    # ring
d.polygon([(512, 390), (720, 600), (512, 900), (304, 600)], fill=gold)     # pendant
d.polygon([(512, 470), (630, 600), (512, 790), (394, 600)], fill=sea)      # gem
d.polygon([(512, 470), (630, 600), (512, 600)], fill='#8fd8cf')            # gem light
img = img.resize((256, 256), Image.LANCZOS)
img.save(os.path.join(HERE, 'icon.png'))
img.save(os.path.join(HERE, 'icon.ico'), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print('icon.png, icon.ico')
