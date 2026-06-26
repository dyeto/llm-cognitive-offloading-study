# LLM Cognitive Offloading Study

This repository contains the code and analysis pipeline used in the study:

"Do Large Language Models Change How Developers Seek Help? A Trace-Based Study of Stack Overflow Behavior"

## Abstract
The rapid integration of large language models (LLMs), notably ChatGPT, is transforming how developers search for information and solve technical problems. While these systems provide powerful assistance, they may also encourage cognitive offloading, potentially affecting independent problem-solving processes. This study examines whether the emergence of LLM tools is linked to changes in troubleshooting traces in developer questions on Stack Overflow. Grounded in cognitive offloading, transactive memory theory, and the self-regulated learning (SRL) framework, we analyze help-seeking behavior before and after the widespread adoption of LLM tools. Using machine learning–assisted annotation, we develop and operationalize a Learning Trace Index (LTI) that aggregates behavioral learning traces embedded in troubleshooting narratives and captures the extent to which questions exhibit active problem-solving processes. Comparing questions from the pre-LLM period (2019–2021) and the post-LLM period (2023–2025) across developer experience levels, we find that although overall activity on Stack Overflow declines sharply after 2023, differences in troubleshooting traces remain modest. These findings provide an empirical perspective on cognitive offloading in developer communities and introduce a trace-based measure for studying learning behaviors in large-scale developer data.

## Main Files and Folders

- `src/so_lti/` - Core Python package for building Stack Overflow thread bundles, generating LTI prompts, running LLM annotations, and computing LTI scores.
- `notebooks/` - Jupyter notebooks used for exploration, annotation checks, LTI analysis, regression analysis, and figure/table generation.
- `outputs_batch/` - Batch-run artifacts for LLM annotation jobs.
- `images/` - Figures and plots used for analysis reporting, such as LTI distributions, dimension comparisons, and activity trends.
- `shared/` - Shared prompt templates and example prompts used across automated annotation workflows.


## Data Folders

- `data/annotated/` - Human or LLM-assisted LTI annotation CSV files for sampled Stack Overflow questions.
- `data/data-exp/` - Developer experience data, including monthly merged and pivoted experience summaries.
- `data/data-meta/` - Question metadata exports by month or period, used to build the study dataset.
- `data/data-starter/` - Raw starter exports for Stack Overflow questions, answers, comments, edits, and users.
- `data/sample_ids/` - Lists of sampled question IDs used for annotation and manual checks.
- `data/samples/` - Sampled question datasets grouped by annotation lot or manual review set.
- `data/tags/` - Selected and top Stack Overflow tags used to scope the analysis.
- `data/google_trends_llm.csv` - Google Trends data for LLM-related search terms.
- `data/split-dates.csv` - Date split definitions used to separate study periods.

## Output Folders

- `outputs/prompts/` - Generated prompt text files, one per sampled question.
- `outputs/lti/` - JSON annotation results and LTI dimension scores for individual questions.
- `outputs/samples/` - Generated sample outputs grouped by lot, manual review, or non-binary annotation runs.
- `outputs/exp/` - Final experiment tables, including experience distributions and LTI metrics.
- `outputs/annotation_progress.json` - Progress tracker for annotation runs.

## SEDE SQL Queries

- `sede-sql-querries/questions-meta.sql` - Monthly Stack Overflow question metadata export for selected programming tags.
- `sede-sql-querries/experience-analysis-data.sql` - Monthly question counts grouped by pre/post LLM era and asker reputation level.
- `sede-sql-querries/top30-tags.sql` - Query for top Stack Overflow tags and tag coverage checks for the selected study tags.
- `sede-sql-querries/base/questions.sql` - Full question text and metadata for sampled question IDs.
- `sede-sql-querries/base/answers.sql` - Answers for sampled questions, including accepted-answer flags.
- `sede-sql-querries/base/comments.sql` - Comments on sampled questions and answers, with asker-comment indicators.
- `sede-sql-querries/base/edits.sql` - Title/body edit history for sampled questions and answers, with asker-edit indicators.
- `sede-sql-querries/base/users.sql` - User reputation and creation dates for askers, answerers, commenters, and editors in sampled threads.
