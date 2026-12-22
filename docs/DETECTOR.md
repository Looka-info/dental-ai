# Panoramic region detection

In Workstation choose **Locate findings**. Each numbered box corresponds to an entry below the image. Select an entry to highlight it. The indices identify predictions, not tooth numbers. The model scores are uncalibrated. The fictional annotation is hidden in this view. Inference runs locally on CPU using the GPU-trained weights. No predictions change case records or claims. Only adult panoramic images were used for training. The aspect ratio guard cannot identify every unsupported image type.

## Training
Follow the [dataset terms](CONDITIONS.md) and [GPU setup](GPU.md). Keep the original archive in data/dental.zip and the initial GPU classifier checkpoint in models/gpu/conditions.pt. Run train_detector.bat. It reconstructs higher-resolution images locally using the original image split digests. A rerun replaces detector artifacts. Restart FastAPI after retraining.

The network reuses the classifier backbone. A new fully convolutional head predicts center scores and class-specific offsets and dimensions on a 64 × 32 grid for 512 × 256 grayscale input. Focal loss supervises centers and smooth L1 supervises regression. Inputs are standardized per image with horizontal flips and intensity augmentation during training. Of 13,323 training annotations, 60 same-class center collisions cannot be represented separately. All ground truth annotations are retained for evaluation.

AdamW uses initial learning rates 0.0007 for the backbone and 0.003 for the head. Training uses batch size 8, four-step accumulation with a final partial group, gradient clipping and cosine decay. Stop after 50 epochs or seven epochs without higher validation mAP@50. There are 1,000 training, 116 validation, 98 internal test and 177 external test images. Patient independence could not be verified. The splits have been used for prior research on the classifier.

## Interpretation
At most 120 center predictions per film are considered. Candidate score floor 0.05, per-class non-maximum suppression at IoU 0.35. Evaluation matches boxes to unused same-class targets in descending score order. AP uses the all-points precision envelope, averaged over supported classes. The stricter metric averages IoU thresholds 0.50 through 0.95 in 0.05 increments. This is a custom evaluation with no COCO area or crowd handling. These numbers cannot be directly compared with whole-image classification AP.

For display, each category needs at least 15 validation objects, AP50 of 0.25 or higher and precision at least 0.50 at its validation F1-maximizing threshold. Prior holds on caries and surgical devices are retained. These experimental thresholds do not establish clinical validity. A missed region does not exclude disease.

POST /api/v1/detections/{key} returns normalized box coordinates for eligible categories. No detection temperatures, probability calibration or diagnostic interpretation are provided. The model report includes all classes, even if the UI withholds them.

## Measured run
GTX 1660 SUPER, 49 epochs, 1,568 optimizer steps, 1,078 seconds of training and validation. Epoch 42 selected. On 98 internal films mAP50 was 0.320 and mAP50–95 was 0.106. On 177 external films the corresponding values were 0.195 and 0.059. Implant predictions were subsequently hidden because external AP50 was 0.046. The external set therefore cannot independently validate that final display decision. The workstation shows only endodontic treatment and impacted tooth prompts. Caries and bone loss localization were weak and remain withheld.

For a visual demo, choose New case, upload models/region_example.png and select Locate findings. This is the first image in archive order among the STS test subset that produced boxes. These predictions are unverified. The sample was not used to calculate the reported detector metrics. STS A_L_004, Wang et al., via [MedOtter](https://huggingface.co/datasets/MedOtter/STS-2D-Tooth), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), re-encoded in grayscale. Screenshots include programmatic overlays.
Studio update. The current inference checkpoint is models/oriented/detector.pt, selected at epoch 81 on 1,000 originals with repeated augmentations. mAP50 was 0.356 internally and 0.227 externally. The epoch 42 record above describes its predecessor.
