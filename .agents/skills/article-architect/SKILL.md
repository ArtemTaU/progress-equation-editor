---
name: article-architect
description: Plan a The Progress Equation publication from a validated approved Research Package before the author approves production.
---

# Article Architect

Read [Editorial policy](../../../standards/editorial_policy.md),
[Research methodology](../../../standards/research_methodology.md), the
appropriate type template in `templates/` and the protected chart spec schema.
Use only the validated package and its linked evidence.

1. Run `validate-input` and import once. Check the current publication state.
2. Write `article_plan.md` using the type template. Map each substantive
   section and any evidence-bearing figure to findings. For historical cases account for all
   methodology blocks. Record the central question, audience, defensible thesis,
   cover concept, limitations, open questions and explained omissions. In
   the Cover concept, describe the foreground subject and propose a
   topic-specific background for approval. Use the author's background
   brief when provided. A setting, texture, or plain backdrop is valid.
   For a programming cover, use the P001 direction in the
   [shared prompt](../../../templates/cover_prompt.md). Specify the focal
   detail and any exact technical labels and connections in the Cover concept.
3. Write `chart_specs.json` in publication order using only approved local data.
   Use an empty array when the plan proposes no charts. List standalone images
   in an optional fenced `images` JSON array within the plan. Give each image
   a `number` and a `title`. Use distinct figure numbers across charts and
   images. Describe a cover with
   one fenced `cover` JSON block containing `layout`, `title`, `subtitle`,
   `description`, `callouts`, `alt_text`, `origin` and `attribution` when needed.
   Use `railway_mania` for L001 and propose an explicit composition for every
   other publication. The V1 compositor provides a `title_left` scaffold when
   the author approves that composition for the edition.
4. Send research gaps to Research in `research_requests.md` with finding ID,
   reason, required information and question. Stop on critical gaps.
5. Run `validate-plan` and present the plan, input and standards hashes.
   Wait for the author to record approval for those exact hashes.

Done when the current plan has actual author approval. A changed input
requires reimport and changes to the plan or standards require fresh approval.
