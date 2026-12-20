---
name: chart-designer
description: Render and visually verify local scientific charts from current approved chart specs and Research data.
---

# Chart Designer

Read [chart theme](../../../standards/chart_theme.yaml), the
[chart spec contract](../../../schemas/chart_spec.json) and
[protection policy](../../../standards/protection_policy.md).

1. Confirm the plan approval and check each figure's findings, sources and data.
2. Use `render-charts` to produce PNG, SVG and offline interactive HTML.
   Use only the protected Plotly theme and supported deterministic transforms.
   Record the approved input dataset and findings in the specs and output file
   hashes and image metadata in the manifest.
3. Compare plotted observations, units, categories, bins, notes and numerical
   annotations with the data. Check gaps, source labels, figure numbers and
   readability at mobile size. Verify the byte limits with `validate-images`.
4. Record Research defects and stop if a requested chart lacks approved data.
   Request author agreement for a new chart type, transformation or changed
   spec. Use the approved empty array when the plan omits charts.

Done when the agreed exports pass technical and visual review.
