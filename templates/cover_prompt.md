# Шаблон обложки The Progress Equation

Основа для обложек всех типов публикаций — [Railway Mania](../assets/references/railway_mania_cover_reference.jpg). Из референса берём композицию, контраст и характер освещения. Номер, тип и текст берём из текущего плана публикации. Шаблон применяется к обложкам и промоматериалам. Для основного текста и исследовательских графиков действуют их собственные стандарты.

## Композиция

| Зона | Содержание и оформление |
| --- | --- |
| Верхний левый угол | `THE PROGRESS EQUATION`, ниже `RESEARCH AND ANALYTICS`. Тонкая приглушённая линия продолжает вторую строку до правой границы текстовой колонки. |
| Верхний правый угол | Номер статьи на медной плашке `#C8855B`. Рядом — тип публикации нейтральным цветом. |
| Левая колонка | Крупный заголовок, подзаголовок с ракурсом статьи, затем лид в 3–4 строки. Лид кратко объясняет предмет статьи и даёт читателю причину открыть её. |
| Под лидом | Короткая медная черта, затем три блока с медными иконками и короткими подписями. Подписи передают ключевые тезисы, вопросы статьи или задачи, которые она решает. Две тонкие вертикальные линии визуально разделяют блоки. |
| Правая часть | Крупный объект исследования на переднем плане. Техническая или документальная фотографика с правдоподобным светом и фактурами. Для статьи о программировании можно использовать читаемую схему реальных папок или компонентов. |
| Позади объекта | Ненавязчивая бирюзовая кривая `#2DD4BF` добавляет глубину единой сцене. Это декоративный штрих без данных, осей, делений, значений, легенды, подписей и источника. |

Базовый фон — глубокий тёмно-синий `#101A29`. Медный акцент связывает номер, иконки и короткую черту. Бирюзовый используется в фоновой линии и отдельных деталях света. Тонкие структурные линии приглушены. Левая колонка остаётся тёмной и контрастной.

## Свободные поля и экспорт

На рабочем холсте 1920 × 1080 от центра каждого вертикального разделителя отводится по 36 px слева и справа. Между лидом и медной чертой оставляем 48 px, между чертой и иконками — 46 px. Под каждой иконкой оставляем 22 px до подписи. Под всей строкой иконок с подписями резервируем ещё 32 px перед нижней безопасной границей. Высота иконки — минимум 8% холста, то есть 87 px при высоте 1080 px.

Итоговый файл — JPEG в sRGB, формат 16:9, целевой размер 1920 × 1080, минимум 1280 × 720, до 1 000 000 байт включительно. Перед передачей проверяем, что заголовок и тезисы различимы на телефоне без увеличения. См. [визуальный стандарт](../standards/visual_identity.yaml) и [SVG-макет](cover_template.svg).

## Универсальный промпт

Подставь значения из согласованного плана, приложи референс Railway Mania и передай промпт агенту подготовки обложек.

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
Foreground subject and setting: {{SUBJECT_AND_SETTING}}

Build one continuous scene. Keep the left side dark and quiet for type. In the
right and lower half, place a large, immediately recognizable subject. Use
plausible technical or documentary photography, tactile materials and
controlled lighting. For a programming piece, a readable diagram of real
project folders or components can be the subject. Keep meaningful details
within the safe area.

Use deep navy (#101A29) as the base. Behind the subject, add a restrained
turquoise (#2DD4BF) graph-like trace for visual depth. Omit real data, axes,
ticks, values, labels, legends and source lines. Keep the trace behind the
subject and clear of the text. Use turquoise sparingly in the scene lighting.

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
separate transparent foreground. Compose the decorative trace, exact text,
badge, icons and rules programmatically with the project template. Check
the title, callouts, cropping and contrast at phone preview size. Deliver an
sRGB JPEG in 16:9 at 1920 × 1080 where possible, at least 1280 × 720, no
larger than 1,000,000 bytes.
```
