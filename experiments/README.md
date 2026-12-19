# Experiments

Early learning scripts and one-off tests from building the project, kept as a
record of how it developed. They aren't part of the app. Run them from the
repository root (for example `python experiments/week2_pretrained_test.py`)
because they use paths relative to it. Some expect local datasets or clips
that aren't in this repo.

| Script | What it was for |
|---|---|
| `day1_basics.py` | First day of learning Python (coming from Java) |
| `week2_pretrained_test.py` | Running an off-the-shelf YOLO model on a game frame (the "skateboard" result) |
| `download_dataset.py`, `download_head_dataset.py` | Fetching the public Roboflow Valorant datasets |
| `finetune.py`, `finetune_head.py`, `finetune_head_gray.py`, `resume_train_head_gray.py` | Training and retraining the detectors, including the failed retrains |
| `check_training_colors.py`, `test_grayscale_colorinvariance.py`, `make_grayscale_dataset.py` | The outline-color investigation and the black-and-white retrain |
| `build_head_hard_negatives.py` | Building "not an enemy" examples for a retrain attempt |
| `extract_candidates.py`, `clip_options.py`, `trim_ads.py` | Early frame-grabbing and clip-prep helpers |

`outputs/` holds the images and logs these produced, including the frames
used in the main README.
