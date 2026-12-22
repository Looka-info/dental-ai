# Whole-image condition evaluation

Training images 1000 · selected epoch 14 of 14

See [method and limitations](CONDITIONS.md). No patient IDs were available to confirm patient-level separation.
The review column includes the post-evaluation holds. Withheld categories are evaluated here but excluded from workstation prompts.

## Test · 98 images · macro AP 0.723

| Label | Positives | AP | Precision | Recall | F1 | Review |
|---|---:|---:|---:|---:|---:|---|
| Implant | 11 | 0.704 | 0.833 | 0.455 | 0.588 | Withheld |
| Prosthetic restoration | 40 | 0.897 | 0.868 | 0.825 | 0.846 | Enabled |
| Filling | 70 | 0.914 | 0.882 | 0.643 | 0.744 | Enabled |
| Endodontic treatment | 65 | 0.937 | 0.701 | 0.938 | 0.803 | Enabled |
| Caries | 41 | 0.607 | 0.533 | 0.976 | 0.690 | Withheld |
| Bone resorption | 21 | 0.472 | 0.400 | 0.286 | 0.333 | Withheld |
| Impacted tooth | 23 | 0.916 | 0.833 | 0.652 | 0.732 | Enabled |
| Apical periodontitis | 40 | 0.568 | 0.591 | 0.650 | 0.619 | Withheld |
| Root fragment | 13 | 0.544 | 0.333 | 0.462 | 0.387 | Withheld |
| Furcation lesion | 9 | 0.301 | 0.273 | 0.333 | 0.300 | Withheld |
| Orthodontic device | 15 | 0.848 | 0.812 | 0.867 | 0.839 | Enabled |
| Surgical device | 18 | 0.966 | 0.900 | 0.500 | 0.643 | Withheld |

## External · 177 images · macro AP 0.643

| Label | Positives | AP | Precision | Recall | F1 | Review |
|---|---:|---:|---:|---:|---:|---|
| Implant | 5 | 0.771 | 1.000 | 0.600 | 0.750 | Withheld |
| Prosthetic restoration | 79 | 0.823 | 0.806 | 0.734 | 0.768 | Enabled |
| Filling | 127 | 0.914 | 0.839 | 0.780 | 0.808 | Enabled |
| Endodontic treatment | 117 | 0.914 | 0.708 | 0.974 | 0.820 | Enabled |
| Caries | 100 | 0.631 | 0.563 | 0.980 | 0.715 | Withheld |
| Bone resorption | 78 | 0.650 | 0.623 | 0.487 | 0.547 | Withheld |
| Impacted tooth | 51 | 0.726 | 0.537 | 0.706 | 0.610 | Enabled |
| Apical periodontitis | 48 | 0.404 | 0.321 | 0.875 | 0.469 | Withheld |
| Root fragment | 33 | 0.456 | 0.367 | 0.667 | 0.473 | Withheld |
| Furcation lesion | 12 | 0.300 | 0.151 | 0.667 | 0.246 | Withheld |
| Orthodontic device | 3 | 1.000 | 0.750 | 1.000 | 0.857 | Enabled |
| Surgical device | 1 | 0.125 | 0.000 | 0.000 | 0.000 | Withheld |

## Validation · 116 images · macro AP 0.726

| Label | Positives | AP | Precision | Recall | F1 | Review |
|---|---:|---:|---:|---:|---:|---|
| Implant | 9 | 0.634 | 0.833 | 0.556 | 0.667 | Withheld |
| Prosthetic restoration | 39 | 0.773 | 0.696 | 0.821 | 0.753 | Enabled |
| Filling | 64 | 0.841 | 0.817 | 0.766 | 0.790 | Enabled |
| Endodontic treatment | 65 | 0.867 | 0.677 | 0.969 | 0.797 | Enabled |
| Caries | 85 | 0.878 | 0.800 | 0.988 | 0.884 | Withheld |
| Bone resorption | 37 | 0.566 | 0.538 | 0.757 | 0.629 | Withheld |
| Impacted tooth | 38 | 0.765 | 0.833 | 0.658 | 0.735 | Enabled |
| Apical periodontitis | 37 | 0.540 | 0.440 | 0.892 | 0.589 | Withheld |
| Root fragment | 31 | 0.707 | 0.560 | 0.903 | 0.691 | Withheld |
| Furcation lesion | 12 | 0.301 | 0.259 | 0.583 | 0.359 | Withheld |
| Orthodontic device | 13 | 0.914 | 0.917 | 0.846 | 0.880 | Enabled |
| Surgical device | 11 | 0.922 | 1.000 | 0.727 | 0.842 | Withheld |
