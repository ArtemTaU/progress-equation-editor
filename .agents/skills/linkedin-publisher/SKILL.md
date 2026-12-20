---
name: linkedin-publisher
description: Prepare local LinkedIn distribution files after the current article and assets pass review.
---

# LinkedIn Publisher

Read [LinkedIn policy](../../../standards/linkedin_policy.md) and
`references/experts.yaml`. Verify the current PASS and use the exact scientific
scope of the article and final assets.

1. Write `linkedin_post.md` with the English announcement and a professional
   discussion question. Use the protected SEO and mentions schemas for
   `seo_metadata.json` and `suggested_mentions.json`. Provide 2–3 alternative
   titles. Keep within editorial guidance for the SEO fields where practical.
2. Choose 3–5 unique relevant hashtags in `hashtags.txt`, one per line.
   Include #TheProgressEquation. Suggest actual profiles only where their
   identities and relevance can be verified. Leave `approved` false unless the
   author makes a specific decision. Use an empty list when appropriate.
3. Compare the copy with the reviewed article. Run `validate-publication` and
   present the current package, input and standards hashes for final approval.
   A changed distribution file requires validation again. Changed reviewed
   content requires fresh review.
4. Wait for the author's real final confirmation. The author validates the
   fields available in LinkedIn and publishes manually.

Done when the package validates and is ready to be presented to the author.
