[STS model, image credit and training instructions](MODEL_CARD.md)

# Evaluation
Run python test_flow.py from the project root. Each run creates an isolated data/test-* fixture. With both servers running and Playwright 1.65.3 plus Chromium installed, run python browser_test.py on a fresh demo in automatic login mode. This rewrites screens. From frontend run node node_modules/typescript/bin/tsc --noEmit.

The binary evaluation script pools pixel TP/FP/FN on the held-out split for precision, recall, Dice and IoU. Empty denominators give zero. See MODEL_CARD.md for the deployed model results. Dashboard latency measures rule execution only. Browser tests cover navigation, not every control.

