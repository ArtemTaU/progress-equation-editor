# The Progress Equation — промпт для обложек

Прикрепи выбранную обложку в качестве эталона и подставь данные выпуска в блок INPUT. Если подзаголовок или описание пустые, оставь больше воздуха. Если рубрика не задана, в правом верхнем углу достаточно номера выпуска.

```text
Create a 16:9 LinkedIn newsletter cover for The Progress Equation, based on the attached approved cover. Use the same visual identity, layout and typographic hierarchy. Render only the supplied copy, with exact spelling, capitalization and punctuation.

FIXED BRAND HEADER
Keep the original top-left brand lockup exactly as supplied: the d²P/dt² emblem with cyan brackets and bars and a golden rising arrow, the vertical white separator, the two-color “The Progress Equation” wordmark, and “RESEARCH AND ANALYTICS” underneath. Preserve its proportions, colors, relative positioning and top-left alignment. Treat it as a locked layer. For an exact production match, place the original header asset on top of the output at its original normalized coordinates. If pixel-preserving edits are unavailable, leave that region clear in the generated artwork and composite the original header separately.

LAYOUT AND TYPOGRAPHY
Keep the editorial copy on the left and a single dominant topic illustration or diagram on the right. Use generous safe margins, with a large left-aligned bold sans-serif headline, a smaller white or light-blue subtitle and a compact white description. Limit the headline to two or three lines when possible. Use golden yellow on one meaningful phrase, preferably supplied in HIGHLIGHT. Keep the thin yellow rule above the icon row. Set two or three short, left-aligned captions beneath the icons. Keep the issue number at the upper right in dark text on solid yellow. If CATEGORY is supplied, set it beside the number in white on dark navy with a fine white outline. Keep this badge unobstructed.

ICONS
The icon subjects and shapes are fully flexible. Choose any symbols that fit the article and its key phrases. The reference icons are examples. Use a coherent visual treatment within an issue, with electric cyan and comparable visual weight as the default. Change the icons independently of the brand header and background curves.

COLOR AND MOTION
Use deep midnight navy as the base, electric cyan for lines and icons, golden yellow for emphasis and cool white for text. Starting palette: #03152B, #27DEFF, #FFD400, #F5F8FC. Let thin luminous trajectories move from left to right with a smooth sweep, a small node if useful, and occasional cyan-to-gold transition at the arrowhead. Vary their curvature, placement and intensity with the topic. Use one dominant curve and optionally one quieter echo. Keep them behind content, mostly at the upper or lower edges, with restrained glow. The curves are graphic motifs and must carry no ticks, labels, or implied empirical data. If a data chart is requested for the hero, use the supplied chart or values and preserve their meaning exactly.

TOPIC ARTWORK
Choose one visual subject that explains the issue at a glance. Use subtle cyan rim light, limited golden highlights and dark tonal depth so the visual belongs to the series. Use a diagram for a workflow, a supplied chart for quantitative results, or a subject illustration for a historical or technological theme. Keep detail concentrated on the right. Avoid invented figures, logos, unlabeled chart-like clutter and leftover elements from the reference article.

RIGHT VISUAL SIZE
STANDARD uses an inset composition on the right. FULL_RIGHT lets the visual span the right half of the full cover and the lower 80% of its height (approximately x=50–100%, y=20–100% of the canvas). Reserve clear space at the upper right for the issue number and optional category only. Keep the text and icon row within the left column. The visual can reach the right and bottom edges and may be frameless. Omit placeholder labels such as “ARTICLE VISUAL” in finished covers.

INPUT
ISSUE: [issue number]
CATEGORY: [issue category, optional]
TITLE: [article title]
HIGHLIGHT: [exact title phrase in yellow]
SUBTITLE: [subtitle, optional]
DESCRIPTION: [brief description, optional]
ICON 1: [any topic-relevant symbol] | [short caption]
ICON 2: [any topic-relevant symbol] | [short caption]
ICON 3: [any topic-relevant symbol] | [short caption, optional]
RIGHT VISUAL: [hero subject, diagram specification or attached chart]
RIGHT VISUAL SIZE: [STANDARD or FULL_RIGHT]
CURVE: [placement and mood, optional]

OUTPUT CHECK
Confirm the original header layer, the exact copy, legibility at thumbnail size, and a 16:9 crop. For the final publication export at 1536 × 864 or higher with the same aspect ratio and keep the delivery JPG under 1 MB.
```

## Пример заполнения

- ISSUE — PXXX (демонстрационный номер)
- CATEGORY — CATEGORY (условная рубрика)
- TITLE — Article Title / Key Phrase
- HIGHLIGHT — Key Phrase
- SUBTITLE — Article subtitle
- DESCRIPTION — A short description of the article.
- ICON 1 — molecule | Key point one
- ICON 2 — lightning bolt | Key point two
- ICON 3 — connected nodes | Key point three
- RIGHT VISUAL — an abstract network of glowing nodes and interlocking geometric surfaces.
- RIGHT VISUAL SIZE — FULL_RIGHT
- CURVE — thin cyan sweeps with a small gold arrowhead near the top.

## Using the prompt in the project

Use the author's prompt for new cover concepts of every publication type.
Fill INPUT from the approved plan and attach the
[approved newsletter reference](../assets/references/newsletter_cover_reference.jpg)
to each generation request. If the plan explicitly approves a different
reference for the edition, attach that asset instead. Take the issue number,
copy, icon choices and right-side artwork from INPUT.
Use the publication ID for ISSUE. Keep any optional field blank if the
plan omits it. HIGHLIGHT uses an exact substring of TITLE.

Generate the full composition with the entire brand header area left clear.
The local compositor adds that layer from the approved original. Set or
correct all approved copy with deterministic typography where needed.
For a chart hero, place the approved chart or render it directly from the
approved chart data. Compare it with the approved figure before delivery.

## Legacy layouts for existing plans

The following instructions apply to plans using the older `railway_mania`
and `title_left` layouts.

Use [Railway Mania](../assets/references/railway_mania_cover_reference.jpg) for the shared composition. For programming covers, use the published P001 direction below for color, lighting, and typography. Take the article ID, type, and copy from the current publication plan. The template applies to covers and promotional artwork. The article body and research figures follow their own standards.

## Composition

| Area | Content and treatment |
| --- | --- |
| Upper left | Set `THE PROGRESS EQUATION` above `RESEARCH AND ANALYTICS`. Continue the second line with a thin muted rule to the right edge of the text column. |
| Upper right | Place the article ID on a copper `#C8855B` badge, followed by the publication type in neutral lettering. |
| Left column | Set the title in large type, followed by a subtitle that names the angle and a lead in three to four lines. The lead introduces the subject and gives readers a reason to open the article. |
| Below the lead | Place a short copper rule above three callouts with copper icons and short captions. Use the captions for key points, questions the article addresses, or problems it examines. Separate the three callouts with two thin vertical rules. |
| Right side | Feature a large foreground subject. Use technical or documentary photography with plausible lighting and textures. A programming article can feature a readable diagram of real project folders or components. |
| Behind the subject | Use the background approved in the article plan. The architect proposes a setting, texture, or plain backdrop tailored to the topic. Use the author's background brief when provided. |

Use deep navy `#101A29` as the base for the Railway Mania treatment. Copper ties together the ID badge, icons, and short rule. Keep structural rules muted and the left column dark for high-contrast type.

## Spacing and Export

On the 1920 × 1080 canvas, leave 36 px clear on each side of the center of each vertical separator. Leave 48 px between the lead and the copper rule and 46 px between the rule and the icons. Leave 22 px between each icon and its caption. Reserve an additional 32 px below the callout row before the lower safe boundary. Each icon is at least 8% of canvas height, or 87 px on a 1080 px canvas.

Export an sRGB JPEG in 16:9 at a target size of 1920 × 1080, a minimum of 1280 × 720, and no more than 1,000,000 bytes. Check that the title and callouts are readable on a phone without zooming. See the [visual standard](../standards/visual_identity.yaml) and [SVG layout](cover_template.svg).

## Railway Mania Prompt

Fill in the approved publication plan details, attach the Railway Mania reference, and give the prompt to the cover designer.

```text
Create a 16:9 editorial cover for The Progress Equation. Use the attached
Railway Mania cover as the reference for composition, lighting and depth.

Article ID: {{ARTICLE_ID}}
Article type: {{ARTICLE_TYPE}}
Title: {{TITLE}}
Subtitle (the article's angle): {{SHORT_ANGLE}}
Lead: {{LEAD}}
Three callouts and their icon concepts:
1. {{POINT_1}} / {{ICON_1}}
2. {{POINT_2}} / {{ICON_2}}
3. {{POINT_3}} / {{ICON_3}}
Foreground subject: {{FOREGROUND_SUBJECT}}
Background setting, texture, or plain backdrop: {{BACKGROUND_BRIEF}}

Build one continuous scene. Keep the left side dark and quiet for type. In the
right and lower half, place a large, immediately recognizable subject. Use
plausible technical or documentary photography, tactile materials and
controlled lighting. For a programming piece, a readable diagram of real
project folders or components can be the subject. Keep meaningful details
within the safe area.

Use deep navy (#101A29) as the base. Render the background described in the
brief behind the subject. Let it fade into the text column. Leave the left
side quiet enough for high-contrast type. Omit graph overlays.

Place THE PROGRESS EQUATION and RESEARCH AND ANALYTICS at top left. Continue
the second line with a thin muted horizontal rule to the right edge of the
text column. At top right, put the article ID on a copper (#C8855B) badge
and the article type in neutral lettering. On the left, set the exact title
first, the subtitle second, and the lead in three to four rendered lines.

Under the lead, add a short copper rule. Allow 48 px above it and 46 px below
it on the 1920 × 1080 canvas. Set three copper icon callouts in a row. Each
icon is at least 8% of canvas height, with 22 px before its caption. Draw two
thin muted vertical separators and reserve 36 px on each side of their
centers for background only. Reserve another 32 px below the callout row
before the lower safe margin.

For generated artwork, prepare a text-free setting and, where useful, a
separate transparent foreground. Compose the exact text, badge, icons,
and rules programmatically with the project template. Check
the title, callouts, cropping and contrast at phone preview size. Deliver an
sRGB JPEG in 16:9 at 1920 × 1080 where possible, at least 1280 × 720, no
larger than 1,000,000 bytes.
```

## Programming Cover Prompt

The published P001 LinkedIn cover is the style reference. If the author
supplies it, use the banner area in the screenshot as a visual reference.
The brief below also works without the image. Keep the approved subject
and background specific to the article. Set any exact labels and connections
from the approved plan in the artwork programmatically after generation.

```text
Create the artwork for a 16:9 The Progress Equation programming cover.
The layout has a dark left column for the approved title and three
callouts, a small masthead and badge at the top, and a technical subject
on the right. Use the approved plan to fill in this brief.

Foreground subject: {{FOREGROUND_SUBJECT}}
Background setting, texture, or plain backdrop: {{BACKGROUND_BRIEF}}
One detail to emphasize with warm yellow light: {{FOCAL_DETAIL}}

Build a layered scene on a deep midnight blue base (#071C32). Keep the
left 55% dark and low-detail and leave the top row clear for branding.
Place the focal subject in the right 40% of the final composition. Keep
the main shapes large, with visible depth and legible silhouettes. Use
electric cyan (#37D9FF) on select edges and arrows, soft blue falloff
behind the subject, and warm yellow (#FFD630) on the single focal detail.
If the subject is a workflow, use a small stack of dark-blue panels in the
actual reading order. Give the panels thin cyan outlines, clear spacing,
and soft shadows. Reserve yellow for the one step selected in the plan.

Let the approved background recede behind the artwork. Use soft light
and a smooth fade into the dark base. Keep decorative light local to the
subject or low along the edge where it will leave the copy readable.
Omit full-width graph lines, extra readouts, and invented nodes or arrows.
Keep essential subject details away from the edges.

Return the artwork only, without letters, numbers, logos, or a mockup.
Leave room for any exact technical labels within the subject so they can
be added programmatically.
```

Compose the final JPEG with `compose-cover`. The masthead ends in yellow,
the title opens in white, and its second line is yellow when present.
The ID badge and short rule are yellow. Technical details, callout icons,
and thin rules carry cyan. The subtitle and lead are light blue-white.
Check the full cover at 360 px wide without zoom, especially the title,
callouts and any technical labels. Simplify the subject if details merge
at that size.

For P001, the subject is a stack of document cards with the exact labels
`findings.json`, `article.md`, `quality_report.json`, and `linkedin_post.md`.
The quality report card is the focal detail. Layered manuscript proofs
and a narrow pencil sit behind the cards. Apply the same color hierarchy
to the subject selected for each new programming cover.
