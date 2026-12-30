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
   Fill INPUT in the [author's cover prompt](../../../templates/cover_prompt.md)
   for each new cover concept. Use the
   [default newsletter reference](../../../assets/references/newsletter_cover_reference.jpg)
   or identify an alternate reference for author approval. Identify the
   original brand header. Specify the exact highlight phrase, icon symbols
   and captions, optional category, right visual size and any curve brief.
   For a chart or diagram, identify the approved data or the exact labels
   and connections.
3. Write `chart_specs.json` in publication order using only approved local data.
   Use an empty array when the plan proposes no charts. List standalone images
   in an optional fenced `images` JSON array within the plan. Give each image
   a `number` and a `title`. Use distinct figure numbers across charts and
   images. Describe a cover with
   one fenced `cover` JSON block containing `layout`, `title`, `subtitle`,
   `description`, `callouts`, `alt_text`, `origin` and `attribution` when needed.
   Use `reference` for new cover concepts. Use empty strings for omitted
   subtitle and description and include two or three caption strings.
   Bind the header in `brand_header` with `credit`, `sha256`, and the
   reference's normalized `x`, `y`, and `width` measured from the
   canvas top left. The height follows the original aspect ratio. Keep
   the existing layout for previously approved cover concepts.
4. Send research gaps to Research in `research_requests.md` with finding ID,
   reason, required information and question. Stop on critical gaps.
5. Run `validate-plan` and present the plan, input and standards hashes.
   Wait for the author to record approval for those exact hashes.

Done when the current plan has actual author approval. A changed input
requires reimport and changes to the plan or standards require fresh approval.
