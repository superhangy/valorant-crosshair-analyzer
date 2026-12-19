# Valorant Aim Coach

**A free Windows app that watches a recording of your Valorant gameplay and
measures one habit that matters a lot: where your crosshair is pointed *before*
an enemy appears.**

I built it from scratch and taught myself Python along the way. It works and
you can download it, but a lot of things along the way didn't work. This page
covers both, and **[the full story](docs/PROJECT_JOURNEY.md)** lists
everything I tried.

![The coaching report the app produces](docs/images/coaching_report.png)
*The report the app produced for one of my own Deathmatch clips.*

---

## Why I built it

I got hooked on machine learning after watching a YouTube video called
"AI Olympics," where AI agents learn to run a 100-meter dash starting from
nothing. They "feel pain" when they fall and get "rewarded" for going
farther. I couldn't stop asking how something made of code could *learn*.
The answer turned out to be that the pain and reward are just numbers, and
the agents chase whatever gets them the highest score. I wanted to build
something that learned, and I wanted it to help with something I actually
cared about: getting better at Valorant.

Building it left me with a bigger question than the one I started with. My
first enemy detector worked, but for the wrong reason: it had learned to
spot the colored outline around enemies, not the enemies themselves. **How
do you teach a machine to look for the real thing, and how do you know when
it's taking a shortcut instead?** Most of this project ended up being about
that question.

---

## The short version

| | |
|---|---|
| **The question** | Good players keep their crosshair where an enemy is about to show up, so they barely have to move to shoot. How close is *my* crosshair when an enemy first appears, and how does that compare to professional players? |
| **What I built** | A program that finds every moment an enemy first appears in a video, measures how far the crosshair was from the enemy's head at that instant, and writes a report with my numbers next to pro players' numbers. |
| **The pro yardstick** | I ran it on **100 public pro-player gameplay videos** and checked its results by hand: **7,719 frames**, looked at one by one. That left **2,741 real enemy appearances**. A typical pro's crosshair was **3.1%** of the screen's width away from the enemy's head. |
| **The biggest lesson** | The AI kept treating **my own teammates** as enemies. That accounted for 4,225 of the 4,975 mistakes I found. Retraining the detector didn't fix it. Adding helper models that check every detection for teammates did. |
| **Try it** | [Download the app](https://github.com/superhangy/valorant-crosshair-analyzer/releases/latest) (Windows, free, runs offline) |

---

## How it works, in plain English

1. **Watch the video.** The app pulls still frames out of a gameplay recording.
2. **Spot enemies.** An object-detection AI model (YOLO) draws a box around
   anything that looks like an enemy, and around their head.
3. **Throw out mistakes.** Three small AI classifiers I trained flag boxes that
   are probably wrong (a teammate, my own gun, part of the map). Anything they
   aren't sure about is shown to a person, who clicks *Keep* or *Drop*.
4. **Measure.** For each real enemy, the app measures the distance from the
   crosshair (the center of the screen) to the enemy's head, as a percent of
   the screen's width. Smaller is better.
5. **Compare and coach.** It compares those numbers with the pro yardstick and
   writes plain tips, for example "your crosshair sits a bit above head height."

It **only works on recorded videos**. It never runs during a live match, never
reads the game's memory, and never touches the game itself. I chose that on
purpose so the tool is clearly a practice aid, not a cheat.

---

## What went wrong, and what I learned

Most of the work was finding out why the AI was wrong and deciding what to do
about it.

### 1. An off-the-shelf AI didn't understand the game

![A general-purpose model labelling my hand and knife as a "person" and the map as a "skateboard"](docs/images/fail_gun_as_person.jpg)

My first attempt used a general-purpose model trained on everyday photos. It
called my own hand a "person," my knife a "skateboard," and part of the
screen's edge a "car." **Lesson:** a model only knows what it was trained on. I
switched to a model fine-tuned on Valorant screenshots.

### 2. The AI was looking at the wrong clue

| Enemies outlined in purple: 9 found | The same targets outlined in yellow: 0 found |
|---|---|
| ![](docs/images/color_test_purple.jpg) | ![](docs/images/color_test_yellow.jpg) |

The fine-tuned model worked, so I tested *why*. In Valorant, players can pick
the color that outlines enemies. Every enemy I sampled from the training data
had a red outline, so I expected red to work best. It didn't. On the same
practice-range targets, purple outlines got 9 detections and yellow got
**0**. My theory was that the model relied on how much the outline *stood
out* against the background: purple stands out against tan walls and yellow
blends in. I retrained it on footage of the practice bots in every outline
color, and it stopped detecting anything at all. So I retrained the model on black-and-white images, so it couldn't
use color at all. **After that, it detected enemies in every outline color
I tested**, and the weakest color's confidence rose almost fivefold. Some
colors still scored a little lower than others, because black-and-white
images keep brightness, which fit the contrast theory. **Lesson:** check
what a model actually relies on, not just whether it gets the answer right.

### 3. Teammates kept getting counted as enemies

![A teammate (Breach) wrongly boxed as an enemy](docs/images/fail_teammate.jpg)

This was the biggest problem. Teammates and enemies are the same characters,
and the only differences on screen are small details. I tried:

- **Color-based filters** that looked for the teammate highlight. They had
  almost no signal, and one test I first thought worked was accidentally
  reading the program's own drawn boxes instead of the game.
- **Retraining the detector with thousands of "this is not an enemy"
  examples.** It failed three times in a row and stopped detecting anything at
  all.
What finally worked was a **second step after detection**. The detector
finds everyone, and then separate helper models check each box: one asks "is
this a teammate?", another asks "is this my own gun?", and a third asks "is
this a real enemy at all?" Anything they flag is thrown out, and only what's
left counts as an enemy. Each helper is about **95% accurate** on frames it
never saw in training.

On a full 5v5 match of mine, the detector found 129 "enemies." The helpers
removed the teammates and junk and kept 14. When I checked all 129 by hand,
there were 15 real enemies, and the helpers had agreed with me on 13 of them.

Because they're right about 95% of the time, not 100%, anything the helpers
aren't sure about goes to a person, who clicks *Keep* or *Drop*. For the pro
yardstick I went further and checked every frame myself, using a review tool
I built for this. **Lesson:** when one model can't do two jobs, split the
work, and be honest about how sure each part is.

These are three of many dead ends. **[The full story](docs/PROJECT_JOURNEY.md)**
covers all of them: the menus and replay screens I had to filter out, the
retrains that stopped detecting anything, the bugs that cost me days, and
the math behind the measurements.

### What the numbers show

![How far pro players' crosshairs were from the enemy's head when the enemy appeared](docs/images/pro_baseline_chart.png)

- **Pros:** across 2,741 checked enemy appearances, the typical (median)
  distance was **3.1% of the screen width**, and **64%** were within 5%.
- **Me:** in a Deathmatch clip, 21 of 21 detections were real, with a median
  of **0.7%** and 76% within 5%. In a full 5v5 match, only **15 of 129**
  detections were real (111 were teammates), with a median of **1.0%**.
  In both, my crosshair sat about 3–4% of the screen height **above** head
  level, which is the most useful tip I got out of this.
- **What these numbers can't show:** my samples are tiny (21 and 15 moments)
  and come from easier situations than pro ranked games, so this does **not**
  mean I aim better than pros. The tool measures distance on the screen, not
  the real angle in the game.

---

## What I'd do next

- Record many more of my own games so my numbers rest on hundreds of moments,
  not dozens.
- Attack the teammate problem at the source: train the detector itself to
  tell teammates from enemies, using the thousands of frames I've now labeled,
  instead of cleaning up its mistakes afterwards.
- Measure the real aiming angle instead of on-screen distance.

## How I built it

- **Language and tools:** Python, OpenCV (video), YOLOv8 (object detection),
  PyTorch (the small classifiers), Tkinter (the app window and the review
  tool), PyInstaller (packaging it as a Windows app).
- **Data:** a public Valorant screenshot dataset from Roboflow to train the
  detector, 100 public YouTube gameplay videos for the pro yardstick (used only
  for measurement, not redistributed), and my own recordings.
- **AI assistance:** I wrote this project with an AI coding assistant
  (Claude) as a tutor and pair programmer. Commits it helped with are marked
  in the history. I chose the project and the question, recorded my own clips,
  tested things in the game, hand-labeled the 7,719 review frames, and made
  the calls on what to keep, what to drop, and when to stop retraining.

---

## Use the app

**[Download the latest release](https://github.com/superhangy/valorant-crosshair-analyzer/releases/latest)**:
under "Assets", get the `ValorantAimCoach-<date>.zip` file.

![The app window](docs/images/app_window.png)

- Needs 64-bit Windows 10 or 11, about 1 GB of disk space and about 4 GB of RAM.
  No graphics card is needed.
- Unzip it, then double-click `ValorantAimCoach.exe`. If Windows says
  *"Windows protected your PC,"* click **More info → Run anyway**. The app
  isn't code-signed because signing certificates cost money.
- Click **Choose clip**, pick an `.mp4` of your gameplay (Deathmatch works
  best), then click **Analyze**. It takes about twice as long as the clip
  (a 20-minute clip takes about 40 minutes).
- Partway through, a small window asks *"is this a real enemy?"* for a few
  frames. Click **Keep** or **Drop**.
- When it's done, the report opens in your browser. It's also saved in a
  `coach_<clipname>` folder next to your clip.

**Troubleshooting:** "0 reveals detected" usually means the clip had little
combat, so try a Deathmatch clip. Some antivirus programs flag packaged Python
apps; you can check the file on virustotal.com. The black console window shows
a log you can copy if you need help.

---

## For programmers

<details>
<summary>Repository layout, pipeline and building from source</summary>

### Layout

| Path | What's there |
|---|---|
| `aimcoach_app.py` | The desktop app (Tkinter front end) |
| `coach_clip.py` | One-command pipeline for a single clip: analyze → classify → spot-check → report |
| `analyze_crosshair_placement.py` | Frame extraction, YOLO detection, HUD and kill-cam filters, distance measurement |
| `predict_*_prob.py`, `train_*_classifier.py`, `extract_*_dataset.py` | The three ResNet18 pre-flag classifiers (teammate, gun viewmodel, general "keep?") |
| `review_engagements.py`, `filter_engagements.py` | The human review tool and the gate that only lets reviewed frames into analysis |
| `analyze_pro_baseline.py` → `analysis_output/` | Builds the pro yardstick and its charts |
| `data/hand_review_labels.csv` | All 7,719 hand-review decisions (video, frame, keep/drop, reason) |
| `experiments/` | Early learning scripts and one-off tests, kept as a record |
| `docs/dev-notes/` | My working notes and plan, written as the project went |

### Pipeline

| Stage | What happens |
|-------|--------------|
| Frame extraction | ffmpeg / OpenCV sample frames from the clip |
| Enemy reveal detection | fine-tuned YOLOv8n body + grayscale head detectors; an enemy "reveal" is the first frame it's visible |
| Non-combat filters | HSV/OCR checks reject buy-phase, kill-cam and match-end screens |
| Pre-flag classifiers | three ResNet18 heads score each reveal; combined score ≥ 0.70 is auto-dropped, ≤ 0.30 is auto-kept |
| Manual spot-check | the user labels the uncertain middle |
| Measurement | pixel distance from screen center to head-box center, as % of screen width |
| Report | Markdown + HTML vs. the pooled pro baseline |

### Build from source

Packaged with PyInstaller (`aimcoach.spec`, `build_release.py`). Needs Python
3.11+, `requirements-build.txt` (CPU-only torch), and ffmpeg + tesseract
binaries staged under `vendor/`. See [`docs/dev-notes/RELEASING.md`](docs/dev-notes/RELEASING.md).

```
py -3.14 -m venv .venv-build
.venv-build\Scripts\python -m pip install -r requirements-build.txt ^
    --extra-index-url https://download.pytorch.org/whl/cpu
.venv-build\Scripts\python build_release.py
```

Run the pipeline on a clip without building the app:
`python coach_clip.py --clip <clip.mp4>`.

</details>

## License

[MIT](LICENSE): free to use, change and share, with no warranty.
