[STS model, image credit and training instructions](MODEL_CARD.md)

# Interview guide
## 60-second introduction
I built DentalGuard AI because an apparently coherent claim can refer to a different tooth from the one documented in the chart. I wanted to show how an engineer can make that disagreement visible and traceable. In this local prototype a reviewer sees an image annotation, the original note and the claim together. Python normalizes the tooth references, checks them and records the evidence behind each flag. The reviewer can correct a source, rerun verification and export the result. I deliberately separated image quality measurements from clinical predictions. The demo uses synthetic annotations, and the trained U-Net segments tooth regions on real panoramic images. The next milestone is to measure performance on licensed, patient-separated data and establish where the system should abstain.

## Five-minute walkthrough
- 0–1 min. Show queue counts, rule latency and STS segmentation metrics. Explain the difference between a rule flag and a diagnosis.
- 1–2 min. Open Alex Morgan. Zoom into the synthetic marker. Compare #14, #15 and #16. Show structured spans.
- 2–3 min. Correct notes first. Explain why the remaining claim disagreement persists. Correct the claim and rerun.
- 3–4 min. Ask about restoration requirements. Inspect the fictional policy citation. Show the evidence tree and archived revisions.
- 4–5 min. Record a review and download a report. Explain how to measure false negatives and reviewer agreement on adjudicated cases.

## Technical discussion
The client proxies requests to FastAPI. SQLite makes a single-machine demo portable. At scale I would separate object storage, PostgreSQL and a bounded inference queue. Hybrid retrieval rewards exact terms with BM25 and partial spelling overlap with trigram cosine. Reciprocal rank fusion combines ranks without assuming comparable score scales. Extractive answers reduce fabrication but a matched passage may still be irrelevant. A future GraphRAG implementation could traverse dated exam, claim and policy edges before retrieval to avoid mixing patients or versions. Today the tree displays direct links only. Missing evidence triggers review. No calibrated confidence claim is made. I would evaluate precision and recall by conflict category, retrieval recall at K, citation support, tail latency and calibration by imaging modality.

