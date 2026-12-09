"""CIV-owned staged grain stock entry; trusted host, not capability security."""
from src.natural import bounded, need


def adjust(villages, village, amount, *, incoming):
    """One stock write after validation; trade coordinator owns atomic transfer."""
    need(type(village) is str and village in ('A', 'B') and village in villages,
         'CIV grain village')
    need(type(incoming) is bool, 'CIV grain direction')
    bounded(amount)
    need(amount > 0, 'CIV grain amount')
    row = villages[village]
    stock = bounded(row['grain_g'])
    updated = bounded(stock + amount if incoming else stock - amount)
    row['grain_g'] = updated
    return amount
