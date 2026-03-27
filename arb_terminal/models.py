from dataclasses import dataclass
from datetime import datetime

@dataclass
class NormalizedMarket:
    source: str           # "polymarket" or "kalshi"
    external_id: str      # their native id/ticker
    title: str            # the question text
    description: str      # optional longer description
    yes_price: float      # 0.0 to 1.0
    no_price: float       # 0.0 to 1.0
    volume: float         # total volume in USD
    liquidity: float      # yes_price * no_price * volume (simple proxy)
    closes_at: datetime   # expiry
    active: bool          # is it still tradeable