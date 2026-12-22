"""Shared, offline-first presentation primitives for Kerov's terminal UI.

This module deliberately has no networking, subprocess, configuration or
persistent state. Renderers format the measurements supplied by callers, with
missing values shown as unavailable, never as fabricated zeroes.
"""
from __future__ import annotations

import math
import os

from rich import box
from rich.align import Align
from rich.console import Group
from rich.cells import cell_len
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
            "copper": ("bright_cyan", "cyan", "bright_white", "white"),
            "teal": ("bright_cyan", "cyan", "bright_white", "white"),
            "amber": ("bright_yellow", "yellow", "bright_white", "white"),
            "wine": ("bright_magenta", "magenta", "bright_white", "white"),
            "contrast": ("bright_white", "bright_black", "bright_white", "white"),
        }
    return {
        "copper": ("#46f1d8", "#9fe4e5", "#f5f7fb", "#9ebedc"),
        "teal": ("#46f1d8", "#9fe4e5", "#f5f7fb", "#9ebedc"),
        "amber": ("#ffca4b", "#8b6a36", "#fff8e1", "#bebac3"),
        "wine": ("#ff9aa8", "#9e4e5d", "#fff2df", "#d8b8b8"),
        "contrast": ("bright_white", "bright_black", "bright_white", "white"),
    }


def semantic_colors(console):
    if console.color_system in ("256", "truecolor"):
        return ("#4af1cf", "#ff777d", "#ffae46", "#39efd8", "#d37af5")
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
    complete, remainder = (("#", ".") if ascii_mode(console) else
                           ("▮", "▮" if console.color_system else "░"))
    line = Text("[", style=muted)
    line.append(complete * filled, style=f"bold {accent}")
    empty_color = "#334b64" if console.color_system in ("256", "truecolor") else "bright_black"
    line.append(remainder * (width - filled), style=empty_color)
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


K_LOGO = (
    "▀▀▀     ▀▀▀", "▀▀▀   ▀▀▀", "▀▀▀ ▀▀▀", "▀▀▀▀▀▀", "▀▀▀ ▀▀▀", "▀▀▀   ▀▀▀", "▀▀▀     ▀▀▀",
)
MENU_GROUPS = (
    ("CONNECT", "Tunnels & access", ("01", "02")),
    ("OBSERVE", "Performance & health", ("03", "04", "05")),
    ("SYSTEM", "Maintenance & management", ("06", "07", "08", "09")),
    ("OPTIMIZE", "Updates, routing & speed", ("10", "11", "12")),
)
MENU_ICONS = {
    "01": ("➜", ">"), "02": ("▱", "="), "03": ("∿", "~"), "04": ("▣", "#"),
    "05": ("◇", "o"), "06": ("⚙", "*"), "07": ("▤", "="), "08": ("×", "x"),
    "09": ("⊡", "#"), "10": ("↻", "r"), "11": ("⊞", "+"), "12": ("◴", "o"),
}
MENU_HOTKEYS = dict(zip((f"{n:02}" for n in range(1,13)), "CMBLWDSRPUGV"))


def selected_style(console, warn):
    return f"bold black on {warn}" if console.color_system in ("256", "truecolor") else "bold black on yellow"


def brand_banner(console, version, status_line, *, accent, cream, muted, compact=False):
    title = Text("KEROV", style=f"bold {cream}")
    title.append(" / ", style=accent)
    title.append("CONTROL CENTER", style=f"bold {accent}")
    title.append(f"\n{version}  {glyph(console, '///', '///')}", style=muted)
    title.append("\n")
    title.append_text(status_line)
    if compact or console.width < 52 or console.height < 30 or ascii_mode(console):
        return Text.assemble(("[K] ", f"bold {accent}"), title)
    body = Table.grid(padding=(0, 1), expand=True)
    body.add_column(width=12)
    body.add_column(width=1)
    body.add_column(ratio=1)
    body.add_row(Text("\n".join(K_LOGO), style=f"bold {accent}"),
                 Text("\n".join(["│"] * len(K_LOGO)), style=accent),
                 Align(title, vertical="middle"))
    return body


def gauge(console, label, value, *, accent, cream, muted, width=8):
    line = Text(label, style=f"bold {muted}")
    line.append(" ")
    if value is not None:
        line.append_text(progress(console, value, 100, accent=accent, muted=muted, width=width))
        line.append(" ")
        line.append(fmt(value, 0) + "%", style=f"bold {cream}")
    else:
        line.append("--", style=muted)
    return line


def dashboard_header(console, version, status_line, *, uptime, cpu, memory, disk, tunnels,
                     rx, tx, metadata, accent, divider, cream, muted, ok, bad, warn, down, up, compact=False):
    """The control center header uses measured host statistics; absent data is --."""
    frames = dict(divider=divider, ok=ok, bad=bad, warn=warn, accent=accent)
    title = brand_banner(console, version, status_line, accent=accent, cream=cream, muted=muted, compact=compact)
    if console.height<32:
        slim=Text.assemble(("[K] KEROV / ",f"bold {cream}"),("CONTROL CENTER",f"bold {accent}"),("\n",muted),status_line)
        stats=Text(f"CPU {fmt(cpu,0)}% · MEM {fmt(memory,0)}% · DISK {fmt(disk,0)}%",style=muted)
        if ascii_mode(console):stats=Text(stats.plain.replace("·","-"),style=muted)
        net=Text("NET ",style=muted);net.append_text(pair(rx,tx,down_color=down,up_color=up,muted=muted,unit="Mb/s"))
        if console.height<23:
            # Keep the short-terminal picker visible; telemetry remains available through Live Monitor.
            return Group(slim,stats,net)
        uptime_line=Text(f"UP {uptime or '--'}  TUN {tunnels}",style=muted)
        return Group(slim,stats,net,uptime_line)
    g = Table.grid(expand=True, padding=(0,1))
    narrow = compact or console.width < 58
    for _ in range(2 if narrow else 3): g.add_column(ratio=1)
    up_time = Text.assemble(("UP ", f"bold {muted}"), (uptime or "--", cream))
    tun = Text.assemble(("TUN ", f"bold {muted}"), (str(tunnels), cream))
    traffic = Text("NET ", style=f"bold {muted}")
    traffic.append_text(pair(rx, tx, down_color=down, up_color=up, muted=muted, unit="Mb/s"))
    bar = 4 if narrow else 8
    gauges = [gauge(console, label, value, accent=accent, cream=cream, muted=muted, width=bar)
              for label,value in (("CPU",cpu),("MEM",memory),("DISK",disk))]
    if narrow:
        g.add_row(up_time, tun)
        g.add_row(*gauges[:2]); g.add_row(gauges[2], Text(""))
        # Wide traffic numbers need a full line in a narrow terminal.
        status = Group(g, traffic, metadata)
    else:
        g.add_row(up_time, gauges[0], gauges[1])
        g.add_row(tun, traffic, gauges[2]); status=Group(g,metadata)
    return Group(frame(console,title,**frames,border_style=accent),frame(console,status,**frames))


def navigation_line(console, code, name, desc, *, selected, accent, cream, muted, warn, width=None, show_hotkey=True):
    hotkey = MENU_HOTKEYS.get(code)
    icon = glyph(console,*MENU_ICONS.get(code,("›", ">")))
    if selected: icon=glyph(console,"➜",">")
    prefix=f" {icon}  {code}  "
    raw=prefix+name
    style=selected_style(console,warn) if selected else cream
    line = Text(raw, style=style, no_wrap=True, overflow="ellipsis")
    if not selected:
        line.stylize(f"bold {accent}", 0,len(prefix))
    if show_hotkey and hotkey and width and cell_len(raw)+5<=width:
        gap=width-cell_len(raw)-len(hotkey)-3
        line.append(" "*max(1,gap)+f"[{hotkey}]",style=style if selected else muted)
    if selected and width and line.cell_len<width:
        line.pad_right(width-line.cell_len)
    return line


def main_navigation(console, items, *, selected, accent, divider, cream, muted, ok, bad, warn, compact=False):
    frames=dict(divider=divider,ok=ok,bad=bad,warn=warn,accent=accent)
    lookup={item[0]:item for item in items}
    framed = console.width>=44 and console.height>=27 and not compact
    groups=[]
    if console.height<23:
        order=[code for _,_,codes in MENU_GROUPS for code in codes if code in lookup]
        if not order:return Group()
        index=order.index(selected) if selected in order else 0
        count=min(len(order),max(3,console.height-10))
        start=max(0,min(index-count//2,len(order)-count))
        title=Text(f"CONTROL MENU {start+1}-{start+count}/{len(order)}",style=f"bold {accent}")
        return Group(rule(console,title,style=divider,align="left"),*(navigation_line(console,*lookup[code],selected=code==selected,accent=accent,cream=cream,muted=muted,warn=warn,width=console.width) for code in order[start:start+count]))
    for group,subtitle,codes in MENU_GROUPS:
        title = Text(group,style=f"bold {accent}")
        if console.width>=48: title.append(f"  {glyph(console,'—','-')}  {subtitle}",style=muted)
        box_width=max(1,console.width-(4 if framed else 0))
        rows=[navigation_line(console,*lookup[code],selected=code==selected,accent=accent,cream=cream,muted=muted,
                              warn=warn,width=box_width) for code in codes if code in lookup]
        if framed:
            groups.append(frame(console,Group(*rows),**frames,title=title))
        else:
            groups.extend([rule(console,title,style=divider,align="left"),*rows])
    return Group(*groups)


def chart(console, samples, *, tone, muted, width=34, height=3):
    """A relative bar history, based solely on measured samples, not interpolation."""
    values=[v for v in samples if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>=0][-max(1,width//2):]
    if not values:
        return Text("Awaiting samples",style=muted)
    peak=max(values) or 1.0
    palette=" .:-=+*#" if ascii_mode(console) else " ▁▂▃▄▅▆▇█"
    levels=[int(round(v/peak*height*8)) for v in values]
    bar_width=max(1,min(3,(width-len(levels)+1)//len(levels)))
    rows=[]
    for row in reversed(range(height)):
        chars=[]
        for level in levels:
            n=max(0,min(8,level-row*8))
            chars.append((palette[min(n,len(palette)-1)] if n else " ")*bar_width)
        rows.append(" ".join(chars).ljust(width))
    return Text("\n".join(rows),style=f"bold {tone}",no_wrap=True)


def benchmark_board(console, title, cases, rows, current, completed, terminal_states, *,
                    version, accent, divider, cream, muted, ok, bad, warn, down, up, compact=False, recent_indices=None):
    """Live benchmark console: real measurements and samples only."""
    color = dict(accent=accent, muted=muted, ok=ok, bad=bad, warn=warn, down=down, up=up)
    frames = dict(divider=divider, ok=ok, bad=bad, warn=warn, accent=accent)
    total = len(rows)
    narrow = compact or console.width < 68
    short = console.height < 22 or (narrow and console.height < 30)
    sep = glyph(console,"·","-")
    heading_title = title.replace("·", "-") if ascii_mode(console) else title
    head=Text("/// ",style=f"bold {accent}")
    if console.width>=90:
        inner_width=console.width-16
        left_pad=max(1,(inner_width-23)//2)
        strip=Text(" "*left_pad+"SMART BENCHMARK "+sep+" ",style=f"bold black on {accent}")
        strip.append("LIVE",style=f"bold {up} on {accent}")
        strip.pad_right(max(1,inner_width-strip.cell_len))
        head.append_text(strip);head.append(" ///",style=f"bold {accent}")
        head.append(f"\nKEROV {version}",style=muted)
    else:
        head.append(" SMART BENCHMARK ",style=f"bold black on {accent}")
        head.append(f" {sep} LIVE ",style=f"bold {up}");head.append("///",style=f"bold {accent}")
    if "SMART BENCHMARK" != heading_title.upper():
        head.append(f"\n{heading_title}",style=muted)
    if not total:
        return frame(console,Group(head,Text("No benchmark cases selected",style=muted)),**frames)
    row=rows[current]
    status=row["status"]
    stage = "Verify" if "VERIFY" in title.upper() else ("Prepare" if status in {"QUEUED","SETUP","WARMUP"} and completed==0 else "Measure")
    count=Text(f"{completed}/{total} complete  {round(100*completed/total)}%  ",style=f"bold {cream}")
    count.append_text(progress(console,completed,total,accent=accent,muted=muted,width=8 if narrow else min(34,max(14,console.width-38))))
    steps=[]
    for i,name in enumerate(("Prepare","Measure","Verify"),1):
        before=(name,stage) in {("Prepare","Measure"),("Prepare","Verify"),("Measure","Verify")}
        tone=ok if before else warn if name==stage else muted
        symbol=glyph(console,"✓","+") if before else glyph(console,"●","*") if name==stage else glyph(console,"○","o")
        idx=glyph(console,("①","②","③")[i-1],str(i))
        step=Text(f"{idx} {name if not narrow else {'Prepare':'Prep','Measure':'Test','Verify':'Verify'}[name]} {symbol}",style=f"bold {tone}")
        steps.append((step,tone))
    stage_line=Text()
    for i,(step,tone) in enumerate(steps):
        if i: stage_line.append(" " if narrow else "  "+glyph(console,"›",">")+"  ",style=divider)
        stage_line.append_text(step)
    engine,transport,direction=cases[current]
    active=Text(f"{glyph(console,'→','>')} {engine} / {transport}",style=f"bold {cream}")
    active.append(f"   # {current+1}/{total}",style=muted)
    if row.get("round"): active.append(f" {sep} Round {row['round']}",style=muted)
    active.append(f"\n{direction} {sep} ",style=muted)
    active.append_text(badge(console,status,**color))
    if row.get("echo"): active.append(f" {sep} Echo {row['echo']}",style=muted)
    if row.get("carrierPort"): active.append(f" {sep} Carrier {row['carrierPort']}",style=muted)
    live_phase=row.get("livePhase") if status not in terminal_states else None
    dl=row.get("mbps"); ul=row.get("ul_mbps")
    def display_speed(phase,final):
        if live_phase==phase and row.get("liveRate") is not None:
            return row["liveRate"],True
        return final,False
    dl_view, dl_live=display_speed("DOWNLOAD",dl); ul_view, ul_live=display_speed("UPLOAD",ul)
    def speed_label(phase,label,value,is_live,tone):
        line=Text(label,style=f"bold {tone}")
        if is_live: line.append(" live"+(" (warmup)" if row.get("warming") else ""),style=muted)
        line.append(f"\n{fmt(value)}",style=f"bold {tone}")
        if value is not None: line.append(" Mb/s",style=tone)
        return line
    dl_text=speed_label("DOWNLOAD",glyph(console,"↓ Download","DL Download"),dl_view,dl_live,down)
    ul_text=speed_label("UPLOAD",glyph(console,"↑ Upload","UL Upload"),ul_view,ul_live,up)
    quality=Text()
    for i,(label,key,unit,precision) in enumerate((("RTT","rtt","ms",1),("LOSS","loss","%",2),("JITTER","jitter","ms",1))):
        if i:quality.append("  |  ",style=divider)
        quality.append(label+" ",style=f"bold {muted}")
        quality.append(fmt(row.get(key),precision)+(unit if row.get(key) is not None else ""),style=f"bold {cream}")
    ordered=recent_indices if recent_indices is not None else [i for i,r in enumerate(rows) if r["status"] in terminal_states]
    last=[i for i in ordered if 0<=i<total and rows[i]["status"] in terminal_states][-5:]
    if short:
        # On short phone terminals preserve the active measurement, not clipped panels.
        values=Text.assemble(pair(dl_view,ul_view,down_color=down,up_color=up,muted=muted,unit="Mb/s"),
                            (" "+str(live_phase or status),warn))
        if live_phase:
            values.append(f" {fmt(100*row.get('liveProgress',0),0)}% live",style=muted)
        return Group(head,count,stage_line,active,values,quality,Text("Ctrl+C Cancel",style=muted))
    # Wide main benchmark follows the dashboard's title, framed stage chips,
    # turquoise download graph, violet upload graph and recent result table.
    wide=console.width>=90 and console.height>=32 and not compact
    header=frame(console,Group(head,count),**frames,border_style=accent)
    if wide:
        stage_grid=Table.grid(expand=True,padding=(0,1))
        for _ in steps:stage_grid.add_column(ratio=1)
        stage_grid.add_row(*(frame(console,step,**frames,border_style=tone) for step,tone in steps))
        graph=Table.grid(expand=True,padding=(0,1));graph.add_column(width=24);graph.add_column(ratio=1)
        graph_width=max(12,console.width-35)
        def history(key,final):
            samples=list(row.get(key) or ())
            if not samples and final is not None:samples=[final]
            return samples
        graph.add_row(dl_text,chart(console,history("downloadSamples",dl),tone=down,muted=muted,width=graph_width,height=3))
        graph.add_row(ul_text,chart(console,history("uploadSamples",ul),tone=up,muted=muted,width=graph_width,height=3))
        current_view=Group(active,graph,rule(console,style=divider),quality)
        stage=stage_grid
    else:
        current_view=Group(active,Text.assemble(pair(dl_view,ul_view,down_color=down,up_color=up,muted=muted,unit="Mb/s"),(" "+str(live_phase or status),warn)),quality)
        stage=stage_line
    if narrow:
        recent=[]
        for i in last[-max(1,(console.height-18)//2):]:
            en,tr,_=cases[i];rr=rows[i]
            entry=Text(f"{i+1:>3} {en}/{tr} ",style=cream);entry.append_text(badge(console,rr["status"],**color))
            entry.append("\n    ");entry.append_text(pair(rr.get("mbps"),rr.get("ul_mbps"),down_color=down,up_color=up,muted=muted,unit="Mb/s"));recent.append(entry)
        recent_view=Group(*recent) if recent else Text("No completed tests yet",style=muted)
    else:
        recent_view=table(console,expand=True,border_style=divider,header_style=f"bold {muted}",padding=(0,1),row_styles=["","on #10202e"] if console.color_system in ("truecolor","256") else ["","dim"])
        recent_view.add_column("#",justify="right",no_wrap=True,style=muted)
        recent_view.add_column("ENGINE / TRANSPORT",ratio=2)
        recent_view.add_column("STATUS",no_wrap=True)
        recent_view.add_column(glyph(console,"↓ DOWNLOAD","DOWNLOAD"),justify="right")
        recent_view.add_column(glyph(console,"↑ UPLOAD","UPLOAD"),justify="right")
        if wide:
            recent_view.add_column("RTT",justify="right",no_wrap=True)
            recent_view.add_column("LOSS",justify="right",no_wrap=True)
        for i in last[-max(1,console.height-(25 if wide else 17)):]:
            en,tr,_=cases[i];rr=rows[i]
            def number(key,unit="",precision=1):
                value=rr.get(key);return fmt(value,precision)+(unit if value is not None and wide else "")
            cells=[str(i+1),Text(f"{en} / {tr}",style=cream),badge(console,rr["status"],**color),Text(number("mbps"," Mb/s"),style=f"bold {down}"),Text(number("ul_mbps"," Mb/s"),style=f"bold {up}")]
            if wide: cells.extend([number("rtt"," ms"),number("loss","%",2)])
            recent_view.add_row(*cells)
        if not last: recent_view=Text("No completed tests yet",style=muted)
    return Group(header,stage,frame(console,current_view,**frames,title=Text("CURRENT TEST",style=f"bold {divider}")),
                 frame(console,recent_view,**frames,title=Text("RECENT RESULTS (LAST 5)",style=f"bold {divider}")),Text("Ctrl+C Cancel safely",style=muted))
