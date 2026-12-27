# Neotvírej

A Czech PS1-style horror series for Shorts and TikTok. Story and rules: `SERIES.md`. The tools it shares (PS1 look, creature, movement) are in `../vent_horror/src`.
Needs Python with `bpy numpy pillow scipy` and `ffmpeg`. Run in this folder:

    python src/step1.py 16                        # stills of the places -> out/part1/ (or only some: step1.py 16 okno zrcadlo)
    python src/step2.py 16                        # stills of the characters (or only some: step2.py 16 zrcadlo dvere)
    python src/film.py check                       # sliding feet, reach, clipping, freezes of the film
    python src/film.py render RAWDIR 4 480 360:756 # frames 360 to 755 (30 per second); run several ranges side by side
    python src/motion.py RAWDIR OUT.mp4            # the frames as a video without sound
    python src/zvuk.py zvuk.wav                    # the soundtrack with the voices, timed by film.py
    python src/konec.py RAWDIR zvuk.wav OUT.mp4 1080   # look, fades, Czech text, sound -> the video (konec.py text OUT.png: all texts on one sheet)
    python src/plan.py                            # floor plan
    python src/hlasy.py MODELDIR voice            # the Czech lines (already made, in voice/)
    python src/scena2.py 16                       # part 2: stills of the characters (or only some: scena2.py 16 dvere; scena2.py check: what goes through what)
    python src/film2.py check                      # part 2: planted feet and hands, what goes through what
    python src/film2.py render RAWDIR 3 480 540:1056 # part 2: frames; then motion.py RAWDIR OUT.mp4 film2
    python src/zrcadlo2.py RAWDIR 3 480 0:84         # part 2: the mirror shot, into the same folder
    python src/zvuk2.py SOUND.wav                    # part 2: the sound
    python src/konec.py RAWDIR SOUND.wav OUT.mp4 540 film2   # part 2: picture, text and sound together

- `src/klekanice.py`: Klekánice, whole, and her poses. `src/scena2.py`: the scene of part 2, in which the front door opens.
- `src/flat.py`: the flat, the landing with the lift, the yard. The mirror is a second copy of the flat behind a hole in the wall, as PS1 games did it.
- `src/postavy.py`: Kuba, you, and the arm of Klekánice. You are only visible in the mirror world.
- `src/film.py`: part 1 as a function of time: Kuba's walk, the lift, the arm, the camera, the light.
- `src/tex.py`: all textures.
