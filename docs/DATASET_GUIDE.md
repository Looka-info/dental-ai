[STS model, image credit and training instructions](MODEL_CARD.md)

# Dataset selection
[Abdi and Kasaei v2](https://data.mendeley.com/datasets/hxt48yk462/2) describes 116 panoramic exams with mandible annotations under CC BY NC 3.0. Check attribution and noncommercial conditions before use. Mandible masks support a mandible binary experiment only. They do not label individual teeth or caries.

[Panoramic YOLOv8-seg candidate](https://huggingface.co/promitbhattacharjee/dental-panoramic-xray-segmentation) lists AGPL-3.0 and adult panoramic instance segmentation. Architecture differs from ml/segment.py. Check original training rights, class order, integrity, preprocessing and license obligations independently. No third-party checkpoints loaded or distributed.

Keep patient aliases consistent across visits. Audit duplicate images, orientation, mask alignment and label licensing. Do not mix synthetic examples into test data.

