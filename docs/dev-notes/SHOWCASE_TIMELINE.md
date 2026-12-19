# Valorant Aim Coach: Showcase Timeline + Math Sheet

Source material for a 90-second project video. Part 1 is the story in
chronological order, with the failures left in. Part 2 is every piece of
math the project uses, written so you can copy it onto paper or a
whiteboard. Part 3 is a rough 90-second cut.

Legend: **[WIN]** success · **[FAIL]** failure or dead end · **[PIVOT]** change of direction · 🎬 = asset worth putting on screen (all paths relative to the repo root unless noted)

---

## Part 1: Chronological timeline

### Aug 14: Week 2, a generic AI can't see Valorant
- Ran an off-the-shelf **YOLOv8n** (trained on COCO, a dataset of real photos) on my own gameplay frames (`week2_pretrained_test.py`).
- **[FAIL]** It boxed my own gun and hands as a `person`, once labeled my ability as a `motorcycle`, and missed real enemies standing in the open.
- Lesson: Valorant is stylized and hand-painted, so a model trained on real photos doesn't transfer.
- 🎬 `sample_frame_annotated.jpg` (viewmodel boxed "person 0.55", plus stray "skateboard 0.29" and "car 0.27"). Good "before" shot.

### Aug 14: Fine-tuning on my own GPU
- Trained the model locally on the RTX 4070 SUPER instead of Colab. Had to reinstall PyTorch with CUDA, and hit a Windows crash that needed the `if __name__ == "__main__":` guard.
- **[WIN]** Body detector trained on 1,170 Roboflow images in about 6 minutes: **precision 0.938, recall 0.930, mAP50 0.952**.
- 🎬 `finetuned_sample_frame_annotated.jpg` (the false positive is gone - real inference on the same frame, 0 detections). Before/after split screen with `sample_frame_annotated.jpg`.

### Aug 14: "That's not an enemy, that's my teammate"
- **[FAIL]** A detection that looked correct turned out to be a **teammate**. I caught it by zooming in on the frame.
- Researched Riot's shader blog: enemies get a red **Friend-or-Foe Fresnel** rim light and allies get blue. The outline's color is the team signal.
- Checked the training data (`check_training_colors.py`): **20 of 20** sampled enemy crops had red outlines, so the dataset was effectively all red.
- 🎬 `zoom_check.jpg`, `training_color_check.jpg` (contact sheet of red outlines).

### Aug 14: Outline-color experiment in the Range
- Recorded the Shooting Range with each Enemy Highlight Color setting.
- **[FAIL / surprise]** Yellow: **0 detections**. Purple: 10 detections at 0.868 confidence. Red, the training color, came in only second.
- New theory: what matters is **contrast against the background**, not the hue itself. Purple stands out against the tan walls and yellow blends into them.
- 🎬 `colortest_real_Purple.jpg` vs `colortest_real_Yellow.jpg` side by side. Same bots and distance; one image has 9 boxes and the other has none.

### Aug 14: Re-scoped from body to head
- Caught my own scope mistake: pre-aim is about the **head**, not the body. Trained a head detector on 2,836 images: **precision 0.936, recall 0.885, mAP50 0.929**.
- The crosshair itself needs no ML because Valorant always draws it at the exact center of the screen. That part is geometry.
- 🎬 `head_test_dense_t099.jpg` (tight head box).

### Aug 14: Phase 4, first real pipeline (`analyze_crosshair_placement.py`)
- Recorded a 5-minute Deathmatch clip. Deathmatch is free-for-all, so there are no teammates to confuse the model.
- **[FAIL]** First run: 129 "engagements", mostly junk (my gun, the floor, doorways, scoreboard portraits, kill banners).
- **[WIN]** Fix: ignore the HUD bands at the top and bottom of the screen, and only trust a head if it sits **inside a body box from the second model**, so two independent models have to agree. That cut 129 to **41 real engagements, averaging 7.91%** of screen width.
- 🎬 `preaim_distribution.png` (first histogram), plus annotated frames from `engagements/`.

### Aug 16: Grayscale experiment (my idea)
- Retrained the head detector on **grayscale-only** images so it can't rely on outline color (`make_grayscale_dataset.py`).
- **[PARTIAL WIN]** The worst color (Red) improved from 0.061 to 0.286 confidence, and the spread across colors shrank from 0.685 to 0.507. The ranking of the colors stayed the same, though, because grayscale still keeps **brightness contrast**. That result backed up the contrast theory.
- Swapped the grayscale model into the main pipeline.
- 🎬 `colortest_annotated_*.jpg` vs `graytest_annotated_*.jpg` grid.

### Aug 16: Pro-VOD pipeline v1: recording YouTube live
- Built a pipeline that recorded pro VODs with ShadowPlay and cut out ads using a browser **MutationObserver** (`trim_ads.py`).
- **[PIVOT]** Retired the same day in favor of bulk downloads with `yt-dlp`, which gave about 104 pro VODs.
- **[FAIL]** A Unicode crash (the `｜` character in a title on Windows cp1252) killed the batch after the first video.
- **[WIN]** First pro VOD: a 48-minute video, **86,160 sampled frames → 316 engagements**, about 87 minutes to analyze.

### Aug 16–19: Filtering out everything that isn't combat
- A full manual audit of demon1's Chamber VOD found only **11 of 66 (17%)** "engagements" were real.
- **[WIN]** Built cheap pixel-color filters (no AI needed) for the kill cam ("KILLED BY" banner), the buy phase, and the Tab scoreboard, plus OCR text reading for spectator mode ("SPECTATORS N"), the combat report, and the match-end screen.
- The demon1 clip went 133 → 121 → 93 → 66. **More than half of the original detections weren't combat at all.**
- Added **smoke tagging** (a gray-pixel mask) so pre-aim could be split into through-smoke and clear sightlines.

### Aug 16: Range-only practice overlay (parked)
- Started `practice_line_overlay.py`, a live overlay for **Shooting Range practice only**. It needs a manual F10 toggle and is never used in a real match. It stayed parked because of a focus-stealing bug.
- Worth one line in the video about ethics: the project stays an analytics tool, not a cheat.

### Aug 21–22: Teammate problem, three signals tried and three failed
- **[FAIL]** Tuned the ally-outline color thresholds against 57 real-enemy frames and 101 teammate frames: **zero separation** (mean ring fraction 0.010 vs 0.017).
- **[FAIL]** Nameplate color band: fired on almost nothing (0 pixels in 56/57 and 100/101 frames).
- **[FAIL]** OCR on the nameplate text: 21–28% hit rate on both classes. It was reading noise.
- Lesson: the signal really isn't visible in real frames. Tuning the numbers can't fix a signal that isn't there.
- 🎬 A slide with three crossed-out approaches works well here.

### Aug 21–24: Retraining the head detector, three collapses
- **[FAIL x3]** Retrained with "hard negatives" (frames the model got wrong): v1-2 scored 0/9 recall, v1-3 scored 0/9, and v1-4, with **1,487 negatives from 26 videos**, scored **0/20**. All three collapsed to detecting nothing.
- Training metrics looked fine (mAP50 0.883). Only an **independent test on fresh frames** (`validate_head_models.py`) exposed the collapse.
- Lesson: don't trust metrics measured on the same data you trained on. This is probably the strongest "what I learned" moment for the video.

### Aug 21: Human-in-the-loop instead
- **[PIVOT → WIN]** Built `review_engagements.py`, a click-through labeling tool: press G for good, or 1–8 for a bad category. `filter_engagements.py` refuses to produce clean data until every frame has a verdict.
- 🎬 Screen recording of rapid G/1/G/G/3 labeling. Easy to film and fun to watch.

### Aug 22 – Sep 1: Three small AI classifiers as pre-flaggers
- Trained three **ResNet18** classifiers on cropped boxes: **teammate** (94.9%), **gun viewmodel** (98.8%), and a general **"would a human keep this"** model (95.2%).
- **[WIN]** They sort the review queue so the likely-bad frames come first. They don't auto-delete anything.
- **[PLATEAU]** Doubling the data didn't raise accuracy. All three stayed in the mid-90s.

### Aug 26–30: Crashes and a silent bug
- **[FAIL]** A new CSV column was added without being registered, so **every run crashed at the very end, after 30–50 minutes of GPU work**. For 3 days the pipeline produced nothing. It had been wrongly blamed on a "bad download" first.
- **[FAIL]** A silent ffmpeg re-encode produced a 50-second video with 34 minutes of audio. Replaced it with a verified stream copy.
- **[WIN]** Built `backlog_watchdog.py`, which auto-resumes after Wi-Fi drops or GPU crashes.

### Sep 1: Pro baseline locked in
- **[WIN]** Reviewed all 24 backlog videos by hand (596 kept out of 1,936 raw, a **31% keep rate**).
- **100 pro VODs → 2,741 verified engagements.**
  - Median pre-aim: **3.06% of screen width**
  - **64%** of reveals pre-aimed (within 5%)
  - Smoke costs pros only **+0.1%**
  - Role barely matters (duelist 3.15 vs non-duelist 2.95)
  - **The map matters most:** Split/Sunset about 2.3%, Ascent/Breeze about 4–4.8%
- The numbers barely moved after a 28% increase in data, which suggests the baseline is stable.
- 🎬 `analysis_output/preaim_distribution_all.png`, `by_map.png`, `by_agent.png`, `baseline.html`.

### Sep 7: `coach_clip.py`, one command to coach yourself
- Drop in a clip. The pipeline analyzes it, the 3 classifiers score every reveal (auto-drop at 0.70 or above, auto-keep at 0.30 or below, a quick keep/drop check for the middle), and then it compares you to the pros and writes tips.
- **[WIN]** Tested on the nats Cypher VOD: 32 kept automatically vs 36 kept by hand.
- **[WIN]** Ran on my own clips (in `Videos\NVIDIA\Valorant\coach_*`):
  - Clip 1 (a 38-minute 5v5 match): 129 detected → classifiers kept 14. **I then hand-reviewed all 129:** 111 were teammates, 2 were my gun, 1 was other junk, and **15 were real enemies**. The classifiers agreed on 13 of 15 (they missed 2 real enemies and kept 1 bad frame). On my verified 15: **median 1.00% vs pro 3.06%, 93% pre-aimed, worst 7.44%**. It also found that I **aim about 4% of screen height too high**.
  - 🎬 Funnel graphic: 129 detections → 111 teammates → 15 real enemies.
  - Clip 0 (the original Aug 14 Deathmatch clip, re-run through the finished pipeline on Sep 24): 21 detected, and **all 21 hand-verified as real enemies**, since Deathmatch has no teammates. The classifiers kept 20 and wrongly dropped 1 (t0004.80s, a real 49% reveal they scored 0.98 "teammate"). Verified numbers: **median 0.73%, 76% pre-aimed**, but **mean 6.44% and p90 29%**, because 3 huge reveals (29%, 30%, 49%) drag the average up. Crosshair height **+0.034** (again aiming slightly high). The same clip gave 41 reveals averaging 7.91% on Aug 14 with the early color model, which shows how much the pipeline changed.
  - 🎬 Good "median vs mean" visual: 18 dots near 0–8% and 3 far out at 29–49%.
  - Together: **36 hand-verified reveals across 2 matches**, median about 0.7–1.0%, crosshair about 3–4% too high both times.
  - Clip 2: only 2 reveals, too small a sample to read much into (a useful honesty point).
- 🎬 `coaching_report.html` scrolling (your numbers vs pro, the tips, the worst-5 screenshots).

### Sep 7: Shipped as a real app
- **[WIN]** Packaged it with PyInstaller as a portable Windows app (tkinter front end, auto-opening HTML report, fully offline, all 5 models bundled).
- Build issues: headless OpenCV broke ultralytics, 380 MB of unused packages had to be stripped, and 130 MB of duplicated Tesseract DLLs had to be removed.
- **[WIN]** Made the repo public, added a README and MIT license, and published **v0.1 on GitHub Releases** (454 MB zip).
- 🎬 Double-click the exe → drop a clip → report opens. This is probably the best closing shot.

### Sep 21: First real user bug
- **[FAIL → FIX]** The spot-check window froze. Clicks and keys did nothing because an index went out of range on the last frame and kept throwing. Fixed and rebuilt (`ValorantAimCoach-20260921.zip`).

### Totals worth putting on screen
- ~104 pro VODs downloaded · 100 reviewed · **2,741 verified engagements**
- 5 trained models (2 YOLO detectors + 3 ResNet classifiers)
- 8+ rule-based filters · 3 failed teammate signals · 3 detector-retrain collapses
- 1 shipped app · 20 commits

---

## Part 2: The math

### 1. Where is the crosshair?
Valorant always draws the crosshair at the exact center of the screen, so no AI is needed:

    crosshair = (W / 2, H / 2)

Example at 2560×1440: crosshair = (1280, 720).

### 2. Where is the head?
YOLO returns a box (x1, y1, x2, y2). The head point is the box's center:

    hx = (x1 + x2) / 2        hy = (y1 + y2) / 2

### 3. Pre-aim distance (the core metric)
The Pythagorean theorem (Euclidean distance) from the crosshair to the head:

    d = √[ (hx − W/2)² + (hy − H/2)² ]

**Normalized so it works at any resolution:**

    d% = (d / W) × 100

Example: head at (1400, 700) on a 2560-wide screen:
d = √(120² + 20²) = √14,800 ≈ 121.7 px → 121.7 / 2560 × 100 ≈ **4.75%**, which counts as pre-aimed.

### 4. Which head counts? (the nearest one)
If several heads are visible, score the one closest to the crosshair:

    target = argmin over heads of d

### 5. Frame sampling
Clips are 120 fps, but analyzing 30 fps is enough (human reaction time is about 200 ms):

    step = round(source_fps / 30) = round(120 / 30) = 4   → analyze every 4th frame

Time of a frame: `t = frame_index / source_fps`

### 6. Detecting a "reveal" (a small state machine)
A reveal is a head appearing after none was visible. To ride out flicker, there's a grace period:

    grace = 0.5 s × 30 fps = 15 samples
    new reveal  ⇔  frames_since_seen > 15

### 7. Screen-region rule (HUD exclusion)
Only trust heads in the middle band of the screen:

    0.20·H ≤ hy ≤ 0.75·H

### 8. Two-model agreement (point-in-box test)
A head only counts if its center is inside a body box from the other model:

    x1 ≤ hx ≤ x2   AND   y1 ≤ hy ≤ y2

### 9. Grayscale conversion (why brightness contrast survived)
OpenCV converts color to gray with the luminance formula:

    Y = 0.299·R + 0.587·G + 0.114·B

Hue disappears, but brightness doesn't. That's why yellow and purple outlines still behaved differently after the grayscale retrain.

### 10. Pixel-fraction filters (color masks)
Convert to HSV (hue, saturation, value). Count the pixels that match a rule inside a region:

    fraction = (# matching pixels) / (# pixels in region)

| Filter | Rule | Trigger |
|---|---|---|
| Smoke | S < 40 and 100 < V < 240 | > 5% coverage within 150 px of the head |
| Kill cam | red hue (0–10 or 170–179), S,V ≥ 120 | fraction ≥ 0.15 |
| Buy phase | white (low S, high V) | fraction ≥ 0.12 |
| Scoreboard | green top half AND red bottom half | both ≥ 0.35 |

Red needs two hue ranges because hue is an **angle** (0–179 in OpenCV), so red sits on both sides of the wrap-around point.

### 11. Gun-viewmodel rule
Measured from real data: enemy boxes are narrow and centered (median width 2.3%, x-center about 50%), while your own gun is wide and sits to the right (median width 6.6%, x-center about 63%):

    flag  ⇔  (box_width / W) > 0.05   AND   (box_center_x / W) > 0.55

Backtest: catches about **73%** of gun false positives and wrongly flags about **3%** of good frames.

### 12. Otsu thresholding (for OCR)
Before reading text, pick the black/white cutoff automatically. Otsu tries every threshold *t* and keeps the one that minimizes the variance inside the two groups:

    t* = argmin_t  [ w₀(t)·σ₀²(t) + w₁(t)·σ₁²(t) ]

### 13. Detector scorecard (precision, recall, IoU, mAP)
    Precision = TP / (TP + FP)      "of what it boxed, how much was real"
    Recall    = TP / (TP + FN)      "of what was real, how much it found"
    IoU       = area(overlap) / area(union)
    mAP50     = average precision where a box counts as correct if IoU ≥ 0.5

| Model | Precision | Recall | mAP50 |
|---|---|---|---|
| Body (color) | 0.938 | 0.930 | 0.952 |
| Head (color) | 0.936 | 0.885 | 0.929 |
| Head (grayscale) | 0.899 | 0.850 | 0.892 |
| Retrain v1-4 | mAP50 0.883 on its own val split, **0/20 recall** on fresh frames |

### 14. The classifiers (ResNet18 transfer learning)
**Input normalization** (ImageNet stats, per color channel):

    x' = (x − μ) / σ      μ = (0.485, 0.456, 0.406), σ = (0.229, 0.224, 0.225)

**Softmax** turns the two raw scores (z_good, z_bad) into a probability:

    P(bad) = e^(z_bad) / ( e^(z_good) + e^(z_bad) )

**Class-weighted cross-entropy loss.** Good and bad examples weren't balanced, so the rarer class counts more:

    w_c  = N / (2 · N_c)
    Loss = − w_y · log P(y)

Example: 1,000 crops with 800 good and 200 bad → w_good = 1000/1600 = 0.625, w_bad = 1000/400 = **2.5**.

**Training setup:** 80/20 stratified train/validation split, Adam optimizer with **two learning rates** (new head 1e-3, pretrained backbone 1e-5, so the pretrained layers barely move), weight decay 1e-4, 30 epochs, and the best validation accuracy is kept.

    Accuracy = correct / total        → 94.9% (teammate), 98.8% (gun), 95.2% (enemy)

### 15. Combining the three classifiers
Take the worst score. If any one model thinks the frame is bad, it's suspicious:

    bad_score = max(P_teammate, P_gun, P_bad)

    bad_score ≥ 0.70 → auto-drop
    bad_score ≤ 0.30 → auto-keep
    in between       → ask the human

### 16. Statistics for the baseline
**Median vs mean.** Pro median 3.06% but mean 6.31%. The data is **right-skewed** (a few huge flicks pull the mean up), so the median is the fair "typical" value.

**Percentile (nearest-rank):**

    k = round( p/100 × (n − 1) )   → value at sorted position k
    p90 = 16.29%  ("the worst 10% of pro reveals are beyond 16%")

**Pre-aimed rate:**

    rate = count(d% ≤ 5) / n          → pros: 64%

(5% of 2560 px = 128 px, roughly one head-width at mid range.)

**Smoke penalty:**

    median_smoke − median_clear = 3.11 − 3.03 ≈ +0.1%

**Outlier rule** (bad even by that player's own standard):

    outlier  ⇔  d% > max(video's own p90, 15%)

**Keep rate:** 596 / 1,936 ≈ **31%** of raw detections were real.

### 17. Coaching math
**Pre-aim ratio:**

    ratio = my_median / pro_median

| ratio | Tip |
|---|---|
| ≤ 1.3 | near pro level |
| ≤ 2.0 | arriving on target but not pre-placed |
| ≤ 3.5 | reacting instead of anticipating |
| > 3.5 | crosshair discipline is the top priority |

My clip 1 (hand-verified): 1.00 / 3.06 = **0.33x**. Aug 14 Deathmatch clip: 0.73 / 3.06 = **0.24x**. Clip 2: 18.03 / 3.06 = **5.9x**.

**Crosshair height (vertical offset):**

    offset = median over reveals of  ( box_center_y − H/2 ) / H

    offset > +0.03 → heads below crosshair → aiming too HIGH
    offset < −0.03 → heads above crosshair → aiming too LOW

My result: **+0.042** (median of 15 hand-verified reveals), meaning I aim about 4% of screen height too high.

**Consistency check:**

    flag inconsistency ⇔ (my_p90 / pro_p90) > 1.4 × (my_median / pro_median)

### 18. Runtime estimate
    runtime ≈ 2 × clip length (on CPU)
    1-hour pro VOD at 30 fps sampling ≈ 108,000 frames analyzed

---

## Part 3: Rough 90-second cut

Three acts: 5s intro, 60s on the AI/ML project itself, 25s on results
(the user's own before/after + rank-up + the app working end to end).

**Trimmed (per user, low prep time available): no math beats, no
histograms/charts. AI/ML act is just the fail → diagnose arc using
footage that already exists** - gun-as-person, teammate mix-up, color
test, teammate false positives. Cut entirely: both math beats, the
129→41 histogram, the retrain-collapse montage, the 100-VODs by-map
chart, the human-in-the-loop labeling-tool beat, the "fixed" before/after
frame (03), and the teammate zoom-in frame (04b) - just the initial
detection (04a) carries that beat now.

| Time | Beat | On screen |
|---|---|---|
| 0–5s | Intro: "Can AI tell if you pre-aim like a pro?" | coaching report HTML flash |
| **AI/ML project (60s)** | | |
| 5–15s | Gun-as-person fail | `sample_frame_annotated.jpg` ("person 0.55", "skateboard 0.29", "car 0.27") |
| 15–25s | Teammate mix-up | `04a_teammate_twist_detection.jpg` - a teammate boxed as an enemy |
| 25–37s | Color test | `06a`/`06b` Purple (9 boxes) vs Yellow (0 boxes) on the same bots; `training_color_check.jpg` (20/20 red outlines) |
| 37–65s | Teammate false positives | `10a_teammate_false_positive_breach.jpg`, `10b_teammate_false_positive_clove.jpg` - the recurring bug that never got a clean fix, stayed a manual-review category |
| **Results (25s)** | | |
| 65–77s | Worst clip vs earliest clip | Sep 7 16:46 clip (18.03% median, n=2, small-sample caveat on screen) vs Aug 14 Deathmatch (0.71% median, n=20) - coaching reports, footage + numbers side by side |
| 77–85s | Ranking up | phone-filmed rank-up screen in client |
| 85–90s | Shipped: exe → drop clip → "you aim 4% too high" | app demo, GitHub release page |

**Note on the worst/earliest pairing:** the single worst-median clip
(Sep 7 16:46, 18.03%) is also the most recently *recorded* clip in the
footage — it's not a "got worse over time" story, it's one rough 2-reveal
clip against the oldest full session on file (Aug 14, 20 reveals, 0.71%).
Say the sample-size caveat out loud or put it on screen — don't imply
recency = decline.
