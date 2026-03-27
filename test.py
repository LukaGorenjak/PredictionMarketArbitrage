from arb_terminal.ingestion.polymarket_client import PolymarketClient
from arb_terminal.ingestion.kalshi_client import KalshiClient
import arb_terminal.ingestion.normalizer as normalizer

kc= KalshiClient()
raw_k = kc.get_markets_with_prices(limit=1)
# pc = PolymarketClient()
# raw_p = pc.get_markets_with_prices(limit=1, tag="economics")
print(raw_k)


normalized_k = normalizer.normalize_kalshi_batch(raw_k)
print(normalized_k)
# normalized_p = normalizer.normalize_polymarket_batch(raw_p)

# import json
# from dataclasses import asdict
# from datetime import datetime

# def default_serializer(obj):
#     if isinstance(obj, datetime):
#         return obj.isoformat()
#     raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

# output = {
#     "raw_kalshi": raw_k[0],
#     "normalized_kalshi": asdict(normalized_k[0])
# }

# with open('kalshi_debug.json', 'w', encoding='utf-8') as f:
#     json.dump(output, f, ensure_ascii=False, indent=4, default=default_serializer)

# print("Written to kalshi_debug.json")