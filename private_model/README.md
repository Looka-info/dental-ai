---
tags:
- pytorch
- dental
- object-detection
- research
---
# DentalGuard panoramic region detector

Private research checkpoint by Muhammad Umer. For de-identified adult panoramic X-rays only. No clinical validation. Do not use for diagnosis, treatment or insurance decisions.

Run locally with Python, PyTorch, NumPy, OpenCV and safetensors installed.

    python predict.py example.png

Returns normalized top-left x, y, width and height plus an uncalibrated score for two review categories, impacted teeth and endodontic treatment. Other classes, including caries, are suppressed. Missing boxes do not establish absence of disease.

The center-based network used 1,000 original training images from [Mureșanu et al.](https://zenodo.org/records/15487430), with repeated orientation augmentation. Follow the original dataset's research restrictions. No source radiographs are included. Selected epoch 81 by validation mAP50 on 116 films. Internal mAP50 was 0.356 on 98 films and external mAP50 was 0.227 on 177 films across the supported evaluation classes. Patient independence is unverified. The holdout sets were used during earlier development. See config.json for class-specific results.
