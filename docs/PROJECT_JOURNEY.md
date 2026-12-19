# The full story: everything I tried

The [main page](../README.md) is the short version. This is everything, in
the order it happened, failures included. Each step says what I tried, what
happened, and what I took from it.

**Contents**
1. [Teaching an AI to see Valorant](#1-teaching-an-ai-to-see-valorant)
2. [Measuring crosshair placement](#2-measuring-crosshair-placement)
3. [Building a pro yardstick from 100 videos](#3-building-a-pro-yardstick-from-100-videos)
4. [The teammate problem](#4-the-teammate-problem)
5. [Putting a human in the loop](#5-putting-a-human-in-the-loop)
6. [Bugs that cost me days](#6-bugs-that-cost-me-days)
7. [What the pro data showed](#7-what-the-pro-data-showed)
8. [Coaching myself](#8-coaching-myself)
9. [Turning it into an app anyone can use](#9-turning-it-into-an-app-anyone-can-use)
10. [The math behind it](#10-the-math-behind-it)

---

## 1. Teaching an AI to see Valorant

**Learning the language.** I came from Java, so I learned Python by mapping
each new idea onto something I already knew from Java.

**An off-the-shelf AI failed.** I ran a standard object-detection model
(YOLOv8, trained on everyday photos) on my own gameplay. It labeled my hand
a "person," my knife a "skateboard," and an ability a "motorcycle," and it
missed real enemies standing in the open. Valorant's art style looks nothing
like real photos, so the model's knowledge didn't carry over.

**Training my own detector.** I fine-tuned the model on 1,170 labeled
Valorant screenshots from a public dataset, training on my own graphics card
(which meant reinstalling PyTorch with GPU support and fixing a
Windows-specific crash). It found **93%** of enemies, and **94%** of what it
boxed were real enemies.

**"That's not an enemy, that's my teammate."** A detection that looked right
turned out to be a teammate. I caught it only by zooming in. Reading Riot's
own article on how the game draws characters, I learned that enemies get a
red outline glow and teammates get blue. Every enemy I sampled from the
training data (20 of 20) had a red outline.

**The outline-color experiment.** Valorant lets players choose the enemy
outline color, so I recorded the practice range with each setting. Purple
got 10 detections. Yellow, the color I play with, got **0**. Red, the color
the model was trained on, came second. My theory was that the model relied on
how much the outline *stood out from the background* rather than the color
itself: purple pops against tan walls, and yellow blends in.

**More colors didn't help.** I tried adding training images with the other
outline colors. It didn't fix the problem, and it made a new one worse: the
model got more willing to box teammates too.

**The grayscale idea.** To take color out of the picture completely, I
retrained the detector on black-and-white images. **After that it detected
enemies in every outline color I tested.** The weakest color's confidence
rose almost fivefold (0.06 → 0.29) and the gap between colors shrank. It also
meant one recording worked for every color setting, instead of needing new
footage for each. Some colors still scored a little lower than others,
because black-and-white images keep brightness, which fit the contrast
theory. The trade-off was that with no color at all, telling teammates from
enemies got even harder.

**Catching my own mistake.** Crosshair placement is about the enemy's
**head**, not their body, so I trained a second detector just for heads
(2,836 images; 89% found, 94% correct). The crosshair itself needs no AI:
Valorant always draws it at the exact center of the screen.

## 2. Measuring crosshair placement

**First real run.** I recorded a 5-minute Deathmatch (every player is an
enemy, so no teammate confusion). The first run reported 129 "enemy
appearances." Most were junk: my gun, the floor, doorways, the scoreboard.

**Two models have to agree.** I made the program ignore the top and bottom
of the screen (where the game's menus and gun are) and only trust a head if
it sits inside a body box from the *other* model. That cut 129 to **41 real
appearances**.

**Throwing out everything that isn't a fight.** On a pro video, a full
frame-by-frame check found only 11 of 66 detections were real. The rest came
from replay screens, the buy menu, the scoreboard, and spectator mode. I
wrote fast checks for each one using pixel colors and text reading (for
example, the red "KILLED BY" banner), with no AI needed. One video went from
133 detections to 66. **More than half of what the AI found wasn't combat at
all.**

**Smoke.** I added a check for smoke near the enemy so I could compare
fights through smoke with clear sightlines.

## 3. Building a pro yardstick from 100 videos

**Recording, then downloading.** My first plan recorded pro gameplay videos
live from YouTube and cut out the ads automatically. I dropped that the same
day and switched to downloading the videos directly, about 104 in total.

**Scale.** A single 48-minute video meant checking 86,160 frames and took
about 87 minutes. The whole set ran for days, so I built a "watchdog" that
restarts the job automatically after a Wi-Fi drop or a crash.

## 4. The teammate problem

This was the hardest problem in the project. Three approaches failed before
one worked.

**Three clues, three failures.** Using 57 confirmed enemy frames and 101
teammate frames, I tested three ways to spot a teammate without AI:

- **Outline color.** No difference between the two groups (1.0% vs 1.7% of
  pixels).
- **Name-tag color.** It fired on almost nothing, because the name tags
  have no colored background.
- **Reading the name tags.** It got 21–28% "hits" on enemies and teammates
  alike, which means it was reading noise.

One test I first thought had worked was actually reading the boxes my own
program had drawn on the image instead of the game. Since then I always test
on fresh, unmarked frames.

**Retraining failed three times.** I retrained the head detector with
frames it had gotten wrong, marked "this is not an enemy," up to 1,487 of
them from 26 videos. All three times it collapsed and found nothing:
**0 out of 20** real heads in the last test. Its training scores still looked
fine. Only an independent test on frames it had never seen exposed the
problem. **Lesson:** don't trust a model's score on the data it was trained
on.

## 5. Putting a human in the loop

**A review tool.** I built a click-through tool: one key for "real enemy,"
other keys for each kind of mistake. A second script **refuses to produce
results until every frame has a human verdict**.

**7,719 frames checked by hand.** I reviewed every pro-video frame myself.
**4,975** were mistakes, and **4,225** of those were teammates.

**Three helper models: the fix that worked.** Instead of asking one model to
find enemies *and* tell them apart from teammates, I split the job. The
detector finds every character, and then three small classifiers I trained
from my hand labels check each box: one for teammates (95% accurate), one for
my own gun (99%), and one general "is this a real enemy?" model (95%).
Whatever they flag as a teammate or junk isn't counted as an enemy.

- **In the app**, anything they're confident is bad (score 0.70 or higher) is
  dropped automatically, anything confident is kept, and the user decides
  only the unclear middle.
- **For the pro yardstick**, I still checked every frame myself, and the
  helpers sorted the queue so likely mistakes came first.

Doubling their training data didn't make them more accurate, so I stopped
there.

## 6. Bugs that cost me days

- **A crash at the very end.** I added a new column of data in one place but
  not another, so every run crashed while saving, after 30–50 minutes of
  work. For three days the pipeline produced nothing, and at first I blamed
  the wrong thing (a "bad download").
- **Out-of-sync video.** A video conversion step silently produced 50
  seconds of picture with 34 minutes of sound. I replaced it with a method
  that copies the video without re-encoding.
- **A crash from one character.** A video title with an unusual character
  (`｜`) crashed the whole batch on Windows.

## 7. What the pro data showed

From 100 pro videos and 2,741 hand-checked enemy appearances:

- The typical (median) pro crosshair is **3.1% of the screen width** from the
  enemy's head when the enemy appears. **64%** are within 5%.
- Smoke barely matters (+0.1%).
- Role barely matters: duelists 3.2% vs everyone else 3.0%.
- The map may matter most (tight maps like Split around 2.3%, open maps like
  Breeze around 4–5%), but only about 16 of the 100 videos had a recognizable
  map name, so this is a hint, not a finding.
- Adding 28% more data barely moved the numbers, which suggests the yardstick
  is stable.

![Pro crosshair distances](images/pro_baseline_chart.png)

## 8. Coaching myself

**One command.** I combined everything into one step: give it a clip, and
it finds enemy appearances, uses the helper models to throw out teammates and
junk, asks a person about the unclear ones, and writes a coaching report. On a pro video it kept 32
appearances where my own hand review kept 36, close enough for practice
feedback.

**My own games.**

- **A full 5v5 match:** 129 detections. I checked all 129 by hand: **111
  were teammates**, 3 were other junk, and **15 were real enemies**. On
  their own, the helper models had narrowed the 129 down to 14, and 13 of
  those were among my 15 real enemies. On the 15: median
  **1.0%**, 93% within 5%.
- **A Deathmatch:** 21 detections, all 21 real. Median **0.7%**, 76% within
  5%, but three big misses (29%, 30%, 49%) show I'm inconsistent when
  surprised.
- **In both**, my crosshair sat about 3–4% of the screen height **above**
  head level. That's the most useful thing the tool has told me.
- These samples are small and come from easier situations than pro ranked
  games, so they don't mean I aim better than pros.

## 9. Turning it into an app anyone can use

**Packaging.** I turned the project into a Windows app that doesn't need
Python installed: a simple window, all five AI models built in, fully
offline, and a report that opens in the browser. Getting there meant fixing a
library conflict and cutting hundreds of megabytes of unneeded files.

**Releases.** I published version 0.1 on GitHub. Version 0.2 fixed a bug
where the review window froze on the last frame.

**A line I drew.** The app only analyzes recordings. It never runs during a
live match, never reads the game's memory, and never touches the game.

### By the numbers

- ~104 pro videos downloaded, 100 fully reviewed
- **7,719** frames checked by hand → **2,741** real enemy appearances
- 5 trained models (2 detectors + 3 classifiers)
- 8+ non-AI filters for menus, replays and the scoreboard
- 3 failed teammate clues and 3 failed retrains
- 1 working Windows app

---

## 10. The math behind it

**Where the crosshair is.** Always the center of a W × H screen:
`crosshair = (W/2, H/2)`.

**Where the head is.** The center of the detector's box (x1, y1, x2, y2):
`hx = (x1+x2)/2`, `hy = (y1+y2)/2`.

**Pre-aim distance (the main measurement).** Straight-line distance
(Pythagorean theorem), divided by screen width so it works at any
resolution:

    d  = √[ (hx − W/2)² + (hy − H/2)² ]
    d% = d / W × 100

Example: a head at (1400, 700) on a 2560-wide screen gives
√(120² + 20²) ≈ 121.7 px → **4.75%**, which counts as pre-aimed (≤ 5%).

**Two models agree.** A head counts only if its center is inside a body
box: `x1 ≤ hx ≤ x2` and `y1 ≤ hy ≤ y2`.

**Why grayscale kept brightness.** Color becomes gray using
`Y = 0.299·R + 0.587·G + 0.114·B`. Hue disappears, but how bright the
outline is doesn't.

**Judging a detector.**
`precision = correct boxes / all boxes` ("of what it boxed, how much was
real"), `recall = enemies found / all enemies` ("of what was real, how much
it found").

**Balancing the helper AIs.** There were far more mistakes of some kinds than
others, so rare examples count for more in training:
`weight = total examples / (2 × examples of that class)`.

**Combining the three helpers.** Take the most suspicious score:
`bad_score = max(P_teammate, P_gun, P_bad)`. 0.70 or above is dropped
automatically, 0.30 or below is kept, and a person decides everything in
between.
