import pandas as pd

from scripts.algo_backtest import ledger_board as lb


def test_board_reads_etf_and_option_ledgers_and_sorts_by_net(tmp_path):
    etf = tmp_path / "db" / "etf_ledger"
    etf.mkdir(parents=True)
    pd.DataFrame({"session": ["2026-11-02", "2026-11-03"], "nav": [100000.0, 101000.0]}).to_csv(
        etf / "c01_base.csv", index=False
    )
    pd.DataFrame({"session": ["2026-11-02"], "nav": [100000.0]}).to_csv(
        etf / "hold_5050_base.csv", index=False
    )
    shadow = tmp_path / "db" / "forward_shadow"
    shadow.mkdir(parents=True)
    pd.DataFrame({"entry": ["2026-11-02 10:15", "2026-11-03 10:15"], "net": [-3000.0, 500.0]}).to_csv(
        shadow / "trades_A.csv", index=False
    )
    board = lb.build(tmp_path)
    assert list(board["ledger"]) == ["c01", "shadow_A"]
    assert board.loc[0, "net"] == 1000.0
    assert board.loc[1, "net"] == -2500.0
    assert round(board.loc[1, "return_pct"], 2) == -2.5
    assert board.loc[1, "fall"] == 3000.0
    assert "| c01 |" in lb.render(board)


def test_empty_board_renders_a_plain_line(tmp_path):
    assert lb.render(lb.build(tmp_path)) == "No ledger has a session yet."
