# Neotvírej: storyline and rules

The memory of this series. Read it before working on any part, and update it when a step is approved or a part is finished.
A Czech horror series in four parts, vertical shorts, written in Czech from the start (not a translation). It is separate from `../vent_horror`, but uses its tools.
"Decided" means the user approved it. "Claude's idea" means proposed and not yet confirmed.

## The story (approved as a pitch: "start with Neotvírej")

You are home at night in a panelák, alone with your little brother **Kuba**. The intercom rings: Kuba is downstairs and begs to be let in. But Kuba is asleep in his bed.
Behind it is **Klekánice**, who in the old Czech rule takes children who stay out after the evening bells. Here she also **takes their place at home**.
The boy downstairs is the real Kuba. She lies in his bed.

| Part | What happens | Ends on |
|---|---|---|
| 1 | Kuba rings, Kuba sleeps. He stands under the lamp, then the lift comes up and somebody knocks | Vote: **Otevřít, nebo vzbudit bráchu?** In the mirror your brother sits up in bed behind you, and turns his head |
| 2 | Whichever they choose, the boy at the door is the real one: "Kdo spí v mojí posteli?" She unfolds: here her far too long arm is seen for the first time | A vote |
| 3 | You both flee in the old lift without an inner door, she climbs down the shaft after you | A vote |
| 4 | Kuba gets home, but the bells ring while you are still outside. You ring your own flat: "To jsem já. Otevři mi." You look up, and **you are already standing in the window** | Leads straight back into part 1 |

Every part hides a clue. Part 1: Kuba's shoes are missing from the hall. The line "Vidím tě v okně." of part 1 is heard again in part 4, from the other side.

## Part 1, timeline (approved, about 33 s; * = Claude's additions)

| Time | What happens | Heard |
|---|---|---|
| 0-4 | The intercom rings. You look into your brother's room: someone small is under the blanket | "Dole zvoní brácha." "Jenže brácha spí." |
| 4-11 | You pick up | Kuba: "To jsem já. Otevři mi! Je mi zima. Prosím!" |
| 11-16 | You let the handset hang* and look out of the kitchen window: a small figure in the snow* under a lamp. It looks up. The lamp goes out | Tinny, out of the hanging handset*: "Vidím tě v okně." |
| 16-24 | The lift comes up by itself and stops at your floor. Through the peephole the landing is dark | Silence, then a quiet knock |
| 24-30 | "Otevřít, nebo vzbudit bráchu?" | "Co uděláš?" |
| 30-33.5 | In the hall mirror*: behind you the brother sits up in bed in one go, does not move, then only his head turns to you. Your eyes go to him | Nothing |

Why the mirror: it shows what you look like, so that part 4 (you in your own window) is understood at once.

## Part 2, "Kontrolní otázka" (the trick question): story approved, about 35 s

The vote (27 December 2026): **otevřít**. The user chose this story out of three.

| Time | What happens | Heard |
|---|---|---|
| 0-3 | In the mirror he still sits in bed, looking at you | "Rozhodli jste: otevřít." |
| 3-8 | The door on its chain. Kuba, covered in snow, looks past you down the hall | Kuba: "Kdo to spí v mojí posteli?" |
| 8-12 | From the bed, in the same voice | "Nepouštěj ho. To nejsem já." |
| 12-18 | You ask both the same question. From the bed; then from the door | "Jak se jmenuje náš pes?" "Jmenuje se Alík." "My přece žádnýho psa nemáme." |
| 18-20 | The one in bed smiles | Silence |
| 20-27 | She unfolds, taller and taller, up to the ceiling. The lamp dies | |
| 27-31 | You both run out to the landing | "Výtah, nebo schody?" (the vote) |
| 31-35 | Your own door closes by itself, long fingers round its edge. From inside, in YOUR voice | "To jsem já. Otevři mi." (leads to part 4) |

Claude's idea, not yet confirmed: in part 2 Klekánice **still wears Kuba's face**: his small smiling head on her own endless body. Her own face is saved for part 3.

## Czech, decided

- The user, listening to the sample, said the Czech sounds natural. Voices: Supertonic 3 (open model, OpenRAIL-M licence, 44.1 kHz, `lang='cs'`). You: `M5`, turned into a whisper with
  `vent_horror/src/voice.py`. Kuba: `F3` made 13 % smaller, through an intercom filter. Whole sentences in one go: single short words come out unclear.
- **Never write a line that gives away whether "you" are a man or a woman** (not "vybral sis"): after a vote say "Rozhodli jste: ...", in the story use the present tense.
- Check every line with a recogniser set to Czech. AI label on when posting.

## Rules taken over from vent_horror (the user's own)

PS1 horror, 1080x1920, 30 fps, sound made in Python, no music, real silence. Strong hook, never a black opening. Hands and feet never slide. Bursts and freezes. The monster is mostly in
shadow. Text short, large, centred, clear of the app buttons. Quick fades between scenes, no long black. Nothing too dark for a phone. Work in steps, show each, wait for the OK, notify when long
steps are done: 1 rooms, 2 characters, 3 movement test, 4 preview with sound, 5 voices, 6 final render and posting instructions.

## Where the work stands

- Story and part 1: approved. Voices: approved from a sample (`out/part1/hlasy_ukazka.mp3`).
- **Step 1, stills of the places** (`out/part1/step1_*.png`, floor plan `step1_plan.png`): approved.
- **Step 2, stills of the characters** (`out/part1/step2_*.png`, `src/postavy.py`): approved.
- **Step 3, movement test** (`out/part1/step3_pohyb.mp4`, `src/film.py`): approved. Three pieces of the timeline:
  - *Yard* (12-16.4 s): Kuba speaks into the bell panel. At 13.35 only his head turns, up to your window. The lamp flickers and dies at 14.75. At 15.3 he runs for the house, right under you.
  - *Landing* (16.4-25.2 s): the peephole never moves. Dark; the light of the cabin climbs up the little window (17.2-19.0); the door opens (19.75) and he stands there facing you; seven steps; the lift door closes behind him and takes the light away; he looks up at you and knocks (24.15).
  - *Mirror* (no longer in part 1, saved for part 2; the poses are in `postavy.py`, the timing in `film.py` of commit c89423e): the blanket rises, then three bursts with freezes in which nothing moves at all: the hand on the wall above his door (31.0), along the ceiling (31.8), down beside your hood (32.5). At 32.9 your eyes go to the side. Cut.
- **Step 4, the whole part as a preview with sound** (`out/part1/step4_nahled.mp4`, 33.5 s): approved. New in it:
  - 0-2.75 the intercom rings, the handset shakes ("Dole zvoní brácha."); 2.75-5.05 his room ("Jenže brácha spí."), it rings again behind you; 5.05-8.0 your hand in the yellow sleeve lifts the
    handset ("To jsem já. Otevři mi!"), mum's note stays in the picture; 8.0-10.35 you look at Kuba's empty hook and empty place in the shoe rack ("Je mi zima. Prosím!" The clue);
    10.35-11.75 you let go, the handset swings on its cord; then the yard, "Vidím tě v okně." the moment he has looked up, and the lamp dies on the last word.
  - 25.2-26.95 the front door from the inside: the handle goes down by itself and **stays down** ("Otevřít,"); 26.95-30 his room ("nebo vzbudit bráchu?" The cut is on "nebo"). At 28.44 the
    handle snaps back behind you, the lamp in the hall gives way. "Co uděláš?"
  - 30-33.5 the mirror, in digital silence. **The first ending, Klekánice's arm reaching over you, was taken out**: the user found the hand "really random and unnecessary for the start of a series",
    the rest "great". Now: you lean closer to the mirror (never turn), he sits up (30.95-31.36), is perfectly still, only his head turns (32.05), your eyes go to him (32.7). The new ending is
    Claude's idea, approved. The end jumps straight back into the ringing.
  - Text: your whisper is white, what Kuba says is warm yellow. The whole question stands in one picture (vote). Sound: `src/zvuk.py`. -16.7 LUFS.
- **Step 5, the voices** (`out/part1/step5_hlasy.mp4`, same picture as step 4): approved. Same voices, new takes. `src/hlasy.py` holds which take, how it is acted, and makes exactly
  the same recording every time.
  - The clearest of 6 to 8 takes of each line, picked by a Czech speech recogniser **inside the finished soundtrack**, not dry. It hears every line; what is left are slips in spelling ("bráha", "my").
  - "Je mi zima, prosím." came out as "zema" in almost every take and in most voices. As two sentences, "Je mi zima. Prosím!", it is right. Changing Kuba's mouth size did not help.
  - Acting: Kuba shivers a little on "zima" (more, and nobody understands him), and "Vidím tě v okně." is said with half its melody, too calmly. The intercom lets a little more through (250-4300 Hz).
  - "nebo" has to fall on the cut at 26.95: with a new take of p1_volba, move its start.
- **Step 6, the final video** (`out/part1/neotvirej_1_final_1080x1920.mp4`, 33.5 s, 6 samples at 360x640, about 40 minutes in three processes): made and sent. **Part 1 is finished.**
  - Told the user for posting: a Czech account of its own, 20:00-21:00, five hashtags, cover at 0:14, AI label on, no music added. Pinned vote: open the door, or wake the brother, 48 hours.
    A few hours later the clue: "Koukněte se znovu na věšák a botník (0:08). Něco tam chybí" (Kuba's jacket and shoes are gone, so he really is outside). Never answer which brother is real.
- **Part 2, step 2, stills** (`out/part2/step2_*.png`, all on one sheet: `step2_prehled.png`): approved. New: the front door really opens and has a chain
  (`flat.OPEN`), Kuba covered in snow, `src/klekanice.py` (her whole body and poses), `src/scena2.py` (the scene, the stills, `check`: what goes through what). There is no step 1, the places exist.
- **Part 2, step 3, movement test** (`out/part2/step3_pohyb.mp4`, `src/film2.py`, 18.0-35.2 s of the film, no sound): approved.
  - 18.0 the one in bed: neutral, a small smile (18.95), a big one (19.35). 20.2 from the hall: only the neck grows, in two bursts (20.75, 21.65), the lamp flickers each time. 22.60 four dark frames; then she is out
    of the bed on her hands. 23.05 she stands up, 24.12 the head tilts, 24.55 under the lintel, 25.42 up to the ceiling of the hall, 26.38 her face drops to yours. Between the bursts nothing moves at all.
  - 27.0 you run out behind Kuba; 28.3 the landing: he looks at the lift, the stairs, you. 31.2 your door: slowly almost shut (32.55), the fingers slip away (32.95), bang (33.26). 33.95 the peephole goes dark.
- **Part 2, step 4, preview with sound** (`out/part2/step4_nahled.mp4`, 36.6 s, 540x960): sent on 27 December, waiting for the user's OK. New: `src/zrcadlo2.py` (the mirror shot, in part 1's scene), `src/zvuk2.py` (sound),
  the `p2_*` lines in `src/hlasy.py` and `voice/`, the texts in `src/film2.py`; `konec.py` and `motion.py` take `film2` as their last argument.
  - Shots: 0 mirror (the view closes in on him, the light flickers at 1.72, then his head is tilted) | 2.8 the door flies open to the chain, Kuba looks at you, then past you | 6.7 bed "Nepouštěj ho. To nejsem já." |
    9.6 you ask, looking at Kuba | 11.9 the one in bed answers first: "Alík. Jmenuje se Alík." (said twice, because on its own the name was not understood) | 14.85 Kuba: "My přece žádnýho psa nemáme." | 18.0 as in step 3.
  - Sound: three knocks at 0.02; a clock ticks in his room and stops at the smile (18.95), then digital silence until the neck (20.75). The last line is your own whisper, from behind the door, in your white text.
  - Kuba and the one in bed have the same yellow text on purpose. Mouths follow the loudness of the recorded lines.
- **Next**: step 5, the voices (best takes, how they are acted), then step 6, the final render (1080x1920) and the posting instructions.

The flat (3rd floor): hall with the intercom, a mirror beside the front door, coats and shoes; Kuba's room straight ahead at the end of the hall, his bed under the window; the kitchen on the
right with the window to the yard; outside the front door the landing with the lift. In the hall his hook and his place in the shoe rack carry his name and are empty (the clue). Under the
intercom hangs mum's note "Kubo, doma v 6! Máma": the rule, before anyone knows it is one.

The characters:
- **Kuba**: seven, 1.18 m, red puffy jacket, blue bobble hat, yellow scarf, mittens. A small red dot in the snow, easy to find on a phone.
- **You**: yellow hoodie with the hood up, dark hair, face half in shadow, could be a boy or a girl (the hoodie is approved). Only ever seen in the mirror, and in part 4 in the window.
- **Klekánice**, part 2: a child's head (Kuba's face, grinning) on a thin neck as long as an arm, Kuba's pyjama top torn over her ribs, grey skin, ribs and backbone, a black skirt of rags, bare feet, too many elbows. About
  3.5 m long: she has to bend under every ceiling. Not seen in part 1 (lesson: no monster before the story has earned it). Her arm is built and saved for part 2: 5 m long, too many elbows, thin bones, grey skin, a torn sleeve, fingers far too long. It comes out from under Kuba's blanket, through the door, along
  the ceiling, and hangs down beside your hood. The hair on the pillow does not move at all. She is never fully lit: the hall lamp is nearly dead by then, street light falls in through the kitchen.
