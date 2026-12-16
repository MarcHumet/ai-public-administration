# Detailed Notebook Split Documentation

## Overview
The original `01_data_exploration.ipynb` has been split into two focused notebooks:

---

## 📊 01_data_exploration.ipynb
**Focus**: Understanding the dataset structure and basic distributions

### Cells Structure (8 cells total)

| # | Type | Content | Purpose |
|---|------|---------|---------|
| 1 | MD | Title: "Data Exploration" | Introduction |
| 2 | CODE | Imports + data loading | Setup environment |
| 3 | MD | "## 1. Estructura del Dataset" | Section header |
| 4 | CODE | Column enumeration & basic info | Show 40-column structure |
| 5 | MD | "## 4. Distribució de Dades" | Section header |
| 6 | CODE | Distribution by: categoria_real, exercici_fiscal, estat_expedient | Statistical distributions |
| 7 | MD | "## Conclusions" | Insights summary |
| 8 | CODE | Summary statistics | Key numbers: records, categories, date range, municipalities |

### Key Outputs
- **Dataset size**: 800 records × 40 columns
- **Categories**: Count of unique classification categories
- **Date range**: Min to max presentation dates
- **Municipalities**: Count of unique municipal areas
- **Case status**: Distribution of expedition states

### Sample Output
```
DATA EXPLORATION SUMMARY
================================================================================
Dataset: 800 expedients, 40 columns

Categories: [n] unique categories
Date range: [earliest] to [latest]
Municipalities: [n] unique municipalities

States distribution:
[status breakdown with counts]
```

---

## ✓ 02_data_quality.ipynb
**Focus**: Validation, anomaly detection, and quality assessment

### Cells Structure (12 cells total)

| # | Type | Content | Purpose |
|---|------|---------|---------|
| 1 | MD | Title: "Data Quality Assessment" | Introduction |
| 2 | CODE | Imports + validation data loading | Setup for quality analysis |
| 3 | MD | "## 2. Validació de Dades" | Section header |
| 4 | CODE | Validation summary: rules, origins, fields | Overview of issues |
| 5 | MD | "## 3. Tipus d'Incidències Úniques" | Section header |
| 6 | CODE | Issue breakdown by field, origin, severity, type | Detailed categorization |
| 7 | MD | "## 5. Anomalies Declarades" | Section header |
| 8 | CODE | Analysis of declared errors (tipus_error field) | Detection coverage |
| 9 | MD | "## 6. Correlació Validació vs Declaració" | Section header |
| 10 | CODE | Compare declared vs detected issues | Coverage analysis |
| 11 | MD | "## Summary & Recommendations" | Findings summary |
| 12 | CODE | Quality assessment metrics | Total issues, overlap, problematic fields |

### Key Outputs
- **Total validation issues**: 6,760 anomalies detected
- **Issue types**: 21 unique combinations (field, origin, severity, error type)
- **Issue distribution**: By field, origin, and severity
- **Declared anomalies**: Analysis of tipos_error entries
- **Correlation**: Overlap between declared and detected issues
- **Most problematic**: Field with highest issue count

### Sample Output
```
DATA QUALITY ASSESSMENT SUMMARY
================================================================================
Total validation issues: 6760
Unique issue types: 21

Records with declared errors: [n]
Records with detected issues: [n]
Overlap: [n] records

Most problematic field: [field name]
Issues in top field: [count]
```

---

## Data Flow & Dependencies

### Original Notebook Split
```
01_data_exploration.ipynb (ORIGINAL - 16 cells)
├── Sections kept in 01_data_exploration:
│   ├── Cell 1: Title
│   ├── Cell 2: Imports
│   ├── Cell 3-4: "1. Estructura del Dataset" ✓
│   └── Cell 9-10: "4. Distribució de Dades" ✓
│
└── Sections moved to 02_data_quality:
    ├── Cell 4-6: "2. Validació de Dades" → 02_cell_3-4
    ├── Cell 6-8: "3. Tipus d'Incidències" → 02_cell_5-6
    ├── Cell 11-12: "5. Anomalies Declarades" → 02_cell_7-8
    ├── Cell 13-14: "6. Correlació" → 02_cell_9-10
    └── Cell 15-16: "7. Conclusions" (quality-focused) → 02_cell_11-12
```

---

## Import Changes

### 01_data_exploration.ipynb
```python
# Focus on main data and visualizations
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Load main dataset only
df = pd.read_csv(data_path, encoding='utf-8')
```

### 02_data_quality.ipynb
```python
# Focus on validation data
import pandas as pd
import numpy as np
from pathlib import Path
from collections import Counter

# Load all three datasets
df = pd.read_csv(data_path)
validation_issues = pd.read_csv(validation_path)
issues_types = pd.read_csv(issues_types_path)
```

---

## Workflow Recommendation

### For Exploration Phase:
1. Run `01_data_exploration.ipynb`
   - Understand the 40-column structure
   - Review distributions across key fields
   - Get baseline statistics

### For Quality Assessment:
2. Run `02_data_quality.ipynb`
   - Review 6,760 detected issues
   - Understand anomaly patterns
   - Identify priority cleaning tasks

### For Cleaning Phase:
3. Run `03_data_cleaning.ipynb`
   - Address high-impact issues first
   - Validate corrections
   - Document cleaning decisions

---

## File Locations
- **01_data_exploration.ipynb**: 12.4 KB (8 cells)
- **02_data_quality.ipynb**: 14.3 KB (12 cells)
- **NOTEBOOK_STRUCTURE.md**: High-level overview
- **NOTEBOOK_SPLIT_DETAILS.md**: This detailed reference

---

## Notes
- Both notebooks maintain independence - can run in any order
- Quality notebook includes correlation analysis unique to it
- Exploration notebook provides foundational context for quality assessment
- Clear separation enables team members to focus on relevant analysis
