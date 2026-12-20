# Standalone Article Images

Proposed on 2026-12-20 against `f1a3e309eca324628e8339dd1ff5dc26116bbbfe`.

The current publication validator accepts the cover and output from approved chart specifications. The author requested a general article image that can contain a diagram or any other illustration. Its required editorial fields are the number and title.

## Proposed behavior

An optional `images` block in the approved article plan lists entries such as `{"number": 1, "title": "Editorial workflow"}`. The finished file goes in `images/fig_01.png`. Images can use PNG, JPEG, WebP, GIF, AVIF, or SVG. Charts and images share unique figure numbers. The article displays the numbered title immediately below the image. The HTML export uses that title as alternative text when the author leaves the Markdown alternative text empty.

The existing image checks apply, including the 1,000,000-byte limit. The package records the dimensions when available and labels the artwork `editorial`, meaning that it entered the workflow as a finished illustration. The image file is part of the reviewed content and final package. Replacing it invalidates a prior review. Existing editions without standalone images use the same plan and review hash inputs as before.

## Exact paths

| Path | Change |
| --- | --- |
| `.agents/skills/article-architect/SKILL.md` | Document the optional image declarations in the plan. |
| `.agents/skills/article-writer/SKILL.md` | Document image placement, titles, and alternative text. |
| `schemas/image_spec.json` | Add the number and title contract. |
| `schemas/publication_package.json` | Allow the `editorial` artifact origin. |
| `src/progress_equation_editor/pipeline.py` | Carry approved images through assets, export, review, and packaging. |
| `src/progress_equation_editor/validation/publication.py` | Validate plan declarations, files, captions, and inclusion in review and packaging. |
| `standards/editorial_policy.md` | Define standalone images and increment the policy version to 1.2. |
| `standards/CHANGELOG.md` | Record the new capability. |
| `README.md` | Show the plan and Markdown syntax. |
| `src/progress_equation_editor/export/markdown.py` | Read the caption next to the image and use the title when alternative text is empty. |
| `tests/test_editorial_images.py` | Test the full lifecycle, revision after replacement, numbering, captions, and the image limit. |

The first eight paths in the table are Author Protected. Existing draft approvals may require renewal when the changed standards take effect.

## Verification

All 70 tests passed in an isolated candidate with the repository's pinned Python 3.15.3. The two P001 diagrams and their existing numbered captions also passed candidate image validation and HTML rendering. Git confirmed that [the exact patch](2026-12-20-standalone-article-images.patch) applies to the current checkout.

## Author approval

On 2026-12-20, the author replied “Подтвержаю” in this conversation to the request to apply the linked patch. The patch was applied on `editorial/standalone-article-images`. All 70 tests passed again on that branch, and the two P001 diagrams passed the image validation and HTML rendering checks.
