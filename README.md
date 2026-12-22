# DentalGuard AI
Multimodal Dental Intelligence and Clinical Verification Platform

[Muhammad Umer](https://mumer.info) · AI/ML Engineer & Full-Stack Developer

Local research prototype. Use synthetic or de-identified inputs only. No diagnostic, coverage or treatment decisions.

## Local setup

This repository contains source code and evaluation reports. The trained weights, datasets, radiographs and local database are excluded. Before starting the API, restore these assets from your authorized local copy.

- Place the STS samples in `models/panorama.png` and `models/region_example.png` (see [sample attribution](docs/MODEL_CARD.md)).
- Restore `models/teeth.pt`, `models/conditions.pt`, `models/detector.pt` and `models/oriented/detector.pt` for inference. The private export script also requires the verified SafeTensors file.

Run setup.bat then start.bat on Windows. Open http://127.0.0.1:3000 for the studio or http://127.0.0.1:3000/workspace for case review. See [demo](docs/DEMO_GUIDE.md), [installation](docs/INSTALLATION.md), [status](PROGRESS.md) and [interview](docs/INTERVIEW_GUIDE.md).



[Trained U-Net and real STS radiograph attribution](docs/MODEL_CARD.md) · Workstation → Segment teeth.

[Panoramic condition classifier](docs/CONDITIONS.md) · [Held-out results](docs/RESULTS.md) · Workstation → Check conditions. Model lab compares internal and external test sets.
[GPU training instructions](docs/GPU.md)
[GPU-trained region detector](docs/DETECTOR.md) · New case → upload models/region_example.png → Locate findings.
## X-ray studio
Open http://127.0.0.1:3000/ to test a de-identified adult panorama in memory. Choose a JPEG or PNG up to 10 MB and 16 megapixels, width at least 1.5 times its height. Clear & return to sample removes the current preview. Workspace at /workspace preserves the original database-backed workflow. Its uploads persist.

The detector now uses the existing orientation fine-tune, epoch 81. The STS segmentation and whole-image classifier are unchanged. No new training is required. Research only. The sample is STS A_L_004 from Wang et al. via MedOtter, CC BY 4.0, selected for visible predictions. See docs/DETECTOR.md.

## Private model
publish_private.bat runs Hugging Face authentication and creates a new private model repo under the authenticated account. Requires Python and the Hugging Face CLI. Only the four verified release files in private_model are eligible. No images, case records, datasets, credentials or workspace files are uploaded. The script refuses existing repository names. Use a write-enabled account. The website stays local.

