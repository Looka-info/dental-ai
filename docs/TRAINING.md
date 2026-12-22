[STS model, image credit and training instructions](MODEL_CARD.md)

# Binary segmentation experiment
Use a separate environment with NumPy, OpenCV and a compatible PyTorch build. Supply pairs.csv with patient,image,mask columns and paths relative to the working directory. Masks must use zero background and positive foreground. Convert polygons to filled binary masks externally. Run from the project root.

    python ml/segment.py prepare pairs.csv
    python ml/segment.py train split.json --epochs 15
    python ml/segment.py evaluate split.json
    python ml/segment.py infer example.png

Preparation hashes patient IDs into disjoint groups, checks exact image duplicates and rejects empty splits. The experiment uses one image at a time, CUDA if available, and saves the best validation Dice checkpoint as binary.pt. Inference writes a resized mask.png and uncalibrated.npy. Outputs overwrite same-named files. Keep experiments isolated. This does not enable clinical detection in the UI.

