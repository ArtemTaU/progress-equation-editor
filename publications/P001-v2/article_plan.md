# Article Plan

- **ID and title** — P001 · An Editorial AI Agent for Evidence-Based Publishing
- **Type** — Programming
- **Central question** — How can an editorial service turn approved findings into a clear, verifiable article and a package for manual publication?
- **Audience** — Editors, researchers, and software teams who regularly publish evidence-based articles.
- **Thesis** — A repeatable workflow can carry approved evidence through planning, formatting, review, and distribution. The same source files feed several outputs, and the review applies to the specific version of the article and its visuals. (F01–F05, F07–F10)

## Sections and evidence

| Template section | Treatment in the article | Findings |
| --- | --- | --- |
| Problem statement | The opening asks what editorial work remains after the evidence is ready. The author explains why the editorial AI agent was the first development priority. | F01, F02, F07, F09 and the author's brief |
| Technical approach | “Plan the story before making the assets” explains how findings and sources inform the brief and how the author approves it. Development work supplies the evidence in this programming example. | F01, F02, F11, F12 |
| Implementation | “Create once and export to several formats” describes the editable Markdown, HTML, chart exports, standalone images, and cover. | F03–F06 |
| Validation and performance | “Verify the claims and fix problems where they start” describes fact-checking and revision routing. The development tests serve as supporting evidence for the review. | F07, F08, F11, F12 |
| Practical applications | “Prepare the launch from the reviewed article” describes the finished files, LinkedIn materials, package validation, and manual publication. | F03–F06, F09, F10 |
| Limitations | The benchmark illustration is hypothetical and scoped to one workload. Time saved in real publication work remains an open question. | F07, F11, F12 |
| References | Keep the source blocks below their corresponding paragraphs. Build the production bibliography and claim map from the approved Research findings and pinned GitHub sources. | F01–F12 |

The article body follows the English draft in `work/P001-preliminary/article.md`. The writer adapts the image paths and evidence files to the production package. On 2026-12-21 the author selected the current title and approved the opening motivation. The goal of building the agent first was to publish faster while maintaining factual accuracy, editorial quality, and a consistent visual style.

## Figures and purpose

- **Figure 1** — The existing `workflow.png` provides a high-level view of the stages and the two review branches. Use it as `images/fig_01.png`. Keep its approved image, caption, and descriptive alternative text. (F01, F02, F07–F10)
- **Figure 2** — The existing `publication-package.png` gives an overview of the article formats, visuals, and LinkedIn materials. Use it as `images/fig_02.png`. Keep its approved image, caption, and descriptive alternative text. (F03–F06, F09, F10)

The plan uses two standalone diagrams. The article explains what chart exports the software supports and uses a hypothetical calculation. There is no quantitative dataset in the approved package to plot.

```images
[
  {"number": 1, "title": "The editorial workflow from approved research to manual publication."},
  {"number": 2, "title": "The article, visuals, and launch materials prepared for the author."}
]
```

## Cover concept

Use the `title_left` composition. The right-hand foreground is an original programmatic illustration of four connected document cards labeled `findings.json`, `article.md`, `quality_report.json`, and `linkedin_post.md`. These files represent research, writing, review, and distribution. Behind the cards, show a dark navy editorial desk seen from above, with layered manuscript proofs, faint horizontal text marks, restrained copper proofreading marks, and a pencil along the right edge. Use soft shadows to separate the papers from the desk. Keep the background low-contrast behind the card labels and let it darken toward the plain navy title column. The background and foreground are drawn together as one artwork. The existing project compositor adds the wordmark, P001 badge, and three callout icons. (F01, F03, F07, F09)

```cover
{
  "layout": "title_left",
  "title": "An Editorial AI Agent for\nEvidence-Based Publishing",
  "subtitle": "A practical editorial workflow",
  "description": "Publishing regularly takes time well beyond writing.\nThe agent handles routine editorial work\nso authors can spend more time on research\nand less time writing and formatting articles.",
  "callouts": ["Plan with evidence", "Review text and visuals", "Prepare for publication"],
  "alt_text": "Four connected document cards represent research findings, the draft article, the quality report, and the LinkedIn announcement against a dark desk with marked-up manuscript pages.",
  "origin": "programmatic",
  "attribution": "Original programmatic illustration of the documented editorial workflow."
}
```

## Limitations and open questions

The integration tests establish behavior under controlled, synthetic conditions. A timed series of real editions would be needed to estimate time saved or the frequency of late corrections. The 40% calculation illustrates scope and denominator using a hypothetical workload. (F07, F11, F12)

## Research gaps

The approved package covers the implementation and test claims in scope. Real-world time savings remain an open evaluation question.
