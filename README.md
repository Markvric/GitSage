# GitSage
### AI-Powered GitHub Issue Intelligence & Auto-Triage Platform

GitSage is an intelligent issue management platform designed to help open-source maintainers understand, classify, and organize GitHub issues more efficiently using Machine Learning.

It integrates GitHub issue synchronization, automated issue classification, prediction confidence, and an interactive dashboard into one unified workflow.

---

## Problem Statement

Open-source repositories can receive large numbers of issues, including bug reports, feature requests, and general questions.

Manually reviewing and categorizing these issues can become time-consuming for maintainers, particularly in repositories with active communities.

GitSage aims to reduce this manual effort by applying machine learning to issue classification and presenting the results through an accessible dashboard.

## Key Features

- **GitHub Integration:** Fetch and synchronize issues from public GitHub repositories.
- **Automated Issue Classification:** Classifies issues into:
  - Bug
  - Feature
  - Question
- **Prediction Confidence:** Displays the model's confidence score for each prediction.
- **Prediction Explanation:** Provides a concise explanation containing the predicted category, model score, and model version.
- **Issue Management:** Stores and retrieves synchronized issues through a local database.
- **Interactive Dashboard:** Explore issues, search, filter by category and state, and inspect individual issue details.
- **Idempotent Synchronization:** Updates existing issues rather than creating duplicate database records during repeated synchronization.
- **Prediction Preservation:** Avoids unnecessary predictions when an existing issue's title and body have not changed.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| Machine Learning | Scikit-learn |
| Feature Extraction | TF-IDF |
| Classification | Logistic Regression |
| GitHub Integration | GitHub REST API |
| Testing | Pytest |

## System Architecture

```text
             GitHub Repository
                     |
                     v
              GitHub REST API
                     |
                     v
             FastAPI Backend
                     |
           +---------+---------+
           |                   |
           v                   v
     Issue Processing     SQLite Database
           |
           v
      ML Predictor
           |
           v
   TF-IDF Feature Extraction
           |
           v
   Logistic Regression Model
           |
           v
   Category + Confidence
           |
           v
       React Dashboard
```

## Machine Learning Approach

GitSage uses a supervised text-classification approach.

### Dataset

The initial model development uses the NLBSE 2024 Issue Report Classification dataset.

The dataset contains 3,000 issue records divided into:
- 1,500 training records
- 1,500 test records

It contains three categories:
- Bug
- Feature
- Question

The dataset includes issues from five repositories.

### Data Processing

The preprocessing pipeline includes:
- Unicode normalization.
- Line-ending and whitespace normalization.
- HTML comment removal.
- Separate title and body processing.
- Duplicate-content auditing.
- Label distribution and structured-field analysis.

Technical terminology, URLs, Markdown, and code content are preserved during preprocessing.

### Feature Engineering

GitSage uses separate TF-IDF vectorizers for issue titles and issue bodies.

The resulting feature representations are combined with different weights:

| Feature | Weight |
|---|---:|
| Issue title | 1.0 |
| Issue body | 2.0 |

### Classification Model

The production classifier uses Logistic Regression with class weighting.

The selected configuration assigns additional weight to the bug category to improve bug detection.

Model artifact:

`models/gitsage_issue_classifier_e4.joblib`

Model version:

`gitsage-e4-v1`

### Evaluation

The model was evaluated using five-fold GroupKFold cross-validation, grouping records by repository to prevent repository overlap between training and validation folds.

| Metric | Result |
|---|---:|
| Accuracy | 61.07% |
| Macro F1-score | 0.6093 |
| Bug Recall | 62.40% |

**Evaluation limitations:**

These are exploratory grouped cross-validation results used during model selection. They are not independent final test-set results.

The dataset is balanced across its three categories, so real-world GitHub issue distributions may produce different results.

The current model is a baseline system intended for further evaluation and improvement.

## Current Feature Status

| Feature | Status |
|---|---|
| GitHub issue synchronization | Implemented |
| Issue classification | Implemented |
| Prediction confidence | Implemented |
| Prediction explanation | Implemented |
| SQLite persistence | Implemented |
| Interactive dashboard | Implemented |
| Search and filtering | Implemented |
| Priority prediction | Not yet implemented |
| Semantic duplicate detection | Not yet implemented |

Unavailable features are explicitly shown as unavailable rather than displaying fabricated predictions.

## Project Structure

```text
GitSage/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── database/
│   │   ├── integrations/
│   │   ├── ml/
│   │   ├── schemas/
│   │   └── services/
│   │
│   └── tests/
│
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.ts
│
├── models/
│   ├── gitsage_issue_classifier_e4.joblib
│   ├── gitsage_model_metadata.json
│   └── class_weights_metrics.json
│
├── research/
│   └── dataset/
│
├── datasets/
│   └── (local research datasets; not included in Git)
│
├── docs/
├── tests/
├── .gitignore
├── README.md
└── requirements.txt
```

## Installation and Setup

### Prerequisites

- Python 3.13
- Node.js and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/GitSage.git
cd GitSage
```

Replace `YOUR_USERNAME` with the GitHub account that hosts the repository.

### 2. Set up the Python environment

Windows PowerShell:

```powershell
py -3.13 -m venv .venv
& .\.venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies

```powershell
pip install -r backend/requirements.txt
```

### 4. Start the backend

From the project root:

```powershell
python -m uvicorn app.main:app --reload --app-dir backend
```

Backend:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### 5. Set up the frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend:

`http://localhost:5173`

The Vite development server proxies API requests to the local FastAPI backend.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check |
| GET | `/api/v1/issues/` | Retrieve stored issues |
| POST | `/api/v1/issues/` | Create an issue |
| GET | `/api/v1/issues/{id}` | Retrieve an individual issue |
| DELETE | `/api/v1/issues/{id}` | Delete an issue |
| POST | `/api/v1/github/{owner}/{repo}/sync` | Synchronize repository issues |

Refer to the interactive Swagger documentation at `/docs` for request parameters and response schemas.

## Testing

GitSage includes automated backend tests covering:

- Database initialization and schema.
- Issue creation and retrieval.
- API validation.
- Pagination.
- GitHub synchronization.
- Duplicate-record prevention.
- Prediction generation.
- Prediction preservation.
- Prediction refresh after issue-content changes.
- Health endpoint.

Run the test suite:

```powershell
python -m pytest -v
```

Latest verified result:

**32 passed, 0 failed.**

## Dataset and Licensing

The project uses the NLBSE 2024 Issue Report Classification dataset for model development.

The dataset's separate redistribution terms have not been conclusively established. The repository therefore does not redistribute the raw or processed dataset files.

Dataset attribution and licensing research are documented in:

`research/dataset/dataset_sources.md`

Please verify the original dataset terms before obtaining or redistributing dataset copies.

## Future Improvements

Potential future development includes:

- Semantic duplicate issue detection.
- Automated priority prediction.
- More detailed prediction explanations.
- Evaluation on additional repositories.
- Improved generalization to previously unseen repositories.
- Larger and more diverse training datasets.
- Maintainer feedback and prediction correction workflows.

## Project Information

**Project:** GitSage  
**Category:** Developer AI / Machine Learning  
**Problem Domain:** GitHub Issue Intelligence and Automated Triage  
**Development:** Python, React, TypeScript and Machine Learning

---

*GitSage — Making GitHub issue triage more intelligent.*