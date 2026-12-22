# DentalGuard STS U-Net v1
[Wang et al., STS via MedOtter](https://huggingface.co/datasets/MedOtter/STS-2D-Tooth) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adult labeled split, revision 1b15de02c3f1d115095eaffb086621769d643bc5. The included A_L_070 panorama was decoded as grayscale and re-encoded as PNG. Display overlays and predicted masks are project additions. It is the first shuffled test image and is reused across fictional cases. No relationship to any named patient or demo claim is implied.

850 rows, 2 empty masks excluded, 258 exact duplicate grayscale images excluded. First nonempty annotation retained per image. Seed 42 split of 590 unique images into 472 training, 59 validation, 59 test. Sample IDs do not guarantee patient separation. Related scans, near duplicates and selection bias remain possible. No external clinical validation.

Three downsampling levels, skip connections, 8/16/32/48 channels. Trained from scratch on CPU with AdamW, horizontal flips, binary cross entropy plus soft Dice loss. Validation Dice selected epoch 7 of 8. Per-image mean on the test split at 192 × 96 with threshold 0.5 was Dice 0.86374, IoU 0.77088, precision 0.85827 and recall 0.87507. These are pixel segmentation metrics. The UI interpolates scores to input size before thresholding. Small structures can disappear or merge. The model cannot number teeth, identify disease or verify claims. Use adult panoramic radiographs only.

## Reproduce
Run setup.bat and activate .venv on Windows with Python 3.13. Install pyarrow==27.0.0 for training only. Tested torch 2.16.0+cpu. From the repository root in PowerShell run the following in a separate working copy to avoid replacing the shipped weights.

    New-Item -ItemType Directory -Force data
    curl.exe -fL https://huggingface.co/datasets/MedOtter/STS-2D-Tooth/resolve/1b15de02c3f1d115095eaffb086621769d643bc5/data/a_pxi_labeled-00000-of-00001.parquet -o data/adult.parquet
    Get-FileHash data/adult.parquet
    python ml/teeth.py

Check SHA256 against models/metrics.json before training. Training writes models/teeth.pt, split.json, metrics.json, panorama.png and prediction.png. Restart the server to reload. The dataset itself is excluded from the ZIP except for the credited example. GET /api/v1/masks/demo generates the transparent prediction using the loaded checkpoint. Use Workstation → Segment teeth. The standalone ml/segment.py experiment is unrelated to these results.

The separate [multilabel classifier](CONDITIONS.md) uses a different dataset and has [its own evaluation](RESULTS.md).
