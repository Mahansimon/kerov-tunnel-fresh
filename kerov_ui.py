"""Shared, offline-first presentation primitives for Kerov's terminal UI.

This module deliberately has no networking, subprocess, configuration or
persistent state. Renderers format the measurements supplied by callers, with
missing values shown as unavailable, never as fabricated zeroes.
"""
from __future__ import annotations

import math
import os

from rich import box
from rich.console import Group
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich.theme import Theme


def ascii_mode(console) -> bool:
    if os.environ.get("KEROV_ASCII") == "1" or os.environ.get("TERM") == "dumb":
        return True
    try:
        "✓│█".encode(console.encoding)
    except (UnicodeError, LookupError):
        return True
    return False


def glyph(console, unicode, ascii):
    return ascii if ascii_mode(console) else unicode


def palettes(console):
    if console.color_system not in ("256", "truecolor"):
        return {
            "copper": ("yellow", "bright_black", "bright_white", "white"),
            "amber": ("bright_yellow", "yellow", "bright_white", "white"),
            "wine": ("bright_magenta", "magenta", "bright_white", "white"),
            "contrast": ("bright_white", "bright_black", "bright_white", "white"),
        }
    return {
        "copper": ("#ffb341", "#6e5635", "#f4f4f5", "#a5a9b5"),
        "amber": ("#ffca4b", "#8b6a36", "#fff8e1", "#bebac3"),
        "wine": ("#ff9aa8", "#9e4e5d", "#fff2df", "#d8b8b8"),
        "contrast": ("bright_white", "bright_black", "bright_white", "white"),
    }


def semantic_colors(console):
    if console.color_system in ("256", "truecolor"):
        return ("#54e881", "#ff777d", "#ffd16a", "#25dceb", "#be91ff")
    return ("green", "red", "yellow", "cyan", "magenta")


def theme(accent, divider, cream, ok, bad, warn, down, up):
    # The existing semantic markup in every menu inherits this palette.
    return Theme({
        "cyan": down, "bold cyan": f"bold {down}",
        "magenta": up, "bold magenta": f"bold {up}",
        "green": ok, "bold green": f"bold {ok}",
        "red": bad, "bold red": f"bold {bad}",
        "yellow": warn, "bold yellow": f"bold {warn}",
        "prompt": f"bold {cream}", "prompt.choices": f"bold {accent}",
        "prompt.default": f"bold {warn}", "prompt.invalid": bad,
        "prompt.invalid.choice": bad, "status.spinner": accent, "rule.line": divider,
    })


def frame(console, body, *, divider, ok, bad, warn, accent, **options):
    border = options.pop("border_style", "")
    options["border_style"] = {"red": bad, "yellow": warn, "green": ok,
                               "cyan": accent}.get(border, border or divider)
    # Ignore older ad-hoc box choices so all CLI cards share a single frame.
    options["box"] = box.ASCII if ascii_mode(console) else box.ROUNDED
    options.setdefault("title_align", "left")
    options.setdefault("padding", (0, 1))
    options.setdefault("safe_box", True)
    return Panel(body, **options)


def rule(console, *args, **options):
    if ascii_mode(console):
        options["characters"] = "-"
    else:
        options.setdefault("characters", "─")
    return Rule(*args, **options)


def table(console, *args, **options):
    if ascii_mode(console):
        options["box"] = box.ASCII
    else:
        options.setdefault("box", box.SIMPLE_HEAD)
    options.setdefault("safe_box", True)
    return Table(*args, **options)


def menu_cell(console, code, name, desc, *, accent, cream, muted, bad, danger=False):
    bracket_a, bracket_b = glyph(console, "‹", "["), glyph(console, "›", "]")
    line = Text(f" {bracket_a}{code.upper():>2}{bracket_b} ", style=f"bold {accent}")
    line.append(name, style=f"bold {bad if danger else cream}")
    if desc:
        line.append(f"   {glyph(console, '·', '-')}   {desc}", style=muted)
    return line


def progress(console, value, total, *, accent, muted, width=20):
    ratio = max(0.0, min(1.0, value / total)) if total else 0.0
    filled = round(ratio * width)
    complete, remainder = ("#", ".") if ascii_mode(console) else ("▰", "▱")
    line = Text("[", style=muted)
    line.append(complete * filled, style=f"bold {accent}")
    line.append(remainder * (width - filled), style=muted)
    line.append("]", style=muted)
    return line


def fmt(value, decimals=1):
    """Values may be absent until the actual corresponding probe completes."""
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return "--"
    return f"{value:.{decimals}f}"


def pair(down, up, *, down_color, up_color, muted, unit=""):
    line = Text(fmt(down), style=f"bold {down_color}")
    line.append(" / ", style=muted)
    line.append(fmt(up), style=f"bold {up_color}")
    if unit:
        line.append(" " + unit, style=muted)
    return line


def badge(console, label, *, accent, muted, ok, bad, warn, down, up):
    symbol, color = {
        "QUEUED": ("○", muted), "SKIPPED": ("–", muted),
        "SETUP": ("●", accent), "WARMUP": ("●", accent),
        "WAITING ECHO": ("●", warn), "ECHO": ("●", warn), "UDP ECHO": ("●", warn),
        "DOWNLOAD": ("↓", down), "UPLOAD": ("↑", up),
        "OK": ("✓", ok), "UNSTABLE": ("!", warn), "TCP ONLY": ("!", warn),
        "UDP ONLY": ("!", warn), "NO ECHO": ("×", bad), "START FAIL": ("×", bad),
    }.get(label, ("●", muted))
    replacement = {"○": "o", "–": "-", "●": "*", "↓": "v", "↑": "^", "✓": "+", "×": "x"}.get(symbol, symbol)
    return Text(f"{glyph(console, symbol, replacement)} {label}", style=f"bold {color}")


def metric(label, number, unit, tone, muted, *, decimals=1):
    line = Text(label, style=f"bold {tone}")
    line.append("\n" + fmt(number, decimals), style=f"bold {tone}")
    if number is not None:
        line.append(" " + unit, style=muted)
    return line


def benchmark_board(console, title, cases, rows, current, completed, terminal_states, *,
                    version, accent, divider, cream, muted, ok, bad, warn, down, up, compact=False):
    """Live compact and wide layouts fed only by BenchmarkBoard's own state."""
    color = dict(accent=accent, muted=muted, ok=ok, bad=bad, warn=warn, down=down, up=up)
    frames = dict(divider=divider, ok=ok, bad=bad, warn=warn, accent=accent)
    total = len(rows)
    narrow = compact or console.width < 68
    short = console.height < 21 or (narrow and console.height < 29)
    divider_glyph = glyph(console, "·", "-")
    heading_title = title.replace("·", "-") if ascii_mode(console) else title
    head = Text(f"[K] KEROV {version} | {heading_title}", style=f"bold {accent}")
    if total == 0:
        return frame(console, Group(head, Text("No benchmark cases selected", style=muted)), **frames)
    current_row = rows[current]
    current_status = current_row["status"]
    verifying = "VERIFY" in title.upper()
    stage = "Verify" if verifying else ("Prepare" if current_status in {"QUEUED", "SETUP", "WARMUP"} and completed == 0 else "Measure")
    stage_line = Text()
    for index, name in enumerate(("Prepare", "Measure", "Verify"), 1):
        if index > 1:
            stage_line.append(" " if narrow else "  " + divider_glyph + "  ", style=muted)
        state = ("done" if (name, stage) in {("Prepare", "Measure"), ("Prepare", "Verify"), ("Measure", "Verify")} else
                 "active" if name == stage else "pending")
        symbol = {"done": glyph(console, "✓", "+"), "active": glyph(console, "●", "*"), "pending": glyph(console, "○", "o")}[state]
        phase_label = name if not narrow else {"Prepare": "Prep", "Measure": "Test", "Verify": "Verify"}[name]
        stage_line.append(f"{index:02} {phase_label} {symbol}", style=f"bold { {'done': ok, 'active': accent, 'pending': muted}[state] }")
    count = Text(f"{completed}/{total} complete  {round(100*completed/total)}%", style=f"bold {cream}")
    count.append(" ")
    count.append_text(progress(console, completed, total, accent=accent, muted=muted, width=8 if narrow else 20))
    count.append("\n")
    count.append_text(stage_line)
    engine, transport, direction = cases[current]
    active = Text(f"TEST {current+1} {divider_glyph} {engine} / {transport}", style=f"bold {accent}")
    active.append(f" {divider_glyph} {direction}", style=muted)
    if current_row.get("round"):
        active.append(f" {divider_glyph} Round {current_row['round']}", style=cream)
    active.append("\n")
    active.append_text(badge(console, current_status, **color))
    if current_row.get("echo"):
        active.append(f" {divider_glyph} Echo {current_row['echo']}", style=muted)
    if current_row.get("carrierPort"):
        active.append(f" {divider_glyph} Carrier {current_row['carrierPort']}", style=muted)
    if current_row.get("livePhase") and current_row.get("liveRate") is not None and current_status not in terminal_states:
        phase = current_row["livePhase"]
        active.append(f"\nLive {phase.lower()} " + ("(warmup) " if current_row.get("warming") else "")
                      + fmt(current_row["liveRate"]) + " Mbps", style=down if phase == "DOWNLOAD" else up)
        active.append(" ")
        active.append_text(progress(console, current_row.get("liveProgress", 0), 1, accent=accent, muted=muted, width=6 if narrow else 12))
    metric_specs = ((glyph(console, "↓ DOWN", "DL"), "mbps", "Mbps", down),
                    (glyph(console, "↑ UP", "UL"), "ul_mbps", "Mbps", up),
                    ("RTT", "rtt", "ms", cream), ("LOSS", "loss", "%", warn), ("JITTER", "jitter", "ms", cream))
    metrics = Table.grid(padding=(0, 1), expand=True)
    if narrow:
        for _ in range(2): metrics.add_column(ratio=1)
        for pos in range(0, len(metric_specs), 2):
            cells = [metric(label, current_row.get(key), unit, tone, muted) for label, key, unit, tone in metric_specs[pos:pos+2]]
            metrics.add_row(*(cells + [Text("")] * (2-len(cells))))
    else:
        for _ in metric_specs: metrics.add_column(ratio=1)
        metrics.add_row(*(metric(label, current_row.get(key), unit, tone, muted) for label, key, unit, tone in metric_specs))
    # Keep the active row visible and retain the useful adjacent terminal results.
    limit = min(total, max(1, (console.height - (24 if narrow else 20)) // (2 if narrow else 1)), 5)
    start = max(0, min(current - limit // 2, total - limit))
    end = start + limit
    if narrow:
        result_rows = []
        for idx in range(start, end):
            en, tr, _ = cases[idx]; row = rows[idx]
            result = Text(f"{glyph(console, '›', '>') if idx==current else ' '} {idx+1:>3} {en}/{tr} ", style=cream)
            result.append_text(badge(console, row["status"], **color))
            result.append("\n    ")
            result.append_text(pair(row.get("mbps"), row.get("ul_mbps"), down_color=down, up_color=up, muted=muted, unit="Mbps"))
            result_rows.append(result)
        recent = Group(*result_rows)
    else:
        recent = table(console, expand=True, border_style=divider, header_style=f"bold {cream}", padding=(0, 1))
        recent.add_column("#", justify="right", no_wrap=True, style=muted)
        recent.add_column("Engine / Transport", ratio=2)
        recent.add_column("Status", no_wrap=True)
        recent.add_column(glyph(console, "↓ / ↑ Mbps", "DL / UL Mbps"), justify="right", no_wrap=True)
        if console.width >= 90:
            recent.add_column("RTT", justify="right", no_wrap=True)
            recent.add_column("Loss", justify="right", no_wrap=True)
        for idx in range(start, end):
            en, tr, direction = cases[idx]; row = rows[idx]
            name = Text(f"{en} / {tr}", style=f"bold {cream}" if idx == current else cream)
            name.append(f" {divider_glyph} {direction}", style=muted)
            cells = [str(idx+1), name, badge(console, row["status"], **color),
                     pair(row.get("mbps"), row.get("ul_mbps"), down_color=down, up_color=up, muted=muted)]
            if console.width >= 90:
                cells.extend([fmt(row.get("rtt")), fmt(row.get("loss"))])
            recent.add_row(*cells)
    if short:
        # Constrained mobile terminals cannot display the full live dashboard.
        # Preserve stage, active case, actual measurements and cancellation hint.
        current_values = Text.assemble(
            pair(current_row.get("mbps"), current_row.get("ul_mbps"), down_color=down, up_color=up, muted=muted, unit="Mbps"),
            (f"  RTT {fmt(current_row.get('rtt'))}  Loss {fmt(current_row.get('loss'))}", muted))
        adjacent = []
        if console.height >= 20:
            adjacent_idx = current - 1 if current > 0 else (1 if total > 1 else None)
            if adjacent_idx is not None:
                case = cases[adjacent_idx]
                adjacent.append(Text.assemble((f"{adjacent_idx+1}. {case[0]}/{case[1]} ", muted),
                                              badge(console, rows[adjacent_idx]["status"], **color)))
        return Group(head, count, active, current_values, *adjacent, Text("Ctrl+C Cancel", style=muted))
    return Group(frame(console, Group(head, count), **frames, border_style=accent, title="LIVE SESSION"),
                 frame(console, Group(active, metrics), **frames, border_style=accent, title="CURRENT TEST"),
                 frame(console, recent, **frames, title=f"RECENT {divider_glyph} {start+1}-{end}"),
                 Text("Ctrl+C Cancel safely", style=muted))
