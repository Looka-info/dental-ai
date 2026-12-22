# DentalGuard AI

**Multimodal Dental Intelligence and Clinical Verification Platform**

[Muhammad Umer](https://mumer.info) · AI/ML Engineer and Full-Stack Developer

[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-frontend-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![Hugging Face model](https://img.shields.io/badge/Hugging%20Face-dentalguard--panoramic--detector-yellow)](https://huggingface.co/Looka-info/dentalguard-panoramic-detector)
[![Research prototype](https://img.shields.io/badge/status-research%20prototype-orange)](#research-use-only)

> Local research prototype. Use synthetic or de-identified inputs only.
> No diagnostic, coverage or treatment decisions. No clinical validation.

DentalGuard AI is a local workstation for reviewing de-identified adult
panoramic X-rays alongside case notes and policy text. It combines three
research models with a case review workflow: tooth segmentation, whole-image
condition classification, and region detection, plus note reference checking,
policy retrieval, and PDF/CSV/JSON/HTML reporting. There is no autonomous
approval step. A human reviewer stays in control of every case.

## Hugging Face model

The trained panoramic region detector is published on Hugging Face:

**[Looka-info/dentalguard-panoramic-detector](https://huggingface.co/Looka-info/dentalguard-panoramic-detector)**

| Item | Detail |
|---|---|
| Task | Region detection on de-identified adult panoramic X-rays |
| Output | Normalized top-left `x`, `y`, width and height, plus an uncalibrated score |
| Review categories shown | Impacted tooth, endodontic treatment. Other classes, including caries, are suppressed |
| Files | `model.safetensors` (613.3 KB), `config.json`, `predict.py`, `README.md` |
| Selected checkpoint | Epoch 81, selected by validation mAP50 on 116 films |
| Internal test | mAP50 0.356 on 98 films |
| External test | mAP50 0.227 on 177 films |
| Training data | 1,000 original training images from [Muresanu et al.](https://zenodo.org/records/15487430), with repeated orientation augmentation. No source radiographs are included |

Missing boxes do not establish absence of disease. Patient independence is
unverified, and the holdout sets were used during earlier development. See
`config.json` in the model repo for class-specific results, and
[docs/DETECTOR.md](docs/DETECTOR.md) for the full training and evaluation
record.

### Run the detector on its own

Requirements: Python, PyTorch, NumPy, OpenCV and safetensors.

```bash
pip install huggingface_hub
hf download Looka-info/dentalguard-panoramic-detector --local-dir dentalguard-detector
cd dentalguard-detector
python predict.py example.png
```

Use a de-identified adult panoramic image. The script prints the detected
boxes as JSON.

## Models in this project

| Model | What it does | Reported result | Details |
|---|---|---|---|
| STS U-Net v1 | Binary tooth segmentation on adult panoramas | Test Dice 0.86374, IoU 0.77088, precision 0.85827, recall 0.87507 (59 test images, threshold 0.5) | [docs/MODEL_CARD.md](docs/MODEL_CARD.md) |
| Condition classifier | Whole-image multilabel classification, 12 labels, 5 enabled for review prompts | Macro AP 0.723 on 98 internal test images, 0.643 on 177 external images | [docs/CONDITIONS.md](docs/CONDITIONS.md), [docs/RESULTS.md](docs/RESULTS.md) |
| Region detector | Center-based box detection on a 64 x 32 grid for 512 x 256 grayscale input | mAP50 0.356 internal (98 films), 0.227 external (177 films), epoch 81 | [docs/DETECTOR.md](docs/DETECTOR.md), [Hugging Face](https://huggingface.co/Looka-info/dentalguard-panoramic-detector) |

These are research metrics on the splits described in the docs. They are not
clinical performance estimates, and the three models were evaluated
differently, so their numbers are not directly comparable.


## Results at a glance

Research metrics only, on the splits described in the docs. No clinical
validation. The three models were evaluated differently, so their numbers
are not directly comparable.

![Bar chart of STS U-Net test Dice 0.864, IoU 0.771, precision 0.858 and recall 0.875 on 59 test images](docs/assets/segmentation-metrics.svg)

![Grouped bar chart comparing internal and external results: condition classifier macro AP 0.723 internal and 0.643 external, region detector mAP50 0.356 internal and 0.227 external](docs/assets/internal-vs-external.svg)

![Grouped bar chart of condition classifier average precision for 12 labels, internal test on 98 images versus external on 177 images](docs/assets/condition-ap-by-label.svg)

Full tables: [held-out results](docs/RESULTS.md),
[STS U-Net model card](docs/MODEL_CARD.md),
[region detector](docs/DETECTOR.md).

## What the app does

- **X-ray studio** at `/`: test a de-identified adult panorama in memory.
  JPEG or PNG up to 10 MB and 16 megapixels, width at least 1.5 times its
  height. Clear and return to sample removes the current preview.
- **Case workspace** at `/workspace`: database-backed case review. Uploads
  here persist, unlike the studio.
- **Workstation tools**: Segment teeth (STS U-Net), Check conditions
  (whole-image classifier), and Locate findings (region detector boxes with
  numbered entries you can select to highlight).
- **Note and policy checks**: note references are normalized to Universal
  numbering, source sets are intersected, and independent documentation checks
  run on top. Policy retrieval ranks chunks with BM25 and character trigram
  cosine, reciprocal rank fusion and query coverage.
- **Reports**: PDF, CSV, JSON and HTML response export, mask consistency
  checks, and a searchable evidence tree.
- **Model lab**: compares internal and external test sets for the classifier.

## Architecture

Next.js serves a TypeScript client and proxies `/api/v1` to one local FastAPI
process. Python `sqlite3` stores patient keys, policy versions, JSON case
snapshots and revision events. Images are grayscale PNG files keyed by random
IDs. A rerun archives the previous snapshot and reopens review. The evidence
tree projects stored references on demand. Full detail:
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/API.md](docs/API.md).


```mermaid
flowchart LR
    A[De-identified panoramic X-ray] --> B[STS U-Net tooth segmentation]
    A --> C[Condition classifier]
    A --> D[Region detector on Hugging Face]
    B --> E[Tooth numbering and mask consistency]
    C --> F[Review prompts, withheld labels suppressed]
    D --> G[Numbered finding boxes]
    E --> H[Human review workspace]
    F --> H
    G --> H
    I[Case notes] --> J[Reference checking, Universal numbering]
    K[Policy text] --> L[BM25 and trigram retrieval]
    J --> H
    L --> H
    H --> M[PDF, CSV, JSON and HTML report]
```

## Local setup

This repository contains source code and evaluation reports. Trained weights,
datasets, radiographs and the local database are excluded from GitHub, with
one exception: the region detector checkpoint is on
[Hugging Face](https://huggingface.co/Looka-info/dentalguard-panoramic-detector)
as SafeTensors. Before starting the API, restore the remaining assets from
your authorized local copy:

- Place the STS samples in `models/panorama.png` and
  `models/region_example.png` (see [sample attribution](docs/MODEL_CARD.md)).
- Restore `models/teeth.pt`, `models/conditions.pt`, `models/detector.pt`
  and `models/oriented/detector.pt` for inference.

Windows: install Python 3.13 and Node 24 on PATH, then run `setup.bat`
followed by `start.bat`. Keep both server consoles open. The backend binds to
`127.0.0.1:8765` and Next.js to `127.0.0.1:3000`. No Docker, API key or GPU
is required to run it. See [docs/INSTALLATION.md](docs/INSTALLATION.md) for
password, data directory and troubleshooting notes, and
[docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md) for a guided walkthrough.

Demo routes once running:

- Studio: http://127.0.0.1:3000/
- Case workspace: http://127.0.0.1:3000/workspace

## Repository layout

```text
backend/        FastAPI app, review engine, policy retrieval
frontend/       Next.js and TypeScript client (studio and workspace)
ml/             Training and inference code for the three models
models/         Evaluation reports and metrics JSON (weights excluded)
private_model/  Detector release files mirrored to Hugging Face
docs/           Model cards, results, architecture, guides, limitations
PROGRESS.md     Delivery matrix: what is implemented, tested, or remaining
```

## Documentation

- [Demo guide](docs/DEMO_GUIDE.md) · [Installation](docs/INSTALLATION.md) ·
  [Architecture](docs/ARCHITECTURE.md) · [API](docs/API.md)
- [STS U-Net model card](docs/MODEL_CARD.md) ·
  [Condition classifier](docs/CONDITIONS.md) ·
  [Held-out results](docs/RESULTS.md) · [Region detector](docs/DETECTOR.md)
- [Evaluation](docs/EVALUATION.md) · [Training](docs/TRAINING.md) ·
  [GPU setup](docs/GPU.md) · [Dataset guide](docs/DATASET_GUIDE.md)
- [Security](docs/SECURITY.md) · [Limitations](docs/LIMITATIONS.md) ·
  [Roadmap](docs/ROADMAP.md) · [Interview guide](docs/INTERVIEW_GUIDE.md) ·
  [Status](PROGRESS.md)

## Limitations

Single-user development servers, synchronous handlers, SQLite JSON records,
no migrations, PostgreSQL, RBAC, full audit, pagination or job queue. No
DICOM, OCR, DOCX, individual tooth detector, calibration, or learned
embeddings. Universal and FDI inputs support permanent teeth only. The full
list, kept honest on purpose, is in [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Attribution

- STS tooth segmentation data: Wang et al., STS via
  [MedOtter](https://huggingface.co/datasets/MedOtter/STS-2D-Tooth),
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The credited
  sample is STS A_L_004, re-encoded in grayscale, with programmatic overlays.
- Detector and classifier training images:
  [Muresanu et al.](https://zenodo.org/records/15487430). Follow the original
  dataset's research restrictions. No source radiographs are redistributed
  here or in the Hugging Face model repo.

## Research use only

DentalGuard AI and its models are research prototypes. They have no clinical
validation and must not be used for diagnosis, treatment, coverage or
insurance decisions. Use synthetic or de-identified inputs only.
