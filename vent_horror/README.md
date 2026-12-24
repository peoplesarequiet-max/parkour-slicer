# Vent horror short

PS1-style vertical horror short (1080x1920, 30 fps, 37.5 s), built entirely from Python in Blender (Eevee).

    python3 -m venv .venv && .venv/bin/pip install bpy==5.2.6 numpy scipy pillow   # Python 3.13
    .venv/bin/python src/step1_room.py 24      # -> out/step1_room.png
    .venv/bin/python src/step2_creature.py 24 /tmp/raw.png bed        # or: closeup
    .venv/bin/python src/step3_crawl.py check                         # sliding / reach / clipping, no render
    .venv/bin/python src/step3_crawl.py render RAWDIR 0 90 1 6        # then: encode RAWDIR out/step3_crawl.mp4
    .venv/bin/python src/film.py check                                # whole creature sequence: sliding, clipping, bed
    .venv/bin/python src/film.py render RAWDIR 6 0:900:1              # all frames (add `low` for a 270x480 preview)
    python src/voice.py MODEL.onnx af_nicole.bin voice                # whispered lines (already made, in voice/)
    .venv/bin/python src/sound.py sound.wav                           # soundtrack, timed from film.py
    .venv/bin/python src/finish.py RAWDIR sound.wav out/final.mp4     # PS1 pass, text, black frames, mux
    .venv/bin/python src/plan_check.py /tmp/plan.png                  # top-down view of the layout

Headless Linux also needs `libegl1 libegl-mesa0 mesa-vulkan-drivers`.
Frames render at 360x640 and are scaled exactly 3x with 15-bit dithering (`src/ps1.py`).
The room follows the user's floor plan (`src/room.py`); the creature mesh and arm IK live in `src/creature.py`.

## Part 2

    .venv/bin/python src/film2.py check 2.5 29                        # sliding, reach, clipping, bed and walls
    .venv/bin/python src/film2.py render RAWDIR 6 640 -60:1140        # all frames (480 instead of 640 for a preview)
    .venv/bin/python src/sound2.py sound2.wav                         # soundtrack, timed from film2.py
    .venv/bin/python src/finish2.py RAWDIR sound2.wav out/part2/final.mp4 1080

Its film clock starts at -2 s, so frames before zero have negative numbers. Lines: `p2_*` in `src/voice.py`, times: `SAY` in `src/film2.py`.

## Part 3

    .venv/bin/python src/film3.py check                               # sliding, reach, clipping, walls: the scream and the chase
    .venv/bin/python src/film3.py render RAWDIR 6 640 0:1200          # all frames (480 instead of 640 for a preview)
    python src/scream.py MODEL.onnx VOICEDIR voice/p3_help.wav        # the scream (already made, in voice/); also needs pyworld
    .venv/bin/python src/sound3.py sound3.wav                         # soundtrack, timed from film3.py
    .venv/bin/python src/finish3.py RAWDIR sound3.wav out/part3/final.mp4 1080

## Part 4

    .venv/bin/python src/p4_step1_rooms.py 16                         # stills of the gallery, mom's room and the porch -> out/part4/
    .venv/bin/python src/p4_plan.py                                   # floor plan with your way and the air ducts
    .venv/bin/python src/p4_step2.py 16                               # stills of the creature and of mom, with a clipping report
    .venv/bin/python src/film4.py check                               # sliding, reach, clipping: the vent and the railing
    .venv/bin/python src/film4.py render RAWDIR 2 480 438:918         # frames of the movement test
    .venv/bin/python src/p4_step3_motion.py encode RAWDIR out/part4/step3_motion.mp4
    .venv/bin/python src/film4.py render RAWDIR 2 480 0:1253          # all frames of the preview (6 640 for the final film)
    python src/people.py MODEL.onnx VOICEDIR voice                    # what you and mom say (already made, in voice/); also needs pyworld
    .venv/bin/python src/sound4.py sound4.wav                         # soundtrack with the voices, timed from film4.py
    .venv/bin/python src/finish4.py RAWDIR sound4.wav out/part4/step4_preview.mp4 540
    .venv/bin/python src/finish4.py RAWDIR sound4.wav out/part4/final.mp4 1080

## Narration

Six whispered lines, spoken by Kokoro-82M (open model, Apache-2.0, voice `af_nicole`) and turned into a true whisper by
`src/voice.py`. The finished WAVs are in `voice/`, so the film builds without the model. To redo them, install
`onnxruntime kokoro-onnx scipy` and join the shards of the npm package `kokoro-q8-shards`; the voice file is in `kokoro-js`.
Lines and wording: `LINES` in `src/voice.py`; when they are heard: `SAY` in `src/film.py`.
