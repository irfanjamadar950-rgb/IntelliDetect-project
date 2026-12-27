# IntelliDetect — AI-Based Deepfake and Fake Content Detection System

Unified verification platform for images, videos, audio and text using computer-vision forensics, NLP stylometric analysis and weighted multimodal fusion.

## Academic Record

**AI-Based Deepfake and Fake Content Detection System Using Computer Vision and NLP**

Department of Computer Science and Engineering,
VSM Somashekhar R. Kothiwale Institute of Technology, Nipani.
Affiliated to Visvesvaraya Technological University, Belagavi. Academic year 2025-26.

Submitted by **Irfan Jamadar (2VS23CS027)**
Guide: **Prof. Mahesh Kumbar**
Coordinator: **Prof. Anup Ganji**
HOD: **Prof. Rahul Palakar**

## System Overview

| Module | Method | Output |
|---|---|---|
| Vision | Error-level analysis, block noise inconsistency, JPEG grid check, edge artifacts, sharpness uniformity, chroma spread | Fake probability + overlay map |
| Text | Naive Bayes language model + capitalization, punctuation, superlative and clickbait-lexicon cues | Fake probability + matched phrases |
| Audio | Clipping, spectral flatness, dynamics consistency, silence structure from 16 kHz mono | Fake probability + reviewer notes |
| Video | 5-frame sampling with per-frame vision scoring and temporal variance | Aggregated verdict + frame table |
| Fusion | Weighted combination: Vision 0.58, Text 0.27, Audio 0.15 | Real / Suspicious / Fake + confidence |

Verdict thresholds: Real ≤ 0.38, Suspicious 0.38-0.62, Fake ≥ 0.62.

## Project Structure

```
deepfake-detection-system/
  app.py
  config.py
  requirements.txt
  src/
    vision.py
    text_engine.py
    audio_analysis.py
    video_analysis.py
    fusion.py
    store.py
    utils.py
  templates/
    index.html
    result.html
    history.html
    report.html
  static/
    css/style.css
    js/app.js
  uploads/
  outputs/
```

## Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

System dependency for video and compressed audio:

```bash
sudo apt install ffmpeg
```

Termux:

```bash
pkg install ffmpeg
```

## Run

```bash
python3 app.py
```

Open `http://127.0.0.1:5000` in a browser.

Health check: `http://127.0.0.1:5000/health`

Text API:

```bash
curl -X POST http://127.0.0.1:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"text":"Sample news caption to verify"}'
```

## Evaluation Guide

1. Image: upload an unedited camera photo, record ELA and noise scores.
2. Image: upload a spliced or heavily recompressed image, compare overlay highlight.
3. Video: upload a short MP4 clip, inspect per-frame table and temporal score.
4. Text: paste an editorial paragraph versus a sensational forwarded message, compare flags.
5. Combined: upload media with its caption to demonstrate fusion weights.
6. History and printable report provide the audit trail for the demonstration.

## Reference Datasets

- FaceForensics++ (Rossler et al., ICCV 2019)
- DeepFake Detection Challenge (Dolhansky et al., 2020)
- Celeb-DF / WildDeepfake for in-the-wild checks
- FakeNewsNet for textual misinformation patterns

This build implements lightweight forensic proxies for the same artifact families so the full pipeline runs offline without GPU model weights. For extended work, replace `src/vision.py` with an EfficientNet-B4 checkpoint and `src/text_engine.py` with a RoBERTa classifier while keeping the Flask routes and fusion interface unchanged.

## Notes

- All processing is local. Uploads remain in `uploads/`, overlays in `outputs/`, records in `records.db`.
- For classroom demo, keep samples under the documented size limits.
- Scores are forensic indicators. Confirm critical decisions with source provenance.
