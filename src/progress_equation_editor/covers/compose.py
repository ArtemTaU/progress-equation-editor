"""Compose an approved layout with supplied art and programmatic lettering."""

from __future__ import annotations

from io import BytesIO
from math import ceil
import os
from pathlib import Path
import re
import warnings

from defusedxml.ElementTree import fromstring
from PIL import Image, ImageChops, ImageCms, ImageColor, ImageDraw, ImageFont, ImageOps

from ..validation.contracts import TYPE_NAMES, web_url
from ..validation.files import EditorialError, file_sha256, parse_json, read_yaml
from ..validation.images import MAX_IMAGE_BYTES, inspect_bytes, inspect_file

REQUIRED_COPY = {"layout", "title", "subtitle", "description", "callouts", "alt_text", "origin"}


def approved_cover_copy(plan: str, publication_id: str) -> dict:
    """One fenced cover block binds final copy and provenance to plan approval."""
    blocks = re.findall(r"^\x60{3}cover[ \t]*\n(.*?)^\x60{3}[ \t]*$", plan, re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise EditorialError("The plan must contain exactly one fenced cover block")
    copy = parse_json(blocks[0])
    optional_fields = {"attribution", "background_chart", "scene_artwork", "brand_header"}
    if not isinstance(copy, dict) or not REQUIRED_COPY <= copy.keys() <= REQUIRED_COPY | optional_fields:
        raise EditorialError("Cover block fields are incomplete or unknown")
    reference = copy["layout"] == "reference"
    fields = REQUIRED_COPY - {"callouts"}
    if reference:
        fields -= {"subtitle", "description"}
        if any(not isinstance(copy[field], str) for field in ("subtitle", "description")):
            raise EditorialError("Optional cover subtitle and description must be strings")
    if "attribution" in copy:
        fields = fields | {"attribution"}
    if any(not isinstance(copy[field], str) or not copy[field].strip() for field in fields):
        raise EditorialError("Cover copy must use nonempty text")
    allowed_counts = {2, 3} if reference else {3}
    if (
        not isinstance(copy["callouts"], list) or len(copy["callouts"]) not in allowed_counts
        or any(not isinstance(line, str) or not line.strip() for line in copy["callouts"])
    ):
        raise EditorialError("The approved cover requires two or three short callouts for reference covers and three for legacy covers")
    if copy["origin"] not in {"programmatic", "ai_generated", "licensed", "author_provided"}:
        raise EditorialError("Invalid cover origin")
    if copy["origin"] in {"ai_generated", "licensed"} and "attribution" not in copy:
        raise EditorialError("Record the tool or rights and attribution for the artwork")
    if "scene_artwork" in copy:
        scene = copy["scene_artwork"]
        if (not isinstance(scene, dict) or scene.keys() != {"credit", "sha256"}
                or not isinstance(scene["credit"], str) or not scene["credit"].strip()
                or not isinstance(scene["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", scene["sha256"])):
            raise EditorialError("A cover scene needs a credit and SHA-256")
    if "background_chart" in copy:
        chart = copy["background_chart"]
        keys = {"credit", "sha256"}
        if (not isinstance(chart, dict) or chart.keys() not in (keys | {"source_url"}, keys | {"figure_id"})
                or any(not isinstance(value, str) or not value.strip() for value in chart.values())):
            raise EditorialError("A cover chart needs a credit, SHA-256 and one source URL or article figure ID")
        if not re.fullmatch(r"[a-f0-9]{64}", chart["sha256"]):
            raise EditorialError("Cover chart SHA-256 must be a lowercase digest")
        if "source_url" in chart:
            try:
                web_url(chart["source_url"])
            except ValueError as exc:
                raise EditorialError("External cover charts need a valid HTTP(S) source URL") from exc
    header = copy.get("brand_header")
    if reference:
        if (
            not isinstance(header, dict) or header.keys() != {"credit", "sha256", "x", "y", "width"}
            or not isinstance(header["credit"], str) or not header["credit"].strip()
            or not isinstance(header["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", header["sha256"])
            or any(type(header[key]) not in (int, float) for key in ("x", "y", "width"))
            or not (0 <= header["x"] < 0.55 and 0 <= header["y"] < 0.2
                    and 0 < header["width"] <= 0.55 - header["x"])
        ):
            raise EditorialError("A reference cover requires a credited brand header with SHA-256 and normalized coordinates")
        if "background_chart" in copy or "scene_artwork" in copy:
            raise EditorialError("Include the approved scene and any exact chart in the reference artwork")
        return copy
    if "brand_header" in copy:
        raise EditorialError("A locked brand header requires the reference layout")
    if publication_id == "L001" and copy["layout"] != "railway_mania":
        raise EditorialError("L001 requires its approved Railway Mania composition")
    if publication_id != "L001" and copy["layout"] != "title_left":
        raise EditorialError("This cover layout is unavailable in V1")
    return copy


def cover_asset_metadata(copy: dict, specs: list[dict]) -> dict:
    metadata = {key: copy[key] for key in ("alt_text", "origin", "attribution") if key in copy}
    credits = [metadata.get("attribution")]
    if "scene_artwork" in copy:
        credits.append(f"Scene artwork: {copy['scene_artwork']['credit']}")
    if "brand_header" in copy:
        credits.append(f"Brand header: {copy['brand_header']['credit']}")
    chart = copy.get("background_chart")
    if chart is not None:
        if "figure_id" in chart:
            source = chart["figure_id"]
            if not any(spec["id"] == source for spec in specs):
                raise EditorialError("The cover chart must refer to a figure in the approved article plan")
        else:
            if specs:
                raise EditorialError("Use an article figure on the cover when the article has charts")
            source = chart["source_url"]
        credits.append(f"Background chart: {chart['credit']} ({source})")
    if attribution := ". ".join(filter(None, credits)):
        metadata["attribution"] = attribution
    return metadata


def font(family: str, fallback: str, size: int, bold: bool = False):
    override = os.environ.get("PROGRESS_EDITOR_FONT_DIR")
    for name in (family, fallback):
        stem = name.replace(" ", "")
        filenames = [f"{stem}-Bold.ttf"] if bold else [f"{stem}-Regular.ttf", f"{stem}.ttf"]
        for filename in filenames:
            candidates = [filename]
            if override:
                candidates.insert(0, str(Path(override) / filename))
            for candidate in candidates:
                try:
                    return ImageFont.truetype(candidate, size)
                except OSError:
                    continue
    raise EditorialError(f"Install {family} or {fallback} (regular and bold) to render typography")


def _wrapped(text: str, face, width: int, max_lines: int) -> list[str]:
    lines = []
    for paragraph in text.splitlines():
        current = ""
        for word in paragraph.split():
            test = " ".join(part for part in (current, word) if part)
            if face.getlength(test) > width:
                if not current:
                    raise EditorialError("A word exceeds the cover text safe area")
                lines.append(current)
                current = word
                if face.getlength(current) > width:
                    raise EditorialError("A word exceeds the cover text safe area")
            else:
                current = test
        if current:
            lines.append(current)
    if len(lines) > max_lines:
        raise EditorialError("Approved cover copy exceeds the text area. Shorten it and reapprove the plan")
    return lines


def _fit(text, family, fallback, size, minimum, width, max_lines, *, bold=False):
    for point_size in range(size, minimum - 1, -2):
        face = font(family, fallback, point_size, bold)
        try:
            return face, _wrapped(text, face, width, max_lines)
        except EditorialError:
            continue
    raise EditorialError("Approved cover copy cannot fit without clipping")


def _load_artwork(path: Path) -> Image.Image:
    try:
        with Image.open(path) as original:
            image = ImageOps.exif_transpose(original)
            srgb = ImageCms.createProfile("sRGB")
            profile = image.info.get("icc_profile")
            if profile:
                alpha = image.getchannel("A") if "A" in image.getbands() else None
                if alpha is not None:
                    image = image.convert("RGB")
                image = ImageCms.profileToProfile(
                    image, ImageCms.ImageCmsProfile(BytesIO(profile)), srgb, outputMode="RGB"
                )
                if alpha is not None:
                    image.putalpha(alpha)
            if "transparency" in image.info:
                return image.convert("RGBA")
            return image.copy()
    except (OSError, ValueError, ImageCms.PyCMSError, Image.DecompressionBombError):
        raise EditorialError("Cannot decode local artwork or its color profile") from None


def _srgb_profile() -> bytes:
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def optimize_jpeg(image: Image.Image, identity: dict, *, max_bytes: int = MAX_IMAGE_BYTES) -> bytes:
    """Use the first allowed quality/size combination and retain the original."""
    width, height = image.size
    artboard = identity["artboard"]
    unit = width // 16
    if width % 16 or height != 9 * unit or width < artboard["min_width"] or height < artboard["min_height"]:
        raise EditorialError("Cover must retain the 16:9 artboard and minimum dimensions")
    original = image.convert("RGB")
    if "A" in image.getbands() and image.getchannel("A").getextrema()[0] != 255:
        raise EditorialError("Flatten transparency against the cover background before creating JPEG")
    min_unit = artboard["min_width"] // 16
    while True:
        size = (16 * unit, 9 * unit)
        working = original if size == original.size else original.resize(size, Image.Resampling.LANCZOS)
        working.info.clear()
        for quality in identity["jpeg_qualities"]:
            buffer = BytesIO()
            working.save(buffer, "JPEG", quality=quality, optimize=True, progressive=True, icc_profile=_srgb_profile())
            data = buffer.getvalue()
            if len(data) <= max_bytes:
                inspect_bytes(data, "cover.jpg")
                return data
        if unit == min_unit:
            raise EditorialError("Cover cannot meet the byte limit at the minimum readable size")
        unit = max(min_unit, int(unit * identity["resize_factor"]))


def _draw_callouts(draw, items, *, left, right, y, bottom, family, fallback, colors,
                   accent, icon_color, rule_color, size):
    if len(items) != 3:
        raise EditorialError("The cover requires three callouts")
    column_width = (right - left) // 3
    draw.line((left, y, left + 130, y), fill=accent, width=4)
    icon_y = y + 46
    caption_y = icon_y + size + 22
    separator_clearance = 36
    caption_width = column_width - 2 * separator_clearance
    content_bottom = caption_y
    for index, callout in enumerate(items):
        x = left + index * column_width
        scale = size / 48
        stroke = max(3, round(3 * scale))

        def box(x0, y0, x1, y1):
            return (x + round(x0 * scale), icon_y + round(y0 * scale),
                    x + round(x1 * scale), icon_y + round(y1 * scale))

        if index == 0:
            for inset in (0, 10, 20):
                draw.ellipse(box(inset, inset, 48 - inset, 48 - inset), outline=icon_color, width=stroke)
        elif index == 1:
            draw.rounded_rectangle(box(3, 0, 42, 48), radius=7, outline=icon_color, width=stroke)
            for offset in (13, 24, 35):
                draw.line(box(12, offset, 33, offset), fill=icon_color, width=stroke)
        else:
            draw.ellipse(box(0, 0, 36, 36), outline=icon_color, width=stroke)
            draw.line(box(31, 31, 48, 48), fill=icon_color, width=stroke)
        face, lines = _fit(callout, family, fallback, 34, 30, caption_width, 2, bold=True)
        for row, line in enumerate(lines):
            position = (x, caption_y + row * 42)
            line_bottom = draw.textbbox(position, line, font=face, anchor="lt")[3]
            if line_bottom > bottom:
                raise EditorialError("Cover callouts exceed the lower safe margin")
            content_bottom = max(content_bottom, line_bottom)
            draw.text(position, line, fill=colors["text"], font=face, anchor="lt")
    for boundary in (1, 2):
        x = left + boundary * column_width - separator_clearance
        draw.line((x, icon_y + 6, x, content_bottom), fill=rule_color, width=3)


def _compose_reference_cover(artwork: Path, header_path: Path | None, copy: dict, identity: dict) -> bytes:
    header_spec = copy["brand_header"]
    if header_path is None or not header_path.is_file() or file_sha256(header_path) != header_spec["sha256"]:
        raise EditorialError("Supply the original brand header approved in the cover plan")
    header = _load_artwork(header_path).convert("RGBA")
    if header.getbbox() is None:
        raise EditorialError("The original brand header is empty")

    source = _load_artwork(artwork)
    canvas_width = identity["artboard"]["width"]
    canvas_height = identity["artboard"]["height"]
    profile = identity["reference_cover"]
    if source.width * 9 != source.height * 16 or source.width < profile["min_width"]:
        raise EditorialError("Reference artwork must be 16:9 at 1536 × 864 or higher")
    background = Image.new("RGBA", (canvas_width, canvas_height), profile["background"])
    background.alpha_composite(source.convert("RGBA").resize(background.size, Image.Resampling.LANCZOS))
    x = round(canvas_width * header_spec["x"])
    y = round(canvas_height * header_spec["y"])
    width = max(1, round(canvas_width * header_spec["width"]))
    height = max(1, round(width * header.height / header.width))
    if y + height > round(canvas_height * 0.20):
        raise EditorialError("The approved brand header must fit within the top-left brand area")
    background.alpha_composite(header.resize((width, height), Image.Resampling.LANCZOS), (x, y))
    output_identity = {**identity, "artboard": {**identity["artboard"], "min_width": profile["min_width"],
                                               "min_height": profile["min_height"]}}
    return optimize_jpeg(background, output_identity, max_bytes=profile["max_bytes_exclusive"] - 1)


def compose_cover(
    repository: Path, publication: dict, copy: dict, artwork: Path, *,
    background_chart: Path | None = None, scene_artwork: Path | None = None,
    brand_header: Path | None = None,
) -> bytes:
    identity = read_yaml(repository / "standards" / "visual_identity.yaml")
    if copy["layout"] == "reference":
        if background_chart is not None or scene_artwork is not None:
            raise EditorialError("Include the approved scene and any exact chart in the reference artwork")
        return _compose_reference_cover(artwork, brand_header, copy, identity)
    if brand_header is not None:
        raise EditorialError("A locked brand header requires the reference layout")
    theme = read_yaml(repository / "standards" / identity["theme"])
    colors = theme["colors"]
    accent = identity["cover_accent"]
    icon_color = accent
    programming_style = identity.get("programming_cover") if publication["type"] == "programming" else None
    if programming_style:
        colors = {**colors, "background": programming_style["background"], "muted": programming_style["secondary_text"]}
        accent = programming_style["yellow"]
        icon_color = programming_style["cyan"]
    family = theme["fonts"]["primary"]
    fallback = theme["fonts"]["fallback"]
    template = fromstring((repository / "templates" / "cover_template.svg").read_bytes(),
                          forbid_dtd=True, forbid_entities=True, forbid_external=True)
    width = int(template.attrib["width"])
    height = int(template.attrib["height"])
    if (width, height) != (identity["artboard"]["width"], identity["artboard"]["height"]):
        raise EditorialError("Cover template and artboard dimensions disagree")
    by_id = {node.attrib["id"]: node for node in template.iter() if "id" in node.attrib}
    art_left = int(by_id["artwork"].attrib["x"])
    art_top = int(by_id["artwork"].attrib["y"])
    left = round(width * identity["safe_margin"])
    top = round(height * identity["safe_margin"])
    right = width - left
    text_width = round(width * identity["text_zone_width"]) - left

    source = _load_artwork(artwork).convert("RGBA")
    background = ImageColor.getrgb(colors["background"])
    canvas = Image.new("RGB", (width, height), background)
    scene_copy = copy.get("scene_artwork")
    if (scene_copy is None) != (scene_artwork is None):
        raise EditorialError("Supply the local scene image only when it is included in the approved cover plan")
    if scene_artwork is not None:
        if file_sha256(scene_artwork) != scene_copy["sha256"]:
            raise EditorialError("The supplied cover scene differs from the approved artwork")
        scene = ImageOps.fit(_load_artwork(scene_artwork).convert("RGB"), canvas.size)
        mask = Image.new("L", canvas.size)
        fade_start = round(width * 0.30)
        fade = Image.linear_gradient("L").rotate(90, expand=True).resize((width - fade_start, height))
        mask.paste(fade.point(lambda value: round(value * 0.73)), (fade_start, 0))
        canvas.paste(scene, (0, 0), mask)
    chart_copy = copy.get("background_chart")
    chart_region = by_id.get("chart-area")
    if chart_region is None and (chart_copy is not None or background_chart is not None):
        raise EditorialError("The current cover template does not accept background data charts")
    if (chart_copy is None) != (background_chart is None):
        raise EditorialError("Supply the local chart image only when it is included in the approved cover plan")
    if background_chart is not None:
        info = inspect_file(background_chart)
        if info is None or info.format != "PNG" or file_sha256(background_chart) != chart_copy["sha256"]:
            raise EditorialError("The supplied cover chart differs from the approved PNG")
        region = chart_region.attrib
        x, y, chart_width, chart_height = (int(region[key]) for key in ("x", "y", "width", "height"))
        credit_font = font(family, fallback, 21)
        credit = f"Source: {chart_copy['credit']}"
        if credit_font.getlength(credit) > chart_width:
            raise EditorialError("Cover chart credit is too long to display clearly")
        ImageDraw.Draw(canvas).text((x, y), credit, font=credit_font, fill=colors["muted"], anchor="lt")
        chart = ImageOps.contain(_load_artwork(background_chart).convert("RGBA"), (chart_width, chart_height - 34))
        canvas.paste(chart, (x, y + 34), chart)
    if background_chart is not None or scene_artwork is not None:
        region = by_id["layered-foreground"].attrib
        x, y, art_width, art_height = (int(region[key]) for key in ("x", "y", "width", "height"))
        bounds = source.getbbox()
        if bounds is None:
            raise EditorialError("Cover artwork is fully transparent")
        art = ImageOps.contain(source.crop(bounds), (art_width, art_height), Image.Resampling.LANCZOS)
        art_x = x + art_width - art.width
        art_y = y + art_height - art.height
        # Fade the foreground where it reaches into the text column.
        text_edge = left + text_width + 55
        fade_width = min(art.width, max(0, text_edge - art_x))
        mask = Image.new("L", art.size, 255)
        if fade_width:
            fade = Image.linear_gradient("L").rotate(90, expand=True).resize((fade_width, art.height))
            mask.paste(fade.point(lambda value: round(255 * (value / 255) ** 2)), (0, 0))
        canvas.paste(art, (art_x, art_y), ImageChops.multiply(mask, art.getchannel("A")))
    else:
        size = (width - art_left + 300, int(by_id["artwork"].attrib["height"]))
        if source.width < size[0] or source.height < size[1]:
            warnings.warn("Artwork is smaller than the cover art area and will be enlarged", stacklevel=2)
        art = ImageOps.fit(source, size, Image.Resampling.LANCZOS, centering=(0.60, 0.50))
        opacity = Image.new("L", size)
        opacity.paste(Image.linear_gradient("L").rotate(90, expand=True).resize((600, art.height)), (0, 0))
        opacity.paste(255, (600, 0, art.width, art.height))
        opacity = ImageChops.multiply(opacity, art.getchannel("A"))
        canvas.paste(art, (art_left - 300, art_top), opacity)
    draw = ImageDraw.Draw(canvas)

    def label(text, xy, size, color, *, bold=False):
        face = font(family, fallback, size, bold)
        draw.text(xy, text, font=face, fill=color, anchor="lt")

    def block(lines, face, y, color, step):
        for line in lines:
            bounds = draw.textbbox((left, y), line, font=face, anchor="lt")
            if bounds[2] > left + text_width or bounds[3] > height - top:
                raise EditorialError("Cover text exceeds the safe area")
            draw.text((left, y), line, fill=color, font=face, anchor="lt")
            y += step
        return y

    descriptor = " ".join(identity["descriptor"])
    if programming_style:
        wordmark_start, _, wordmark_end = programming_style["wordmark"].rpartition(" ")
        wordmark_face = font(family, fallback, 43, bold=True)
        draw.text((left, top), wordmark_start, font=wordmark_face, fill=colors["text"], anchor="lt")
        wordmark_end_x = left + wordmark_face.getlength(wordmark_start + " ")
        draw.text((wordmark_end_x, top), wordmark_end, font=wordmark_face, fill=accent, anchor="lt")
    else:
        wordmark = " ".join(identity["wordmark"])
        label(wordmark, (left, top), 31, colors["text"], bold=True)
    descriptor_face = font(family, fallback, 22)
    descriptor_position = (left, top + 55)
    draw.text(descriptor_position, descriptor, font=descriptor_face, fill=colors["muted"], anchor="lt")
    _, descriptor_top, descriptor_right, descriptor_bottom = draw.textbbox(
        descriptor_position, descriptor, font=descriptor_face, anchor="lt"
    )
    descriptor_rule = by_id.get("descriptor-rule")
    rule_color = descriptor_rule.attrib["stroke"] if descriptor_rule is not None else colors["muted"]
    if programming_style:
        rule_color = icon_color
    rule_y = (descriptor_top + descriptor_bottom) // 2
    draw.line((descriptor_right + 26, rule_y, left + text_width, rule_y), fill=rule_color, width=3)
    badge_id = publication["id"]
    badge_kind = TYPE_NAMES[publication["type"]].upper()
    kind_font = font(family, fallback, 24)
    id_font = font(family, fallback, 32, True)
    kind_width = round(kind_font.getlength(badge_kind)) + 48
    id_width = round(id_font.getlength(badge_id)) + 44
    badge_left = right - kind_width - id_width
    draw.rectangle((badge_left, top, right, top + 59), outline=colors["muted"], width=2)
    draw.rectangle((badge_left, top, badge_left + id_width, top + 59), fill=accent)
    label(badge_id, (badge_left + 22, top + 14), 32, colors["background"], bold=True)
    label(badge_kind, (badge_left + id_width + 24, top + 19), 24, colors["text"])

    title_face, title_lines = _fit(copy["title"], family, fallback, 105, 61, text_width, 2, bold=True)
    y = top + 155
    for index, line in enumerate(title_lines):
        title_color = accent if programming_style and index == 1 else colors["text"]
        y = block([line], title_face, y, title_color, round(title_face.size * 1.13))
    face, lines = _fit(copy["subtitle"], family, fallback, 55, 37, text_width, 2)
    y = block(lines, face, y + 22, colors["muted"], round(face.size * 1.24))
    lead = identity["description_lines"]
    face, lines = _fit(copy["description"], family, fallback, 34, 28, text_width, lead["max"])
    if len(lines) < lead["min"]:
        raise EditorialError("The cover description must span at least three rendered lines")
    line_height = round(face.size * 1.32)
    y = block(lines, face, y + 38, colors["muted"], line_height)
    description_bottom = draw.textbbox((left, y - line_height), lines[-1], font=face, anchor="lt")[3]
    _draw_callouts(draw, copy["callouts"], left=left, right=left + text_width,
                   y=description_bottom + 48, bottom=height - top - 32, family=family, fallback=fallback,
                   colors=colors, accent=accent, icon_color=icon_color, rule_color=rule_color,
                   size=ceil(height * identity["icon_min_height_ratio"]))
    return optimize_jpeg(canvas, identity)
