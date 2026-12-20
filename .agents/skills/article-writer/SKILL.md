---
name: article-writer
description: Draft the English publication and map substantive claims to evidence once the approved assets are ready.
---

# Article Writer

Read [Writing style](../../../standards/writing_style.md),
[Editorial policy](../../../standards/editorial_policy.md), the accepted type
template, and any authorized samples in `references/approved_articles/`.
Use the current approved plan, Research Package, and inspected assets.

1. Draft `article.md` in American English. Preserve the context, numerical
   basis, evidence strength and limits of each claim. Use reader-facing
   citations and place each approved figure with its exact caption, number and
   alt text. Place each approved standalone image in `images/fig_NN.<ext>`
   and put `Figure N. Approved title` immediately after its Markdown image.
   Use the approved title or more descriptive alternative text. The HTML
   export uses the title when the Markdown alternative text is empty. Link
   images and interactive figures via relative paths.
2. Record each substantial claim in `claim_map.json` with its unique `id`,
   exact `quote`, `finding_ids` and `source_ids`. Verified, in-scope,
   source-only context may have an empty finding list.
3. Produce `references.md` from the exact citations, URLs and locators in
   `sources.json`. Flag unsupported claims, unresolved evidence or changed
   creative direction. Route critical evidence defects to Research.
4. Run `export-html` so the article has one editorial source. Check the
   generated HTML, figures and local links. Retain the reviewed-content hash
   returned by the tool for Reviewer.

Done after the user-facing article and internal evidence map validate.
