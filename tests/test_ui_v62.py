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
    assert ok!=bad and bad!=warn and down==up  # exact classic theme: both rates copper
    colors = dict(accent="yellow", muted="white",ok=ok,bad=bad,warn=warn,down=down,up=up)
    assert ok in ui.badge(console,"OK",**colors).style
    assert bad in ui.badge(console,"START FAIL",**colors).style
    assert ok in ui.badge(console,"DOWNLOAD",**colors).style
    assert ok in ui.badge(console,"UPLOAD",**colors).style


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
def test_classic_navigation_preserves_all_actions_and_scrollback(width,height):
    console=Console(file=io.StringIO(),width=width,height=height,color_system=None,force_terminal=True)
    with patch.object(k,"console",console),patch.dict("os.environ",{"TERM":"xterm-256color","KEROV_ASCII":"0"}):
        k._render_main_menu()
    out=console.file.getvalue()
    assert all(cell_len(line)<=width for line in out.splitlines())
    for number in range(1,13):assert f"{number:02}   " in out
    for name in ("TUNNELS","SERVER & PANEL","ROUTING & TESTS","Create Tunnel","Network Toolkit","Speed Test"):assert name in out
    assert "CONTROL CENTER" not in out  # native scrolling instead of viewport-filling dashboard


def test_classic_copper_palette_and_no_forced_background():
    console=Console(file=io.StringIO(),width=80,color_system="truecolor",force_terminal=True,no_color=False)
    assert ui.palettes(console)["copper"]==("#ff7861","#785a50","#f3eee7","#b5ada4")
    from rich.text import Text
    console.print(ui.surface(Text("KEROV",style="#ff7861")))
    ansi=console.file.getvalue();assert "38;2;255;120;97" in ansi and "48;2;" not in ansi


def test_optional_arrow_picker_opens_selected_and_restores_terminal():
    import os,pty,termios
    master,slave=pty.openpty()
    console=Console(file=io.StringIO(),width=80)
    try:
        with os.fdopen(slave,"r",closefd=False) as terminal,patch("sys.stdin",terminal),patch("sys.stdout.isatty",return_value=True),patch.object(k,"console",console):
            previous=termios.tcgetattr(slave)
            os.write(master,b"\x1b[B\x1b[B\n")
            assert k._pick_menu(sorted((*k.MAIN_MENU_LEFT,*k.MAIN_MENU_RIGHT)))=="03"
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


@pytest.mark.parametrize("typed,expected",[("12","12"),("m","m"),("d","d"),("/backup","/backup"),("q","q"),("","")])
def test_classic_prompt_uses_native_line_input(typed,expected):
    import os,pty,termios
    master,slave=pty.openpty();console=Console(file=io.StringIO(),width=32)
    try:
        with patch.object(k,"console",console),patch.object(console,"input",return_value=typed) as native:
            previous=termios.tcgetattr(slave)
            assert k.Prompt.ask("❯",default="",show_default=False)==expected
            native.assert_called_once()
            assert termios.tcgetattr(slave)==previous
    finally:os.close(master);os.close(slave)


@pytest.mark.parametrize("failure",[EOFError,KeyboardInterrupt])
def test_optional_arrow_picker_restores_terminal_on_interrupt_and_eof(failure):
    import os,pty,termios
    master,slave=pty.openpty();console=Console(file=io.StringIO(),width=32)
    try:
        with os.fdopen(slave,"r",closefd=False) as terminal,patch("sys.stdin",terminal),patch("sys.stdout.isatty",return_value=True),patch.object(k,"console",console),patch.object(k.os,"read",side_effect=failure):
            previous=termios.tcgetattr(slave)
            with pytest.raises(failure):k._pick_menu(sorted((*k.MAIN_MENU_LEFT,*k.MAIN_MENU_RIGHT)))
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
def test_complete_classic_screen_width_and_normal_scrollback(width,height):
    from types import SimpleNamespace
    console=Console(file=io.StringIO(),width=width,height=height,color_system=None,force_terminal=True)
    with patch.multiple(k,console=console,_ui_width=lambda:width,list_tunnels=lambda:[],_header_engine_count=lambda:(11,11),_header_address=lambda:'203.0.113.42',_sample_net_mbps=lambda:(245.8,81.2),_header_state=lambda command:'bbr' if command[0]=='sysctl' else 'active',get_os_name=lambda:'Ubuntu 24.04.1 LTS',_last_winner=lambda:None),patch.object(k.psutil,'cpu_percent',return_value=24),patch.object(k.psutil,'virtual_memory',return_value=SimpleNamespace(percent=41)),patch.dict("os.environ",{"TERM":"xterm-256color","KEROV_ASCII":"0"}):
        rows=k.render_header(main_menu=True);k._render_main_menu();k._render_tunnel_list(width,rows);k.render_footer_bar()
    out=console.file.getvalue()
    import re
    lines=re.sub(r"\x1b\[[0-9;?]*[A-Za-z]","",out).splitlines()
    assert all(cell_len(line)<=width for line in lines)
    for item in ("KerovTunnel","TUNNELS","SERVER & PANEL","ROUTING & TESTS","LIVE TUNNELS","245.8","81.2","Q Quit"):assert item in " ".join(out.split())
    assert "48;2;" not in out and "1049" not in out
    # Short screens intentionally scroll as the historical terminal did.
    if height<24:assert len(lines)>height


def test_reference_chart_actual_samples():
    console=Console(file=io.StringIO(),width=56,height=42,color_system=None,force_terminal=True)
    graph=ui.chart(console,[250,600,1100,958.4],tone="cyan",muted="white",width=55,height=6,times=[100,110,120,130])
    assert all(cell_len(l)<=56 for l in graph.plain.splitlines())
    assert "1200" in graph.plain and "200" in graph.plain and "30.0s" in graph.plain
    board=k.BenchmarkBoard("SMART BENCHMARK",[CASES[0]])
    board.record(0,"DOWNLOAD");board._collect_speed_sample("DOWNLOAD",55,.25)
    assert board.rows[0]["liveRate"]==55 and board.rows[0]["liveProgress"]==.25
    assert "mbps" not in board.rows[0]


def test_classic_header_unknown_measurements_are_not_fake_zeroes():
    from types import SimpleNamespace
    console=Console(file=io.StringIO(),width=48,height=39,color_system=None,force_terminal=True)
    with patch.multiple(k,console=console,_ui_width=lambda:48,list_tunnels=lambda:[],_header_engine_count=lambda:(0,11),_header_address=lambda:'--',_sample_net_mbps=lambda:(None,None),_header_state=lambda command:None,get_os_name=lambda:'Ubuntu'),patch.object(k.psutil,'cpu_percent',return_value=0),patch.object(k.psutil,'virtual_memory',return_value=SimpleNamespace(percent=0)):
        k.render_header(main_menu=True)
    out=console.file.getvalue();assert "-- Mbps" in out and "Watchdog --" in out and "BBR --" in out
    assert "0.0 Mbps" not in out


def test_header_network_sampling_missing_first_and_real_delta():
    from types import SimpleNamespace
    first=SimpleNamespace(bytes_recv=1000,bytes_sent=2000);second=SimpleNamespace(bytes_recv=1001000,bytes_sent=502000)
    with patch.object(k,"_header_network",None),patch.object(k.psutil,"net_io_counters",return_value={"eth0":first}),patch.object(k,"link_rates",side_effect=[[first],[second],[]]),patch.object(k.time,"monotonic",side_effect=[10,11]):
        assert k._sample_net_mbps()==(None,None)
        assert k._sample_net_mbps()==[8.0,4.0]
        assert k._sample_net_mbps()==(None,None)


@pytest.mark.parametrize("width",[32,40,56,80,124])
def test_classic_final_results_always_show_both_real_rates(width):
    out=io.StringIO();console=Console(file=out,width=width,height=45,color_system=None,force_terminal=True)
    rows=[dict(engine="backhaul",transport="tcp",direction="reverse",display_status="OK",mbps=958.4,ul_mbps=584.6,rtt=18.4,loss=0),dict(engine="rakhsh",transport="tcp",direction="direct",display_status="UNSTABLE",mbps=42,ul_mbps=None),dict(engine="overal",transport="tls",direction="reverse",display_status="OK",mbps=12,ul_mbps=0)]
    with patch.object(k,"console",console):k._render_bench_results(rows)
    rendered=out.getvalue();assert "584.6" in rendered and "--" in rendered and "0.0" in rendered
    assert all(cell_len(l)<=width for l in rendered.splitlines())

@pytest.mark.parametrize("width,height",[(32,16),(40,24),(48,39),(56,30),(80,40)])
def test_control_center_monitor_fits_and_keeps_real_directions(width,height):
    out=io.StringIO();console=Console(file=out,width=width,height=height,color_system=None,force_terminal=True)
    palette=dict(accent="cyan",cream="white",muted="white",ok="green",bad="red",warn="yellow",down="cyan",up="magenta")
    rows=[dict(name="route-"+str(i),status="active",engine="backhaul",transport="tcp",endpoint="192.0.2.1:443") for i in range(10)]
    console.print(ui.monitor_view(console,version="v6.5.0",window=60,cpu=24,memory=41,connections=12,rx=245.8,tx=81.2,rx_hist=[1,4,0,9],tx_hist=[2,8,3,7],cpu_hist=[24],mem_hist=[41],times=[1,2,3,4],tunnels=rows,tunnel_samples={},**palette))
    text=out.getvalue();assert "245.80" in text and "81.20" in text and "Q" in text
    assert len(text.splitlines())<=height and all(cell_len(l)<=width for l in text.splitlines())


def test_classic_table_preserves_all_fields():
    out=io.StringIO();console=Console(file=out,width=80,color_system=None,force_terminal=True)
    records=ui.table(console,"Port","Protocol","Received (bytes)","Sent (bytes)","Unique TCP IPs")
    records.add_row("443","TCP","12345","67890","15")
    console.print(records);text=out.getvalue()
    from rich.table import Table
    assert isinstance(records,Table) and records.row_count==1 and all(v in text for v in ("443","TCP","12345","67890","15"))

@pytest.mark.parametrize("width",[32,40,48,96])
@pytest.mark.parametrize("color_system",["standard","256","truecolor"])
def test_classic_palette_leaves_ssh_background_and_scrolling_natural(width,color_system):
    import re
    console=Console(file=io.StringIO(),width=width,height=16,color_system=color_system,force_terminal=True,no_color=False)
    accent,divider,cream,muted=ui.palettes(console)["copper"]
    with patch.multiple(k,console=console,ACCENT=accent,DIVIDER=divider,CREAM=cream,MUTED=muted),patch.dict("os.environ",{"TERM":"xterm-256color","KEROV_ASCII":"0"}):
        k._render_main_menu()
    ansi=console.file.getvalue();out=re.sub(r"\x1b\[[0-9;?]*[A-Za-z]","",ansi)
    assert all(f"{n:02}   " in out for n in range(1,13))
    assert "48;2;" not in ansi and "48;5;" not in ansi and "1049" not in ansi
    assert "CONTROL CENTER" not in out and "Network Toolkit" in out
    if width==48:assert "01   Create Tunnel" in out and "Direct / Reverse" not in out
    if width==96:assert "01   Create Tunnel   ·   Direct / Reverse" in out


def test_header_engine_count_includes_real_family_readiness():
    with patch.object(k,"core_executable",side_effect=lambda name: "/fixture/"+name),patch.object(k.os,"access",return_value=True),patch.object(k,"_ctunnel_ready",return_value=True),patch.object(k.shutil,"which",return_value="/fixture/tailscale"),patch("kerov_overal.problem",return_value=None):
        assert k._header_engine_count()==(11,11)
    with patch.object(k,"core_executable",side_effect=lambda name: "/fixture/"+name),patch.object(k.os,"access",return_value=False),patch.object(k,"_ctunnel_ready",return_value=False),patch.object(k.shutil,"which",return_value=None),patch("kerov_overal.problem",return_value="missing"):
        assert k._header_engine_count()==(0,11)


def test_saved_teal_preference_migrates_to_classic_copper():
    console=Console(file=io.StringIO(),width=48,color_system="truecolor",force_terminal=True)
    palettes=ui.palettes(console)
    console.push_theme(ui.theme(*palettes["copper"][:3],*ui.semantic_colors(console)))
    with patch.multiple(k,console=console,CLI_PALETTES=palettes,ACCENT="other",DIVIDER="other",CREAM="other",MUTED="other",OK_C="other",DOWN_C="other",UP_C="other",CLI_THEME=k.CLI_THEME):
        k._select_palette("teal")
        assert k.ACCENT=="#ff7861" and k.CREAM=="#f3eee7" and k.DOWN_C==k.UP_C==k.ACCENT
