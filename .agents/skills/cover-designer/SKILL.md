---
name: cover-designer
description: Compose the current approved edition's scientific editorial cover from local artwork with programmatic typography.
---

# Cover Designer

Read [visual identity](../../../standards/visual_identity.yaml), the
[cover template](../../../templates/cover_template.svg) and the approved
Railway Mania composition in `assets/references/`. Other editions require
their own author-approved composition in the plan. Use the published P001
direction from the shared prompt for programming covers.

1. Check the approved plan, exact cover copy and artwork provenance. L001 uses
   the accepted composition, L001 and Literature Review. Use the
   [shared prompt](../../../templates/cover_prompt.md) for all cover types.
2. Obtain authorized local artwork. If generating, use the background brief
   from the approved Cover concept in the artwork prompt. Request text-free
   artwork and omit logos, invented numbers, and graph overlays. For
   programming covers, add any approved technical labels programmatically
   to the artwork and keep cyan lighting and the yellow focal detail in the
   brief. Apply the same direction to programmatically drawn artwork.
   Save the actual prompt and tool in the package when generation was used.
   Otherwise retain rights, origin and attribution in the manifest as
   appropriate.
3. Keep the original in `work/` or system temp. Run
   `compose-cover <edition> --artwork <local-file>`. For layered artwork,
   supply the approved setting with `--scene-artwork`. Place it behind the
   subject. The compositor applies the programming palette to the final
   typography, badge and icons. Record alt text. At 360 px without zoom,
   inspect title, technical labels, callouts, cropping and contrast. Check
   the header rule, the clear space on each side of both callout separators
   and around the short rule and icon row. Confirm one final cover and the
   byte limit.
4. If artwork or rights are unavailable, record the blocker and request the
   missing original or permission. Keep the draft open.

Done when the approved cover passes technical and visual checks.
