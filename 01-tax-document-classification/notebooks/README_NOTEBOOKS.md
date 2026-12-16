# Tax Document Classification - Notebook Pipeline

## 📋 Notebook Overview

This directory contains Jupyter notebooks for the tax document classification project. The pipeline is organized into logical stages:

### Core Analysis Pipeline

#### 1️⃣ **01_data_exploration.ipynb** ➜ Understand Your Data
Answers the question: **"What data do we have?"**

- **Dataset Structure**: Review all 40 columns and their contents
- **Data Distributions**: Analyze distributions by:
  - Category (categoria_real)
  - Fiscal Year (exercici_fiscal)
  - Case Status (estat_expedient)
- **Basic Statistics**: Record counts, unique values, date ranges
- **Output**: Understanding of data schema and distributions

**Run this first** to understand what you're working with.

---

#### 2️⃣ **02_data_quality.ipynb** ➜ Assess Data Quality
Answers the question: **"What quality issues exist?"**

- **Validation Summary**: Overview of 6,760 detected issues
- **Issue Categorization**: 21 unique issue types by:
  - Field (which column has the issue)
  - Origin (where the issue was detected)
  - Severity (how critical is it)
  - Type (category of problem)
- **Declared Anomalies**: Analysis of tipos_error field
- **Correlation Analysis**: Compare declared vs detected issues
- **Quality Report**: Most problematic fields and patterns
- **Output**: Clear understanding of data quality gaps

**Run this second** to understand quality issues and priorities.

---

#### 3️⃣ **03_data_cleaning.ipynb** ➜ Fix Quality Issues
Answers the question: **"How do we fix the problems?"**

- Addresses high-priority quality issues
- Implements data corrections
- Validates cleaning effectiveness
- Documents decisions

**Run this third** to clean the data based on quality findings.

---

### Advanced Processing Pipeline

#### 4️⃣ **04_nlp_preprocessing.ipynb**
Natural language processing for text fields

#### 5️⃣ **05_feature_engineering.ipynb**
Create features for machine learning

#### 6️⃣ **06_model_training.ipynb**
Train classification models

#### 7️⃣ **07_model_evaluation.ipynb**
Evaluate model performance

#### 8️⃣ **08_model_explainability.ipynb**
Understand model decisions

---

## 🚀 Quick Start

### For Data Analysis
```bash
# Step 1: Explore the dataset
jupyter notebook 01_data_exploration.ipynb

# Step 2: Review quality issues
jupyter notebook 02_data_quality.ipynb

# Step 3: Clean the data
jupyter notebook 03_data_cleaning.ipynb
```

### For Full Pipeline
```bash
# After cleaning, proceed with:
jupyter notebook 04_nlp_preprocessing.ipynb
jupyter notebook 05_feature_engineering.ipynb
jupyter notebook 06_model_training.ipynb
jupyter notebook 07_model_evaluation.ipynb
jupyter notebook 08_model_explainability.ipynb
```

---

## 📊 Data Summary

### Input Data
- **File**: `../data/raw/expedients_tributaris_sintetics.csv`
- **Records**: 800 tax procedures (expedients)
- **Features**: 40 columns
- **Domain**: Municipal tax procedures

### Validation Data
- **File**: `../reports/validation_issues.csv`
- **Issues**: 6,760 detected anomalies
- **Types**: 21 unique issue combinations

### Output Flow
```
Raw Data
  ↓
01_data_exploration.ipynb (understand structure)
  ↓
02_data_quality.ipynb (identify issues)
  ↓
03_data_cleaning.ipynb (fix problems)
  ↓
04_nlp_preprocessing.ipynb (process text)
  ↓
05_feature_engineering.ipynb (create features)
  ↓
06_model_training.ipynb (train models)
  ↓
07_model_evaluation.ipynb (measure performance)
  ↓
08_model_explainability.ipynb (understand decisions)
  ↓
Production-ready classifier
```

---

## 🎯 Key Features by Notebook

| Notebook | Key Outputs | Recommended Audience |
|----------|------------|----------------------|
| 01_data_exploration | Dataset schema, distributions, basic statistics | Everyone (start here) |
| 02_data_quality | Quality metrics, issue breakdown, problem fields | QA, Data Engineers |
| 03_data_cleaning | Cleaned dataset, transformations applied | Data Engineers |
| 04_nlp_preprocessing | Processed text features | NLP Specialists |
| 05_feature_engineering | ML-ready features | Data Scientists |
| 06_model_training | Trained models, training metrics | ML Engineers |
| 07_model_evaluation | Performance metrics, comparisons | Product Teams |
| 08_model_explainability | Model insights, decision logic | Stakeholders |

---

## 📌 Important Notes

### Data Exploration & Quality Separation
The original `01_data_exploration.ipynb` has been split into two focused notebooks:

- **01_data_exploration**: Structure & distributions (8 cells)
- **02_data_quality**: Validation & anomalies (12 cells)

This separation allows:
- Clear focus on each analysis type
- Independent reusability
- Easier team collaboration
- Better documentation

### Running Notebooks Locally

Requirements:
```
pandas
numpy
matplotlib
seaborn
jupyter
```

Setup:
```bash
cd 01-tax-document-classification/notebooks
jupyter notebook
```

---

## 🔗 Related Documentation

- `NOTEBOOK_STRUCTURE.md` - High-level overview of changes
- `NOTEBOOK_SPLIT_DETAILS.md` - Detailed split documentation
- `../README.md` - Project overview
- `../data/raw/README.md` - Data dictionary

---

## 💡 Tips

### For First-Time Users
1. Start with 01_data_exploration.ipynb
2. Read the conclusions to understand the data
3. Move to 02_data_quality.ipynb
4. Review which fields have most issues
5. This informs your cleaning strategy

### For Quality Assurance
1. Focus on 02_data_quality.ipynb
2. Review the validation issues
3. Prioritize by frequency and impact
4. Use 03_data_cleaning.ipynb to verify fixes

### For Data Science
1. Run all notebooks in sequence
2. Use cleaned data as input for 04_nlp_preprocessing.ipynb
3. Build features in 05_feature_engineering.ipynb
4. Train and evaluate models in 06-07
5. Explain results in 08_model_explainability.ipynb

---

**Last Updated**: 2024
**Status**: Active
**Version**: 2.0 (separated notebooks)
