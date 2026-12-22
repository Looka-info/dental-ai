# Panoramic findings model

Open Workstation and choose **Check conditions** on an adult panoramic image. The local model returns whole-image prompts for review. The cyan mask belongs to the separate STS model. The chart and fictional case metadata are never inputs to the findings network. No rule, claim decision or chart entry changes in response to its output.

## Data and use
Mureșanu, Hedeșiu, Iacob, Eftimie, Olariu, Dinu, Jacobs and Team Project Group (2024), [Automating Dental Condition Detection on Panoramic Radiographs](https://doi.org/10.3390/diagnostics14202336). [Original Zenodo dataset](https://zenodo.org/records/15487430), record 15487430. This project treats the source images as restricted to noncommercial research. The source limits presentation and publication of images to research papers and conferences. The archive and its images are excluded from the project ZIP. The app uses a separately credited STS example.

The archive provides 14 YOLO box categories. The two rarest training categories, apical surgery and root resorption, occur on only 42 and 4 training films respectively and are excluded. Absent annotations are treated as negatives for the other 12 labels. Annotations can be incomplete. This is an experimental label prediction system and cannot establish or exclude a diagnosis.

## Design and evaluation
1. Read the original training, validation, internal test and external center partitions in order. Within each, shuffle with NumPy seed 119. Skip invalid labels. Remove repeated resized pixel hashes and reject very similar 32 × 16 binary thumbnails with at most four differing bits. Keep exactly 1,000 training films. These checks cannot establish patient independence or rule out all near duplicates.
2. Convert to grayscale, resize to 384 × 192 and standardize each film independently. Encode the middle 70% of each annotated box on a 48 × 24 grid. Train a residual convolutional network from scratch with horizontal flips and intensity scaling. The loss combines a spatial focal term with binary cross entropy on the mean of the three highest logits for each label. Batch size 16, AdamW, cosine decay from 0.002 to 0.00018, 14 epochs.
3. Select the best validation macro average precision. For each category choose a threshold maximizing validation F1. Permit review prompts only with at least 10 positive validation images, average precision at least 0.10 above prevalence and validation precision of at least 0.60. These engineering cutoffs are exploratory. No calibrated probability is reported.
4. Freeze the thresholds for both test sets. Report image-level average precision, precision, recall and F1, including withheld categories. Average precision summarizes the ranking across thresholds and is sensitive to prevalence. Empty precision and recall denominators yield zero. Average precision is omitted if no positives exist. No detection mAP, lesion localization or patient-level validation is implied.

## Reproduce
Run these commands from the project directory with the Python environment used by the app. The download needs about 3 GB of working space for archive and chunks. Training overwrites the model and results, so use a separate copy.

    python ml/download_conditions.py
    python ml/conditions.py
    python test_conditions.py

The downloader verifies the archive against the publisher's MD5 checksum. models/condition_splits.json contains resized pixel digests, models/condition_exclusions.json records exclusions and models/conditions.json contains validation history, thresholds, confusion counts and held-out results. Restart the API after changing weights. POST /api/v1/conditions/{key} with an authenticated cookie and x-dental header to run inference. GET /api/v1/models provides evaluation data.

This model is specific to the adult panoramic dataset. The aspect ratio check is only a basic input guard. It cannot recognize all unsupported views. Different equipment, case mix and acquisition settings may substantially affect performance.

## Post-evaluation holds
The original evaluation used frozen validation thresholds. The UI additionally withholds caries because it flagged 174/177 external images (98 true positives, 76 false positives), and surgical devices because the only external positive was missed. These choices were made after inspecting external results. The external set cannot serve as independent validation of this final display policy. Raw results remain in [the evaluation table](RESULTS.md). Only three external films had orthodontic devices. Do not generalize from that small sample.
