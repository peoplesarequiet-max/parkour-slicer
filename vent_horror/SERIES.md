# Vent horror series: storyline and rules

The memory of this series. Read it before working on any episode, and update it when an episode is finished.
"Decided" means the user asked for it or approved it. "Open" means nobody has decided yet: ask, don't assume.

## Where the story stands (end of part 2)

Still 3:07 at night. After part 1 the viewer chose **act like you're asleep** (over jumping out of bed and running). The thing climbed over the
foot of the bed, stared, shot out of sight, and came down from the ceiling along the wall beside the pillow. It now hangs from that wall with its
face upside down, inches from the viewer's, and one of its hands lies on the pillow, tapping. It is checking whether the viewer is asleep. The
viewer has not moved or made a sound. The viewer was asked to choose:

- **Scream for help**, or
- **Keep pretending**

## Part 1 (finished, `out/final.mp4`, 37.5 s)

| Time | What happens | Heard |
|---|---|---|
| 0-1.8 | Close-up of the vent, pale fingers push through the slats. Text: "Something was in my vent." Cut to black | Whisper: "Something was in my vent." |
| 2-6 | View from the bed, dark still room | AC hum. "I woke up at three a.m. I think it's still in there." |
| 6-13 | The vent shakes, dust falls | Metal banging, faint, then loud and close. The narrator goes quiet |
| 13-14 | The cover breaks off and hits the floor | Crash |
| 14-17 | Only the black hole | Total silence |
| 17-20 | A head slides out upside down and turns to the viewer | Low drone |
| 20-27.4 | It crawls over the ceiling, down the wall, over the floor, with 4 sudden freezes (0.35-0.8 s) | Fast hand taps |
| 27.4-30 | Gone at the foot of the bed; one hand rises and grips the mattress | Total silence |
| 30-37.5 | Black. "What would you do next?" and the two choices appear as they are spoken | Whisper, then the hum returns for the loop |

## Part 2 (finished, `out/part2/final.mp4`, 40 s): "Don't let it know"

Decided: follows **act like you're asleep**; as tense as possible; a strong hook that opens straight on the picture, never on black;
**quick fades to black (about half a second) at the scene changes**, because hard cuts looked weird to the user; no long black screens. The eyes only narrow,
they never fully close (`OPEN` in `film2.py` stays at .70 or more, lower blacks out too much), and the end question sits over the picture. Work files: `src/room2.py`, `src/eyes.py`, `src/closehand.py`, `src/p2_step*.py`,
`out/part2/`.
Status: timeline, step 1 (room stills) and step 2 (creature stills) approved. Step 3 (movement test) approved. Step 4 (`out/part2/step4_preview.mp4`,
whole short with sound, no whisper yet) approved. Step 5 (`out/part2/step5_narration.mp4`, whispered narration) approved,
with two lines changed afterwards at the user's request: "It's at the foot of your bed. It's checking if you're asleep." In part 2 the
whisper speaks to the viewer as "you". Step 6, the final 1080x1920 render, is made and sent. Timing, movement and fades: `src/film2.py`;
sound: `src/sound2.py`; text and encoding: `src/finish2.py`.

It opens with "You chose to act asleep." (the user's idea) so viewers know there is a first part. That line was added in front of time 0
(`START` in `film2.py`), so the finished file is 40 s long and everything in the table is heard 2 s later in it.

Timeline (approved):

| Time | What happens | Heard |
|---|---|---|
| -2-0 | Head on the pillow. A pale hand is already there, inches away, tapping one finger at a time. Text: "You chose to act asleep." | Whisper: the same line |
| 0-2.5 | The same view, the tapping goes on. Text: "Don't let it know you're awake." | Whisper: the same line |
| 2.5-6.5 | View from the bed through half-closed eyes. The hand from part 1 grips the mattress, then slides out of sight | "It's at the foot of your bed. It's checking if you're asleep." |
| 6.5-11 | Hand after hand comes over the foot of the bed. The head rises last and turns to the viewer | Creaking bed. The narrator goes quiet |
| 11-13 | It freezes and stares. The eyes narrow to a slit | The breathing stops |
| 13-14 | It shoots out of view to the right | Taps racing up the wall |
| 14-17 | The room is empty | Total silence |
| 17-18.5 | Dust falls past the face from above | Hum creeps back |
| 18.5-21 | Dust gets in the eyes, quick fade, and the eyes open on the ceiling: it is flat up there, in the striped light. Only its head turns | Low drone |
| 21-26 | It comes down the wall beside the pillow in 3 bursts, each freeze closer | Fast hand taps |
| 26-29 | Its face slides in upside down, inches away, half in shadow, and tilts | Total silence |
| 29-31 | A glance at the pillow (the view of the hook): its hand comes down, finger by finger. One finger taps | One tap |
| 31-38 | The face keeps staring. "What would you do next?" "Scream for help" or "Keep pretending". Cuts to the tapping hand of the hook | Whisper |

## Part 3 (in progress): "Scream for help"

Decided by the user: the vote was **scream for help** (2 voters). You scream for help in a neutral voice, run out into the hallway, and the creature
chases you over the walls, moving as in part 1. The hallway is long, with white walls, a wooden floor, modern white light, paintings, and one room on
each side. It turns right into the living room: big, with a couch and open stairs to the second floor. You turn round and the creature is gone. Then
you remember mom, asleep, who it might attack. Choice: **get out of the house**, or **wake up and help mom**. The viewer is the character.
Work files: `src/house.py` (hallway and living room), `src/p3_*.py`, `out/part3/`.
Status: step 1 (stills of the new rooms, floor plan) and the timeline below are approved, Claude's additions included. Step 2 (creature stills `out/part3/step2_*.png`: the scream, on
the wall, on the ceiling, fingers round mom's door) is approved. Step 3, the movement test of the chase (`out/part3/step3_motion.mp4`, film time 7.0 to
24.6 s, no sound), is approved ("beautiful"). Step 4, the low-res preview of all 40 s with sound (`out/part3/step4_preview.mp4`), is approved, with scream take 1.
Step 5, the whispered narration (`out/part3/step5_narration.mp4`), is sent, waiting for the OK. Next: step 6, the final 1080x1920 render and the posting instructions.
The whisper: "You chose to scream for help." | "Mom is" (at the portrait) ... "still asleep upstairs." (at her door) | "What would you do next?" | "Get out of the house?" | "Or, wake up mom?".
Silent from the scream until the creature is gone. A whisper is always quieter than the scream.
Step 4 in short: `film3.py` now holds the whole film in three sets: the bed (`film_bed`), the way out through a real bedroom door (`film_out`, `room.DOORWAY`),
and the house (`film_house`). It opens on exactly the pose part 2 ended on. You fall out of bed, kick away the vent cover from part 1 and throw the door open.
"Mom is" stands over the portrait and "still asleep upstairs." under her door, so it works without sound. At the end the lamp over mom's door flickers, then
two hands come round it and push it further open. `sound3.py` makes the sound, `finish3.py` the texts, `scream.py` the scream.
**The scream, corrected by the user ("more human, less loud"):** the first one was distorted and held a flat tone, and sounded like a machine. Now the real
voice stays intact, rises and falls in one arc, stays under about 300 Hz, and is about 7 dB quieter; you gasp before it and a shaky breath comes after. No distortion, no
artificial roughness, never the loudest thing in the film. The voice is half a woman's and half a man's, so the viewer can be anyone (three takes:
`out/part3/step4_scream_takes.mp3`; take 1 is in the film).
`src/film3.py` holds the timeline: your run (`SPEED`, `GAZE`, `STEPS` = when a foot lands), the lights (`OUT`, `ON`), the two crawls (`FIRST`, `SECOND`) and
the paintings (`HIT` = when each one is knocked off). The chase uses part 1's crawl turned along the hallway (`src/chase.py`), with longer steps.
The hallway became 30 m, because at a running speed 22 m was over too soon for two looks back. A look back is one quick turn, then the view holds still and
the creature moves through it. You slow down while you look. The creature knocks the paintings off the wall as it runs over them; they stay on the floor
when it is gone, as the only trace of it. A small white light over mom's door makes her door and the fingers readable on a phone.

Timeline (approved; * = Claude's own additions):

| Time | What happens | Heard |
|---|---|---|
| 0-2 | Where part 2 ended: its face upside down, inches away. Text: "You chose to scream for help." | Whisper: the same line |
| 2-4 | Text: "HELP!" Its head snaps back* | The scream, then silence for a moment* |
| 4-7 | Out of bed, across the dark room, through the door | Bare feet, panting, hands slamming on the wall behind you |
| 7-10 | The bright white hallway. You run | Footsteps on wood |
| 10-12 | You look back: it comes out of the dark bedroom and onto the wall. The ceiling lights go out one by one as it passes under them* | Fast hand taps |
| 12-17 | You run on, the dark catches up*. A second look back: on the wall, then the ceiling, much closer | Taps right behind you |
| 17-19 | Round the corner to the right, into the living room | One last slam |
| 19-24 | You stop and turn round. The hallway is empty; the lights come back on one by one*. Nothing there | Total silence |
| 24-27 | Your eyes stop on the portrait at the end of the hallway*: mom | Whisper: "Mom is still asleep upstairs." |
| 27-31 | You look up the open stairs. Her door stands ajar* | Low drone |
| 31-40 | Front door and stairs in one picture. "What would you do next?" "Get out of the house" or "Wake up mom". In the last second pale fingers close round mom's door from inside* | Whisper |

## Decided: characters

- **The creature.** Pale humanoid, long thin segmented torso, 6 long limbs ending in human-like hands, human-like head,
  hollow dark eyes. Mostly in shadow, never fully lit. It has no name.
- **How it moves.** Like a centipede: limbs move in a wave from front to back, the body bends side to side, planted hands
  never slide. Fast bursts, then sudden random freezes of 0.3-1 s, and in a freeze only the head turns to the camera.
- **The narrator.** The person in the bed, never seen. A basic, genuine whisper in short sentences. Part 1 says "I" and "my";
  from part 2 on, after the viewer has chosen, it says "you" and "your" (don't mix the two in one part).
  Speaks at the start to explain what is happening, stays silent once the creature is moving, and comes back at the end.

## Decided: look and sound

- PS1 horror, vertical 1080x1920, 30 fps, Blender (Eevee) driven by Python.
- One small bedroom at night, built to the user's floor plan: bed, side table, door with the vent above it, dresser with TV
  and a clock at 3:07, chair with clothes, poster, rug. Keep the layout and the models.
- The camera is the narrator lying still in bed; no zooms. In part 1 it breathes and turns the head slowly. **From part 2 on the head never
  turns: it lies still and only the eyes follow the creature**, in small quick jumps that then hold (`HEADS`, `EYES`, `gaze` in `film2.py`).
  A new head position is only allowed in the black of a fade, and the picture must already be still when it fades in. In part 3 the viewer
  leaves the bed and runs, so there the head does turn (the user's story asks for it).
- The house (`house.py`): the bedroom door opens into the near end of the hallway; mom's bedroom is upstairs, off the gallery over the living room;
  the front door is under that gallery. Mom's portrait hangs at the end of the hallway. The hallway is bright, so the creature stays in the dark part.
- Sound is generated in Python: AC hum, metal banging, crash, hand taps, one low drone. No music. Real silence before the scares.
- Text is short, large, centred and clear of the app buttons at the bottom and right.
- Each short opens with a hook, ends on a question to the viewer and loops cleanly into its start.

## Open

- What happens after part 3.
- The name of the series and of the creature, where it came from, how many parts there are.

## How the user likes to work

- In steps, showing each one and waiting for an OK: still of the room, still of the creature, short motion test, low-res
  preview of the whole video, narration, final render.
- A notification whenever a long step or render is done.
- Check every render for clipping, sliding hands and shots too dark to read on a phone.

## Making the next part

- Reuse `src/`: `room.py`, `creature.py`, `crawl.py` (movement), `film.py` (timeline), `sound.py`, `voice.py`, `finish.py`.
  Commands are in `README.md`. Copy the timeline for a new part (`film2.py`, `sound2.py`, `finish2.py` are
  the newest and have the still head, eye jumps, eyelids and fades) so the older parts can still be rebuilt.
- 6 samples look the same as 48 in this style. With 3 render workers on 4 cores, 894 full frames took about 35 minutes, and part 2's 1200 frames about 55 minutes.
- The pixel font in `finish.py` only holds the letters used so far: a new text may need a new letter drawn.
- Nobody can hear the sound in a cloud session: check levels, true silence and the words with a speech recogniser, and ask
  the user to listen.
