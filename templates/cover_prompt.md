# The Progress Equation Cover Template

Use [Railway Mania](../assets/references/railway_mania_cover_reference.jpg) as the visual reference for every publication type. Carry over the composition, contrast, and lighting. Take the article ID, type, and copy from the current publication plan. The template applies to covers and promotional artwork. The article body and research figures follow their own standards.

## Composition

| Area | Content and treatment |
| --- | --- |
| Upper left | Set `THE PROGRESS EQUATION` above `RESEARCH AND ANALYTICS`. Continue the second line with a thin muted rule to the right edge of the text column. |
| Upper right | Place the article ID on a copper `#C8855B` badge, followed by the publication type in neutral lettering. |
| Left column | Set the title in large type, followed by a subtitle that names the angle and a lead in three to four lines. The lead introduces the subject and gives readers a reason to open the article. |
| Below the lead | Place a short copper rule above three callouts with copper icons and short captions. Use the captions for key points, questions the article addresses, or problems it examines. Separate the three callouts with two thin vertical rules. |
| Right side | Feature a large foreground subject. Use technical or documentary photography with plausible lighting and textures. A programming article can feature a readable diagram of real project folders or components. |
| Behind the subject | Use the background approved in the article plan. The architect proposes a setting, texture, or plain backdrop tailored to the topic. Use the author's background brief when provided. |

Use deep navy `#101A29` as the base. Copper ties together the ID badge, icons, and short rule. Keep structural rules muted and the left column dark for high-contrast type.

## Spacing and Export

On the 1920 × 1080 canvas, leave 36 px clear on each side of the center of each vertical separator. Leave 48 px between the lead and the copper rule and 46 px between the rule and the icons. Leave 22 px between each icon and its caption. Reserve an additional 32 px below the callout row before the lower safe boundary. Each icon is at least 8% of canvas height, or 87 px on a 1080 px canvas.

Export an sRGB JPEG in 16:9 at a target size of 1920 × 1080, a minimum of 1280 × 720, and no more than 1,000,000 bytes. Check that the title and callouts are readable on a phone without zooming. See the [visual standard](../standards/visual_identity.yaml) and [SVG layout](cover_template.svg).

## Reusable Prompt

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
