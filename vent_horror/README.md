# Vent horror short

PS1-style vertical horror short (1080x1920, 30 fps, ~32 s), built entirely from Python in Blender (Eevee).

    python3 -m venv .venv && .venv/bin/pip install bpy==5.2.6 numpy scipy pillow   # Python 3.13
    .venv/bin/python src/step1_room.py 24      # -> out/step1_room.png

Headless Linux also needs `libegl1 libegl-mesa0 mesa-vulkan-drivers`.
Frames render at 360x640 and are scaled exactly 3x with 15-bit dithering (`src/ps1.py`).
