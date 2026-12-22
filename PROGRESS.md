# Delivery matrix
|Status|Scope|
|---|---|
|Implemented and tested|FastAPI session gate, invalid file handling, SQLite persistence, NLP example, permanent numbering, mismatch and resolution, review, policy match and abstention, PDF/CSV/JSON/HTML response, mask consistency|
|Browser smoke tested|All 12 views at 1440×1000. Screens captured. Navigation and overflow checked. Full correction path tested via API.|
|Implemented with limited verification|Pan, zoom, manual box, chart, themes, text import, PDF import via optional pypdf, timeline selection, evidence tree, review priority, case revisions, Windows scripts. Clean installation not tested.|
|Trained and tested|STS U-Net binary tooth segmentation. See docs/MODEL_CARD.md. No clinical evaluation.|
|Demonstration only|20 fictional people, 30 exams, shared real STS image with fictional markers, example scores and policy. Default login grants local access.|
|Remaining|See docs/LIMITATIONS.md. This is a partial implementation of phases 2–5.|

Python 3.13.15 and Node 24.21.0 on Windows. Four unittest methods passed. Browser console clean during page walk. No clinical benchmarks. SQLite handle warnings fixed before final API rerun.
Chromium workflow_browser.py passed with isolated Uvicorn on port 8766. Created patient, uploaded image, entered evidence, observed mismatch, corrected claim, reran, marked reviewed and verified downloaded PDF signature. TypeScript noEmit passed.


## Condition classification update
Trained on exactly 1,000 distinct training films. 116 validation, 98 internal test and 177 external films after filtering. Nine unit and integration tests passed, TypeScript passed and Chromium completed the 12-view walk including inference and external metrics. Five labels available for research review. See docs/RESULTS.md and docs/CONDITIONS.md.

GPU classifier run completed. See docs/GPU.md and models/gpu/conditions.json. Checkpoint digest and CPU inference verified.
GPU detector completed. See docs/DETECTOR.md. 14 tests passed and Chromium checked both empty and populated region overlays.

## Orientation fine-tuning
Started a separate CUDA fine-tune of the 12-label region detector. This experiment schedules 100 transformed views per original for 1,000 source images. A 100-view geometric alignment check passed. Training uses in-memory rotations between -10 and 10 degrees, reflections, translations, scaling and contrast changes. Each box is transformed with the image and clipped to its frame. Mirroring assumes the labels have no laterality. This cannot substitute for distinct patients or new disease labels.

Run training_status.bat to check the background log. If interrupted, resume_oriented.bat continues from models/oriented/resume.pt. The progress.json file is updated each epoch. The best validation checkpoint is evaluated after 100 epochs and results.json is written after both test sets. The active application checkpoint is unchanged. Do not treat extra epochs as evidence of improved generalization.
X-ray studio tested on three viewport sizes. Existing orientation detector exported to SafeTensors with tensor equality verified. Private publication requires authenticated HF write access. No new training initiated.
