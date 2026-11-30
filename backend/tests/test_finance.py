from raaji.finance import calculate, recommend


INPUTS = dict(budget=75000, startup=45000, price=120, variable=55, fixed=8500, units=240)


def test_baseline_and_scenarios():
    result = calculate(INPUTS)
    worst, base, best = result['scenarios']
    assert base == dict(name='Realistic', units=240, revenue=28800, variable_total=13200,
                        gross_profit=15600, net_profit=7100, margin=24.65, break_even=131, recovery=6.34)
    assert worst['net_profit'] == 1496
    assert best['net_profit'] == 12638


def test_missing_zero_and_negative():
    assert calculate({})['scenarios'] == []
    zero = calculate(dict(INPUTS, units=0))['scenarios'][1]
    assert zero['net_profit'] == -8500
    assert zero['margin'] is None
    assert zero['recovery'] is None
    loss = calculate(dict(INPUTS, price=50))['scenarios'][1]
    assert loss['break_even'] is None
    assert loss['net_profit'] == -9700


def test_recommendation_rules():
    assert recommend(calculate(INPUTS), {})['code'] == 'proceed'
    assert recommend(calculate(INPUTS), {'risk': 'low'})['code'] == 'pilot'
    assert recommend(calculate(dict(INPUTS, units=0)), {})['code'] == 'modify'
    assert recommend(calculate(dict(INPUTS, budget=100)), {})['code'] == 'reconsider'
