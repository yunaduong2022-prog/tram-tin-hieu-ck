"""Read-only research data foundation. Snapshot provenance and arithmetic, not a live feed."""
from dataclasses import dataclass
from decimal import Decimal
from datetime import date
from stock_research_professional_v3171 import quarter_rows, periods, SHARES

@dataclass(frozen=True)
class Observation:
    symbol: str
    period: str
    metric: str
    value: Decimal | None
    unit: str
    source: str
    observed_on: str
    basis: str
    def __post_init__(self):
        date.fromisoformat(self.observed_on)
        if not all((self.symbol,self.period,self.metric,self.unit,self.source,self.basis)):
            raise ValueError('Incomplete provenance')
        if self.value is not None and (not isinstance(self.value,Decimal) or not self.value.is_finite()):
            raise ValueError('Invalid number')

def from_snapshot(earnings):
    return tuple(Observation('PHR',q,m,v,'VND billion','WiData snapshot','2026-12-16',b)
                 for q,r,p in quarter_rows(earnings) for m,v,b in [('revenue',r,'consolidated net revenue'),('parent_profit',p,'parent shareholders profit')])

def financial_series(earnings,mode):
    obs=from_snapshot(earnings)
    rows=[(obs[i].period,obs[i].value,obs[i+1].value) for i in range(0,len(obs),2)]
    return periods(rows,mode)

def implied_valuation(earnings):
    """Illustrative share-count basis, not statutory weighted-average/diluted EPS."""
    _,_,profit=financial_series(earnings,'TTM')[-1]
    price=Decimal('27600'); shares=Decimal(SHARES)
    eps=profit*Decimal(10**9)/shares
    return {'eps':eps,'pe':price/eps,'cap_bn':price*shares/Decimal(10**9)}
