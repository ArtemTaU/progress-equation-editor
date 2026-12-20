# Cover Backgrounds by Article Plan

Proposed on 2026-12-20 at the author's request. Visual identity v1.7
removes the shared turquoise trace. The Article Architect proposes a
topic-specific background in the existing Cover concept section. When
the author provides a brief, it is used in the plan. The Cover Designer
uses the approved background in the artwork prompt. A setting, texture,
or plain backdrop is valid.

The author requested:

> I don't like the turquoise curve in the background on the right. Let's
> keep the background flexible so I can describe what I want in the prompt,
> or better yet have the agent propose it in the plan. Remove the turquoise
> line from the project and add this to the requirements.

Original author direction:

> Мне не нравится бирюзовая кривая на фоне у изображения справа, давай формирование фона оставим гибким, чтобы можно было написать в промпт что именно я хочу видеть на фоне или даже лучше ятлбы он сам предложил в плане, а бирюзовую линию уберем из пропкта, добавь это в требования

## Paths

- `standards/visual_identity.yaml` and `standards/CHANGELOG.md` define and record v1.7.
- `templates/cover_prompt.md` adds a background brief separate from the subject.
- `templates/cover_template.svg` removes the shared visual overlay.
- `.agents/skills/article-architect/SKILL.md` and
  `.agents/skills/cover-designer/SKILL.md` connect the plan to the artwork prompt.
- `src/progress_equation_editor/covers/compose.py` removes the automatic
  overlay and retains separate approved scene compositing.
- `tests/test_demo.py` verifies that the approved scene is rendered without
  the former overlay.

## Impact

New drafts follow the existing approval process for cover concepts. This
uses the existing Cover concept section and scene artwork input. Research
figures, publication schemas, and approved editions retain their current
behavior. The historical Railway Mania image remains a composition reference.

[Exact implementation diff](2026-12-20-flexible-cover-background.patch).
