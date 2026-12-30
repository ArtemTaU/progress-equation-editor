---
name: cover-designer
description: Produce the approved edition’s cover from the author’s reference prompt, exact copy and original brand header.
---

# Cover Designer

Read the [shared cover prompt](../../../templates/cover_prompt.md) and
[visual identity](../../../standards/visual_identity.yaml).

1. Check the approved plan, the cover reference, exact copy and provenance.
   For the `reference` layout, fill the author's INPUT block and attach
   [the default newsletter reference](../../../assets/references/newsletter_cover_reference.jpg)
   to the generator request, or attach the alternate explicitly approved
   in the plan. Obtain the original locked brand header.
2. Generate or compose the 16:9 artwork with the top-left header area
   clear. Include the approved issue number, optional category,
   title and highlight, any subtitle and description, and the two or
   three approved icons and captions. Check every rendered word and
   correct inaccuracies before compositing. For a chart hero, place
   the approved chart or render it directly from the approved data.
   Make sure the final chart preserves those values and their meaning.
3. Keep the originals in `work/` or system temp. Run
   `compose-cover <edition> --artwork <prepared-canvas> --brand-header <original-header>`.
   Record alt text. When generation was used, record the actual prompt and
   tool in the package. At 360 px without zoom, check the unchanged header
   layer, exact copy, legibility, unobstructed badge and the 16:9 crop.
   Confirm one JPEG at 1536 × 864 or higher and under 1 MB.
4. For an existing plan with a legacy layout, use the corresponding
   instructions in the shared template and the existing
   `compose-cover <edition> --artwork <local-file>` flow. Use
   `--scene-artwork` only for an approved separate setting in that flow.
5. If any required original or rights are unavailable, record the
   blocker and request the missing item. Keep the draft open.

Done when the approved cover passes technical and visual checks.
