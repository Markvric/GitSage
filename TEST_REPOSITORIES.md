# GitSage — Repository Testing Guide

This document provides a collection of public GitHub repositories that can be used to test GitSage's GitHub synchronization and machine-learning-based issue classification.

## 1. How to Test a Repository

Follow these steps:

1. Run main.py then Launcher.py to Launch GitSage.
2. Navigate to the **Repositories** section.
3. Enter a GitHub repository in `owner/repository` format.
4. Click **Sync GitHub Issues**.
5. Wait for synchronization to complete.
6. Navigate to the Overview or AI Triage section.
7. Review the retrieved issues and their predicted categories.

No manual repository registration on GitHub is required.

## 2. Recommended Test Repositories

The following public repositories can be used for testing.

| No. | Repository | Project Domain |
|---|---|---|
| 1 | `pallets/flask` | Python Web Framework |
| 2 | `fastapi/fastapi` | Python Web Framework |
| 3 | `django/django` | Python Web Framework |
| 4 | `facebook/react` | Frontend Development |
| 5 | `microsoft/vscode` | Code Editor |
| 6 | `numpy/numpy` | Scientific Computing |
| 7 | `pytorch/pytorch` | Machine Learning |
| 8 | `tensorflow/tensorflow` | Machine Learning |
| 9 | `kubernetes/kubernetes` | Cloud Infrastructure |
| 10 | `godotengine/godot` | Game Development |
| 11 | `electron/electron` | Desktop Applications |

**Note:** These are suggested public repositories, not a list of independently verified classification results. Availability and API access can vary.

## 3. What GitSage Does During Synchronization

When a repository is synchronized, GitSage:

1. Connects to the GitHub REST API.
2. Retrieves repository issues.
3. Filters pull requests from the issue-processing workflow.
4. Stores relevant issue information in the local SQLite database.
5. Passes eligible issues to the trained machine-learning classifier.
6. Predicts one of three categories:
   - Bug
   - Feature
   - Question
7. Displays the results in the GitSage dashboard.

## 4. Understanding Synchronization Results

After synchronization, GitSage displays four important metrics:

| Metric | Description |
|---|---|
| Fetched | Number of items retrieved from GitHub |
| Created | Number of new issues stored locally |
| Updated | Number of existing issues updated |
| Predicted | Number of issues receiving new classification predictions |

**Important:** Fetched and processed counts may differ because GitHub's Issues API can return pull requests, which GitSage filters out.

## 5. Requirements and Limitations

- An active internet connection is required for GitHub synchronization.
- Public repositories can generally be accessed without authentication.
- A GitHub personal access token can increase the standard API rate limit.
- GitHub API rate limits and secondary restrictions may still apply.
- Classification predictions are machine-learning outputs and are not guaranteed to be correct.
- GitSage currently supports Bug, Feature, and Question classification.

## 6. Important

GitSage is not restricted to the repositories listed in this document.

Users can synchronize other accessible public GitHub repositories by entering their owner and repository name in the existing synchronization interface.

**The repository list is provided only as a testing reference.**