import json
from test_m0r_trade import scenario
from src.trade_candidate import total

if __name__ == '__main__':
    print(json.dumps([dict(tick=s.tick,stocks=dict(s.stocks),in_transit_g=sum(q.grams for q in s.shipments if q.due>s.tick),residual_g=total(s)-500000) for s in scenario()],sort_keys=True,separators=(',',':')))
