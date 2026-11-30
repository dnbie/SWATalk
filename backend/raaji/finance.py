from decimal import Decimal, ROUND_HALF_UP
from math import ceil

INPUTS = ('budget', 'startup', 'price', 'variable', 'fixed', 'units')


def money(value):
    return float(value.quantize(Decimal('.01'), rounding=ROUND_HALF_UP))


def calculate(values):
    data = {key: Decimal(str(values[key])) for key in INPUTS if values.get(key) is not None}
    missing = [key for key in INPUTS if key not in data]
    if any(key not in data for key in INPUTS[1:]):
        return {'missing': missing, 'inputs': values, 'scenarios': []}
    price, variable, fixed, startup = (data[key] for key in ('price', 'variable', 'fixed', 'startup'))
    contribution = price - variable
    scenarios = []
    for name, volume, cost in [('Worst', '.70', '1.10'), ('Realistic', '1', '1'), ('Best', '1.30', '.95')]:
        units = int((data['units'] * Decimal(volume)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        unit_cost = variable * Decimal(cost)
        revenue = price * units
        gross = revenue - unit_cost * units
        net = gross - fixed
        scenarios.append(dict(name=name, units=units, revenue=money(revenue), variable_total=money(unit_cost * units),
                              gross_profit=money(gross), net_profit=money(net),
                              margin=money(100 * net / revenue) if revenue else None,
                              break_even=ceil(fixed / (price - unit_cost)) if price > unit_cost else (0 if fixed == 0 else None),
                              recovery=money(startup / net) if net > 0 else (0 if startup == 0 else None)))
    return {'missing': missing, 'inputs': values, 'contribution': money(contribution), 'scenarios': scenarios}


def recommend(finance, answers):
    def result(code, label, reason):
        return {'code': code, 'label': label, 'reason': reason,
                'uncertainty': 'Sales and costs are founder estimates. Paid demand, supplier quotes and recurring expenses still need validation.'}

    if finance['missing']:
        return result('reconsider', 'Reconsider before investing', 'Complete the missing financial inputs before committing capital.')
    data = finance['inputs']
    worst, base, _ = finance['scenarios']
    if data['startup'] > data['budget']:
        return result('reconsider', 'Reconsider before investing', 'Estimated startup investment exceeds your stated budget.')
    if finance['contribution'] <= 0 or base['net_profit'] <= 0:
        return result('modify', 'Modify the business model', 'The current price, costs and sales volume do not support positive operating profit.')
    tolerance = answers.get('risk', '').lower()
    conservative = any(word in tolerance for word in ('low', 'avoid', 'குறை', 'முடியாது'))
    if worst['net_profit'] > 0 and data['startup'] < data['budget'] and not conservative:
        return result('proceed', 'Proceed with the business', 'Startup cost fits your budget and operating profit remains positive in the downside scenario. Confirm assumptions before scaling.')
    return result('pilot', 'Proceed with a small pilot', 'The base case is profitable, but the downside, budget buffer or stated risk tolerance favors a limited pilot.')
