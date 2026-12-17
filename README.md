# GitSage
### AI-Powered GitHub Issue Intelligence & Auto-Triage Platform

GitSage is an intelligent issue management platform designed to help open-source maintainers understand, classify, and organize GitHub issues more efficiently using Machine Learning.

It combines GitHub issue synchronization, automated text classification, prediction confidence, and an interactive dashboard into a unified workflow.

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
- **Prediction Explanation:** Provides a concise, template-based explanation containing the predicted category, confidence score, and model version.
- **Issue Management:** Stores and retrieves synchronized issues through a local SQLite database.
- **Interactive Dashboard:** Explore issues, search, filter by category and state, and inspect individual issue details.
- **Idempotent Synchronization:** Updates existing issues instead of creating duplicate database records during repeated synchronization.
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
              Issue Processing
                     |
           +---------+---------+
           |                   |
           v                   v
      ML Predictor        SQLite Database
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
      Stored Prediction
           |
           v
       React Dashboard
```

## Machine Learning Approach

GitSage uses supervised machine learning for text-based issue classification.

### Dataset

Model development uses the NLBSE 2024 Issue Report Classification dataset.

The selected model-development data contains 1,500 records, balanced across three categories:

- Bug: 500 records
- Feature: 500 records
- Question: 500 records

The data includes issues from five repositories.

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

The resulting feature representations are combined using different weights:

| Feature | Weight |
|---|---:|
| Issue title | 1.0 |
| Issue body | 2.0 |

### Classification Model

The classifier uses Logistic Regression with class weighting.

The selected configuration assigns additional weight to the bug category to improve bug detection.

**Model artifact:**

`models/gitsage_issue_classifier_e4.joblib`

**Model version:**

`gitsage-e4-v1`

### Evaluation

The model was evaluated using five-fold GroupKFold cross-validation, grouping records by repository to prevent repository overlap between training and validation folds.

| Metric | Result |
|---|---:|
| Accuracy | 61.07% |
| Macro F1-score | 0.6093 |
| Bug Recall | 62.40% |

**Evaluation limitations:**

These metrics are grouped cross-validation results used during model selection. They are not independent final holdout test results.

The dataset is balanced across three categories, so real-world GitHub issue distributions may produce different results.

Prediction confidence represents the classifier's output and should not be interpreted as a guarantee that a prediction is correct.

The current classifier is a baseline system intended for further evaluation and improvement.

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
| Priority prediction | Not implemented |
| Semantic duplicate detection | Not implemented |

Unavailable features are explicitly shown as unavailable rather than displaying fabricated predictions.

## Project Structure

```text
GitSage/
|
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |-- core/
|   |   |-- database/
|   |   |-- integrations/
|   |   |-- ml/
|   |   |-- schemas/
|   |   |-- services/
|   |
|   |-- tests/
|   |-- requirements.txt
|
|-- frontend/
|   |-- src/
|   |-- public/
|   |-- package.json
|   |-- package-lock.json
|   |-- vite.config.ts
|
|-- models/
|   |-- gitsage_issue_classifier_e4.joblib
|
|-- research/
|   |-- dataset/
|
|-- datasets/
|   |-- (local research datasets)
|
|-- docs/
|-- tests/
|-- main.py
|-- pytest.ini
|-- .env.example
|-- .gitignore
|-- README.md
```

## Installation and Setup

### Prerequisites

- Windows 10/11
- Python 3.13
- Node.js and npm
- Git
- Internet connection for installing dependencies and synchronizing GitHub issues

### 1. Clone the repository

```powershell
git clone https://github.com/Markvric/GitSage.git
cd GitSage
```

### 2. Automated environment setup

GitSage includes a setup script that automates the dependency installation process.

From the project root, execute:

```powershell
py -3.13 main.py
```

The setup script automatically:

1. Checks the required project files.
2. Verifies Node.js and npm availability.
3. Creates the Python virtual environment if it does not exist.
4. Installs backend dependencies from `backend/requirements.txt`.
5. Checks Python dependency consistency.
6. Installs frontend dependencies using `npm ci`.

There is no need to manually create the virtual environment or install the dependencies separately.

### 3. Optional GitHub configuration

GitSage can synchronize public repositories without a personal access token.

For authenticated requests, create a `.env` file in the project root using `.env.example` as a reference.

Configure the GitHub token:

```env
GITHUB_TOKEN=your_github_token
```

Do not commit your `.env` file or expose your token publicly.

### 4. Start the backend

Open a terminal in the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --app-dir backend
```

Backend:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### 5. Start the frontend

Open another terminal:

```powershell
cd frontend
npm.cmd run dev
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

Run the test suite from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -v
```

**Latest verified result: 32 passed, 0 failed.**

The frontend production build can be verified using:

```powershell
cd frontend
npm.cmd run build
```

## Dataset and Licensing

The project uses the NLBSE 2024 Issue Report Classification dataset for model development.

The dataset's separate redistribution terms have not been conclusively established. Therefore, the repository does not redistribute the raw or processed dataset files.

Dataset attribution and licensing research are documented in:

`research/dataset/dataset_sources.md`

Please verify the original dataset terms before obtaining or redistributing dataset copies.

## Limitations

- Classification is limited to three categories: Bug, Feature, and Question.
- Model performance may vary across repositories and real-world issue distributions.
- Prediction confidence does not guarantee classification correctness.
- Prediction explanations are template-based rather than generated by a language model.
- Priority prediction and semantic duplicate detection are not currently implemented.
- GitHub synchronization requires an internet connection.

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