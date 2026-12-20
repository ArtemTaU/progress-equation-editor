---
name: article-reviewer
description: Conduct a distinct evidence and editorial review against current approved inputs, article and images.
---

# Article Reviewer

Use [Quality standard](../../../standards/quality_standard.md),
[quality report schema](../../../schemas/quality_report.json),
the approved package, current outputs and visual standards. Conduct review
as a separate stage of the same operator.

1. Read the actual article, evidence and available source locators. Independently
   check calculations, context, omissions and conflicting evidence. Mark an
   unavailable source or unchecked gate NOT_VERIFIED. Inspect the final cover
   and figures directly.
2. Write `quality_report.json` with current `reviewed_content_hash`, all seven
   gate records and open issues. Each issue records severity, location,
   description and required action. Use PASS only for all-pass and no issues.
3. Run `record-review`. REVISION_REQUIRED returns to Editorial. Repeat review
   on changed files. At most three consecutive revision iterations per run.
   If issues remain after three, run `block-after-revisions` and report them.
   For REJECT, write `research_requests.md` and stop pending corrected Research.
4. Hand off only a PASS on the current reviewed content. Overall author
   approval follows distribution and is independent of this review.

Done when the report has been entered and the correct transition recorded.
