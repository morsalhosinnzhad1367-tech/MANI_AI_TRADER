from mani_trader.risk import build_position_plan

def test_position_respects_cash():
    plan = build_position_plan(100, 20, 50000, 500, 0.5, 0.1, 0.05)
    assert plan is not None
    assert plan.quantity * plan.entry * 1.001 <= 20.000001

def test_invalid_inputs_return_none():
    assert build_position_plan(0, 10, 100, 1, 0.5, 0.1, 0.05) is None

def test_equity_deducts_estimated_exit_fee():
    from mani_trader.paper import PaperAccount
    account = PaperAccount(starting_balance=100, cash=50,
        position={"qty": 1, "entry": 50, "total_cost": 50})
    assert account.equity(100, 0.1) == 149.9

def test_close_accounts_for_both_sides_fees():
    from mani_trader.paper import PaperAccount
    account = PaperAccount(starting_balance=100, cash=49.95,
        position={"qty": 1, "entry": 50, "total_cost": 50.05})
    pnl = account.close(60, 0.1, "test", "candle-1")
    assert round(pnl, 4) == 9.89
    assert account.position is None
    assert round(account.cash, 4) == 109.89
