---
name: write-replication-journal-github
description: Turn calculated replication folders into formal journal-style replication papers, trace and verify source results, validate citation quality, and prepare compiled PDFs for publication to BoBryceAi/Replication-paper.
---

# Replication Paper Skill

Use this skill when expanding a calculated replication folder into a formal paper for [BoBryceAi/Replication-paper](https://github.com/BoBryceAi/Replication-paper).

## Core Rule

The paper is not a workflow memo. It must read like a formal journal article while remaining fully traceable to the current local executable datasets.

## Required Sequence

1. Read the source paper first.
2. Reconstruct the source paper's actual methodology before writing the local paper: theory, estimand, sample logic, variable definitions, estimator, identifying comparison, decision points, and reported results.
3. Register the source results to be checked before estimating. Identify the data, author code, and software each target requires.
4. Check which inputs and code are executable in the workspace. Choose the approach for each target and record any access barriers or departures from the source design.
5. Run or verify the baseline calculations. Compare them with the registered targets, record the scope checked, and have an independent reviewer challenge unresolved differences.
6. Use the writing stack deliberately:
   - `dgm-method-design` for source-to-data mapping and explicit decision tracking
   - `dgm-research-positioning` for the paper's bounded contribution claim
   - `citation-management` and `literature-review` for reference verification and denser literature support
   - `peer-review` for an internal prepublication review of the link between the baseline evidence and the manuscript's claims, as well as structure and readability
7. Write the paper only after the source logic and local evidence mapping are both explicit.
8. Compile, validate, and publish the PDF.

## Data Rules

- Use the executable datasets already available in the local workspace, including author-supplied inputs when available. Use additional data sources when the user authorizes them.
- Do not claim access to unreconstructed raw pipelines when they are not locally available.
- Do not invent variables, coefficients, robustness checks, citations, or measurement steps.
- Separate direct source facts from local replication decisions.
- Keep the main text focused on data lineage and empirical meaning rather than dumping file paths.
- In the paper body, explicitly name the local dataset families used in the replication, for example DISCERN-linked panels, PatentView-style patent files, rolling citation-link networks, CRSP or Compustat-linked controls, or other verified processed sources already present in the workspace.

## Baseline Reproduction Checks

This procedure adapts the reproduction, sensitivity, improvement, and extension checks in §§2.3–2.5 of the Schwartz, Andrews, and Shapiro working paper. Their public release page lists the original workflow as in preparation. [NBER Working Paper 35782](https://www.nber.org/papers/w35782) [MetaEconomics release page](https://github.com/MetaEconomics/AIDataEditorWorkflowPublic)

- An **author-package rerun** uses the author's code and inputs for the target. Record the package version, runtime, and any changes needed to execute it. An **equivalent reimplementation** uses independently implemented code with the same inputs, sample, outcome, and specification. A **local reconstruction** uses a substitute dataset or materially changes the sample, outcome, or specification. Its results support a comparison within that design's scope.
- Keep a target ledger in the paper's local `results/` directory and summarize it in the appendix or replication notes. Give each target a stable ID. Record the source version, page and table/panel/column/row or other locator, exact printed value and units, sample and estimand, applicable fixed effects and clustering, approach, input and code versions, and run evidence such as the command, log, and output. Record the available full-precision estimates, standard errors, and sample counts alongside the source values.
- Record whether each comparable target matches at reported precision, is compatible with rounding, differs, is blocked, or was not attempted. For values that differ after rounding to reported precision, a difference of at most one unit of the last printed digit on the same scale can be marked rounding-compatible. Use the reported bound when the paper prints an inequality. Explain each blocked or unattempted check, distinguishing declared access restrictions from unexpectedly missing data, code, or software. Report how many distinct targets were registered and verified by each approach. When a local reconstruction accompanies a blocked author-package rerun, record both outcomes against the same target ID. Agreement in direction or significance can inform interpretation of a local reconstruction.
- For a discrepancy, ask an independent reviewer to try to explain it before treating it as a numerical mismatch. Check the paper version, target location, value scale and precision, sample exclusions, variable construction, estimator, fixed effects, and clustering as relevant. Use the original runtime for a follow-up when it is available. Record the review evidence and result. A conflict between prose, tables, and code can be recorded as a documentation discrepancy while the numerical result remains unverified.
- Add sensitivity checks, performance improvements, or extensions after establishing the applicable baseline. Where the design supports independent units and an influence approximation is available, use it to rank the five most influential observations or clusters, then refit after removing each unit individually. Compare equivalent implementations on the same hardware with the same algorithm and comparable numerical precision. Validate a changed algorithm against a high-precision or tractable reference. Document any additional assumptions needed for an extension.

### Check the target ledger

Use [the synthetic CSV example](../../docs/target-ledger.example.csv) as a header and vocabulary reference. Give each published coefficient, standard error, sample count, or bound its own target ID. Repeat the source fields when the same target is recorded under another route. Use `exact` in `comparison` for counts and other quantities requiring equality. Use `printed_precision` for rounded estimates and reported bounds. Use the `evidence` field to locate the run or static material and its specification, runtime, and inputs. An `author_package` or `equivalent_reimplementation` rerun is eligible for a numeric match. A `local_reconstruction` contributes local results, and a `static_review` contributes document or code evidence. Keep project ledgers in their local results directories.

```text
python tools/check-targets.py docs/target-ledger.example.csv
```

The checker validates the ledger and summarizes coverage by route. It compares values marked `exact` by numeric equality and tests inequalities such as `<.001` directly. Other values are rounded to the printed decimal place using half-even ties, with rounding-compatible differences reported separately. Record failed access as `blocked` and give the cause in `reason`, such as `declared_data_gate`, `undeclared_data_gate`, `missing_code`, or `missing_software`. Use `not_attempted` and describe why the check was skipped. A mismatch requires `pending`, `confirmed`, or `unresolved` in `review_status` plus a review note or locator. A successful check means that the ledger is structurally valid and the recorded numbers were compared. The checker uses the supplied evidence references and numerical inputs as recorded.

## Paper Requirements

- The manuscript must be paper-like in structure:
  - Abstract
  - Introduction
  - Original study, theory, and replication boundary
  - Data, sample, and measures
  - Empirical strategy
  - Results
  - Comparison to the published study
  - Discussion
  - Conclusion
  - Appendices
- The total paper should usually be 30 to 40 pages.
- The main content before appendices should usually exceed 25 pages.
- The total manuscript should usually exceed 5,000 words.
- The body must include detailed writing, detailed derivation logic, detailed decision reasoning, and detailed data analysis based on the current local dataset.
- The paper's narrative, descriptive emphasis, figure choice, and section flow should follow the logic of the original article rather than forcing every paper into one repeated template.
- Include a detailed comparison section that sets the original paper and local replication side by side on methodology, measurement architecture, sample definition, estimator, focal effects, substantive interpretation, and final conclusion.

## Citation Standards

- Each paper must include more than 30 references.
- Different papers should not all have the same bibliography size; the literature set should vary by topic.
- Use topic-compatible, top-journal references rather than repeating one generic backbone unchanged across all papers.
- Maintain dense citation support in the prose, roughly one citation every 100 to 200 words when the text is making literature-backed claims.
- Use author-year in-text citation style.
- Use APA-like bibliography output with full author, year, title, journal, volume, issue, and pages.
- After compilation, verify the actual rendered bibliography count from the `.bbl` file rather than assuming the `.bib` file is enough.

## Number And Table Standards

- Format numbers according to type:
  - years as years
  - counts as integers with separators
  - identifiers without inappropriate separators
  - percentages as percentages
  - coefficients and test statistics with scale-sensitive decimals
  - very small values only when scientific notation is genuinely needed
- Do not use one decimal rule for every number type.
- Tables must fit on the page.
- Do not allow important columns to print off-page or half-render.
- Remove raw file paths from manuscript tables unless a path is essential for an appendix-level audit.

## Writing Standards

- The main text should read like a top-journal-style replication paper, not a checklist.
- Keep audit and file-manifest material in appendices or replication notes when it would clutter the narrative.
- Explain why each major local design choice was necessary.
- When the local design differs from the source paper, state the difference directly and interpret its implications.
- Do not pad page length with empty summary tables or repetitive filler.
- Use the stronger scientific-writing stack when drafting:
  - literature positioning should be explicit and conservative
  - citations should be checked rather than assumed
  - the manuscript should receive an internal peer-review-style pass before publishing
- The original-versus-replication comparison should read as analysis, not bookkeeping: explain what changes in data architecture do to the estimated effects and what that means for the original paper's conclusion.

## Validation Checklist

Before publishing, verify all of the following:

1. The manuscript compiles successfully to PDF.
2. The paper is based on actual local calculations from the current processed dataset stack.
3. The main text includes detailed empirical analysis, not just brief table statements.
4. The reference list exceeds 30 references.
5. The reference count has been checked from the compiled `.bbl`.
6. The bibliography style is author-year APA-like.
7. Table width and formatting are readable in the PDF.
8. Numeric formatting is type-aware.
9. The GitHub publish copy matches the latest compiled local PDF.
10. The paper explicitly names the local dataset families used in the replication body.
11. The original-versus-replication comparison covers methodology, effects, and conclusion in substantive prose.
12. The numerical claims trace to the target ledger. The appendix or replication notes report coverage, unresolved differences, and the independent review outcome.

## Publish Workflow

- Build manuscripts from the research workspace.
- Compile with `scripts/build_daily_replication_pdfs.ps1`.
- Refresh the public archive with `publish/Replication-paper/tools/publish-batch.ps1 -Date YYYY-MM-DD` so the PDFs, README, and site data feed stay in sync.
- Let `publish/Replication-paper/tools/update-site.ps1` regenerate the GitHub Pages metadata after any archive change.
- Update repository-facing documentation when the workflow standard changes.
- Inspect `git status` before commit.
- Commit only the intended publish artifacts.
- Push from `publish/Replication-paper`.

## Default Quality Bar For This Project

If the user says to "remember the process," assume the following standard:

- source paper first
- original methodology first
- exact decision-point mapping
- exact local data-object mapping
- exact local dataset-family naming in the paper body
- current executable dataset only
- detailed derivations in the paper
- detailed data analysis in the paper body
- over 30 references
- varying topic-specific reference counts across papers
- APA-like author-year citations
- detailed comparison to original methodology, results, and conclusion
- paper-style prose, not messy workflow notes
- validated PDF published to GitHub
- website homepage and library feed refreshed with the new batch
- GitHub-side skill and README kept aligned with the current workflow standard
