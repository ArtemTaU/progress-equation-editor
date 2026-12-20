# Cover Design v1.6 · Copper Accents, a Decorative Trace, and Dividers

Proposed on 2026-12-19. The author requested the final cover template and
prompt be added to the project and recorded.

> Gather everything we discussed for the final version, describe the template,
> write a prompt for it, add it to the project, and record the changes.

Original author direction:

> Собери все, что мы обсудили при подготовке финального варианта и сделай описание шаблона и подходящий промпт для него, добавь его в проект и зафиксируй изменения

A hand-drawn turquoise `#2DD4BF` trace adds depth behind the subject.
It has no data, axes, numbers, legend, or source line. The copper
`#C8855B` sampled from the Railway Mania ID badge is used for the article
ID, the three icons, and the short rule. The publication type uses a
neutral color.

A thin horizontal rule extends RESEARCH AND ANALYTICS to the right edge
of the text column. Two thin vertical rules separate the three callouts.
On the 1920 × 1080 canvas, leave 36 px clear on each side of the center of
each vertical rule. Leave 48 px above and 46 px below the copper rule.
Leave room between each icon and its caption and reserve clear space
below the full row before the lower safe boundary.

## Protected Files

- `standards/visual_identity.yaml` describes the decorative layer, palette,
  dividers, and clear spaces for v1.6.
- `standards/CHANGELOG.md` records visual identity v1.6.
- `templates/cover_prompt.md` describes the layout, spacing, export, and
  reusable prompt.
- `templates/cover_template.svg` defines the decorative trace, copper
  accents, and dividers.
- `.agents/skills/cover-designer/SKILL.md` explains how to compose a cover.

## Supporting Files

- `src/progress_equation_editor/covers/compose.py` draws the decorative
  trace, dividers, and spacing relative to the rendered text. The new
  template rejects data charts as cover inputs.
- `README.md` points operators to the cover instructions.
- `tests/test_demo.py` checks the copper badge, decorative trace, and
  composition with an approved background image.

## Impact

The change applies to covers and previews. The article body and its
research figures follow their own standards. Affected drafts follow the
existing reapproval process. Approved publication versions are protected
by the existing policy.

The [original implementation diff](2026-12-19-cover-decorative-trace.patch)
is preserved as a historical record. The author's subsequent project-wide
American English direction applies to the cover template documentation.
The translation changes the description and headings in
`templates/cover_prompt.md` and preserves the approved design and prompt.
Compare against commit `9a76a0d` for the translation diff.
