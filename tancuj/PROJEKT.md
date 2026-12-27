# Tancuj! (one funny short for a Czech audience)

The user's request (27 December 2026): *"v tomto meste je monstrum kteremu kdyz se nelibi jak tancujes tak te sni. Than a sequence where the monster dances sturdy emotes and
tiktok dances and the citizens do too in sync. The song im using is jebe x memories remix"*. It is **not** part of `neotvirej/` or `vent_horror/`: funny, colourful, same PS1 look and tools.

## What happens (28.8 s, vertical 1080x1920, 30 fps)

| Time | Picture | Heard |
|---|---|---|
| 0-2.2 | The square of Horní Dolní at night, the town sign. A huge monster looks over the roofs, in front of the moon | "V tomhle městě je monstrum." |
| 2.2-4.9 | A clerk dances terribly under a street lamp. Behind him the monster's brows come down | "Když se mu nelíbí, jak tancuješ," |
| 4.9-5.9 | It comes at you with its mouth open. From inside: the teeth close on the town | "tak tě sní." A roar, CHOMP |
| 5.9-7.6 | His shoes and glasses on the cobbles, the whole town behind them. A burp. The monster's eyes slide to the others | Real silence, clink, burp, gulp |
| 7.6 (DROP) - 26.8 | The dance, 48 beats: sturdy, heels (paty), hands (ruce), swing (houpacka), sturdy again, finale | The song |
| 26.8-28.8 | Everybody stands still and points at you | "A teď ty!" |

## The song

- The user names the song "jebe x memories remix". It is in no database (searched on 27 December): **tempo and drop are unknown, ask the user for the file.** Until then `src/zvuk.py` plays a beat of its own
  (150 BPM, F minor, music box and accordion), only as something to dance to.
- Everything after the drop is counted in beats. For another tempo: `BPM=140 film.py render ...` and the whole dance follows. With the file: `zvuk.py OUT.wav SONG.wav SECOND` (the second of its drop).
- For TikTok it is best to also add the official sound in the app, at volume 0 or 1, so the video is listed under the song.

## Who is who

- **The monster** (`people.py`): 6.5 m, violet fur, light belly, horns, big square teeth, yellow eyes. The brows say what it thinks. `look()` moves jaw, brows, pupils.
- **The town**: man in a blue tracksuit, grandma with a red headscarf, policeman, girl with pink hair, pub cook, schoolboy, grandpa with a hat, lady in a bathrobe with curlers. All of them look scared, all of them dance
  perfectly: that is the joke. The clerk (glasses, red tie) is eaten.
- One skeleton for all (`figure.py`), poses without units (`moves.py`), so they are always in sync. A spare move that is not used yet: `beh` (running man).

## Commands (Blender's python; numpy, scipy, Pillow)

    python src/film.py check                                     # nobody goes through anybody, feet do not slide or sink
    python src/film.py render RAW 2 480 0:864                    # preview; final film: 5 640. In three processes: split the range
    python src/hlas.py MODELDIR voice M2 1                       # narrator (Supertonic 3) and the four who shout; the last line is seed 2: ... M2 2 m4
    python src/zvuk.py sound.wav                                 # or: bez-hudby | SONG.wav SECOND
    python src/finish.py RAW sound.wav OUT.mp4 1080

Shadows only from the lamps Celni, Kuzel, Disko: the others cost half of the time and change nothing you can see.

## Where it stands (27 December 2026): finished

The user added the song themselves and uses `out/tancuj_nahled.mp4` as it is (28.8 s, 1080x1920, -14.8 LUFS, peak -1.4 dB): "the version u provided is enough". No final render is needed.
If they ever want a sharper one or another tempo: 6 samples at 640, `BPM` and the drop as described above.
