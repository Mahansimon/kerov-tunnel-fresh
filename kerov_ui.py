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
        "copper": ("#55d8f6", "#6dbdd0", "#e7e5df", "#a9b5bf"),
        "teal": ("#55d8f6", "#6dbdd0", "#e7e5df", "#a9b5bf"),
        "amber": ("#ffca4b", "#8b6a36", "#fff8e1", "#bebac3"),
        "wine": ("#ff9aa8", "#9e4e5d", "#fff2df", "#d8b8b8"),
        "contrast": ("bright_white", "bright_black", "bright_white", "white"),
    }


def semantic_colors(console):
    if console.color_system in ("256", "truecolor"):
        return ("#61ed68", "#ff777d", "#ffcb4b", "#55d8f6", "#d37af5")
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
        parts.append(heading(console, title, accent=tone))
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


def table(console, *args, **options):
    if ascii_mode(console):
        options["box"] = box.ASCII
    else:
        options.setdefault("box", box.SIMPLE_HEAD)
    options.setdefault("safe_box", True)
    return Table(*args, **options)


def menu_cell(console, code, name, desc, *, accent, cream, muted, bad, danger=False):
    line = Text(f"   {code.upper():>2}  ", style=f"bold {accent}")
    line.append(name, style=f"bold {bad if danger else cream}")
    if desc:
        line.append(f"  {glyph(console, '·', '-')} {desc}", style=muted)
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


# Pixel typography is drawn from terminal block glyphs, not image assets.
FONT = {
    'K': ('10001','10010','11100','10010','10001'),
    'E': ('11111','10000','11110','10000','11111'),
    'R': ('11110','10001','11110','10010','10001'),
    'O': ('01110','10001','10001','10001','01110'),
    'V': ('10001','10001','10001','01010','00100'),
    '0': ('01110','10001','10001','10001','01110'),
    '1': ('010','110','010','010','111'),
    '2': ('11110','00001','01110','10000','11111'),
    '3': ('11110','00001','01110','00001','11110'),
    '4': ('10010','10010','11111','00010','00010'),
    '5': ('11111','10000','11110','00001','11110'),
    '6': ('01111','10000','11110','10001','01110'),
    '7': ('11111','00010','00100','01000','01000'),
    '8': ('01110','10001','01110','10001','01110'),
    '9': ('01110','10001','01111','00001','11110'),
    '.': ('00','00','00','00','11'),
    '-': ('000','000','111','000','000'),
}

MENU_ICONS = {
    "01": ("›_", ">_"), "02": ("◇", "="), "03": ("◴", "~"), "04": ("≈", "~"),
    "05": ("♢", "o"), "06": ("⚒", "*"), "07": ("▣", "#"), "08": ("⊠", "x"),
    "09": ("◎", "@"), "10": ("↻", "r"), "11": ("⌘", "+"), "12": ("◔", "o"),
}
MENU_HOTKEYS = dict(zip((f"{n:02}" for n in range(1,13)), "CMBLWDSRPUGV"))


def block_text(console, text, *, tone, width=None):
    text = str(text)
    if ascii_mode(console) or any(c not in FONT for c in text):
        return Text(text, style=f"bold {tone}")
    rows = [" ".join(FONT[c][y].replace("0", " ").replace("1", "█") for c in text) for y in range(5)]
    if len(rows[0])>(width or console.width):
        return Text(text, style=f"bold {tone}")
    # Pack pairs of pixel rows into half-blocks for a natural terminal aspect.
    packed=[]
    for y in (0,2,4):
        lower=rows[y+1] if y<4 else " "*len(rows[y])
        packed.append("".join(("█" if a==b=="█" else "▀" if a=="█" else "▄" if b=="█" else " ") for a,b in zip(rows[y],lower)))
    return Text("\n".join(packed),style=f"bold {tone}",no_wrap=True)


def heading(console, title, *, accent, cream=None):
    if isinstance(title, Text):
        text = title.copy()
    else:
        text=Text.from_markup(str(title))
    if cream:
        text.style=f"bold {cream}"
    stroke=Text(glyph(console,"━━━━━","-----"),style=accent)
    return Group(text,stroke)


def server_art(accent, cream, ok, *, compact=False):
    """Render a three-tier isometric rack at the braille terminal's dot resolution."""
    columns=9 if compact else 21
    rows=5 if compact else 13
    w,h=columns*2,rows*4
    mid=w//2;left=1;right=w-2
    top=1
    rise=3 if compact else 8
    height=5 if compact else 9
    levels=2 if compact else 3
    pixel={}
    def point(x,y,color):
        if 0<=x<w and 0<=y<h:pixel[(x,y)]=color
    def line(x1,y1,x2,y2,color):
        length=max(abs(x2-x1),abs(y2-y1),1)
        for i in range(length+1):
            point(round(x1+(x2-x1)*i/length),round(y1+(y2-y1)*i/length),color)
    # Decorative stipple texture for the top face, LEDs on each rack unit.
    for y in range(top+2,top+rise*2-1,3):
        span=(mid-left)*(1-abs(y-top-rise)/rise)
        for x in range(math.ceil(mid-span)+2,math.floor(mid+span)-1,3):
            point(x,y,accent)
    for n in range(levels):
        start=n*height
        for x in range(left+3,mid-3,4):
            y=round(top+rise+start+(x-left)*rise/(mid-left))+2
            line(x,y,x,y+max(1,height-5),cream)
        for x in range(mid+4,right-2,5):
            y=round(top+2*rise+start-(x-mid)*rise/(right-mid))+(2 if compact else 4)
            point(x,y,ok);point(x+1,y,ok)
    # A thin ice-blue pedestal visually continues the route from the wordmark.
    offset=levels*height+(2 if compact else 4)
    line(0,top+rise+offset,mid,top+2*rise+offset,accent)
    line(mid,top+2*rise+offset,w-1,top+rise+offset,accent)
    # The diamond top and three tiers share the same slanted edges.
    line(left,top+rise,mid,top,cream)
    line(mid,top,right,top+rise,cream)
    for n in range(levels+1):
        offset=n*height
        line(left,top+rise+offset,mid,top+2*rise+offset,cream)
        line(mid,top+2*rise+offset,right,top+rise+offset,cream)
    for x,y in ((left,top+rise),(mid,top+2*rise),(right,top+rise)):
        line(x,y,x,y+levels*height,cream)
    out=Text(no_wrap=True)
    for row in range(rows):
        if row:out.append("\n")
        for col in range(columns):
            bits=0;colors=[]
            for dx,weights in ((0,(1,2,4,64)),(1,(8,16,32,128))):
                for dy,weight in enumerate(weights):
                    color=pixel.get((2*col+dx,4*row+dy))
                    if color is not None:bits|=weight;colors.append(color)
            tone=cream if cream in colors else ok if ok in colors else accent
            out.append(chr(0x2800+bits) if bits else " ",style=tone)
    return out


def selected_style(console, warn):
    return f"bold {warn}"


def brand_banner(console, version, status_line, *, accent, cream, muted, compact=False, ok="green"):
    top=Text.assemble((glyph(console,"●","*")+" ",ok),(f"KEROV Linux {version}",cream))
    top.append("  |  ",style=muted); top.append_text(status_line)
    if ascii_mode(console) or console.height<28 or console.width<32:
        return top
    if compact and console.width>=52:
        return top
    if console.width<52 or console.height<38:
        word=block_text(console,"KEROV",tone=cream)
        logo=Group(word,Text("        L i n u x",style=cream))
        if console.width>=39:
            grid=Table.grid(padding=(0,1))
            grid.add_column(width=29)
            grid.add_column(width=9)
            grid.add_row(Align(logo,vertical="middle"),server_art(accent,cream,ok,compact=True))
            return Group(top,grid)
        if console.height>=34:
            return Group(top,logo,server_art(accent,cream,ok,compact=True))
        return Group(top,logo)
    word=block_text(console,"KEROV",tone=cream)
    subtitle=Text("        L i n u x",style=cream)
    circuit=Text("·  ·  ●──────╲\n              ╲────────□─────",style=accent)
    body=Table.grid(padding=(0,2))
    body.add_column(width=29)
    body.add_column(width=22)
    body.add_row(Align(Group(word,subtitle,Text(""),circuit),vertical="middle"),server_art(accent,cream,ok))
    return Group(top,body)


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
    return brand_banner(console,version,status_line,accent=accent,cream=cream,muted=muted,compact=compact,ok=ok)


def system_line(console, *, cpu, memory, disk, uptime, free_gb, cream, muted, accent):
    line=Text("System: ",style=cream)
    line.append(f"CPU {fmt(cpu,0)}%  MEM {fmt(memory,0)}%",style=cream)
    if console.width>=44:
        line.append(f"  |  {fmt(free_gb,1)} GB free RAM",style=muted)
    elif console.height>=24:
        line.append(f"\n  {fmt(free_gb,1)} GB free RAM",style=muted)
    if console.width>=72:
        line.append(f"  |  Disk {fmt(disk,0)}%  UP {uptime or '--'}",style=muted)
    return line


def navigation_line(console, code, name, desc, *, selected, accent, cream, muted, warn, width=None, show_hotkey=True):
    icon=glyph(console,*MENU_ICONS.get(code,("›",">")))
    mark=glyph(console,"▶",">") if selected else " "
    style=selected_style(console,warn) if selected else cream
    prefix=f"{mark} {icon:<2}  {code}  "
    raw=prefix+name
    line=Text(raw,style=style,no_wrap=True,overflow="ellipsis")
    if show_hotkey and MENU_HOTKEYS.get(code) and width and cell_len(raw)+5<=width:
        line.append("  ["+MENU_HOTKEYS[code]+"]",style=style if selected else muted)
    return line


def main_navigation(console, items, *, selected, accent, divider, cream, muted, ok, bad, warn, compact=False):
    items=sorted(items)
    count=min(len(items),max(3,console.height-9))
    if console.height>=25:count=len(items)
    index=next((i for i,item in enumerate(items) if item[0]==selected),0)
    start=max(0,min(index-count//2,len(items)-count))
    title="MAIN MENU" if count==len(items) else f"MAIN MENU {start+1}-{start+count}/{len(items)}"
    head=heading(console,Text(title,style=f"bold {cream}"),accent=accent)
    return Group(head,*(navigation_line(console,*item,selected=item[0]==selected,accent=accent,cream=cream,
                                        muted=muted,warn=warn,width=console.width) for item in items[start:start+count]))


def _valid(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0


def chart(console, samples, *, tone, muted, width=34, height=3, times=None, unit="Mb/s", peak=None):
    """Plot sampled points as filled braille columns; no fabricated interpolated values."""
    pairs=[(i,float(v)) for i,v in enumerate(samples) if _valid(v)]
    if not pairs:return Text("Awaiting samples",style=muted)
    peak=max(peak or 0,max(v for _,v in pairs))
    if peak<=0:peak=1
    # Round up the plotted axis to a useful number; never hide a measured peak.
    step=10**math.floor(math.log10(peak/max(1,height)))
    step=next(scale*step for scale in (1,2,2.5,3,4,5,10) if scale*step>=peak/max(1,height))
    peak=step*height
    width=max(6,width-8); height=max(1,height)
    dots_w=width*2;dots_h=height*4
    valid_times=times is not None and len(times)==len(samples) and all(_valid(t) for t in times)
    positions=[(float(times[i]-times[0]) if valid_times else float(i),v) for i,v in pairs]
    extent=max(p for p,_ in positions)
    bins={}
    for pos,val in positions:
        x=round(pos/max(extent,1e-12)*(dots_w-1)) if extent else 0
        bins[x]=max(val,bins.get(x,0))
    # Adjacent dots share the nearest actual sample; no interpolation of rates.
    if len(bins)>1:
        observed=sorted(bins.items())
        bins={x:min(observed,key=lambda item:abs(item[0]-x))[1] for x in range(observed[0][0],observed[-1][0]+1)}
    def label(val):
        return f"{val:.0f}" if val>=10 or val==0 else f"{val:.2g}"
    out=Text(f"{unit}\n",style=muted)
    ascii=ascii_mode(console)
    for row in range(height):
        level=peak*(height-row)/height
        out.append(f"{label(level):>6} {glyph(console,'│','|')}",style=muted)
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
    out.append(f"{'0':>6} {glyph(console,'└','+')}{glyph(console,'─','-')*width}\n",style=muted)
    end=(f"{extent:.1f}s" if valid_times else "sample "+str(int(extent)+1))
    out.append(" "*8+"0"+(" "*max(1,width-len(end)-1))+end,style=muted)
    return out


def comparison_rows(console, entries, *, accent, cream, muted, ok, bad, warn, down, up):
    entries=list(entries)
    peaks=[v for _,r in entries for key in ("mbps","ul_mbps") if _valid(v:=r.get(key))]
    peak=max(peaks,default=1) or 1
    color=dict(accent=accent,muted=muted,ok=ok,bad=bad,warn=warn,down=down,up=up)
    output=[]
    for name,row in entries:
        status=row.get("display_status",row.get("status","QUEUED"))
        line=Text(name+"  ",style=f"bold {cream}");line.append_text(badge(console,status,**color))
        output.append(line)
        for key,direction,tone in (("mbps","DL",down),("ul_mbps","UL",up)):
            val=row.get(key)
            line=Text("  "+direction+" ",style=tone)
            if _valid(val) and status not in {"START FAIL","SKIPPED","NO ECHO"}:
                line.append_text(progress(console,val,peak,accent=tone,muted=muted,width=max(5,min(32,console.width-22))))
                line.append(" "+fmt(val)+" Mb/s",style=cream)
            else:line.append("--",style=muted)
            output.append(line)
        quality=Text("  RTT "+fmt(row.get("rtt"))+" ms  |  Loss "+fmt(row.get("loss"),2)+"%",style=muted)
        if row.get("jitter") is not None:quality.append("  |  Jitter "+fmt(row["jitter"])+" ms")
        output.append(quality)
        if row.get("p95") is not None:
            output.append(Text(f"  P95 {fmt(row['p95'])} ms  {row.get('replies',0)}/{row.get('attempts',0)} replies",style=muted))
        if row.get("reason"):output.append(Text("  "+str(row["reason"]),style=muted))
    return Group(*output) if output else Text("No completed tests yet",style=muted)


def benchmark_board(console, title, cases, rows, current, completed, terminal_states, *,
                    version, accent, divider, cream, muted, ok, bad, warn, down, up, compact=False, recent_indices=None):
    colors=dict(accent=accent,cream=cream,muted=muted,ok=ok,bad=bad,warn=warn,down=down,up=up)
    total=len(rows)
    heading_title=title.replace("·","-") if ascii_mode(console) else title
    head=heading(console,Text(glyph(console,"◴ ","~ ")+heading_title,style=f"bold {cream}"),accent=accent)
    if not total:return Group(head,Text("No benchmark cases selected",style=muted))
    row=rows[current];status=row["status"]
    phase=row.get("livePhase") if status not in terminal_states else None
    dl=row.get("liveRate") if phase=="DOWNLOAD" else row.get("mbps")
    ul=row.get("liveRate") if phase=="UPLOAD" else row.get("ul_mbps")
    engine,transport,direction=cases[current]
    active=Text(f"{engine} / {transport}  {direction} ",style=cream)
    active.append_text(badge(console,status,accent=accent,muted=muted,ok=ok,bad=bad,warn=warn,down=down,up=up))
    if row.get("round"):active.append(f"  Round {row['round']}",style=muted)
    if row.get("echo"):active.append(f"  Echo {row['echo']}",style=muted)
    cnt=Text(f"{completed}/{total} complete  {round(100*completed/total)}% ",style=cream)
    if console.width>=40:cnt.append_text(progress(console,completed,total,accent=accent,muted=muted,width=min(30,max(4,console.width-26))))
    if phase:cnt.append(f"\n{phase} {fmt(100*row.get('liveProgress',0),0)}% live",style=muted)
    quality=Text(f"RTT {fmt(row.get('rtt'))} ms  |  Loss {fmt(row.get('loss'),2)}%  |  Jitter {fmt(row.get('jitter'))} ms",style=muted)
    rates=Text.assemble(("DL "+fmt(dl),down),("  UL "+fmt(ul),up),(" Mb/s",cream))
    parts=[Text(f"KEROV Linux {version}",style=muted),head,active,rates,quality,cnt]
    if console.height>=28:
        value=ul if phase=="UPLOAD" else dl if dl is not None else ul
        tone=up if phase=="UPLOAD" or dl is None else down
        if _valid(value):
            parts.insert(3,Group(Text(("UPLOAD" if tone==up else "DOWNLOAD")+"  Mb/s",style=tone),
                                 block_text(console,fmt(value),tone=cream,width=console.width)))
        series=[(key,tone,label) for key,tone,label in (("downloadSamples",down,"Download"),("uploadSamples",up,"Upload")) if row.get(key)]
        remaining=console.height-17
        for key,col,label in series:
            # At short heights keep the live direction and leave room for the result list.
            if remaining<6:break
            if len(series)>1 and console.height<38 and label.upper()!=phase:continue
            parts.append(chart(console,row[key],tone=col,muted=muted,width=console.width-1,
                               height=3 if console.height<40 else 4,times=row.get(key+"Times"),unit=label+" Mb/s"))
            remaining-=7
        ordered=recent_indices if recent_indices is not None else [i for i,r in enumerate(rows) if r["status"] in terminal_states]
        last=[i for i in ordered if 0<=i<total and rows[i]["status"] in terminal_states]
        if remaining>=7:
            parts.extend([heading(console,Text("COMPARISON RESULTS",style=f"bold {cream}"),accent=accent),
                          comparison_rows(console,[(f"{cases[i][0]} / {cases[i][1]}",rows[i]) for i in last[-max(1,(remaining-2)//5):]],**colors)])
    parts.append(Text("Ctrl+C Cancel safely",style=muted))
    return Group(*parts)


def monitor_view(console, *, version, window, cpu, memory, connections, rx, tx, rx_hist, tx_hist,
                 cpu_hist, mem_hist, times, tunnels, tunnel_samples, accent, cream, muted, ok, bad,warn,down,up,page=0):
    head=heading(console,Text("LIVE MONITOR",style=f"bold {cream}"),accent=accent)
    host=Text(f"KEROV Linux {version}  |  {connections} conns",style=muted)
    rates=Text.assemble(("DL "+fmt(rx,2),down),("  UL "+fmt(tx,2),up),(" Mb/s",cream))
    cpu_mem=Text(f"CPU {fmt(cpu,0)}%   MEM {fmt(memory,0)}%",style=cream)
    width=min(console.width-1,70)
    parts=[head,host,rates,cpu_mem]
    if console.height>=25:
        for label,hist,col in (("Download",rx_hist,down),("Upload",tx_hist,up)):
            parts.append(chart(console,hist,tone=col,muted=muted,width=width,height=2 if console.height<34 else 4,times=times,unit=label+" Mb/s"))
    for label,value,hist in (("CPU",cpu,cpu_hist),("MEM",memory,mem_hist)):
        if console.height>=34:
            parts.append(gauge(console,label,value,accent=accent,cream=cream,muted=muted,width=min(30,console.width-16)))
    if tunnels:
        capacity=max(1,(console.height-sum(len(console.render_lines(part,pad=False)) for part in parts)-4)//4)
        start=min(max(0,page),max(0,len(tunnels)-capacity))
        parts.append(heading(console,Text(f"TUNNEL HEALTH {start+1}-{min(start+capacity,len(tunnels))}/{len(tunnels)}",style=f"bold {cream}"),accent=accent))
        for t in tunnels[start:start+capacity]:
            active=t["status"]=="active"
            line=Text(glyph(console,"●","*")+" "+t["name"],style=ok if active else bad)
            line.append("  "+t["status"].upper(),style=cream)
            line.append("\n  "+t["engine"]+" / "+t["transport"],style=muted)
            sample=tunnel_samples.get(t["name"]);rates=sample[2] if sample else None
            if rates is not None:
                line.append("\n  DL "+fmt(rates[0],2),style=down)
                line.append("  UL "+fmt(rates[1],2)+" Mb/s",style=up)
            else:line.append("\n  No rate sample",style=muted)
            if sample:
                source=sample[0]
                line.append("  "+("TCP" if source.startswith("tcp:") else "Service IP" if source.startswith("service:") else source),style=muted)
            if t.get("endpoint"):line.append("\n  "+str(t["endpoint"]),style=muted)
            parts.append(line)
    parts.append(Text(f"Last {window} samples  |  +/- Zoom  |  N/P Scroll  |  Q Back",style=muted))
    return Group(*parts)
