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
