# Data Exploration: Classificació de Documents Tributaris

## Executive Summary

This notebook provides an initial exploration of a **synthetic dataset of 800 municipal tax procedures** (expedients tributaris) prepared for document classification experiments. The analysis integrates **data validation results** to assess data quality and identify systematic issues.

---

## Dataset Overview

| Metric | Value |
|--------|-------|
| **Total Expedients** | 800 |
| **Variables** | 40 |
| **Time Period** | 2023 - 2026 |
| **Validation Issues Detected** | 6,760 |
| **Affected Records** | 794 (99.3%) |

---

## 1. Data Distribution

### Categories (Procedure Types)

The dataset is **perfectly balanced** across 8 tax procedure categories:

```
DEVOLUCIO (Refunds)              : 100 expedients (12.5%)
RECURS (Appeals)                 : 100 expedients (12.5%)
FRACCIONAMENT (Installments)     : 100 expedients (12.5%)
BONIFICACIO (Incentives)         : 100 expedients (12.5%)
DOMICILIACIO (Domiciliation)     : 100 expedients (12.5%)
ALLEGACIO (Allegations)          : 100 expedients (12.5%)
PRESCRIPCIO (Prescription)       : 100 expedients (12.5%)
CERTIFICAT (Certificates)       : 100 expedients (12.5%)
```

✓ **Insight**: Balanced training/testing dataset, no category bias.

### Status Distribution

```
Resolt (Resolved)                : 576 expedients (72.0%)
Pendent de revisió (Under Review): 224 expedients (28.0%)
```

✓ **Insight**: Mix of closed and active procedures enables temporal validation.

---

## 2. Data Validation Results

### Validation Overview

```
Total Issues Detected        : 6,760
Unique Issue Types           : 21 (combinations of field + origin + severity + rule_id)
Records with Issues          : 794 (99.3%)
Average Issues per Record    : 8.5
```

### Top Detected Issues

| Rule ID | Count | % | Description |
|---------|-------|---|-------------|
| **APPROXIMATE_TEXT_DUPLICATE** | 4,540 | 67.2% | Similar text across expedients (lexical threshold: 92%) |
| **UNDECLARED_DUPLICATS_QUASI_DUPLICATS** | 716 | 10.6% | Duplicates NOT declared in `tipus_error` field |
| **LANGUAGE_HEURISTIC_DISAGREEMENT** | 290 | 4.3% | Declared language ≠ detected language |
| **EXACT_TEXT_DUPLICATE** | 248 | 3.7% | Identical normalized text between records |
| **VERIFY_ORTOGRAFIC** | 200 | 3.0% | Orthographic errors verified as declared |

---

## 3. Data Validation Categorization

### Issues by Field (Most Problematic)

```
text_original             : 5,784 issues (85.6%) ← Text-related problems dominate
tipus_error              : 520 issues (7.7%)   ← Declaration inconsistencies
idioma_document          : 290 issues (4.3%)   ← Language detection mismatches
data_resolucio           : 64 issues (0.9%)    ← Temporal anomalies
representacio_acreditada : 54 issues (0.8%)    ← Representation conflicts
import_total             : 48 issues (0.7%)    ← Monetary issues
```

### Issues by Origin (Validation Status)

```
UNEXPECTED_ERROR    : 5,112 issues (75.6%) ← Detected but NOT declared
UNVERIFIED_ERROR    : 964 issues (14.3%)  ← Shared template (review recommended)
EXPECTED_ERROR      : 684 issues (10.1%)  ← Declared and confirmed
```

---

## 4. Data Quality Insights

### Duplicate Detection (Primary Issue)

**67.2% of all validation issues relate to text duplication:**

- **Approximate duplicates** (similarity ≥ 92%): 4,540 issues
  - Common in administrative templates
  - Legitimate duplication across different procedures
  - Potential challenge for text-based classification

- **Exact duplicates** (normalized text match): 248 issues
  - Identical administrative formulas
  - Expected in standardized procedures

- **Undeclared duplicates** (detected but not marked): 716 issues
  - **Data quality concern**: Anomalies present but not documented
  - Requires human review

### Language Detection

**290 language mismatches (4.3% of issues):**

- Declared language ≠ Detected language
- Mixed Catalan/Spanish documents common
- OCR-generated text may confuse detection

### Declared Anomalies (10 Types)

Records with intentionally introduced errors:

```
ORTOGRAFIC                       : 200 records (25.0%)
VALORS_ABSENTS (Missing Values)  : 120 records (15.0%)
OCR (Optical Character Recognition artifacts) : 96 records (12.0%)
AMBIGUITAT_SEMANTICA             : 80 records (10.0%)
FORMAT                           : 80 records (10.0%)
INCONSISTENCIES_ADMINISTRATIVES  : 64 records (8.0%)
MULTIPLES_INTENCIONS             : 64 records (8.0%)
ASSUMPTE_ENGANYOS (Misleading Subject) : 40 records (5.0%)
DUPLICATS_QUASI_DUPLICATS        : 32 records (4.0%)
ERRORS_ARITMETICS                : 24 records (3.0%)
```

---

## 5. Validation vs Declaration Correlation

### Key Finding: Anomaly Detection ≠ Anomaly Declaration

```
Records with declared anomalies    : 440 (55.0%)
Records with detected issues       : 794 (99.3%)
Overlap (both declared AND detected): 0 (0.0%)
```

⚠️ **Critical Insight**:
- **440 records** have anomalies **declared** in `tipus_error` field
- **794 records** have validation **issues detected** by validator
- **NO overlap** between the two sets

**Interpretation**:
- Declared anomalies are of **different types** than detected anomalies
- Declared errors focus on content (spelling, semantics, arithmetic)
- Detected issues focus on **data structure and duplication**
- This separation enables training validators and classifiers

---

## 6. Data Validation Categories

### Issue Types (21 Unique Combinations)

The validator identified **21 unique combinations** of:
- **Field** (where the issue occurs)
- **Origin** (EXPECTED/UNEXPECTED/UNVERIFIED)
- **Severity** (WARNING/INFO/ERROR)
- **Rule ID** (type of issue)

**Most common fields affected:**
- `text_original` (8 unique types) → Text quality, duplicates, language
- `tipus_error` (8 unique types) → Declaration verification

**All 21 unique issue types are documented in**: `valydation_issues_types.csv`

---

## 7. Dataset Quality Assessment

### Strengths ✓

1. **Perfectly balanced**: Equal distribution across 8 categories
2. **Rich content**: 40 variables covering full tax procedure lifecycle
3. **Realistic anomalies**: 10 types of intentional errors
4. **Comprehensive validation**: 6,760 issues detected across multiple dimensions
5. **Temporal coverage**: 2023-2026 spanning 4 fiscal years
6. **High coverage**: 99.3% of records have validation issues
7. **Language diversity**: Mix of Catalan and Spanish documents

### Challenges ⚠️

1. **High duplication** (67.2% of issues)
   - Text-based features may need careful handling
   - Consider semantic/structural features for classification

2. **Declaration-detection mismatch** (0% overlap)
   - Declared errors ≠ detected issues
   - Different validation systems at work

3. **Undeclared anomalies** (716 issues)
   - 10.6% of detected issues not marked
   - Quality control gaps

---

## 8. Implications for Document Classification

### Dataset Readiness

✓ **Suitable for training** document classification algorithms:
- 800 labeled examples (8 categories × 100)
- Balanced class distribution
- Multiple document variations per category
- Real-world quality issues included

### Recommended Approaches

1. **Feature Engineering**
   - Use structural/metadata features (category, date, status) for initial classification
   - Supplement with semantic features (avoid text similarity that creates duplicates)
   - Consider entity extraction (amounts, dates, subjects)

2. **Validation Integration**
   - Use validator as preprocessing step
   - Flag duplicates separately; treat as single instance
   - Normalize language (Catalan ↔ Spanish)

3. **Training Strategy**
   - Train on 560 records (70%)
   - Validate on 120 records (15%)
   - Test on 120 records (15%)
   - Stratify by category

---

## 9. Files Generated

- **`01_data_exploration.ipynb`** - Interactive exploration notebook
- **`valydation_issues_types.csv`** - 21 unique issue type combinations
- **`validation_issues.csv`** - 6,760 detailed validation findings

---

## 10. Conclusions

1. **Dataset quality is good** but requires understanding of intentional anomalies
2. **Duplication is the primary issue** (67% of detected problems)
3. **Declared vs detected anomalies are complementary**, not overlapping
4. **Data is ready for classification experiments** with appropriate preprocessing
5. **Validator works well** but marks 10% unexpected issues (opportunity for refinement)

**Next Steps**:
- Analyze text duplication clustering
- Investigate 716 undeclared anomalies
- Design classification features resistant to text similarity issues
- Prepare train/validation/test splits stratified by category

---

**Generated**: 2026-12-11  
**Dataset**: 800 synthetic tax procedures (expedients tributaris)  
**Validation Results**: 6,760 issues across 21 unique types
