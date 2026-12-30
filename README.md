# The Progress Equation

A local editorial workspace for approved Research Packages. One Codex operator
uses six explicit skills, local renderers and a file-based state machine.

Use American English in project files, including documentation, templates,
prompts, code comments, tests, and editorial materials. Preserve verbatim source
quotations and approval records in their original language.

```mermaid
flowchart TD
    R[Approved Research Package] --> I[Validate and import]
    I --> P[Article Architect]
    P --> A{Author approves plan}
    A --> C[Chart Designer]
    A --> O[Cover Designer]
    C --> W[Article Writer]
    O --> W
    W --> V[Article Reviewer]
    V -->|Revision| W
    V -->|Research defect| Q[Return request to Research]
    V -->|PASS| L[LinkedIn Publisher]
    L --> F{Author approves validated package}
    F --> E[Approved edition for manual publication]
```

## Setup

Use the repository's pinned Python 3.15.3 and `uv`. Kaleido requires a local
Chrome or Chromium installation. Set `BROWSER_PATH` when the browser is outside
normal discovery paths. Install Inter or DejaVu Sans through the OS. For Pillow
the optional `PROGRESS_EDITOR_FONT_DIR` can point at a directory with regular
and bold font files. Commands leave platform and network actions to the operator.

```bash
uv sync --locked
uv run pytest -q
```

## Working with a Research Package

Have Research place its approved files in `input/<ID>/`: `manifest.yaml`,
`findings.json`, `sources.json` and optional approved CSV or Parquet in
`data/`. Mount `input/` read-only for Editorial. Keep the approved source
files there while working. Required fields and link rules live in the protected
[`research_package.json`](schemas/research_package.json).

```bash
uv run progress-editor validate-input input/L001
uv run progress-editor init-publication input/L001
uv run progress-editor status L001
uv run progress-editor validate-plan L001
uv run progress-editor render-charts L001
uv run progress-editor compose-cover L001 --artwork work/railway_artwork.jpg
uv run progress-editor export-html L001
uv run progress-editor validate-images
uv run progress-editor validate-publication L001
```

Start with [AGENTS.md](AGENTS.md). Call each skill in the diagram explicitly in
order. Use the template for the publication type. The Architect writes the plan,
including its structured cover copy, and chart specs. `validate-plan` records
the hash. Give the author the plan hash, input hash and standards hash for the
first independent approval. The author records a real approval in the manifest
using fields in [the protected policy](standards/protection_policy.md).
Use supplied local artwork or approved generation, then visually inspect the
composited cover and every chart. Follow the
[cover layout and reusable prompt](templates/cover_prompt.md) for all
publication types.
For a `reference` cover, provide a prepared canvas with a clear header
area and the original header asset. Record its `credit`, `sha256`, and
normalized `x`, `y`, and `width` in the plan's `brand_header` block.
Run `compose-cover <edition> --artwork <canvas> --brand-header <original>`.
For a separate background in a legacy layout, record its `credit` and
`sha256` in `scene_artwork` and supply it with `--scene-artwork`.
The Writer supplies Markdown and its claim
map and source list. The HTML exporter derives the local HTML from Markdown.
The Reviewer reads the actual source content and records all seven gates for
the current reviewed content hash. After PASS, the LinkedIn Publisher prepares
the manual distribution assets.

`validate-publication` verifies the package and exposes the hashes for a real
final decision. Once the author has entered the matching final record, the
author can run `progress-editor finalize-publication L001`. For an approved
edition use `init-publication input/L001 --version 2` to start the next draft.
An approved status is eligibility for manual publication by the author.

### Standalone article images

For diagrams, photographs, and other finished illustrations, include an
optional `images` block in `article_plan.md` before plan approval. Use distinct
figure numbers across images and charts.

````markdown
```images
[{"number": 1, "title": "Editorial workflow"}]
```
````

Place the approved image in the edition folder as `images/fig_01.png`. The
image can also be JPEG, WebP, GIF, AVIF, or SVG. Use one file per number. The
project's usual image checks and 1,000,000-byte limit apply.

```markdown
![Steps from planning through manual publication](images/fig_01.png)

*Figure 1. Editorial workflow*
```

Place the numbered title immediately below the image. With empty Markdown
alternative text, the HTML exporter uses the planned title. `export-html`
checks the placement and includes the images in the review hash. Final
validation includes the images in the publication package.

Review [protection policy](standards/protection_policy.md) before protected edits.
Resolve policy changes via a dated proposal and author review. Work from a
dedicated branch. Local guard installation and GitHub branch rules require
author action. Never commit input, temporary source artwork, or secrets.

## Isolated demonstration

Run the synthetic suite with `uv run pytest -q`. Run
`uv run pytest -q tests/test_demo.py --basetemp=work/demo-test-output` to retain
the synthetic package for visual inspection. Use a fresh base directory for
each run because pytest clears that directory. The demo artwork and author
records are fixtures. The fixture verifies workflow mechanics in a temporary
repository, with no historical L001 edition created.

## Installing protection

`progress-editor validate-protection` checks the staged paths and declines
protected changes. The optional author-installed hook at
[.github/hooks/pre-commit](.github/hooks/pre-commit) also checks tracked,
staged and new image files. Use the independent author review path for
authorized protected diffs. The hook remains a local convenience.
The workflow with base-trusted policy reads candidate objects without
checking out or executing candidate code. Candidate tests run separately
with a read-only token. Configure both named checks on main alongside
required PR and author/code-owner review, dismissal of stale approvals and
disabled bypass, force-push and deletion. The author must install the
initial trusted baseline before subsequent PRs can run the base workflow.

`export-html` reports the exact content hash for `quality_report.json`.
Call `record-review` after writing the report. When three consecutive
revisions have left unresolved issues during the same Codex run, the
Reviewer calls `block-after-revisions`. Use `reimport-publication` once an
updated approved input arrives. A production block is visible via `status`.

## Small VPS operation

Run chart exports, cover composition and tests sequentially. The static
export uses one local Chromium process per missing figure, with one Kaleido
tab and numerical libraries capped at two computing threads. It performs
one attempt with a 45-second supervisor deadline and a 16-second Kaleido
render deadline. On timeout or failure the supervisor terminates its
process group. The browser uses a local single-process configuration
and never contacts a chart service.

Successful PNG and SVG exports have bounded, private checkpoints in
system temp, outside Git. Checkpoints reflect the figure and rendering
environment. After a partial failure, rerun `render-charts` for that
edition to reuse the completed formats. Retrying this command does not
rerun the cover, writer or review. Publication outputs are still promoted
by the existing stage only after validation. Run a specific pytest file
or test while diagnosing a stage, and run the complete suite serially
for acceptance.
