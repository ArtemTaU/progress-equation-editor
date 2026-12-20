# Mobile Chart Reference Refresh

Proposed on 2026-12-20 and requested by the author. The old static references
use smaller type than the shared Plotly theme already used for the heatmap.
Regenerate the protected references through that same renderer using synthetic
fixtures. Export at 1800 × 1200 and review all eight chart types at 360 px.
The shared chart theme and contract retain their current versions. In the
renderer, increase the size of annotated line markers and move their labels
away from the trace. Shorten sample subtitles and the histogram axis label
to avoid crowding. The previous line reference's approval belongs to the
previous PNG.

| Protected path | Previous SHA-256 | Replacement SHA-256 |
| --- | --- | --- |
| `assets/references/chart_line_reference.png` | `0eae015d348386a7d93d2a7539834b3ed6192675b9ea8674a94605db7e994c13` | `f0a5b83b146c9597d375a9810f1916fa251f37c5343914a03dccae92d8958ba9` |
| `assets/references/chart_bar_reference.png` | `524eea1d7487dbadab67455d99118497522113f19f6fc0dca28dfe1cae260489` | `27fcc127013796c5fdb783c6e8ed1ef75273cea2fe981fe3e2de9d69a7605892` |
| `assets/references/chart_histogram_reference.png` | `f76efbd23b500b1c2757c4b27e7ddbd53bdb785905aade31cb797f015c41f1e6` | `b1282d7db46e846846eb060a1a82417722c913c93df046c116ae5094d6b53b09` |
