"""Generate PWA icons for CropMitra AI."""
from PIL import Image, ImageDraw
import os

icon_dir = os.path.join('frontend', 'static', 'icons')
os.makedirs(icon_dir, exist_ok=True)

sizes = [72, 96, 128, 144, 152, 192, 384, 512]

for size in sizes:
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Green circle background
    padding = max(1, int(size * 0.02))
    draw.ellipse([padding, padding, size - padding, size - padding], fill='#198754')

    # White inner circle
    inner = int(size * 0.22)
    draw.ellipse([inner, inner, size - inner, size - inner], fill='#ffffff')

    # Green leaf shape in center
    cx, cy = size // 2, size // 2
    leaf_r = int(size * 0.17)
    draw.ellipse([cx - leaf_r, cy - leaf_r, cx + leaf_r, cy + leaf_r], fill='#198754')

    # Small white sprout mark
    sr = int(size * 0.06)
    draw.ellipse([cx - sr, cy - sr - int(size*0.04), cx + sr, cy + sr - int(size*0.04)], fill='#ffffff')

    filepath = os.path.join(icon_dir, f'icon-{size}x{size}.png')
    img.save(filepath, 'PNG')
    print(f'Created: {filepath}')

print('All PWA icons generated successfully.')
