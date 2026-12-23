import sys
from PIL import Image
out, *fs = sys.argv[1:]
s = Image.new('RGB', (730 * len(fs), 1280))
for i, f in enumerate(fs):
    s.paste(Image.open(f).convert('RGB').resize((720, 1280), Image.LANCZOS), (i * 730, 0))
s.save(out)
