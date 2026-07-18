#!/usr/bin/env python3
"""Build the HAWK private reputation protection proposal as a vector PDF."""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path

import cairo
import gi
from PIL import Image

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo  # noqa: E402


ROOT = Path(__file__).resolve().parent
REFERENCE_PDF = ROOT / "HAWK_Privacy_and_Reputation.pdf"
ASSET_DIR = ROOT / "proposal-assets"
OUTPUT_PDF = ROOT / "HAWK_Private_Reputation_Protection_Proposal.pdf"

PAGE_W = 612
PAGE_H = 792
MARGIN = 40
CONTENT_W = PAGE_W - (2 * MARGIN)
PAGE_COUNT = 9

CREAM = "#F4F1EC"
PAPER = "#FAF8F4"
CHARCOAL = "#2D323A"
TEAL = "#2D817A"
TEAL_DARK = "#236A65"
NAVY = "#071027"
MUTED = "#69727E"
PALE = "#9AA2AC"
RULE = "#BDB6AA"
SOFT_RULE = "#D9D4CB"
WHITE = "#FBFAF7"
WARM_GREY = "#C6C0B6"
LIGHT_TEAL = "#DCEAE7"

HEAD_FONT = "Ubuntu Sans"
BODY_FONT = "Noto Sans"


def rgb(hex_color: str) -> tuple[float, float, float]:
    value = hex_color.lstrip("#")
    return tuple(int(value[i : i + 2], 16) / 255 for i in (0, 2, 4))


def set_source(ctx: cairo.Context, color: str, alpha: float = 1.0) -> None:
    red, green, blue = rgb(color)
    ctx.set_source_rgba(red, green, blue, alpha)


def rectangle(
    ctx: cairo.Context,
    x: float,
    y: float,
    width: float,
    height: float,
    fill: str,
    radius: float = 0,
    stroke: str | None = None,
    line_width: float = 1,
) -> None:
    if radius <= 0:
        ctx.rectangle(x, y, width, height)
    else:
        radius = min(radius, width / 2, height / 2)
        ctx.new_sub_path()
        ctx.arc(x + width - radius, y + radius, radius, -math.pi / 2, 0)
        ctx.arc(x + width - radius, y + height - radius, radius, 0, math.pi / 2)
        ctx.arc(x + radius, y + height - radius, radius, math.pi / 2, math.pi)
        ctx.arc(x + radius, y + radius, radius, math.pi, 3 * math.pi / 2)
        ctx.close_path()
    set_source(ctx, fill)
    ctx.fill_preserve()
    if stroke:
        set_source(ctx, stroke)
        ctx.set_line_width(line_width)
        ctx.stroke()
    else:
        ctx.new_path()


def line(
    ctx: cairo.Context,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str = RULE,
    width: float = 0.8,
) -> None:
    set_source(ctx, color)
    ctx.set_line_width(width)
    ctx.move_to(x1, y1)
    ctx.line_to(x2, y2)
    ctx.stroke()


def text(
    ctx: cairo.Context,
    content: str,
    x: float,
    y: float,
    width: float,
    size: float = 9,
    color: str = CHARCOAL,
    font: str = BODY_FONT,
    weight: int = Pango.Weight.NORMAL,
    spacing: float = 0,
    leading: float = 1.8,
    align: int = Pango.Alignment.LEFT,
    max_lines: int | None = None,
) -> float:
    layout = PangoCairo.create_layout(ctx)
    pango_context = layout.get_context()
    PangoCairo.context_set_resolution(pango_context, 72)

    description = Pango.FontDescription()
    description.set_family(font)
    description.set_size(int(size * Pango.SCALE))
    description.set_weight(weight)
    layout.set_font_description(description)
    layout.set_width(int(width * Pango.SCALE))
    layout.set_wrap(Pango.WrapMode.WORD_CHAR)
    layout.set_alignment(align)
    layout.set_spacing(int(leading * Pango.SCALE))
    if max_lines is not None:
        layout.set_height(-max_lines)
        layout.set_ellipsize(Pango.EllipsizeMode.END)

    attributes = Pango.AttrList()
    if spacing:
        attributes.insert(Pango.attr_letter_spacing_new(int(spacing * Pango.SCALE)))
    layout.set_attributes(attributes)
    layout.set_text(content, -1)

    set_source(ctx, color)
    ctx.move_to(x, y)
    PangoCairo.show_layout(ctx, layout)
    _, height = layout.get_pixel_size()
    return height


def section_label(
    ctx: cairo.Context,
    number: str,
    label: str,
    y: float,
    x: float = MARGIN,
    color: str = TEAL,
    line_color: str = TEAL,
) -> None:
    line(ctx, x, y + 5, x + 23, y + 5, line_color, 1.4)
    text(
        ctx,
        f"{number}   ·   {label.upper()}",
        x + 34,
        y,
        CONTENT_W - 34,
        7.2,
        color,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        2.1,
        0,
    )


def page_title(
    ctx: cairo.Context,
    title: str,
    subtitle: str,
    number: str,
    label: str,
    y: float = 86,
) -> float:
    section_label(ctx, number, label, y)
    title_h = text(
        ctx,
        title,
        MARGIN,
        y + 23,
        CONTENT_W,
        25,
        CHARCOAL,
        HEAD_FONT,
        Pango.Weight.ULTRABOLD,
        0,
        0.4,
    )
    sub_y = y + 30 + title_h
    text(ctx, subtitle, MARGIN, sub_y, CONTENT_W, 9.5, MUTED, leading=2.6)
    return sub_y + 30


def draw_image_cover(
    ctx: cairo.Context,
    path: Path,
    x: float,
    y: float,
    width: float,
    height: float,
) -> None:
    surface = cairo.ImageSurface.create_from_png(str(path))
    image_w = surface.get_width()
    image_h = surface.get_height()
    scale = max(width / image_w, height / image_h)
    rendered_w = image_w * scale
    rendered_h = image_h * scale
    offset_x = x + ((width - rendered_w) / 2)
    offset_y = y + ((height - rendered_h) / 2)

    ctx.save()
    ctx.rectangle(x, y, width, height)
    ctx.clip()
    ctx.translate(offset_x, offset_y)
    ctx.scale(scale, scale)
    ctx.set_source_surface(surface, 0, 0)
    ctx.paint()
    ctx.restore()


def draw_logo(
    ctx: cairo.Context,
    path: Path,
    x: float,
    y: float,
    width: float,
) -> None:
    surface = cairo.ImageSurface.create_from_png(str(path))
    scale = width / surface.get_width()
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    ctx.set_source_surface(surface, 0, 0)
    ctx.paint()
    ctx.restore()


def header(ctx: cairo.Context) -> None:
    draw_logo(ctx, ASSET_DIR / "hawk-logo-dark.png", MARGIN, 28, 135)
    text(
        ctx,
        "PRIVACY &\nREPUTATION.",
        PAGE_W - 122,
        31,
        82,
        7.1,
        PALE,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        2.2,
        1.6,
        Pango.Alignment.RIGHT,
    )
    text(
        ctx,
        "REPUTATION.",
        PAGE_W - 122,
        42,
        82,
        7.1,
        TEAL,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        2.2,
        0,
        Pango.Alignment.RIGHT,
    )
    line(ctx, MARGIN, 70, PAGE_W - MARGIN, 70, RULE, 0.8)


def footer(ctx: cairo.Context, page_number: int, dark: bool = False) -> None:
    footer_y = PAGE_H - 42
    color = WARM_GREY if dark else RULE
    text_color = WHITE if dark else CHARCOAL
    muted_color = PALE
    line(ctx, MARGIN, footer_y, PAGE_W - MARGIN, footer_y, color, 0.7)
    text(
        ctx,
        "HAWK GROUP",
        MARGIN,
        footer_y + 10,
        80,
        6.5,
        text_color,
        BODY_FONT,
        Pango.Weight.SEMIBOLD,
        2.2,
        0,
    )
    text(
        ctx,
        "·  PRIVATE REPUTATION PROGRAM",
        MARGIN + 76,
        footer_y + 10,
        220,
        6.5,
        muted_color,
        BODY_FONT,
        Pango.Weight.NORMAL,
        1.8,
        0,
    )
    text(
        ctx,
        f"PAGE {page_number:02d} / {PAGE_COUNT:02d}",
        PAGE_W - 125,
        footer_y + 10,
        85,
        6.5,
        muted_color,
        BODY_FONT,
        Pango.Weight.NORMAL,
        1.8,
        0,
        Pango.Alignment.RIGHT,
    )


def begin_page(ctx: cairo.Context, page_number: int) -> None:
    rectangle(ctx, 0, 0, PAGE_W, PAGE_H, CREAM)
    header(ctx)
    footer(ctx, page_number)


def small_number(ctx: cairo.Context, number: str, x: float, y: float) -> None:
    text(
        ctx,
        number,
        x,
        y,
        46,
        24,
        TEAL,
        HEAD_FONT,
        Pango.Weight.ULTRABOLD,
        0,
        0,
    )


def bullet_row(
    ctx: cairo.Context,
    x: float,
    y: float,
    width: float,
    title: str,
    description: str,
    number: str | None = None,
    dark: bool = False,
) -> float:
    title_color = WHITE if dark else CHARCOAL
    body_color = WARM_GREY if dark else MUTED
    accent = TEAL
    if number:
        text(
            ctx,
            number,
            x,
            y,
            30,
            10,
            accent,
            HEAD_FONT,
            Pango.Weight.ULTRABOLD,
            0,
            0,
        )
        tx = x + 34
        tw = width - 34
    else:
        line(ctx, x, y + 6, x + 6, y + 6, accent, 1.3)
        tx = x + 14
        tw = width - 14
    title_h = text(
        ctx,
        title,
        tx,
        y,
        tw,
        9.2,
        title_color,
        HEAD_FONT,
        Pango.Weight.BOLD,
        0,
        0.5,
    )
    body_h = text(ctx, description, tx, y + title_h + 4, tw, 7.8, body_color, leading=2)
    return title_h + body_h + 7


def prepare_assets() -> None:
    ASSET_DIR.mkdir(exist_ok=True)
    required = [
        ASSET_DIR / "hawk-hero.png",
        ASSET_DIR / "hawk-logo-light.png",
        ASSET_DIR / "hawk-logo-dark.png",
    ]
    if all(path.exists() for path in required):
        return
    if not REFERENCE_PDF.exists():
        raise FileNotFoundError(f"Reference PDF not found: {REFERENCE_PDF}")

    with tempfile.TemporaryDirectory(prefix="hawk-proposal-") as temp_dir:
        prefix = Path(temp_dir) / "asset"
        subprocess.run(
            ["pdfimages", "-png", str(REFERENCE_PDF), str(prefix)],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        extracted = [Path(f"{prefix}-{index:03d}.png") for index in range(5)]
        Image.open(extracted[0]).save(required[0])

        for rgb_path, mask_path, output_path in (
            (extracted[1], extracted[2], required[1]),
            (extracted[3], extracted[4], required[2]),
        ):
            logo = Image.open(rgb_path).convert("RGBA")
            alpha = Image.open(mask_path).convert("L")
            logo.putalpha(alpha)
            logo.save(output_path)


def cover_page(ctx: cairo.Context) -> None:
    hero_h = 455
    draw_image_cover(ctx, ASSET_DIR / "hawk-hero.png", 0, 0, PAGE_W, hero_h)
    set_source(ctx, NAVY, 0.40)
    ctx.rectangle(0, 0, PAGE_W, hero_h)
    ctx.fill()

    draw_logo(ctx, ASSET_DIR / "hawk-logo-light.png", MARGIN, 28, 138)
    text(
        ctx,
        "PRIVACY &\nREPUTATION.",
        PAGE_W - 130,
        30,
        90,
        7.2,
        PALE,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        2.2,
        1.6,
        Pango.Alignment.RIGHT,
    )
    text(
        ctx,
        "REPUTATION.",
        PAGE_W - 130,
        41,
        90,
        7.2,
        TEAL,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        2.2,
        0,
        Pango.Alignment.RIGHT,
    )

    line(ctx, MARGIN, 111, MARGIN + 27, 111, TEAL, 1.5)
    text(
        ctx,
        "PRIVATE INTELLIGENCE  ·  REPUTATION",
        MARGIN + 35,
        106,
        320,
        6.7,
        WARM_GREY,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        2.1,
        0,
    )
    text(
        ctx,
        "Protect the person.\nShape the record.",
        MARGIN,
        154,
        500,
        38,
        WHITE,
        HEAD_FONT,
        Pango.Weight.ULTRABOLD,
        0,
        0,
    )
    text(
        ctx,
        "A bespoke online reputation protection program for a private principal.",
        MARGIN,
        352,
        455,
        10,
        WARM_GREY,
        BODY_FONT,
        Pango.Weight.NORMAL,
        0,
        2.4,
    )
    line(ctx, MARGIN, 418, MARGIN + 31, 418, TEAL, 1.5)

    rectangle(ctx, 0, hero_h, PAGE_W, PAGE_H - hero_h, CREAM)
    text(
        ctx,
        "PRIVATE REPUTATION PROTECTION PROGRAM",
        MARGIN,
        482,
        CONTENT_W,
        19,
        CHARCOAL,
        HEAD_FONT,
        Pango.Weight.ULTRABOLD,
        0,
        0,
    )
    text(
        ctx,
        "A discreet, evidence-led service spanning intelligence, lawful remediation, authoritative communications and continuous response.",
        MARGIN,
        522,
        480,
        9.5,
        MUTED,
        BODY_FONT,
        Pango.Weight.NORMAL,
        0,
        3,
    )

    line(ctx, MARGIN, 612, PAGE_W - MARGIN, 612, RULE, 0.8)
    text(
        ctx,
        "PREPARED FOR",
        MARGIN,
        628,
        120,
        6.5,
        TEAL,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        1.8,
        0,
    )
    text(
        ctx,
        "Confidential Principal",
        MARGIN,
        647,
        220,
        10,
        CHARCOAL,
        HEAD_FONT,
        Pango.Weight.BOLD,
        0,
        0,
    )
    text(
        ctx,
        "PROPOSAL DATE",
        338,
        628,
        120,
        6.5,
        TEAL,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        1.8,
        0,
    )
    text(
        ctx,
        "July 2026",
        338,
        647,
        160,
        10,
        CHARCOAL,
        HEAD_FONT,
        Pango.Weight.BOLD,
        0,
        0,
    )
    footer(ctx, 1)


def brief_page(ctx: cairo.Context) -> None:
    begin_page(ctx, 2)
    body_y = page_title(
        ctx,
        "Protect the person, not just the search results.",
        "Reputation risk now moves across search, news, social platforms, data brokers and AI answers.",
        "01",
        "The brief",
    )

    columns = [
        (
            "01",
            "Exposure",
            "Locate visible, persistent and sensitive information across open, indexed and specialist sources.",
        ),
        (
            "02",
            "Interpretation",
            "Establish accuracy, authority, reach, narrative effect and real-world consequences.",
        ),
        (
            "03",
            "Response",
            "Choose correction, removal, delisting, contextualization, communications or monitoring.",
        ),
    ]
    gap = 14
    col_w = (CONTENT_W - (2 * gap)) / 3
    top = body_y + 18
    line(ctx, MARGIN, top - 14, PAGE_W - MARGIN, top - 14, RULE, 0.8)
    for index, (number, title, description) in enumerate(columns):
        x = MARGIN + index * (col_w + gap)
        if index:
            line(ctx, x - (gap / 2), top, x - (gap / 2), top + 142, RULE, 0.8)
        small_number(ctx, number, x, top)
        text(
            ctx,
            title,
            x,
            top + 39,
            col_w,
            13,
            CHARCOAL,
            HEAD_FONT,
            Pango.Weight.BOLD,
            0,
            0,
        )
        text(ctx, description, x, top + 65, col_w - 4, 8.2, MUTED, leading=2.4)

    line(ctx, MARGIN, top + 156, PAGE_W - MARGIN, top + 156, RULE, 0.8)
    section_label(ctx, "02", "Program objective", top + 186)
    text(
        ctx,
        "Make the online record more accurate, resilient and aligned with demonstrable facts.",
        MARGIN,
        top + 211,
        470,
        21,
        CHARCOAL,
        HEAD_FONT,
        Pango.Weight.ULTRABOLD,
        0,
        0,
    )

    callout_y = top + 315
    rectangle(ctx, MARGIN, callout_y, CONTENT_W, 133, NAVY)
    section_label(ctx, "03", "Operating boundaries", callout_y + 19, MARGIN + 20, PALE, TEAL)
    text(
        ctx,
        "Discreet, lawful and built to withstand scrutiny.",
        MARGIN + 20,
        callout_y + 46,
        465,
        15,
        WHITE,
        HEAD_FONT,
        Pango.Weight.BOLD,
        0,
        0,
    )
    boundaries = [
        "No hacking, harassment or covert pressure.",
        "No fake profiles, reviews or bot engagement.",
        "No unsupported claims about hidden motives.",
        "No removal promises outside our control.",
    ]
    for index, item in enumerate(boundaries):
        x = MARGIN + 20 + (index % 2) * 260
        y = callout_y + 83 + (index // 2) * 24
        line(ctx, x, y + 5, x + 6, y + 5, TEAL, 1.2)
        text(ctx, item, x + 14, y, 225, 7.5, WARM_GREY, leading=1)


def architecture_page(ctx: cairo.Context) -> None:
    begin_page(ctx, 3)
    body_y = page_title(
        ctx,
        "Five disciplines. One accountable program.",
        "The engagement connects reputation, privacy, communications and response around a single evidence base.",
        "02",
        "Program architecture",
    )

    workstreams = [
        (
            "01",
            "Intelligence",
            "Search and AI audit, narrative taxonomy, source map and issue register.",
            "Know what is visible and why it matters.",
        ),
        (
            "02",
            "Strategy",
            "Desired narrative pillars, prioritization model and stakeholder response plan.",
            "Set direction before taking action.",
        ),
        (
            "03",
            "Remediation",
            "Corrections, policy reports, privacy rights, delisting and counsel-led escalation.",
            "Reduce harm through proportionate means.",
        ),
        (
            "04",
            "Amplification",
            "Credible owned assets, third-party validation, search visibility and PR alignment.",
            "Strengthen the accurate public record.",
        ),
        (
            "05",
            "Operations",
            "Monitoring, human triage, evidence management, playbooks and executive reporting.",
            "Turn protection into a managed service.",
        ),
    ]
    row_y = body_y + 4
    row_h = 78
    for index, (number, title, description, outcome) in enumerate(workstreams):
        if index == 0:
            line(ctx, MARGIN, row_y - 8, PAGE_W - MARGIN, row_y - 8, RULE, 0.8)
        small_number(ctx, number, MARGIN, row_y + 7)
        text(
            ctx,
            title,
            MARGIN + 67,
            row_y + 7,
            145,
            13.5,
            CHARCOAL,
            HEAD_FONT,
            Pango.Weight.BOLD,
            0,
            0,
        )
        text(ctx, description, MARGIN + 221, row_y + 5, 190, 7.8, MUTED, leading=1.8)
        text(
            ctx,
            outcome,
            MARGIN + 421,
            row_y + 5,
            111,
            7.5,
            TEAL_DARK,
            BODY_FONT,
            Pango.Weight.MEDIUM,
            0,
            1.8,
        )
        row_y += row_h
        line(ctx, MARGIN + 67, row_y - 8, PAGE_W - MARGIN, row_y - 8, SOFT_RULE, 0.8)

    band_y = row_y + 10
    rectangle(ctx, MARGIN, band_y, CONTENT_W, 78, NAVY)
    text(
        ctx,
        "ONE OPERATING MODEL",
        MARGIN + 20,
        band_y + 19,
        150,
        6.8,
        TEAL,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        1.9,
        0,
    )
    text(
        ctx,
        "Counsel, PR, family office, cyber and physical security stay in the loop with explicit decision rights.",
        MARGIN + 20,
        band_y + 41,
        482,
        9,
        WHITE,
        HEAD_FONT,
        Pango.Weight.BOLD,
        0,
        1.2,
    )


def timeline_page(ctx: cairo.Context) -> None:
    begin_page(ctx, 4)
    body_y = page_title(
        ctx,
        "Eight weeks to operational readiness.",
        "The first month establishes the evidence and strategy. The second launches action and the operating system.",
        "03",
        "Mobilization plan",
    )

    stages = [
        ("00", "WEEK 0", "Governance", "Authority, scope, jurisdictions, privacy rules and decision rights."),
        ("01", "WEEKS 1–2", "Baseline", "Search, AI, media, privacy and risk exposure audit."),
        ("02", "WEEKS 3–4", "Deep dive", "Narrative map, claim matrix, source profiles and priorities."),
        ("03", "WEEKS 5–8", "Action", "Remediation, asset roadmap, monitoring MVP and playbooks."),
        ("04", "MONTH 3+", "Operations", "Continuous monitoring, response and narrative development."),
    ]
    start_y = body_y + 17
    gap = 8
    col_w = (CONTENT_W - (4 * gap)) / 5
    line(ctx, MARGIN, start_y - 12, PAGE_W - MARGIN, start_y - 12, RULE, 0.8)
    for index, (number, period, title, description) in enumerate(stages):
        x = MARGIN + index * (col_w + gap)
        if index:
            line(ctx, x - (gap / 2), start_y, x - (gap / 2), start_y + 184, RULE, 0.8)
        text(
            ctx,
            number,
            x,
            start_y,
            col_w,
            23,
            TEAL,
            HEAD_FONT,
            Pango.Weight.ULTRABOLD,
            0,
            0,
        )
        text(
            ctx,
            period,
            x,
            start_y + 39,
            col_w,
            6.4,
            PALE,
            BODY_FONT,
            Pango.Weight.MEDIUM,
            1.1,
            0,
        )
        text(
            ctx,
            title,
            x,
            start_y + 62,
            col_w,
            10.5,
            CHARCOAL,
            HEAD_FONT,
            Pango.Weight.BOLD,
            0,
            0.4,
        )
        text(ctx, description, x, start_y + 94, col_w - 2, 7.2, MUTED, leading=1.8)

    line(ctx, MARGIN, start_y + 198, PAGE_W - MARGIN, start_y + 198, RULE, 0.8)
    section_label(ctx, "04", "Decision gates", start_y + 230)
    gate_y = start_y + 260
    gate_w = (CONTENT_W - 18) / 2
    gates = [
        (
            "END OF MONTH ONE",
            "Baseline Reputation Report\nNarrative and source map\nPrioritized risk register\nApproved action plan",
        ),
        (
            "END OF MONTH TWO",
            "Remediation actions underway\nPositive asset roadmap\nMonitoring and triage live\nFirst executive report",
        ),
    ]
    for index, (title, items) in enumerate(gates):
        x = MARGIN + index * (gate_w + 18)
        rectangle(ctx, x, gate_y, gate_w, 157, PAPER, 0, SOFT_RULE, 0.8)
        line(ctx, x, gate_y, x + 31, gate_y, TEAL, 2)
        text(
            ctx,
            title,
            x + 17,
            gate_y + 18,
            gate_w - 34,
            6.8,
            TEAL_DARK,
            BODY_FONT,
            Pango.Weight.MEDIUM,
            1.4,
            0,
        )
        for item_index, item in enumerate(items.split("\n")):
            y = gate_y + 49 + item_index * 23
            line(ctx, x + 17, y + 5, x + 23, y + 5, TEAL, 1.2)
            text(ctx, item, x + 31, y, gate_w - 48, 8, CHARCOAL, leading=1)

    text(
        ctx,
        "Timing assumes prompt access to the client team and counsel. Active disputes may require a longer review window.",
        MARGIN,
        gate_y + 176,
        CONTENT_W,
        7,
        PALE,
        BODY_FONT,
        Pango.Weight.NORMAL,
        0,
        1.4,
    )


def measurement_page(ctx: cairo.Context) -> None:
    begin_page(ctx, 5)
    body_y = page_title(
        ctx,
        "Measure the environment, not a mood.",
        "A transparent 0–100 Reputation Health Score links visible outcomes to the evidence underneath them.",
        "04",
        "Measurement framework",
    )

    chart_y = body_y + 6
    left_w = 169
    right_x = MARGIN + 194
    right_w = CONTENT_W - 194
    rectangle(ctx, MARGIN, chart_y, left_w, 273, NAVY)
    text(
        ctx,
        "REPUTATION\nHEALTH SCORE",
        MARGIN + 18,
        chart_y + 20,
        left_w - 36,
        7,
        PALE,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        1.7,
        1.3,
    )
    center_x = MARGIN + (left_w / 2)
    center_y = chart_y + 139
    set_source(ctx, "#1B2941")
    ctx.set_line_width(10)
    ctx.arc(center_x, center_y, 49, math.pi * 0.78, math.pi * 2.22)
    ctx.stroke()
    set_source(ctx, TEAL)
    ctx.set_line_width(10)
    ctx.arc(center_x, center_y, 49, math.pi * 0.78, math.pi * 1.49)
    ctx.stroke()
    text(
        ctx,
        "0–100",
        center_x - 47,
        center_y - 18,
        94,
        22,
        WHITE,
        HEAD_FONT,
        Pango.Weight.ULTRABOLD,
        0,
        0,
        Pango.Alignment.CENTER,
    )
    text(
        ctx,
        "BASELINE SET\nIN WEEK TWO",
        center_x - 47,
        center_y + 17,
        94,
        6.3,
        PALE,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        1.3,
        1,
        Pango.Alignment.CENTER,
    )
    text(
        ctx,
        "Every movement is explained by the underlying URLs, sources, rankings, incidents and actions.",
        MARGIN + 18,
        chart_y + 222,
        left_w - 36,
        7.1,
        WARM_GREY,
        BODY_FONT,
        Pango.Weight.NORMAL,
        0,
        1.8,
    )

    components = [
        ("Search environment", 25),
        ("Narrative alignment", 20),
        ("Source-weighted sentiment", 15),
        ("Risk exposure control", 15),
        ("AI answer visibility", 10),
        ("Social and community risk", 10),
        ("Owned asset strength", 5),
    ]
    text(
        ctx,
        "WEIGHTED COMPONENTS",
        right_x,
        chart_y + 3,
        right_w,
        6.8,
        TEAL_DARK,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        1.6,
        0,
    )
    for index, (label, weight) in enumerate(components):
        y = chart_y + 31 + index * 33
        text(ctx, label, right_x, y, 180, 7.8, CHARCOAL, leading=1)
        text(
            ctx,
            f"{weight}%",
            right_x + right_w - 38,
            y,
            38,
            7.8,
            TEAL_DARK,
            BODY_FONT,
            Pango.Weight.BOLD,
            0,
            0,
            Pango.Alignment.RIGHT,
        )
        rectangle(ctx, right_x, y + 17, right_w, 4, SOFT_RULE)
        rectangle(ctx, right_x, y + 17, right_w * (weight / 25), 4, TEAL)

    section_label(ctx, "05", "Narrative progress", chart_y + 310)
    narrative_y = chart_y + 342
    cards = [
        (
            "01",
            "Top-20 presence",
            "Share of priority search results carrying one or more approved narrative pillars.",
        ),
        (
            "02",
            "AI answer accuracy",
            "Accuracy, citation quality and desired-fact inclusion across observable answer engines.",
        ),
        (
            "03",
            "Authority reinforcement",
            "High-quality third-party sources validating the desired narrative over time.",
        ),
    ]
    card_gap = 12
    card_w = (CONTENT_W - 2 * card_gap) / 3
    for index, (number, title, description) in enumerate(cards):
        x = MARGIN + index * (card_w + card_gap)
        rectangle(ctx, x, narrative_y, card_w, 125, PAPER, 0, SOFT_RULE, 0.8)
        text(
            ctx,
            number,
            x + 14,
            narrative_y + 14,
            30,
            8,
            TEAL,
            HEAD_FONT,
            Pango.Weight.ULTRABOLD,
            0,
            0,
        )
        text(
            ctx,
            title,
            x + 14,
            narrative_y + 39,
            card_w - 28,
            9.3,
            CHARCOAL,
            HEAD_FONT,
            Pango.Weight.BOLD,
            0,
            0,
        )
        text(ctx, description, x + 14, narrative_y + 67, card_w - 28, 7.2, MUTED, leading=1.6)

    text(
        ctx,
        "Illustrative framework. Final weights and narrative pillars are agreed during mobilization.",
        MARGIN,
        narrative_y + 142,
        CONTENT_W,
        6.8,
        PALE,
        BODY_FONT,
        Pango.Weight.NORMAL,
        0,
        1,
    )


def deep_dive_page(ctx: cairo.Context) -> None:
    begin_page(ctx, 6)
    body_y = page_title(
        ctx,
        "A response calibrated to the evidence.",
        "The deep dive separates genuine risk from noise, misinformation, privacy exposure and legitimate scrutiny.",
        "05",
        "Intelligence and remediation",
    )

    facets = [
        ("WHAT", "Claims, themes, evidence and narrative effect."),
        ("WHO", "Originators, validators and amplifiers using public evidence."),
        ("WHERE", "Search, news, social, reference, AI and privacy surfaces."),
        ("WHY", "Observable drivers with fact, inference and unknown kept distinct."),
    ]
    facet_y = body_y + 7
    gap = 10
    facet_w = (CONTENT_W - 3 * gap) / 4
    for index, (title, description) in enumerate(facets):
        x = MARGIN + index * (facet_w + gap)
        rectangle(ctx, x, facet_y, facet_w, 104, PAPER, 0, SOFT_RULE, 0.8)
        line(ctx, x, facet_y, x + 28, facet_y, TEAL, 2)
        text(
            ctx,
            title,
            x + 13,
            facet_y + 18,
            facet_w - 26,
            7,
            TEAL_DARK,
            BODY_FONT,
            Pango.Weight.MEDIUM,
            1.8,
            0,
        )
        text(ctx, description, x + 13, facet_y + 44, facet_w - 26, 7.3, CHARCOAL, leading=1.8)

    section_label(ctx, "06", "Lawful escalation ladder", facet_y + 139)
    ladder_y = facet_y + 171
    rectangle(ctx, MARGIN, ladder_y, CONTENT_W, 241, NAVY)
    steps = [
        ("01", "Preserve", "Capture URLs, timestamps, rankings, reach and archived evidence."),
        ("02", "Classify", "True, false, misleading, outdated, private, threatening or policy-violating."),
        ("03", "Correct", "Seek factual correction with documentation and approved language."),
        ("04", "Remove", "Use platform policy, privacy rights and search delisting where applicable."),
        ("05", "Escalate", "Involve counsel when content is materially false, unlawful or threatening."),
        ("06", "Strengthen", "Contextualize fixed results with accurate, higher-authority information."),
    ]
    inner_gap = 18
    step_w = (CONTENT_W - 40 - 2 * inner_gap) / 3
    for index, (number, title, description) in enumerate(steps):
        col = index % 3
        row = index // 3
        x = MARGIN + 20 + col * (step_w + inner_gap)
        y = ladder_y + 23 + row * 103
        if col:
            line(ctx, x - (inner_gap / 2), y, x - (inner_gap / 2), y + 75, "#26314A", 0.8)
        text(
            ctx,
            number,
            x,
            y,
            28,
            12,
            TEAL,
            HEAD_FONT,
            Pango.Weight.ULTRABOLD,
            0,
            0,
        )
        text(
            ctx,
            title,
            x + 33,
            y + 1,
            step_w - 33,
            9.3,
            WHITE,
            HEAD_FONT,
            Pango.Weight.BOLD,
            0,
            0,
        )
        text(ctx, description, x, y + 29, step_w, 7, WARM_GREY, leading=1.5)
        if row == 0:
            line(ctx, x, y + 89, x + step_w, y + 89, "#26314A", 0.8)

    text(
        ctx,
        "Critical but accurate journalism is treated as a communications matter, not a takedown target.",
        MARGIN,
        ladder_y + 258,
        CONTENT_W,
        7.4,
        TEAL_DARK,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        0,
        1,
    )


def monitoring_page(ctx: cairo.Context) -> None:
    begin_page(ctx, 7)
    body_y = page_title(
        ctx,
        "Monitoring becomes an operating system.",
        "Automation provides coverage and speed. Human analysts provide judgment before anything is escalated.",
        "06",
        "Monitoring and response",
    )

    pipeline_y = body_y + 9
    nodes = [
        "SOURCES",
        "NORMALIZE",
        "ENTITY MATCH",
        "CLASSIFY",
        "RISK SCORE",
        "ANALYST REVIEW",
        "ROUTE",
        "CASE",
        "REPORT",
    ]
    node_gap = 6
    node_w = (CONTENT_W - (8 * node_gap)) / 9
    for index, label in enumerate(nodes):
        x = MARGIN + index * (node_w + node_gap)
        fill = NAVY if index in (0, 5, 8) else PAPER
        label_color = WHITE if index in (0, 5, 8) else CHARCOAL
        rectangle(ctx, x, pipeline_y, node_w, 54, fill, 0, SOFT_RULE if fill == PAPER else None, 0.8)
        text(
            ctx,
            label,
            x + 4,
            pipeline_y + 18,
            node_w - 8,
            5.6,
            label_color,
            BODY_FONT,
            Pango.Weight.MEDIUM,
            0.6,
            0,
            Pango.Alignment.CENTER,
            2,
        )
        if index < len(nodes) - 1:
            line(ctx, x + node_w, pipeline_y + 27, x + node_w + node_gap, pipeline_y + 27, TEAL, 0.9)

    section_label(ctx, "07", "Alert coverage", pipeline_y + 91)
    alert_y = pipeline_y + 124
    alerts = [
        ("01", "Reputation", "High-authority mention\nNarrative spike\nSearch movement\nAI answer issue"),
        ("02", "Privacy", "Personal data exposure\nData broker listing\nDoxxing\nFamily safety signal"),
        ("03", "Identity", "Impersonation\nFraudulent account\nDeepfake\nDomain abuse"),
        ("04", "Security", "Credential leak\nThreat or harassment\nBreach mention\nPhysical risk signal"),
    ]
    alert_gap = 12
    alert_w = (CONTENT_W - 3 * alert_gap) / 4
    for index, (number, title, items) in enumerate(alerts):
        x = MARGIN + index * (alert_w + alert_gap)
        rectangle(ctx, x, alert_y, alert_w, 151, PAPER, 0, SOFT_RULE, 0.8)
        text(
            ctx,
            number,
            x + 13,
            alert_y + 14,
            28,
            8.5,
            TEAL,
            HEAD_FONT,
            Pango.Weight.ULTRABOLD,
            0,
            0,
        )
        text(
            ctx,
            title,
            x + 13,
            alert_y + 39,
            alert_w - 26,
            10.2,
            CHARCOAL,
            HEAD_FONT,
            Pango.Weight.BOLD,
            0,
            0,
        )
        for item_index, item in enumerate(items.split("\n")):
            y = alert_y + 70 + item_index * 18
            line(ctx, x + 13, y + 4, x + 18, y + 4, TEAL, 1.1)
            text(ctx, item, x + 25, y, alert_w - 38, 6.8, MUTED, leading=0.8)

    section_label(ctx, "08", "Triage targets", alert_y + 184)
    triage_y = alert_y + 217
    targets = [
        ("P1", "Immediate review", "Safety, doxxing, fast-moving allegations or high-authority publication."),
        ("P2", "Same business day", "Material but contained issues requiring analysis or coordination."),
        ("P3", "Managed queue", "Low-level mentions, routine search movement and watch items."),
    ]
    target_gap = 12
    target_w = (CONTENT_W - 2 * target_gap) / 3
    for index, (priority, title, description) in enumerate(targets):
        x = MARGIN + index * (target_w + target_gap)
        text(
            ctx,
            priority,
            x,
            triage_y,
            30,
            9,
            TEAL_DARK,
            HEAD_FONT,
            Pango.Weight.ULTRABOLD,
            0,
            0,
        )
        text(
            ctx,
            title,
            x + 36,
            triage_y,
            target_w - 36,
            8.7,
            CHARCOAL,
            HEAD_FONT,
            Pango.Weight.BOLD,
            0,
            0,
        )
        text(ctx, description, x, triage_y + 28, target_w, 7, MUTED, leading=1.4)

    text(
        ctx,
        "Exact coverage, response windows and out-of-hours arrangements are confirmed during Stage 0.",
        MARGIN,
        triage_y + 89,
        CONTENT_W,
        6.8,
        PALE,
        leading=1,
    )


def operations_page(ctx: cairo.Context) -> None:
    begin_page(ctx, 8)
    body_y = page_title(
        ctx,
        "Continuous protection, with clear ownership.",
        "The subscription combines a predictable operating cadence with defined legal, PR, security and client approvals.",
        "07",
        "Long-term operations",
    )

    cadence = [
        ("DAILY", "Automated monitoring\nHigh-risk alert review\nTriage queue management"),
        ("WEEKLY", "Narrative movement\nSearch changes\nRemediation and PR review"),
        ("MONTHLY", "Health score report\nExecutive summary\nRisk and opportunity register"),
        ("QUARTERLY", "Strategy refresh\nSearch and AI audit\nPrivacy sweep and exercise"),
    ]
    cadence_y = body_y + 4
    gap = 10
    col_w = (CONTENT_W - 3 * gap) / 4
    for index, (period, items) in enumerate(cadence):
        x = MARGIN + index * (col_w + gap)
        rectangle(ctx, x, cadence_y, col_w, 145, PAPER, 0, SOFT_RULE, 0.8)
        line(ctx, x, cadence_y, x + 29, cadence_y, TEAL, 2)
        text(
            ctx,
            period,
            x + 13,
            cadence_y + 18,
            col_w - 26,
            7.1,
            TEAL_DARK,
            BODY_FONT,
            Pango.Weight.MEDIUM,
            1.7,
            0,
        )
        for item_index, item in enumerate(items.split("\n")):
            y = cadence_y + 51 + item_index * 25
            line(ctx, x + 13, y + 4, x + 18, y + 4, TEAL, 1.1)
            text(ctx, item, x + 25, y, col_w - 38, 6.9, CHARCOAL, leading=1.2)

    section_label(ctx, "08", "Operating model", cadence_y + 178)
    ops_y = cadence_y + 211
    half_w = (CONTENT_W - 18) / 2
    groups = [
        (
            "HAWK CORE TEAM",
            [
                "Engagement lead and intelligence analyst",
                "OSINT / digital risk analyst",
                "SEO and content strategist",
                "Privacy operations and technical lead",
            ],
        ),
        (
            "CLIENT ECOSYSTEM",
            [
                "Principal or delegated decision-maker",
                "Legal counsel and PR partner",
                "Family office and executive protection",
                "Cyber, corporate and local advisers",
            ],
        ),
    ]
    for index, (title, items) in enumerate(groups):
        x = MARGIN + index * (half_w + 18)
        text(
            ctx,
            title,
            x,
            ops_y,
            half_w,
            6.9,
            TEAL_DARK,
            BODY_FONT,
            Pango.Weight.MEDIUM,
            1.7,
            0,
        )
        line(ctx, x, ops_y + 22, x + half_w, ops_y + 22, RULE, 0.8)
        for item_index, item in enumerate(items):
            y = ops_y + 39 + item_index * 24
            text(
                ctx,
                f"{item_index + 1:02d}",
                x,
                y,
                24,
                7.1,
                TEAL,
                HEAD_FONT,
                Pango.Weight.ULTRABOLD,
                0,
                0,
            )
            text(ctx, item, x + 30, y, half_w - 30, 7.3, CHARCOAL, leading=1)

    guard_y = ops_y + 145
    rectangle(ctx, MARGIN, guard_y, CONTENT_W, 119, NAVY)
    text(
        ctx,
        "GOVERNANCE",
        MARGIN + 20,
        guard_y + 18,
        110,
        6.8,
        TEAL,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        1.8,
        0,
    )
    text(
        ctx,
        "Lawful. Accurate. Proportionate. Discreet.",
        MARGIN + 20,
        guard_y + 42,
        472,
        14.2,
        WHITE,
        HEAD_FONT,
        Pango.Weight.BOLD,
        0,
        0,
    )
    text(
        ctx,
        "Written authority, data minimization, least-privilege access, evidence retention and human approval for sensitive actions.",
        MARGIN + 20,
        guard_y + 76,
        475,
        7.8,
        WARM_GREY,
        BODY_FONT,
        Pango.Weight.NORMAL,
        0,
        1.8,
    )


def close_page(ctx: cairo.Context) -> None:
    rectangle(ctx, 0, 0, PAGE_W, PAGE_H, NAVY)
    draw_logo(ctx, ASSET_DIR / "hawk-logo-light.png", MARGIN, 30, 138)
    text(
        ctx,
        "PRIVACY &\nREPUTATION.",
        PAGE_W - 130,
        31,
        90,
        7.2,
        PALE,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        2.2,
        1.6,
        Pango.Alignment.RIGHT,
    )
    text(
        ctx,
        "REPUTATION.",
        PAGE_W - 130,
        42,
        90,
        7.2,
        TEAL,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        2.2,
        0,
        Pango.Alignment.RIGHT,
    )
    line(ctx, MARGIN, 112, MARGIN + 29, 112, TEAL, 1.6)
    text(
        ctx,
        "08   ·   PROPOSED ENGAGEMENT",
        MARGIN + 39,
        107,
        300,
        7,
        PALE,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        2,
        0,
    )
    text(
        ctx,
        "A reputation program built to hold up under scrutiny.",
        MARGIN,
        151,
        515,
        31,
        WHITE,
        HEAD_FONT,
        Pango.Weight.ULTRABOLD,
        0,
        0,
    )
    text(
        ctx,
        "The recommended starting point is an eight-week mobilization followed by a continuous protection retainer.",
        MARGIN,
        265,
        470,
        9.5,
        WARM_GREY,
        BODY_FONT,
        Pango.Weight.NORMAL,
        0,
        2.5,
    )

    line(ctx, MARGIN, 337, PAGE_W - MARGIN, 337, "#30384D", 0.8)
    offers = [
        ("01", "WEEKS 0–4", "Foundation assessment", "Baseline, narrative map, risk register and approved action plan."),
        ("02", "WEEKS 5–8", "Active protection launch", "Remediation, asset roadmap, monitoring MVP and response playbooks."),
        ("03", "MONTH 3+", "Continuous protection", "Always-on coverage, reporting, incident response and strategy refresh."),
    ]
    offer_y = 363
    gap = 16
    offer_w = (CONTENT_W - 2 * gap) / 3
    for index, (number, period, title, description) in enumerate(offers):
        x = MARGIN + index * (offer_w + gap)
        text(
            ctx,
            number,
            x,
            offer_y,
            35,
            17,
            TEAL,
            HEAD_FONT,
            Pango.Weight.ULTRABOLD,
            0,
            0,
        )
        text(
            ctx,
            period,
            x,
            offer_y + 33,
            offer_w,
            6.2,
            PALE,
            BODY_FONT,
            Pango.Weight.MEDIUM,
            1.2,
            0,
        )
        text(
            ctx,
            title,
            x,
            offer_y + 57,
            offer_w,
            10.2,
            WHITE,
            HEAD_FONT,
            Pango.Weight.BOLD,
            0,
            0.5,
        )
        text(ctx, description, x, offer_y + 94, offer_w, 7.2, WARM_GREY, leading=1.8)

    next_y = 550
    rectangle(ctx, MARGIN, next_y, CONTENT_W, 107, "#101A33")
    text(
        ctx,
        "NEXT STEP",
        MARGIN + 20,
        next_y + 18,
        100,
        6.8,
        TEAL,
        BODY_FONT,
        Pango.Weight.MEDIUM,
        1.8,
        0,
    )
    text(
        ctx,
        "Confidential scoping workshop",
        MARGIN + 20,
        next_y + 44,
        245,
        14.5,
        WHITE,
        HEAD_FONT,
        Pango.Weight.BOLD,
        0,
        0,
    )
    text(
        ctx,
        "Confirm entities, jurisdictions, narrative objectives, red lines and client-side decision-makers.",
        MARGIN + 282,
        next_y + 39,
        228,
        7.7,
        WARM_GREY,
        BODY_FONT,
        Pango.Weight.NORMAL,
        0,
        1.8,
    )
    text(
        ctx,
        "We commit to evidence quality, response discipline and transparent reporting. Outcomes controlled by publishers, platforms and search engines cannot be guaranteed.",
        MARGIN,
        682,
        CONTENT_W,
        6.6,
        PALE,
        BODY_FONT,
        Pango.Weight.NORMAL,
        0,
        1.5,
    )
    footer(ctx, 9, dark=True)


def build() -> None:
    prepare_assets()
    surface = cairo.PDFSurface(str(OUTPUT_PDF), PAGE_W, PAGE_H)
    surface.set_metadata(cairo.PDF_METADATA_TITLE, "HAWK — Private Reputation Protection Proposal")
    surface.set_metadata(cairo.PDF_METADATA_AUTHOR, "HAWK Group")
    surface.set_metadata(cairo.PDF_METADATA_SUBJECT, "Confidential proposal")
    ctx = cairo.Context(surface)

    pages = [
        cover_page,
        brief_page,
        architecture_page,
        timeline_page,
        measurement_page,
        deep_dive_page,
        monitoring_page,
        operations_page,
        close_page,
    ]
    for index, draw_page in enumerate(pages):
        draw_page(ctx)
        if index < len(pages) - 1:
            ctx.show_page()
    surface.finish()


if __name__ == "__main__":
    build()
    print(OUTPUT_PDF)
