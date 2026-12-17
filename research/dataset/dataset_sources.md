\# GitSage Dataset Research



Research date: 15 December 2026



\## Candidate 1: NLBSE 2023



Repository:

https://github.com/nlbse2023/issue-report-classification



Dataset size:

Approximately 1.4 million issue reports.



Classes:

\- bug

\- feature

\- question

\- documentation



Split:

90% training / 10% testing.



Known concern:

Repository code is AGPL-3.0.

Separate dataset licensing requires verification.



Status: Under review.



\## Candidate 2: NLBSE 2024



Repository:

https://github.com/nlbse2024/issue-report-classification



Dataset size:

3,000 issue reports.



Classes:

\- bug

\- feature

\- question



Repositories:

Five open-source projects.



Split:

50% training / 50% testing.



Known concern:

Repository LICENSE file is empty.



Status: Under review.



\## Candidate 3: GitHub REST API



Source:

https://docs.github.com/en/rest/issues



Purpose:

Collect additional real-world issue data.



Status: Available through GitSage integration.



\## Dataset selection criteria



1\. Clear licensing and attribution.

2\. Reliable labels.

3\. Sufficient examples per class.

4\. Reproducible train/test separation.

5\. No duplicate records across splits.

6\. Suitable for issue classification.



\## Licensing Review — 15 December 2026



\### NLBSE 2023

\- Repository archived.

\- Code repository identifies AGPL-3.0.

\- Separate dataset licence not clearly established.

\- Decision: Pending clarification.



\### NLBSE 2024

\- Repository archived.

\- Separate dataset licence not clearly established.

\- Decision: Pending clarification.



\### Data usage policy

\- Preserve original dataset files unchanged.

\- Record source and attribution.

\- Do not redistribute datasets without confirming permissions.

\- Keep externally sourced evaluation data separate from training data.



\## Current Dataset Strategy



\- Primary research candidate: NLBSE 2023.

\- Secondary research candidate: NLBSE 2024.

\- Additional collection candidate: GitHub REST API.

\- Final selection: Pending dataset inspection and licensing review.

