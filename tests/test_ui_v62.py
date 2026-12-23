"""CLI design and input validation regressions; no network or root needed."""
import io
from unittest.mock import patch

import pytest
from rich.cells import cell_len
from rich.console import Console

import kerov as k
import kerov_ui as ui


CASES = [("backhaul", "tcp", "reverse"), ("overal", "tls", "direct"),
         ("rakhsh", "tcp", "direct"), ("ctunnel", "tcp", "reverse"), ("paqet", "tcp", "direct")]


def board_sample():
    board = k.BenchmarkBoard("SMART BENCHMARK · FULL", CASES)
    board.record(0, "OK", mbps=184.1, ul_mbps=97.5, loss=0, rtt=33.2, jitter=2)
    board.record(1, "START FAIL")
    board.record(2, "UPLOAD", round=2, mbps=182.4, echo="8/12",
                 livePhase="UPLOAD", liveRate=96.2, liveProgress=.5)
    return board


@pytest.mark.parametrize("width,height", [(124,40), (80,24), (40,30), (32,16)])
@pytest.mark.parametrize("ascii_mode", [False, True])
def test_live_board_responsive(width,height,ascii_mode):
    console = Console(file=io.StringIO(), width=width, height=height, color_system=None,
                      force_terminal=True)
    with patch.object(k,"console",console), patch.dict("os.environ", {"TERM":"xterm-256color", "KEROV_ASCII":"1" if ascii_mode else "0", "KEROV_COMPACT":"0"}):
        board = board_sample()
        with console.capture() as capture:
            console.print(board.render())
    text = capture.get()
    assert all(cell_len(line) <= width for line in text.splitlines())
    assert len(text.splitlines()) <= height
    assert "2/5 complete" in text and "40%" in text and "182.4" in text and "96.2" in text
    assert "UPLOAD" in text and "Ctrl+C" in text and "rakhsh" in text
    assert "--" in text # No RTT/LOSS/Jitter measurement has been reported for the current case yet.
    if ascii_mode:
        assert text.isascii()


def test_live_phase_reset_and_new_round_clear_old_measurements():
    board = board_sample()
    board.record(2, "OK", mbps=182.4, ul_mbps=96.2, rtt=34, loss=0, jitter=3)
    assert "liveRate" not in board.rows[2]
    board.record(2, "SETUP", round=3)
    assert board.rows[2] == {"status":"SETUP", "round":3}
    board.probe = lambda *a: None
    assert board.completed == 2


def test_speed_sample_is_not_final_measurement():
    board = k.BenchmarkBoard("MANAGED TEST", [CASES[0]])
    with patch.object(board,"live"):
        board.speed("DOWNLOAD", 51.2,.25,True)
    assert board.rows[0]["liveRate"] == 51.2
    assert "mbps" not in board.rows[0]


def test_status_semantics_different_colors():
    console=Console(file=io.StringIO(),force_terminal=True,color_system="truecolor")
    ok,bad,warn,down,up = ui.semantic_colors(console)
    assert len({ok,bad,warn,down,up})==5
    colors = dict(accent="yellow", muted="white",ok=ok,bad=bad,warn=warn,down=down,up=up)
    assert ok in ui.badge(console,"OK",**colors).style
    assert bad in ui.badge(console,"START FAIL",**colors).style
    assert down in ui.badge(console,"DOWNLOAD",**colors).style
    assert up in ui.badge(console,"UPLOAD",**colors).style


@pytest.mark.parametrize("link", [None,"kerov-test://bad", "kerov-test://????", "kerov-test://"])
def test_malformed_sync_link_value_error(link):
    with pytest.raises(ValueError):
        k.decode_link(link,"kerov-test")


@pytest.mark.parametrize("payload", [[],[1,2],None,17,"hello",True])
def test_sync_link_requires_object(payload):
    with pytest.raises(ValueError,match="object"):
        k.decode_link(k.encode_link("kerov-test",payload),"kerov-test")


def test_speed_test_link_error_returns_to_cli():
    console=Console(file=io.StringIO(),width=80,color_system=None)
    with patch.object(k,"console",console), patch.object(k,"render_header"), patch.object(k.Prompt,"ask",return_value="2"), \
         patch.object(k,"read_sync_link",return_value=k.encode_link("kerov-test",[1,2])), \
         patch.object(k,"pause") as pause,patch.object(k,"_serve_managed_benchmark") as peer:
        k.speed_test_menu()
    assert "Speed test peer failed:" in console.file.getvalue()
    peer.assert_not_called()
    pause.assert_called_once()
    data = {"kind":"managed", "nested":{"number":1}}
    assert k.decode_link(k.encode_link("kerov-test",data),"kerov-test") == data


@pytest.mark.parametrize("width,height",[(124,40),(80,24),(40,30),(32,16)])
def test_control_center_navigation_width_and_selection(width,height):
    console=Console(file=io.StringIO(),width=width,height=height,color_system=None,force_terminal=True)
    with patch.object(k,"console",console),patch.dict("os.environ",{"TERM":"xterm-256color","KEROV_ASCII":"0"}):
        k._render_main_menu(selected="08",full=True)
    out=console.file.getvalue()
    assert all(cell_len(line)<=width for line in out.splitlines())
    assert "08" in out and "Uninstall" in out
    if height>=23:
        for name in ("CONTROL CENTER","Create tunnel","Load balancing","Doctor / tools","Speed test"):
            assert name in out


def test_selected_navigation_uses_approved_blue_full_width():
    console=Console(file=io.StringIO(),width=80,color_system="truecolor",force_terminal=True)
    line=ui.navigation_line(console,"01","Create Tunnel","",selected=True,accent="#46f1d8",cream="white",muted="cyan",warn="#ffae46",width=76)
    assert line.cell_len==76 and line.style=="bold #46f1d8 on #10212d"
    assert "[C]" not in line.plain
    assert "[C]" in ui.navigation_line(console,"01","Create Tunnel","",selected=True,accent="#46f1d8",cream="white",muted="cyan",warn="#ffae46",width=76,show_hotkey=True).plain


def test_main_arrow_opens_selected_and_restores_terminal():
    import os,pty,termios
    master,slave=pty.openpty()
    console=Console(file=io.StringIO(),width=80)
    try:
        with os.fdopen(slave,"r",closefd=False) as terminal,patch("sys.stdin",terminal),patch("sys.stdout.isatty",return_value=True),patch.object(k,"console",console):
            previous=termios.tcgetattr(slave)
            os.write(master,b"\x1b[B\x1b[B\n")
            redraw=[]
            assert k._read_main_choice(redraw.append)=="3"
            assert redraw==["02","03"]
            assert termios.tcgetattr(slave)==previous
    finally:
        os.close(master);os.close(slave)


def test_benchmark_chart_records_only_real_current_round_samples():
    board=k.BenchmarkBoard("SMART BENCHMARK",[CASES[0]])
    with patch.object(board,"live"):
        for rate in (12.5,35.6,31.7):board.speed("DOWNLOAD",rate,.5)
        board.speed("UPLOAD",17.3,.4)
    assert board.rows[0]["downloadSamples"]==[12.5,35.6,31.7]
    assert board.rows[0]["uploadSamples"]==[17.3]
    assert "mbps" not in board.rows[0] and "ul_mbps" not in board.rows[0]
    board.record(0,"SETUP",round=2)
    assert not board.rows[0].get("downloadSamples")


@pytest.mark.parametrize("typed,expected",[(b"12\n","12"),(b"m\n","m"),(b"d\n","d"),(b"/backup\n","/backup"),(b"q","q"),(b"\n","1")])
def test_main_choice_numeric_letter_and_search_in_pty(typed,expected):
    import os,pty,termios
    master,slave=pty.openpty()
    console=Console(file=io.StringIO(),width=32)
    try:
        with os.fdopen(slave,"r",closefd=False) as terminal,patch("sys.stdin",terminal),patch("sys.stdout.isatty",return_value=True),patch.object(k,"console",console):
            previous=termios.tcgetattr(slave);os.write(master,typed)
            assert k._read_main_choice(lambda _:None)==expected
            assert termios.tcgetattr(slave)==previous
    finally:os.close(master);os.close(slave)


@pytest.mark.parametrize("failure",[EOFError,KeyboardInterrupt])
def test_main_choice_restores_terminal_on_interrupt_and_eof(failure):
    import os,pty,termios
    master,slave=pty.openpty();console=Console(file=io.StringIO(),width=32)
    try:
        with os.fdopen(slave,"r",closefd=False) as terminal,patch("sys.stdin",terminal),patch("sys.stdout.isatty",return_value=True),patch.object(k,"console",console),patch.object(k.os,"read",side_effect=failure):
            previous=termios.tcgetattr(slave)
            with pytest.raises(failure):k._read_main_choice(lambda _:None)
            assert termios.tcgetattr(slave)==previous
    finally:os.close(master);os.close(slave)

@pytest.mark.parametrize("width,height",[(32,16),(40,30),(80,40),(124,50)])
@pytest.mark.parametrize("ascii_mode",[False,True])
def test_vertical_chart_uses_only_samples(width,height,ascii_mode):
    console=Console(file=io.StringIO(),width=width,height=height,color_system=None,force_terminal=True)
    with patch.dict("os.environ",{"TERM":"xterm-256color","KEROV_ASCII":"1" if ascii_mode else "0"}):
        console.print(ui.chart(console,[20,10,40,30],times=[100,101,103,104],tone="cyan",muted="white",width=width))
    out=console.file.getvalue()
    assert "4.0s" in out and "Mb/s" in out
    assert all(cell_len(line)<=width for line in out.splitlines())
    if ascii_mode: assert out.isascii()
    else: assert any(0x2800<ord(c)<=0x28ff for c in out)

@pytest.mark.parametrize("width,height",[(32,16),(40,20),(40,34),(48,39),(56,24),(80,40),(124,50)])
@pytest.mark.parametrize("ascii_mode",[False,True])
def test_main_full_vertical_screen(width,height,ascii_mode):
    console=Console(file=io.StringIO(),width=width,height=height,color_system=None,force_terminal=True)
    fixture=dict(active=3,tunnels=4,cpu=24,memory=41,cores=8,used_gb=1.6,rx=245.8,tx=81.2,uptime="2d 3h 4m")
    with patch.object(k,"console",console),patch.object(k,"_main_snapshot",fixture),patch.dict("os.environ",{"TERM":"xterm-256color","KEROV_ASCII":"1" if ascii_mode else "0"}):
        k._render_main_menu(selected="08",full=True)
    lines=console.file.getvalue().splitlines();out="\n".join(lines)
    assert len(lines)<height # one row reserved for actual prompt
    assert all(cell_len(line)<=width for line in lines)
    assert "08  Uninstall" in out and "CONTROL CENTER" in out
    if height>=39:
        for item in ("TUNNELS","SERVER","ROUTING","HOST","CPU","RAM","245.8","81.2"):assert item in out
    if ascii_mode: assert all(line.isascii() for line in lines)
    else:assert "▌ 08" in out



def test_reference_status_and_benchmark_ticks():
    from rich.text import Text
    console=Console(file=io.StringIO(),width=40,height=34,color_system=None,force_terminal=True)
    with patch.dict("os.environ",{"TERM":"xterm-256color","KEROV_ASCII":"0"}):
        line=ui.status_banner(console,k.KEROV_VERSION,Text("● online  |  4 tunnels"),cream="white",muted="white",ok="green")
        assert line.cell_len<=40 and "4 tunnels" in line.plain
        c=Console(file=io.StringIO(),width=56,height=42,color_system=None,force_terminal=True)
        graph=ui.chart(c,[250,600,1100,958.4],tone="cyan",muted="white",width=55,height=6,times=[100,110,120,130])
        assert all(cell_len(l)<=56 for l in graph.plain.splitlines())
        assert "1200" in graph.plain and "200" in graph.plain and "30.0s" in graph.plain
        board=k.BenchmarkBoard("SMART BENCHMARK",[CASES[0]])
        board.record(0,"DOWNLOAD")
        board._collect_speed_sample("DOWNLOAD",55,.25)
        assert board.rows[0]["liveRate"]==55 and board.rows[0]["liveProgress"]==.25
        assert "mbps" not in board.rows[0]

def test_reference_truecolor_surface_emits_ansi_background_and_accent():
    from rich.text import Text
    output=io.StringIO()
    console=Console(file=output,width=56,height=45,color_system="truecolor",force_terminal=True,no_color=False)
    with patch.dict("os.environ",{"TERM":"xterm-256color","KEROV_ASCII":"0"}):
        console.print(ui.surface(Text("KEROV",style="#65cafa")))
    ansi=output.getvalue()
    assert "\x1b[38;2;101;202;250" in ansi
    assert "48;2;8;12;17" in ansi
    assert "KEROV" in ansi

def test_reference_roomy_menu_actual_geometry():
    console=Console(file=io.StringIO(),width=48,height=39,color_system="truecolor",force_terminal=True,no_color=False)
    fixture=dict(active=3,tunnels=4,cpu=24,memory=41,cores=8,used_gb=1.6,rx=245.8,tx=81.2,uptime="2d 3h 4m")
    with patch.object(k,"console",console),patch.object(k,"_main_snapshot",fixture),patch.dict("os.environ",{"TERM":"xterm-256color","KEROV_ASCII":"0"}):
        k._render_main_menu(selected="03",full=True)
    ansi=console.file.getvalue()
    import re
    lines=re.sub(r"\x1b\[[0-9;]*m","",ansi).splitlines();out="\n".join(lines)
    assert len(lines)<39 and all(cell_len(line)<=48 for line in lines)
    assert "03  Smart benchmark" in out and "12  Speed test" in out
    assert "48;2;16;33;45" in ansi # exactly the selected prototype's blue focus surface
    assert "245.8 Mb/s" in out and "81.2 Mb/s" in out and "8 cores" in out
    assert out.index("TUNNELS")<out.index("SERVER")<out.index("ROUTING")<out.index("HOST")


def test_main_header_unknown_measurements_are_not_fake_zeroes():
    console=Console(file=io.StringIO(),width=48,height=39,color_system=None,force_terminal=True)
    with patch.object(k,"console",console),patch.object(k,"_main_snapshot",{}):k._render_main_menu(full=True)
    out=console.file.getvalue();assert "-- Mb/s" in out and "-- tunnels" in out
    assert "0.0 Mb/s" not in out


def test_header_network_sampling_missing_first_and_real_delta():
    from types import SimpleNamespace
    first=SimpleNamespace(bytes_recv=1000,bytes_sent=2000);second=SimpleNamespace(bytes_recv=1001000,bytes_sent=502000)
    with patch.object(k,"_header_network",None),patch.object(k.psutil,"net_io_counters",return_value={"eth0":first}),patch.object(k,"link_rates",side_effect=[[first],[second],[]]),patch.object(k.time,"monotonic",side_effect=[10,11]):
        assert k._sample_net_mbps()==(None,None)
        assert k._sample_net_mbps()==[8.0,4.0]
        assert k._sample_net_mbps()==(None,None)


@pytest.mark.parametrize("width", [32,40,56,80])
@pytest.mark.parametrize("include_detail", [False,True])
def test_benchmark_comparison_always_shows_measured_upload(width,include_detail):
    out=io.StringIO();console=Console(file=out,width=width,height=45,color_system=None,force_terminal=True)
    palette=dict(accent="cyan",cream="white",muted="white",ok="green",bad="red",warn="yellow",down="cyan",up="magenta")
    console.print(ui.comparison_rows(console,[("Backhaul",dict(status="OK",mbps=958.4,ul_mbps=584.6,rtt=18.4,loss=0)),("Missing",dict(status="OK",mbps=42,ul_mbps=None)),("Zero",dict(status="OK",mbps=12,ul_mbps=0))],**palette,include_detail=include_detail))
    rendered=out.getvalue()
    assert "584.6 Mb/s" in rendered and "UL --" in rendered and "0.0 Mb/s" in rendered
    assert all(cell_len(l)<=width for l in rendered.splitlines())

@pytest.mark.parametrize("width,height",[(32,16),(40,24),(48,39),(56,30),(80,40)])
def test_control_center_monitor_fits_and_keeps_real_directions(width,height):
    out=io.StringIO();console=Console(file=out,width=width,height=height,color_system=None,force_terminal=True)
    palette=dict(accent="cyan",cream="white",muted="white",ok="green",bad="red",warn="yellow",down="cyan",up="magenta")
    rows=[dict(name="route-"+str(i),status="active",engine="backhaul",transport="tcp",endpoint="192.0.2.1:443") for i in range(10)]
    console.print(ui.monitor_view(console,version="v6.5.0",window=60,cpu=24,memory=41,connections=12,rx=245.8,tx=81.2,rx_hist=[1,4,0,9],tx_hist=[2,8,3,7],cpu_hist=[24],mem_hist=[41],times=[1,2,3,4],tunnels=rows,tunnel_samples={},**palette))
    text=out.getvalue();assert "245.80" in text and "81.20" in text and "Q Back" in text
    assert len(text.splitlines())<=height and all(cell_len(l)<=width for l in text.splitlines())


def test_vertical_record_list_preserves_all_fields_without_table_borders():
    out=io.StringIO();console=Console(file=out,width=32,color_system=None,force_terminal=True)
    records=ui.table(console,"Port","Protocol","Received (bytes)","Sent (bytes)","Unique TCP IPs")
    records.add_row("443","TCP","12345","67890","15")
    console.print(records);text=out.getvalue()
    assert records.row_count==1 and all(v in text for v in ("443","TCP","12345","67890","15"))
    assert "┏" not in text and "┃" not in text
