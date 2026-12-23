"""Shared, offline-first presentation primitives for Kerov's terminal UI.

This module deliberately has no networking, subprocess, configuration or
persistent state. Renderers format the measurements supplied by callers, with
missing values shown as unavailable, never as fabricated zeroes.
"""
from __future__ import annotations

import math
import os

from rich.console import Group
from rich.cells import cell_len
from rich.rule import Rule
from rich.segment import Segment
from rich.style import Style
from rich.text import Text
from rich.theme import Theme


SCREEN_BG="#080c11"
SELECT_BG="#10212d"
EMPTY_BAR="#172734"

class Surface:
    """Apply the near-black reference background to each actual terminal cell."""
    def __init__(self,body):
        self.body=body

    def __rich_console__(self,console,options):
        if console.color_system not in ("truecolor","256") or ascii_mode(console):
            yield self.body
            return
        style=Style(bgcolor=SCREEN_BG)
        for line in console.render_lines(self.body,options,style=style,pad=True):
            yield from line
            yield Segment.line()

def surface(body):
    return Surface(body)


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
        "copper": ("#65cafa", "#293e4e", "#e8f0f8", "#8ca1b5"),
        "teal": ("#65cafa", "#293e4e", "#e8f0f8", "#8ca1b5"),
        "amber": ("#ffca4b", "#8b6a36", "#fff8e1", "#bebac3"),
        "wine": ("#ff9aa8", "#9e4e5d", "#fff2df", "#d8b8b8"),
        "contrast": ("bright_white", "bright_black", "bright_white", "white"),
    }


def semantic_colors(console):
    if console.color_system in ("256", "truecolor"):
        return ("#5de5ac", "#ff7786", "#f2cc82", "#65cafa", "#91b6ff")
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
    border = options.get("border_style", "")
    tone = {"red": bad, "yellow": warn, "green": ok, "cyan": accent}.get(border, border or accent)
    title = options.get("title")
    subtitle = options.get("subtitle")
    parts = []
    if title:
        parts.append(heading(console, title, accent=tone, divider=divider))
    parts.append(Text.from_markup(body) if isinstance(body, str) else body)
    if subtitle:
        parts.append(Text.from_markup(subtitle) if isinstance(subtitle, str) else subtitle)
    return Group(*parts)


def rule(console, *args, **options):
    if ascii_mode(console):
        options["characters"] = "-"
    else:
        options.setdefault("characters", "─")
    return Rule(*args, **options)


class RecordList:
    """Unboxed, vertical records for forms and diagnostics at every width."""
    def __init__(self, *headers, title=None, title_style=None, header_style=None, border_style=None, **options):
        self.headers=list(headers);self.rows=[];self.title=title
        self.accent=header_style or title_style or "cyan";self.divider=border_style or "bright_black"

    def add_column(self,header="",**options):self.headers.append(header)
    def add_row(self,*values):self.rows.append(values)
    @property
    def row_count(self):return len(self.rows)

    def __rich_console__(self,console,options):
        if self.title:yield heading(console,self.title,accent=self.accent,divider=self.divider)
        for index,row in enumerate(self.rows):
            if not row:continue
            first=row[0].copy() if isinstance(row[0],Text) else Text(str(row[0]))
            first.stylize("bold")
            line=Text(" ");line.append_text(first)
            if len(row)==2 and "\n" not in first.plain:
                value=row[1] if isinstance(row[1],Text) else Text(str(row[1]))
                if "\n" not in value.plain and line.cell_len+value.cell_len+3<=console.width:
                    line.append("   ",style="dim");line.append_text(value);yield line;continue
            yield line
            for i,value in enumerate(row[1:],1):
                label=str(self.headers[i])+": " if i<len(self.headers) and self.headers[i] else ""
                detail=Text("   "+label,style="dim")
                detail.append_text(value if isinstance(value,Text) else Text(str(value)))
                yield detail
            if index<len(self.rows)-1:yield Text("")


def table(console, *args, **options):
    return RecordList(*args,**options)


def menu_cell(console, code, name, desc, *, accent, cream, muted, bad, danger=False):
    line = Text(f"  {code.upper():>2}  ", style=muted)
    line.append(name, style=bad if danger else cream)
    if desc:
        extra=f"  {glyph(console, '·', '-')} {desc}"
        line.append(extra if line.cell_len+cell_len(extra)<=console.width else "\n      "+desc, style=muted)
    return line


def progress(console, value, total, *, accent, muted, width=20):
    ratio = max(0.0, min(1.0, value / total)) if total else 0.0
    filled = round(ratio * width)
    complete, remainder = (("#", ".") if ascii_mode(console) else
                           ("■", "■" if console.color_system else "░"))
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


# The approved Control Center uses only native terminal text, strokes and bars.
MENU_HOTKEYS = dict(zip((f"{n:02}" for n in range(1,13)), "CMBLWDSRPUGV"))


def aligned(console, left, right, *, width=None):
    """Right-align a second label without spilling on narrow screens."""
    width=width or console.width
    left=left.copy() if isinstance(left,Text) else Text(str(left))
    right=right if isinstance(right,Text) else Text(str(right))
    if left.cell_len+right.cell_len+1>width:
        left.append("  ");left.append_text(right);return left
    left.pad_right(width-left.cell_len-right.cell_len)
    left.append_text(right)
    return left


def heading(console, title, *, accent, cream=None, divider=None):
    text=title.copy() if isinstance(title,Text) else Text.from_markup(str(title))
    text.stylize(f"bold {cream or accent}")
    text.truncate(max(1,console.width-2),overflow="ellipsis")
    out=Text(" ");out.append_text(text)
    if out.cell_len<console.width:
        out.append(" ")
        out.append(glyph(console,"─","-")*max(0,console.width-out.cell_len),style=divider or accent)
    return out


def selected_style(console, accent):
    bg=SELECT_BG if console.color_system in ("truecolor","256") else "black"
    return f"bold {accent} on {bg}"


def status_banner(console,version,status_line,*,cream,muted,ok):
    left=Text.assemble((" KEROV",f"bold {cream}"),(f"  {version}",muted))
    right=status_line.copy();right.append(" ")
    if left.cell_len+right.cell_len+1>console.width:
        return Text.assemble((" KEROV",f"bold {cream}"),(f" {version}",muted),("  ",muted),status_line)
    return aligned(console,left,right)


def brand_banner(console, version, status_line, *, accent, cream, muted, compact=False, ok="green", rack_color=None):
    return status_banner(console,version,status_line,cream=cream,muted=muted,ok=ok)


def meter(console, label, value, *, accent, cream, muted, divider=None, detail=None):
    out=Text(f" {label:<4} {fmt(value,0):>3}% ",style=muted)
    if value is None:out=Text(f" {label:<4}  --  ",style=muted)
    suffix=Text("  "+detail,style=cream) if detail else Text()
    if out.cell_len+suffix.cell_len+4>console.width:suffix=Text()
    width=min(24,max(4,console.width-24),max(4,console.width-out.cell_len-suffix.cell_len-1))
    count=round(width*max(0,min(100,value))/100) if _valid(value) else 0
    out.append(glyph(console,"━","=")*count,style=accent)
    out.append(glyph(console,"━","-")*(width-count),style=divider or muted)
    out.append_text(suffix)
    return out


def gauge(console,label,value,*,accent,cream,muted,width=8):
    return meter(console,label,value,accent=accent,cream=cream,muted=muted)


def dashboard_header(console, version, status_line, *, uptime, cpu, memory, disk, tunnels,
                     rx, tx, metadata, accent, divider, cream, muted, ok, bad, warn, down, up, compact=False):
    return status_banner(console,version,status_line,cream=cream,muted=muted,ok=ok)


def system_line(console, *, cpu, memory, disk, uptime, free_gb, cream, muted, accent, health=None, ok="green", warn="yellow"):
    line=Text(f" CPU {fmt(cpu,0)}%   RAM {fmt(memory,0)}%",style=cream)
    if console.width>=44:line.append(f"  |  {fmt(free_gb,1)} GB free",style=muted)
    return line


def navigation_line(console, code, name, desc, *, selected, accent, cream, muted, warn, width=None, show_hotkey=False):
    width=width or console.width
    style=selected_style(console,accent) if selected else ""
    line=Text(style=style,no_wrap=True,overflow="ellipsis")
    line.append((glyph(console,"▌",">")+" ") if selected else "  ",style=accent if selected else muted)
    line.append(str(code),style=f"bold {accent}" if selected else f"bold {muted}")
    line.append("  "+str(name),style=f"bold {accent}" if selected else warn if str(code)=="08" and str(name)=="Uninstall" else cream)
    if show_hotkey and MENU_HOTKEYS.get(code) and line.cell_len+5<=width:
        line.append("  ["+MENU_HOTKEYS[code]+"]",style=accent if selected else muted)
    line.truncate(width,overflow="ellipsis")
    if selected:line.pad_right(max(0,width-line.cell_len))
    return line


def main_navigation(console, items, *, selected, accent, divider, cream, muted, ok, bad, warn, compact=False, budget=None, grouped=False, airy=False):
    items=sorted(items)
    # Full list on ordinary terminals; short terminal windows scroll around the
    # selection without hiding its number or changing the numeric action map.
    count=min(len(items),max(1,(budget if budget is not None else console.height-3)))
    index=next((i for i,item in enumerate(items) if item[0]==selected),0)
    start=max(0,min(index-count//2,len(items)-count))
    out=[]
    if grouped and count==len(items):
        groups={"01":"TUNNELS","05":"SERVER","11":"ROUTING"}
        for item in items:
            if item[0] in groups:
                if airy and out:out.append(Text(""))
                out.append(heading(console,groups[item[0]],accent=accent,divider=divider))
            out.append(navigation_line(console,*item,selected=item[0]==selected,accent=accent,cream=cream,muted=muted,warn=warn))
    else:
        if count<len(items):out.append(heading(console,f"ACTIONS {start+1}-{start+count}/{len(items)}",accent=accent,divider=divider))
        for item in items[start:start+count]:
            out.append(navigation_line(console,*item,selected=item[0]==selected,accent=accent,cream=cream,muted=muted,warn=warn))
    return Group(*out)


def control_center(console, items, *, selected, version, active=None, tunnels=None, cpu=None, cores=None, memory=None, used_gb=None, rx=None, tx=None, uptime=None, accent, divider, cream, muted, ok, bad, warn, down, up):
    palette=dict(accent=accent,divider=divider,cream=cream,muted=muted,ok=ok,bad=bad,warn=warn)
    state="ONLINE" if active else "NO ACTIVE" if active==0 else "UNKNOWN"
    status=Text.assemble((glyph(console,"●","*")+" ",ok if active else muted),(state,cream))
    rows=[status_banner(console,version,status,cream=cream,muted=muted,ok=ok)]
    height=console.height
    if height>=24:
        rows.append(Text(" Local server"+(" / uptime "+uptime if uptime else ""),style=muted))
        if height>=36:rows.append(Text(""))
    rows.append(Text(" CONTROL CENTER",style=f"bold {accent}"))
    if height>=35:rows.extend([Text(" One place for every tunnel.",style=muted),Text("")])
    count_line=aligned(console,Text.assemble((" "+f"{tunnels:02}" if tunnels is not None else " --",f"bold {cream}"),(" tunnels",muted)),Text.assemble((f"{active:02}" if active is not None else "--",f"bold {ok}"),(" online  ",muted)))
    rates=aligned(console,Text.assemble((" "+glyph(console,"↓","v")+" "+fmt(rx),f"bold {down}"),(" Mb/s",muted)),Text.assemble((glyph(console,"↑","^")+" "+fmt(tx),f"bold {up}"),(" Mb/s  ",muted)))
    if height>=25:rows.extend([count_line,rates])
    if height>=36:rows.append(Text(""))
    bottom=[]
    detail=next((item[2] for item in items if item[0]==selected),"")
    if height>=33:
        bottom.extend([Text(""),heading(console,"HOST",accent=accent,divider=divider),meter(console,"CPU",cpu,accent=down,cream=cream,muted=muted,divider=divider,detail=f"{cores} cores" if cores is not None else None),meter(console,"RAM",memory,accent=up,cream=cream,muted=muted,divider=divider,detail=f"{fmt(used_gb)} GB used" if used_gb is not None else None),Text("")])
    elif height>=22:bottom.append(Text(f" CPU {fmt(cpu,0)}%   RAM {fmt(memory,0)}%",style=muted))
    if detail and height>=30:
        bottom.append(Text.assemble((" "+selected+"  ",f"bold {accent}"),(detail,muted)))
    footer=[Text(glyph(console,"─","-")*console.width,style=divider),Text(" "+glyph(console,"↑↓","^v")+" Navigate   Enter Open   q Quit",style=muted)]
    def line_count(parts):return sum(len(console.render_lines(p,pad=False)) for p in parts)
    budget=max(1,height-line_count(rows)-line_count(bottom)-line_count(footer)-2)
    grouped=budget>=len(items)+3
    airy=budget>=len(items)+5
    nav=main_navigation(console,items,selected=selected,**palette,budget=budget-(1 if budget<len(items) else 0),grouped=grouped,airy=airy)
    rows.extend([nav,*bottom])
    # One row reserved for the real typing prompt, one margin on roomy screens.
    while height>=36 and line_count(rows)+line_count(footer)<height-2:rows.append(Text(""))
    return Group(*rows,*footer)


def _valid(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0


def chart(console, samples, *, tone, muted, width=34, height=3, times=None, unit="Mb/s", peak=None):
    """Real rate samples held to nearest measured value, with actual elapsed time ticks."""
    pairs=[(i,float(v)) for i,v in enumerate(samples) if _valid(v)]
    if not pairs:return Text("Awaiting samples",style=muted)
    peak=max(peak or 0,max(v for _,v in pairs))
    if peak<=0:peak=1
    height=max(1,height)
    step=10**math.floor(math.log10(peak/height))
    step=next(scale*step for scale in (1,2,2.5,3,4,5,10) if scale*step>=peak/height)
    peak=step*height
    width=max(6,width-6)
    dots_w=width*2;dots_h=height*4
    valid_times=times is not None and len(times)==len(samples) and all(_valid(t) for t in times) and all(a<=b for a,b in zip(times,times[1:]))
    positions=[(float(times[i]-times[0]) if valid_times else float(i),v) for i,v in pairs]
    extent=max(p for p,_ in positions)
    bins={}
    for pos,val in positions:
        x=round(pos/max(extent,1e-12)*(dots_w-1)) if extent else 0
        bins[x]=max(val,bins.get(x,0))
    if len(bins)>1:
        observed=sorted(bins.items())
        bins={x:min(observed,key=lambda item:abs(item[0]-x))[1] for x in range(observed[0][0],observed[-1][0]+1)}
    def label(val):
        return f"{val:.0f}" if val>=10 or val==0 else f"{val:.2g}"
    out=Text(f"{unit}\n",style=muted)
    ascii=ascii_mode(console)
    for row in range(height):
        level=peak*(height-row)/height
        out.append(f"{label(level):>4} {glyph(console,'┤','|')}",style=muted)
        for cx in range(width):
            char=0
            for dx,weights in ((0,(1,2,4,64)),(1,(8,16,32,128))):
                val=bins.get(cx*2+dx)
                if val is None:continue
                filled=round(val/peak*dots_h)
                for dy,weight in enumerate(weights):
                    if dots_h-(row*4+dy)<=filled:char|=weight
            out.append(("#" if char else " ") if ascii else chr(0x2800+char) if char else " ",style=tone)
        out.append("\n")
    ticks=min(6,max(2,width//8))
    marks=[round(i*(width-1)/ticks) for i in range(ticks+1)] if extent else [0]
    axis=["-" if ascii else "─"]*width
    labels=[" "]*width
    for i,x in enumerate(marks):
        axis[x]="+" if ascii else "┬"
        val=extent*x/max(1,width-1)
        text=(f"{val:.1f}s" if i==len(marks)-1 else f"{val:.0f}s") if valid_times else str(round(val)+1)
        start=max(0,min(width-len(text),x-len(text)//2))
        if all(c==" " for c in labels[start:start+len(text)]):labels[start:start+len(text)]=text
    out.append(f"{'0':>4} {glyph(console,'└','+')}"+ "".join(axis)+"\n",style=muted)
    out.append(" "*6+"".join(labels),style=muted)
    return out


def _comparison_bar(console, value, total, width, tone, muted):
    ratio=max(0,min(1,value/total)) if total else 0
    count=round(width*ratio)
    line=Text(glyph(console,"█","#")*count,style=tone)
    line.append(glyph(console,"░",".")*(width-count),style="#293e4e" if console.color_system in ("truecolor","256") else "bright_black")
    return line


def sparkline(console,samples,*,tone,muted,width=24):
    """A plotted glyph per actual observed sample; absent samples remain blank."""
    vals=list(samples or [])
    if len(vals)>width:vals=[vals[round(i*(len(vals)-1)/max(1,width-1))] for i in range(width)]
    valid=[v for v in vals if _valid(v)]
    if not valid:return Text("Awaiting samples",style=muted)
    peak=max(valid) or 1
    glyphs=" .:-=+*#" if ascii_mode(console) else "▁▂▃▄▅▆▇█"
    return Text("".join(glyphs[min(7,max(0,round(v/peak*7)))] if _valid(v) else " " for v in vals),style=tone)


def comparison_rows(console, entries, *, accent, cream, muted, ok, bad, warn, down, up, include_detail=True):
    entries=list(entries)
    peaks=[v for _,r in entries for key in ("mbps","ul_mbps") if _valid(v:=r.get(key))]
    peak=max(peaks,default=1) or 1
    # Round up to a common scale, not a fictional advertised maximum.
    scale=10**math.floor(math.log10(peak))
    peak=math.ceil(peak/scale)*scale
    output=[]
    for index,(name,row) in enumerate(entries):
        status=row.get("display_status",row.get("status","QUEUED"))
        measured=status not in {"START FAIL","SKIPPED","NO ECHO"}
        tone=ok if status=="OK" else warn if status in {"UNSTABLE","TCP ONLY","UDP ONLY"} else bad
        lead=Text.assemble((" "+glyph(console,"●","*")+" ",tone),(str(name),f"bold {cream}"))
        quality=Text(f"{fmt(row.get('rtt') if measured else None)} ms  {fmt(row.get('loss') if measured else None,2)}%  ",style=muted)
        if status!="OK":lead.append("  "+status,style=tone)
        if lead.cell_len+quality.cell_len+1<=console.width:output.append(aligned(console,lead,quality))
        else:output.extend([lead,Text("   RTT "+quality.plain.strip(),style=muted)])
        for label,arrow,key,color in (("DL",("↓","v"),"mbps",down),("UL",("↑","^"),"ul_mbps",up)):
            val=row.get(key) if measured else None
            line=Text("   "+glyph(console,*arrow)+" ",style=color)
            if _valid(val):
                suffix=Text(f" {fmt(val)} Mb/s",style=cream)
                bar_w=max(2,min(25,console.width-line.cell_len-suffix.cell_len-1))
                line.append_text(_comparison_bar(console,val,peak,bar_w,color,muted));line.append_text(suffix)
            else:line.append(label+" --",style=muted)
            output.append(line)
        if include_detail and (row.get("jitter") is not None or row.get("p95") is not None):
            detail=Text("   ",style=muted)
            if row.get("jitter") is not None:detail.append("Jitter "+fmt(row["jitter"])+" ms")
            if row.get("p95") is not None:detail.append(f"  |  P95 {fmt(row['p95'])} ms  {row.get('replies',0)}/{row.get('attempts',0)} replies")
            output.append(detail)
        if row.get("reason") and include_detail:output.append(Text("   "+str(row["reason"]),style=muted))
        if index<len(entries)-1 and console.height>=33:output.append(Text(""))
    return Group(*output) if output else Text(" No completed tests yet",style=muted)


def benchmark_board(console, title, cases, rows, current, completed, terminal_states, *,
                    version, accent, divider, cream, muted, ok, bad, warn, down, up, compact=False, recent_indices=None):
    colors=dict(accent=accent,cream=cream,muted=muted,ok=ok,bad=bad,warn=warn,down=down,up=up)
    total=len(rows)
    matrix="CONNECTION TEST" in title.upper() or "SMART BENCHMARK" in title.upper()
    head_title="SMART BENCHMARK" if matrix else title.split("·",1)[0].strip()
    if not total:return Group(heading(console,head_title,accent=accent,divider=divider),Text("No benchmark cases selected",style=muted))
    row=rows[current];status=row["status"]
    phase=row.get("livePhase") if status not in terminal_states else None
    dl=row.get("liveRate") if phase=="DOWNLOAD" else row.get("mbps")
    ul=row.get("liveRate") if phase=="UPLOAD" else row.get("ul_mbps")
    engine,transport,direction=cases[current]
    active=Text(f" {engine} / {transport}  {direction} ",style=muted)
    active.append_text(badge(console,status,accent=accent,muted=muted,ok=ok,bad=bad,warn=warn,down=down,up=up))
    if row.get("round"):active.append(f"  Round {row['round']}",style=muted)
    if row.get("echo"):active.append(f"  Echo {row['echo']}",style=muted)
    top=status_banner(console,version,Text.assemble((glyph(console,"●","*")+" ",ok),("BENCHMARK",cream)),cream=cream,muted=muted,ok=ok)
    title_row=aligned(console,Text(" "+head_title,style=f"bold {accent}"),Text(f"{completed}/{total}  "+("RUN" if completed<total else "DONE")+" ",style=ok))
    quality=Text.assemble((f" RTT {fmt(row.get('rtt'))} ms   ",cream),(f"Loss {fmt(row.get('loss'),2)}%",ok if row.get("loss")==0 else muted))
    labels=aligned(console,Text(" DOWNLOAD",style=muted),Text("UPLOAD  ",style=muted))
    rates=aligned(console,Text.assemble((" "+fmt(dl),f"bold {down}"),(" Mb/s",muted)),Text.assemble((fmt(ul),f"bold {up}"),(" Mb/s  ",muted)))
    percent=round(100*completed/total)
    progress_label=f"{completed}/{total} complete  {percent}%"
    if phase and _valid(row.get("liveProgress")):progress_label+=f"  {phase} {round(100*row['liveProgress'])}%"
    footer=Text(" Ctrl+C Cancel safely",style=muted)
    if console.height<24:
        return Group(top,title_row,active,labels,rates,quality,Text(progress_label,style=muted),footer)
    parts=[top]
    if console.height>=34:parts.extend([Text(" Local benchmark / observed rates",style=muted),Text("")])
    parts.extend([title_row,active])
    if console.height>=34:parts.append(Text(""))
    parts.extend([labels,rates])
    for sym,fallback,key,tone in (("↓","v","downloadSamples",down),("↑","^","uploadSamples",up)):
        chart=Text(" "+glyph(console,sym,fallback)+" ",style=tone)
        chart.append_text(sparkline(console,row.get(key,[]),tone=tone,muted=muted,width=min(24,console.width-4)))
        parts.append(chart)
    if console.height>=34:parts.append(Text(""))
    parts.append(quality)
    if console.height>=34:parts.append(Text(""))
    count=Text(" Test progress  ",style=muted)
    count.append_text(_comparison_bar(console,completed,total,max(3,min(30,console.width-count.cell_len-7)),ok,muted));count.append(f"  {percent}%",style=f"bold {cream}")
    tail=[count,Text(" "+progress_label,style=muted),Text(glyph(console,"─","-")*console.width,style=divider),footer]
    def lines(parts):return sum(len(console.render_lines(p,pad=False)) for p in parts)
    ordered=recent_indices if recent_indices is not None else [i for i,r in enumerate(rows) if r["status"] in terminal_states]
    last=[i for i in ordered if 0<=i<total and rows[i]["status"] in terminal_states]
    room=console.height-lines(parts)-lines(tail)-2
    if room>=4:
        title2=heading(console,"ROUTE COMPARISON",accent=accent,divider=divider)
        chosen=[]
        for i in reversed(last):
            name=f"{cases[i][0]} / {cases[i][1]}"
            candidate=(name,rows[i])
            trial=comparison_rows(console,[candidate,*chosen],**colors,include_detail=False)
            if lines([trial,title2])>room:break
            chosen.insert(0,candidate)
            if len(chosen)>=5:break
        parts.extend([title2,comparison_rows(console,chosen,**colors,include_detail=False)])
    while console.height>=34 and lines([*parts,*tail])<console.height-2:parts.append(Text(""))
    return Group(*parts,*tail)


def monitor_view(console, *, version, window, cpu, memory, connections, rx, tx, rx_hist, tx_hist,
                 cpu_hist, mem_hist, times, tunnels, tunnel_samples, accent, cream, muted, ok, bad,warn,down,up,page=0):
    head=heading(console,"LIVE MONITOR",accent=accent,divider=accent)
    host=status_banner(console,version,Text(f"Monitor  |  {connections} conns",style=cream),cream=cream,muted=muted,ok=ok)
    rates=Text.assemble(("DL "+fmt(rx,2),down),("  UL "+fmt(tx,2),up),(" Mb/s",cream))
    cpu_mem=Text(f"CPU {fmt(cpu,0)}%   MEM {fmt(memory,0)}%",style=cream)
    width=min(console.width-1,70)
    parts=[host,Text(""),head,rates,cpu_mem]
    if console.height>=25:
        for label,hist,col in (("Download",rx_hist,down),("Upload",tx_hist,up)):
            line=Text(" "+label+"  ",style=muted);line.append_text(sparkline(console,hist,tone=col,muted=muted,width=max(8,min(32,width-line.cell_len))));parts.append(line)
    for label,value,hist in (("CPU",cpu,cpu_hist),("MEM",memory,mem_hist)):
        if console.height>=34:
            parts.append(gauge(console,label,value,accent=accent,cream=cream,muted=muted,width=min(30,console.width-16)))
    footer=[Text(glyph(console,"─","-")*console.width,style=muted),Text(f"Last {window} samples  |  +/- Zoom  |  N/P Scroll  |  Q Back",style=muted)]
    def lines(items):return sum(len(console.render_lines(item,pad=False)) for item in items)
    if tunnels:
        start=min(max(0,page),len(tunnels)-1);body=[];count=0
        for t in tunnels[start:]:
            active=t["status"]=="active"
            line=Text(glyph(console,"●","*")+" "+t["name"],style=ok if active else bad)
            line.append("  "+t["status"].upper(),style=cream)
            line.append("\n  "+t["engine"]+" / "+t["transport"],style=muted)
            sample=tunnel_samples.get(t["name"]);rates=sample[2] if sample else None
            if rates is not None:
                line.append("\n  DL "+fmt(rates[0],2),style=down);line.append("  UL "+fmt(rates[1],2)+" Mb/s",style=up)
            else:line.append("\n  No rate sample",style=muted)
            if sample:
                source=sample[0]
                line.append("  "+("TCP" if source.startswith("tcp:") else "Service IP" if source.startswith("service:") else source),style=muted)
            if t.get("endpoint"):line.append("\n  "+str(t["endpoint"]),style=muted)
            if lines([*parts,*body,line,*footer])+2>console.height:break
            body.append(line);count+=1
        if count:parts.extend([heading(console,f"TUNNEL HEALTH {start+1}-{start+count}/{len(tunnels)}",accent=accent),*body])
    parts.extend(footer)
    return Group(*parts)
