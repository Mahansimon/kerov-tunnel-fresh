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
from rich.table import Table
from rich.cells import cell_len
from rich.rule import Rule
from rich.text import Text
from rich.theme import Theme


def surface(body):
    """Use the SSH client's own terminal background and regular scrollback."""
    return body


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
            "copper": ("bright_red", "bright_black", "bright_white", "white"),
            "wine": ("bright_magenta", "magenta", "bright_white", "white"),
            "amber": ("bright_yellow", "yellow", "bright_white", "white"),
            "contrast": ("bright_white", "white", "bright_white", "white"),
        }
    return {
        "copper": ("#ff7861", "#785a50", "#f3eee7", "#b5ada4"),
        "wine": ("#ff9aa8", "#9e4e5d", "#fff2df", "#d8b8b8"),
        "amber": ("#ffbe69", "#aa7651", "#fff6d6", "#dac5ae"),
        "contrast": ("bright_white", "white", "bright_white", "white"),
    }


def semantic_colors(console):
    accent,_,cream,_=palettes(console)["copper"]
    if console.color_system in ("256","truecolor"):
        return cream,"#ff654f","#f6c477",accent,accent
    return cream,"red","yellow",accent,accent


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


def frame(console,body,*,divider,ok,bad,warn,accent,**options):
    border=options.pop("border_style","")
    options["border_style"]={"red":bad,"yellow":warn,"green":ok}.get(border,divider)
    options["box"]=box.ASCII if ascii_mode(console) else box.SQUARE
    options.setdefault("title_align","left")
    return Panel(body,**options)


def rule(console, *args, **options):
    if ascii_mode(console):
        options["characters"] = "-"
    else:
        options.setdefault("characters", "─")
    return Rule(*args, **options)


def table(console,*args,**options):
    options.setdefault("box",box.ASCII if ascii_mode(console) else box.SIMPLE_HEAD)
    options.setdefault("safe_box",True)
    return Table(*args,**options)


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


def badge(console,label,*,accent,muted,ok,bad,warn,down,up):
    color={"QUEUED":muted,"SETUP":accent,"WARMUP":accent,"WAITING ECHO":warn,
           "ECHO":warn,"UDP ECHO":warn,"DOWNLOAD":ok,"UPLOAD":ok,"OK":ok,
           "UNSTABLE":warn,"NO ECHO":bad,"START FAIL":bad,"SKIPPED":muted,
           "TCP ONLY":warn,"UDP ONLY":warn}.get(label,muted)
    return Text(f"{glyph(console,'●','*')} {label}",style=f"bold {color}")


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


def heading(console,title,*,accent,cream=None,divider=None):
    text=title.copy() if isinstance(title,Text) else Text.from_markup(str(title))
    text.stylize(f"bold {cream or accent}")
    return rule(console,text,style=divider or accent,align="left")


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


def benchmark_board(console,title,cases,rows,current,completed,terminal_states,*,
                    version,accent,divider,cream,muted,ok,bad,warn,down,up,compact=False,recent_indices=None):
    """The original 6.0.0 table; current probe state remains live and truthful."""
    total=len(rows)
    sep=glyph(console,"·","-");mult=glyph(console,"×","x");dash=glyph(console,"–","-")
    if ascii_mode(console):title=title.replace("·","-").replace("×","x")
    head=rule(console,Text(title,style=f"bold {accent}"),style=divider,align="left")
    if not total:return Group(head,Text("No benchmark cases selected",style=muted))
    current=min(max(0,current),total-1)
    row=rows[current];phase=row.get("livePhase") if row["status"] not in terminal_states else None
    dl=row.get("liveRate") if phase=="DOWNLOAD" else row.get("mbps")
    ul=row.get("liveRate") if phase=="UPLOAD" else row.get("ul_mbps")
    engine,transport,direction=cases[current]
    active=Text(f"  {engine} / {transport} {sep} {direction} {sep} {row['status']}",style=cream)
    if row.get("carrierPort"):active.append(f" {sep} carrier {row['carrierPort']}",style=muted)
    if row.get("round"):active.append(f" {sep} {mult}{row['round']}",style=muted)
    rates=Text(f"  {glyph(console,'↓','v')} {fmt(dl)} / {glyph(console,'↑','^')} {fmt(ul)} Mbps",style=cream)
    if phase and _valid(row.get("liveProgress")):rates.append(f" {sep} {phase} {round(100*row['liveProgress'])}%",style=muted)
    if row.get("rtt") is not None or row.get("loss") is not None:rates.append(f" {sep} RTT {fmt(row.get('rtt'))} ms {sep} Loss {fmt(row.get('loss'))}%",style=muted)
    else:rates.append(" {sep} RTT --",style=muted)
    footer=Text("Ctrl+C Cancel safely",style=muted)
    colors=dict(accent=accent,muted=muted,ok=ok,bad=bad,warn=warn,down=down,up=up)
    def build(limit):
        start=max(0,min(current-limit//2,total-limit));end=min(total,start+limit)
        progress_line=Text(f"  {completed}/{total} complete {sep} {round(100*completed/total)}%",style=cream)
        if total!=limit:progress_line.append(f"  {sep}  showing {start+1}{dash}{end}",style=muted)
        skinny=console.width<64;narrow=console.width<42
        t=table(console,expand=True,header_style=f"bold {cream}",border_style=divider,padding=(0,1))
        t.add_column("#",no_wrap=True,justify="right",style=muted)
        t.add_column("Engine / Transport",ratio=3,overflow="fold")
        if not skinny:t.add_column("Mode",no_wrap=True,style=muted)
        t.add_column("Status",no_wrap=not narrow,overflow="fold")
        if not narrow:t.add_column("Echo",justify="right",no_wrap=True,style=muted)
        t.add_column(glyph(console,"↓ / ↑ Mbps","DL/UL Mbps"),justify="right",no_wrap=not narrow,overflow="fold")
        for index in range(start,end):
            en,tr,di=cases[index];data=rows[index]
            name=Text(f"{en} / {tr}",style=cream)
            if skinny:name.append(f" {sep} {di}",style=muted)
            cells=[str(index+1),name]
            if not skinny:cells.append(di.upper())
            status=badge(console,data["status"],**colors)
            if narrow and data.get("echo"):status.append("\n"+str(data["echo"]),style=muted)
            cells.append(status)
            if not narrow:cells.append(str(data.get("echo","—" if not ascii_mode(console) else "--")))
            live=data.get("livePhase") if data["status"] not in terminal_states else None
            a=data.get("liveRate") if live=="DOWNLOAD" else data.get("mbps")
            b=data.get("liveRate") if live=="UPLOAD" else data.get("ul_mbps")
            cells.append(f"{fmt(a)} / {fmt(b)}")
            t.add_row(*cells)
        return Group(head,progress_line,active,rates,t,footer)
    limit=min(total,max(1,console.height-12),8)
    for count in range(limit,0,-1):
        view=build(count)
        if len(console.render_lines(view,pad=False))<=console.height:return view
    # Very short keyboard viewport: keep real current values and progress.
    return Group(head,Text(f"  {completed}/{total} complete {sep} {round(100*completed/total)}%",style=cream),active,rates,footer)


def monitor_view(console,*,version,window,cpu,memory,connections,rx,tx,rx_hist,tx_hist,
                 cpu_hist,mem_hist,times,tunnels,tunnel_samples,accent,cream,muted,ok,bad,warn,down,up,page=0,
                 divider=None,memory_used=None,memory_total=None):
    divider=divider or accent
    def series(hist,width,scale=None):
        vals=list(hist);width=min(max(1,width),len(vals))
        if not width:return ""
        samples=[]
        for i in range(width):
            chunk=[v for v in vals[i*len(vals)//width:(i+1)*len(vals)//width] if _valid(v)]
            samples.append(max(chunk) if chunk else None)
        peak=scale or max([.001]+[v for v in samples if _valid(v)])
        chars=" .:-=+*#" if ascii_mode(console) else "▁▂▃▄▅▆▇█"
        return "".join(chars[min(7,max(0,round(v*7/peak)))] if _valid(v) else " " for v in samples)
    graph_width=max(5,min(26,console.width//2-8))
    graphs=f"CPU {series(cpu_hist,graph_width,100)}  RAM {series(mem_hist,graph_width,100)}"
    def panel(body,title):return frame(console,body,title=title,divider=divider,ok=ok,bad=bad,warn=warn,accent=accent)
    start=min(max(0,page),max(0,len(tunnels)-1));title=f"LIVE {window}s · +/- · N/P · Q"
    if console.width<88:
        view=Text(f"CPU {fmt(cpu,0)}% · RAM {fmt(memory,0)}% · {connections} conns\n",style=cream)
        view.append(graphs+"\n",style=accent)
        for arrow,fallback,val,hist in (("↓","v",rx,rx_hist),("↑","^",tx,tx_hist)):
            view.append(f"{glyph(console,arrow,fallback)} {fmt(val,2)} Mbps  ",style=accent)
            view.append(series(hist,max(3,console.width-23))+"\n",style=muted)
        for i,row in enumerate(tunnels[start:],start):
            sample=tunnel_samples.get(row["name"]);rates=sample[2] if sample else None
            entry=Text(row["name"]+" · "+row["status"]+"\n",style=cream)
            entry.append((f"{glyph(console,'↓','v')} {fmt(rates[0],2)} {glyph(console,'↑','^')} {fmt(rates[1],2)} Mbps" if rates is not None else "No rate sample")+"\n",style=muted)
            trial=view.copy();trial.append_text(entry)
            if len(console.render_lines(panel(trial,title),pad=False))+1>console.height:break
            view=trial
        return panel(view,title)
    text=Text()
    for arrow,val,hist,label,tone in (("↓",rx,rx_hist,"RX (Download)",ok),("↑",tx,tx_hist,"TX (Upload):",accent)):
        text.append(f"{arrow} {label}: ",style=f"bold {tone}")
        text.append(f"{fmt(val,2):>6} Mbps   ",style=f"bold {cream}")
        text.append(series(hist,34)+"\n",style=tone)
    text.append("\nCPU: ",style=f"bold {accent}")
    text.append(str(fmt(cpu,1))+"%   RAM: ",style=cream)
    text.append(f"{fmt(memory_used)}/{fmt(memory_total)} GB   Conns: {connections}\n{graphs}",style=cream)
    net=panel(text,f"LIVE · {window}s · +/- Zoom · N/P Scroll · Q Exit")
    tbl=table(console,title=Text("ACTIVE TUNNEL HEALTH",style=f"bold {accent}"),border_style=divider,header_style=f"bold {cream}",expand=True)
    for name in ("Name","Engine","Transport","Endpoint","↓ / ↑ Mbps","Counter","Health"):tbl.add_column(name,overflow="fold")
    for row in tunnels[start:start+max(1,console.height-14)]:
        sample=tunnel_samples.get(row["name"]);rates=sample[2] if sample else None;source=sample[0] if sample else ""
        speed=f"{fmt(rates[0],3)} / {fmt(rates[1],3)}" if rates is not None else "--"
        counter="TCP" if source.startswith("tcp:") else "Service IP" if source.startswith("service:") else source or "--"
        health=Text("● "+row["status"].upper(),style=ok if row["status"]=="active" else bad)
        tbl.add_row(row["name"],row["engine"],row["transport"],row.get("endpoint","-"),speed,counter,health)
    if not tunnels:tbl.add_row("No tunnels","-","-","-","-","-","-")
    return Group(net,tbl)
