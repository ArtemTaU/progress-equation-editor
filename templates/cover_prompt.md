# The Progress Equation Cover Template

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
