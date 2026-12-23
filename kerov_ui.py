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
from rich.cells import cell_len
from rich.rule import Rule
from rich.segment import Segment
from rich.style import Style
from rich.table import Table
from rich.text import Text
from rich.theme import Theme


SCREEN_BG="#08090a"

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
        "copper": ("#55d6ef", "#6bbdcd", "#e7e3da", "#b6c0c6"),
        "teal": ("#55d6ef", "#6bbdcd", "#e7e3da", "#b6c0c6"),
        "amber": ("#ffca4b", "#8b6a36", "#fff8e1", "#bebac3"),
        "wine": ("#ff9aa8", "#9e4e5d", "#fff2df", "#d8b8b8"),
        "contrast": ("bright_white", "bright_black", "bright_white", "white"),
    }


def semantic_colors(console):
    if console.color_system in ("256", "truecolor"):
        return ("#62ec68", "#ff777d", "#ffcc55", "#55d6ef", "#bd8ee1")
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

def _mini_icon(pattern):
    """One-row, three-cell monochrome line icon drawn at braille resolution."""
    chars=[]
    for c in range(0,6,2):
        bits=0
        for dx,weights in ((0,(1,2,4,64)),(1,(8,16,32,128))):
            for y,weight in enumerate(weights):
                if pattern[y][c+dx]=="1":bits|=weight
        chars.append(chr(0x2800+bits) if bits else " ")
    return "".join(chars)

MENU_ICONS={
    "01":("›_",">_"),"02":("◇","="),"03":("◴","~"),"04":("∿","~"),
    "05":(_mini_icon(("001100","010010","010010","111111")),"!"),
    "06":("⚒","*"),"07":("▣","#"),"08":("▥","x"),"09":("◎","@"),
    "10":("↻","r"),"11":("⌘","+"),
    "12":(_mini_icon(("111111","100001","011110","001100")),"o"),
}
MENU_HOTKEYS = dict(zip((f"{n:02}" for n in range(1,13)), "CMBLWDSRPUGV"))

# Pixel font shapes, with a triangular V and sloping K leg matching the reference.
LOGO_FONT={
    "K":("1100011","1100110","1111100","1111000","1100110","1100011"),
    "E":("1111111","1100000","1111100","1100000","1100000","1111111"),
    "R":("1111110","1100011","1111110","1101100","1100110","1100011"),
    "O":("0111110","1100011","1100011","1100011","1100011","0111110"),
    "V":("1100011","1100011","1100011","0110110","0011100","0001000"),
}
SPEED_FONT={
    "0":("01110","11011","11011","11011","11011","11011","01110"),
    "1":("011","111","011","011","011","011","111"),
    "2":("11110","00011","00011","01110","11000","11000","11111"),
    "3":("11110","00011","00011","01110","00011","00011","11110"),
    "4":("11010","11010","11010","11111","00010","00010","00010"),
    "5":("11111","11000","11000","11110","00011","00011","11110"),
    "6":("01110","11000","11000","11110","11011","11011","01110"),
    "7":("11111","00011","00010","00100","01000","01000","01000"),
    "8":("01110","11011","11011","01110","11011","11011","01110"),
    "9":("01110","11011","11011","01111","00011","00011","11110"),
    ".":("00","00","00","00","00","11","11"),
    "-":("000","000","000","111","000","000","000"),
}

def block_text(console, text, *, tone, width=None, logo=False, speed=False):
    text=str(text)
    font=LOGO_FONT if logo else SPEED_FONT if speed else FONT
    if ascii_mode(console) or any(c not in font for c in text):
        return Text(text,style=f"bold {tone}")
    height=len(next(iter(font.values())))
    if logo:
        # Two-by-two standard quadrant blocks give the slim, pixel-cut
        # wordmark half-cell horizontal precision on an ordinary terminal.
        pixels=["00".join(font[c][y] for c in text) for y in range(height)]
        quads=" ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"
        if math.ceil(len(pixels[0])/2)>(width or console.width):return Text(text,style=tone)
        packed=[]
        for y in range(0,height,2):
            upper=pixels[y];lower=pixels[y+1] if y+1<height else "0"*len(upper)
            if len(upper)%2:upper+="0";lower+="0"
            packed.append("".join(quads[int(upper[x])+2*int(upper[x+1])+4*int(lower[x])+8*int(lower[x+1])] for x in range(0,len(upper),2)))
        return Text("\n".join(packed),style=tone,no_wrap=True)
    rows=[" ".join(font[c][y].replace("0"," ").replace("1","█") for c in text) for y in range(height)]
    if len(rows[0])>(width or console.width):return Text(text,style=f"bold {tone}")
    packed=[]
    for y in range(0,height,2):
        lower=rows[y+1] if y+1<height else " "*len(rows[y])
        packed.append("".join(("█" if a==b=="█" else "▀" if a=="█" else "▄" if b=="█" else " ") for a,b in zip(rows[y],lower)))
    return Text("\n".join(packed),style=tone,no_wrap=True)


def heading(console, title, *, accent, cream=None):
    text=title.copy() if isinstance(title,Text) else Text.from_markup(str(title))
    if cream:text.style=f"bold {cream}"
    stroke=Text(glyph(console,"━━━━━","-----"),style=accent)
    return Group(text,stroke)


def _wire_rack(accent, cream, led, *, compact=False):
    """Three-tier isometric rack built from standard terminal glyphs only.

    The solid vertical rails are line glyphs; sloped wire edges are sampled at
    braille sub-cell resolution so the roof and case remain diamonds, not boxes.
    """
    columns=9 if compact else 15
    rows=6 if compact else 10
    w,h=columns*2,rows*4
    mid=w//2;left=1;right=w-2
    rise=3 if compact else 6
    tier=5 if compact else 8
    levels=2 if compact else 3
    top=0
    pixels={}
    overlay={}
    def point(x,y,color):
        if 0<=x<w and 0<=y<h:pixels[(x,y)]=color
    def line(x1,y1,x2,y2,color):
        length=max(abs(x2-x1),abs(y2-y1),1)
        for i in range(length+1):
            point(round(x1+(x2-x1)*i/length),round(y1+(y2-y1)*i/length),color)
    # The dashed cyan top stipple and pedestal are explicitly decorative.
    for y in range(top+2,top+rise*2-1,2):
        span=(mid-left)*(1-abs(y-top-rise)/rise)
        for x in range(math.ceil(mid-span)+2,math.floor(mid+span)-1,3):point(x,y,accent)
    offset=levels*tier+(2 if compact else 3)
    line(0,top+rise+offset,mid,top+2*rise+offset,accent)
    line(mid,top+2*rise+offset,w-1,top+rise+offset,accent)
    line(left,top+rise,mid,top,cream)
    line(mid,top,right,top+rise,cream)
    for n in range(levels+1):
        offset=n*tier
        line(left,top+rise+offset,mid,top+2*rise+offset,cream)
        line(mid,top+2*rise+offset,right,top+rise+offset,cream)
    for x,y in ((left,top+rise),(mid,top+2*rise),(right,top+rise)):
        end=y+levels*tier
        line(x,y,x,end,cream)
        for r in range((y+3)//4,end//4):overlay[x//2,r]=("│",cream)
    def free(c,r):
        return all(pixels.get((2*c+dx,4*r+dy))!=cream for dx in (0,1) for dy in range(4))
    for n in range(levels):
        start=n*tier
        for c in range(1,columns//2-1):
            x=2*c+1;y=round(top+rise+start+(x-left)*rise/(mid-left))+2
            for r in (y//4,(y+2)//4,(y+4)//4):
                if free(c,r):
                    overlay[c,r]=("╎",cream);break
        for c in ((columns//2+2,columns//2+3,columns//2+4) if not compact else (columns//2+1,columns//2+2)):
            x=2*c+1;y=round(top+2*rise+start-(x-mid)*rise/(right-mid))+4
            for r in (y//4,(y+2)//4,(y-2)//4):
                if free(c,r):
                    overlay[c,r]=("•",led);break
    result=[]
    for row in range(rows):
        out=Text(no_wrap=True)
        for col in range(columns):
            if (col,row) in overlay:
                char,color=overlay[col,row];out.append(char,style=color);continue
            bits=0;colors=[]
            for dx,weights in ((0,(1,2,4,64)),(1,(8,16,32,128))):
                for dy,weight in enumerate(weights):
                    color=pixels.get((2*col+dx,4*row+dy))
                    if color is not None:bits|=weight;colors.append(color)
            tone=cream if cream in colors else accent
            out.append(chr(0x2800+bits) if bits else " ",style=tone)
        result.append(out)
    return result


def server_art(accent, cream, ok, *, compact=False):
    return Text("\n").join(_wire_rack(accent,cream,ok,compact=compact))


def selected_style(console, warn):
    return f"bold {warn}"


def status_banner(console,version,status_line,*,cream,muted,ok):
    top=Text.assemble((glyph(console,"●","*")+"  ",ok),(f"KEROV Linux {version}",cream))
    top.append("  |  ",style=muted);top.append_text(status_line)
    if top.cell_len>console.width:
        top=Text.assemble((glyph(console,"●","*")+" ",ok),(f"KEROV {version} | ",cream))
        top.append_text(Text(" | ",style=muted).join(status_line.split("  |  ")))
    if top.cell_len>console.width:
        top=Text.assemble((f"KEROV {version} | ",cream))
        top.append_text(Text("|",style=muted).join(status_line.split("  |  ")))
    return top


def brand_banner(console, version, status_line, *, accent, cream, muted, compact=False, ok="green", rack_color=None):
    top=status_banner(console,version,status_line,cream=cream,muted=muted,ok=ok)
    if ascii_mode(console) or console.height<27 or console.width<32:
        return top
    if compact and console.width>=52:return top
    narrow=console.width<52 or console.height<35
    rack=_wire_rack(accent,cream,rack_color or muted,compact=narrow)
    word=block_text(console,"KEROV",tone=cream,logo=True)
    # The first upper-left cell in the approved wordmark is cyan.
    if word.plain and word.plain[0] in "█▀▄":word.stylize(accent,0,1)
    wordlines=word.split("\n",allow_blank=True)
    if narrow and console.width<38:return Group(top,*wordlines,Text("        L i n u x",style=cream))
    indent=1 if narrow else 4
    rack_x=29 if narrow else 34
    logo_y=1 if narrow else 2
    subtitle_y=logo_y+3
    cable_y=subtitle_y+2
    rows=[]
    for y,line in enumerate(rack):
        left=Text()
        if logo_y<=y<logo_y+len(wordlines):
            left=Text(" "*indent);left.append_text(wordlines[y-logo_y])
        elif y==subtitle_y:
            left=Text(" "*(indent+8)+"L i n u x",style=cream)
        elif not narrow and y in (cable_y,cable_y+1):
            first="· · · ●─────┐";second="└─────□──────┘"
            x1=indent+cell_len(first)-1;x2=x1+cell_len(second)-1
            if y==cable_y:
                left=Text(" "*indent+first+" "*max(0,x2-x1-1)+"┌"+"─"*max(0,rack_x-x2-1),style=accent)
            else:
                left=Text(" "*x1+second,style=accent)
        left.pad_right(max(0,rack_x-left.cell_len))
        left.append_text(line)
        rows.append(left)
    return Group(top,Text(""),*rows)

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
    return brand_banner(console,version,status_line,accent=accent,cream=cream,muted=muted,compact=compact,ok=ok,rack_color=ok)


def system_line(console, *, cpu, memory, disk, uptime, free_gb, cream, muted, accent, health=None, ok="green", warn="yellow"):
    line=Text()
    if health is not None and console.width>=44:
        line.append(glyph(console,"●","*")+"  ",style=ok if health=="healthy" else warn)
        line.append("System: ",style=cream)
        line.append(health,style=ok if health=="healthy" else warn)
        line.append("  |  ",style=accent)
    else:
        line.append("System: ",style=cream)
    line.append(f"CPU {fmt(cpu,0)}%  MEM {fmt(memory,0)}%",style=cream)
    if console.width>=53:
        line.append(f"  |  {fmt(free_gb,1)} GB free",style=cream)
    elif console.height>=24:
        line.append(f"\n  {fmt(free_gb,1)} GB free RAM",style=muted)
    return line


def navigation_line(console, code, name, desc, *, selected, accent, cream, muted, warn, width=None, show_hotkey=False):
    icon=glyph(console,*MENU_ICONS.get(code,("›",">")))
    mark=glyph(console,"▶",">") if selected else " "
    style=selected_style(console,warn) if selected else cream
    prefix=f"{mark}  {icon}"+" "*max(1,4-cell_len(icon))+f"{code}  "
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
    title="M A I N  M E N U" if count==len(items) else f"MAIN MENU {start+1}-{start+count}/{len(items)}"
    head=heading(console,Text(title,style=cream),accent=accent)
    out=[head]
    if console.height>=27:out.append(Text(""))
    airy=console.height>=45 and console.width>=49 and count==len(items)
    for idx,item in enumerate(items[start:start+count]):
        out.append(navigation_line(console,*item,selected=item[0]==selected,accent=accent,cream=cream,
                                   muted=muted,warn=warn,width=console.width))
        if airy and idx<count-1:out.append(Text(""))
    if console.height>=35:out.append(Text(""))
    return Group(*out)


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
    line=Text(glyph(console,"■","#")*count,style=tone)
    line.append(glyph(console,"■" if console.color_system else "░",".")*(width-count),style="#30353a" if console.color_system in ("truecolor","256") else "bright_black")
    return line


def comparison_rows(console, entries, *, accent, cream, muted, ok, bad, warn, down, up, include_detail=True):
    entries=list(entries)
    peaks=[v for _,r in entries for key in ("mbps","ul_mbps") if _valid(v:=r.get(key))]
    peak=max(peaks,default=1) or 1
    color=dict(accent=accent,muted=muted,ok=ok,bad=bad,warn=warn,down=down,up=up)
    output=[]
    wide=console.width>=49
    name_w=min(27,max(17,console.width//3))
    bar_w=max(5,min(38,console.width-name_w-17))
    for name,row in entries:
        status=row.get("display_status",row.get("status","QUEUED"))
        measured=status not in {"START FAIL","SKIPPED","NO ECHO"}
        dl=row.get("mbps") if measured else None
        ul=row.get("ul_mbps") if measured else None
        marker,tone=(("●",ok) if status=="OK" else ("●",warn) if status in {"UNSTABLE","TCP ONLY","UDP ONLY"} else ("○",bad))
        lead=Text(glyph(console,marker,"*" if marker=="●" else "o")+" ",style=tone)
        lead.append(name,style=cream)
        if wide and lead.cell_len<=name_w and _valid(dl):
            lead.pad_right(name_w-lead.cell_len)
            lead.append_text(_comparison_bar(console,dl,peak,bar_w,down,muted))
            lead.append(f"  {fmt(dl)} Mb/s",style=cream)
            output.append(lead)
        else:
            if status!="OK":lead.append(" "+status,style=tone)
            output.append(lead)
            line=Text("  DL ",style=down)
            if _valid(dl):
                line.append_text(_comparison_bar(console,dl,peak,min(30,max(4,console.width-19)),down,muted))
                line.append(" "+fmt(dl)+" Mb/s",style=cream)
            else:line.append("--",style=muted)
            output.append(line)
        quality=Text(" "* (name_w if wide else 2),style=muted)
        quality.append("RTT "+fmt(row.get("rtt") if measured else None)+" ms  |  Loss "+fmt(row.get("loss") if measured else None,2)+"%",style=muted)
        if status!="OK" and wide and _valid(dl):quality.append("  "+status,style=tone)
        output.append(quality)
        # Keep upload visible in the compact live board as well as final results.
        upload=Text(" "*max(2,name_w-3)+"UL " if wide else "  UL ",style=up)
        if _valid(ul):
            upload.append_text(_comparison_bar(console,ul,peak,bar_w if wide else min(30,max(4,console.width-19)),up,muted))
            upload.append(f"  {fmt(ul)} Mb/s",style=cream)
        else:upload.append("--",style=muted)
        output.append(upload)
        if include_detail and (row.get("jitter") is not None or row.get("p95") is not None):
            detail=Text("  ",style=muted)
            if row.get("jitter") is not None:detail.append("Jitter "+fmt(row["jitter"])+" ms",style=muted)
            if row.get("p95") is not None:detail.append(f"  |  P95 {fmt(row['p95'])} ms  {row.get('replies',0)}/{row.get('attempts',0)} replies",style=muted)
            output.append(detail)
        if row.get("reason") and include_detail:output.append(Text("  "+str(row["reason"]),style=muted))
    return Group(*output) if output else Text("No completed tests yet",style=muted)


def _rate_readout(console,value,quality,*,cream,accent,muted,wide):
    number=block_text(console,fmt(value),tone=cream,width=console.width-20 if wide else console.width,speed=True)
    if not wide:return Group(number,Text("Mb/s",style=cream),quality)
    digits=number.split("\n",allow_blank=True)
    stats=quality.split("\n",allow_blank=True)
    left_w=max(d.cell_len for d in digits)+6
    if left_w+max(s.cell_len for s in stats)+3>console.width:
        return Group(number,Text("Mb/s",style=cream),quality)
    result=[]
    for i in range(max(len(digits),len(stats))):
        line=digits[i].copy() if i<len(digits) else Text()
        if i==len(digits)-1:line.append(" Mb/s",style=cream)
        line.pad_right(max(0,left_w-line.cell_len))
        line.append(glyph(console,"│","|")+"  ",style=accent)
        if i<len(stats):line.append_text(stats[i])
        result.append(line)
    return Group(*result)


def _speedometer(console):
    if ascii_mode(console):return ("/---\\","| ^ |")
    pattern=("00111100","01000010","10000001","10000001","10000101","10001001","10011001","00010000")
    out=[]
    for y0 in (0,4):
        chars=[]
        for x0 in (0,2,4,6):
            bits=0
            for dx,weights in ((0,(1,2,4,64)),(1,(8,16,32,128))):
                for dy,weight in enumerate(weights):
                    if pattern[y0+dy][x0+dx]=="1":bits|=weight
            chars.append(chr(0x2800+bits) if bits else " ")
        out.append("".join(chars))
    return tuple(out)


def benchmark_board(console, title, cases, rows, current, completed, terminal_states, *,
                    version, accent, divider, cream, muted, ok, bad, warn, down, up, compact=False, recent_indices=None):
    colors=dict(accent=accent,cream=cream,muted=muted,ok=ok,bad=bad,warn=warn,down=down,up=up)
    total=len(rows)
    matrix="CONNECTION TEST" in title.upper() or "SMART BENCHMARK" in title.upper()
    head_title="SMART BENCHMARK" if matrix else title.split("·",1)[0].strip()
    if not total:return Group(heading(console,head_title,accent=accent),Text("No benchmark cases selected",style=muted))
    row=rows[current];status=row["status"]
    phase=row.get("livePhase") if status not in terminal_states else None
    dl=row.get("liveRate") if phase=="DOWNLOAD" else row.get("mbps")
    ul=row.get("liveRate") if phase=="UPLOAD" else row.get("ul_mbps")
    engine,transport,direction=cases[current]
    active=Text(f"{engine} / {transport}  {direction} ",style=muted)
    active.append_text(badge(console,status,accent=accent,muted=muted,ok=ok,bad=bad,warn=warn,down=down,up=up))
    if row.get("round"):active.append(f"  Round {row['round']}",style=muted)
    if row.get("echo"):active.append(f"  Echo {row['echo']}",style=muted)
    mode=title.split("·",1)[1].strip().title() if "·" in title and matrix else "Smart" if matrix else head_title.title()
    live_percent=round(100*row.get("liveProgress",0)) if phase else None
    percent=live_percent if live_percent is not None else round(100*completed/total)
    gauge_top,gauge_bottom=_speedometer(console)
    title_line=Text(gauge_top+"  ",style=accent)
    title_line.append("S M A R T  B E N C H M A R K" if matrix and console.width>=40 else head_title,style=cream)
    subtitle=Text(gauge_bottom+"  ",style=accent)
    subtitle.append("Intelligent multi-route performance test" if matrix and console.width>=46 else "Multi-route performance test" if matrix else "Tunnel performance test",style=muted)
    quality=Text("RTT:  ",style=cream);quality.append(fmt(row.get("rtt"))+" ms",style=down)
    quality.append("\nLoss: ",style=cream);quality.append(fmt(row.get("loss"),2)+"%",style=ok if row.get("loss")==0 else muted)
    quality.append("\nMode: ",style=cream);quality.append(mode,style=accent)
    rates=Text.assemble(("DL "+fmt(dl),down),("  UL "+fmt(ul),up),(" Mb/s",cream))
    test_status=Text(glyph(console,"●","*")+" testing",style=ok if status not in terminal_states else muted)
    test_status.append("  |  Benchmark",style=cream)
    top=status_banner(console,version,test_status,cream=cream,muted=muted,ok=ok)
    # A compact mode preserves the real measurements on short terminals.
    if console.height<26:
        part=Text(f"{completed}/{total} complete  {round(100*completed/total)}%",style=cream)
        if phase:part.append(f"  {phase} {percent}%",style=accent)
        return Group(top,title_line,active,rates,quality,part,Text("Ctrl+C Cancel safely",style=muted))
    parts=[top,title_line,subtitle,Text(glyph(console,"━━━━","----"),style=accent)]
    value=ul if phase=="UPLOAD" else dl if dl is not None else ul
    if _valid(value):
        parts.append(_rate_readout(console,value,quality,cream=cream,accent=accent,muted=muted,wide=console.width>=49))
    else:parts.append(quality)
    # Show the actual current direction, other measured rate, and case.
    key="uploadSamples" if phase=="UPLOAD" else "downloadSamples"
    if not row.get(key):key="uploadSamples" if row.get("uploadSamples") else "downloadSamples"
    if row.get(key):
        chart_tone=up if key=="uploadSamples" else down
        graph=chart(console,row[key],tone=chart_tone,muted=cream,width=console.width-1,
                    height=6 if console.height>=42 else 3,times=row.get(key+"Times"),unit="Mb/s")
        if sum(len(console.render_lines(p,pad=False)) for p in parts)+len(console.render_lines(graph,pad=False))+5<=console.height:parts.append(graph)
    else:parts.append(Text("Awaiting speed samples",style=muted))
    count=Text("Testing routes... " if matrix else "Testing tunnel... ",style=cream)
    if console.width>=40:
        count.append_text(progress(console,percent,100,accent=accent,muted=muted,width=max(5,min(35,console.width-count.cell_len-8))))
    count.append(f"  {percent}%",style=cream)
    parts.append(count)
    detail=Text(f"{completed}/{total} complete ({round(100*completed/total)}%)  ",style=muted)
    detail.append_text(active)
    parts.append(detail)
    parts.append(rates)
    # Compact rows show both measured directions and quality.
    ordered=recent_indices if recent_indices is not None else [i for i,r in enumerate(rows) if r["status"] in terminal_states]
    last=[i for i in ordered if 0<=i<total and rows[i]["status"] in terminal_states]
    footer=Group(Text(glyph(console,"─","-")*min(console.width,68),style=accent),Text("Ctrl+C Cancel safely",style=muted))
    left=console.height-sum(len(console.render_lines(p,pad=False)) for p in parts)-3
    if left>=5:
        sub=heading(console,Text("C O M P A R I S O N  R E S U L T S" if console.width>=40 else "COMPARISON RESULTS",style=cream),accent=accent)
        parts.append(sub);left-=2
        chosen=[]
        for i in reversed(last):
            candidate=(f"{cases[i][0]} / {cases[i][1]}",rows[i])
            trial=comparison_rows(console,[candidate,*chosen],**colors,include_detail=False)
            if len(console.render_lines(trial,pad=False))>left:break
            chosen.insert(0,candidate)
            if len(chosen)>=5:break
        parts.append(comparison_rows(console,chosen,**colors,include_detail=False))
    parts.append(footer)
    return Group(*parts)


def monitor_view(console, *, version, window, cpu, memory, connections, rx, tx, rx_hist, tx_hist,
                 cpu_hist, mem_hist, times, tunnels, tunnel_samples, accent, cream, muted, ok, bad,warn,down,up,page=0):
    head=heading(console,Text("LIVE MONITOR",style=f"bold {cream}"),accent=accent)
    host=status_banner(console,version,Text(f"Monitor  |  {connections} conns",style=cream),cream=cream,muted=muted,ok=ok)
    rates=Text.assemble(("DL "+fmt(rx,2),down),("  UL "+fmt(tx,2),up),(" Mb/s",cream))
    cpu_mem=Text(f"CPU {fmt(cpu,0)}%   MEM {fmt(memory,0)}%",style=cream)
    width=min(console.width-1,70)
    parts=[host,head,rates,cpu_mem]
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
