# ingestion/normalizer.py

from datetime import datetime, timezone
from arb_terminal.models import NormalizedMarket


# ------------------------------------------------------------------
# Polymarket
# ------------------------------------------------------------------

def normalize_polymarket(raw: dict) -> NormalizedMarket | None:
    """
    Convert a raw Polymarket market dict (already enriched with
    yes_price and no_price by PolymarketClient) into a NormalizedMarket.

    Returns None if the market is missing critical fields — the caller
    should skip None values rather than crashing.
    """
    try:
        yes_price = float(raw["yes_price"])
        no_price  = float(raw["no_price"])
        volume    = float(raw.get("volume", 0) or 0)

        return NormalizedMarket(
            source      = "polymarket",
            external_id = raw["condition_id"],
            title       = raw.get("question", "").strip(),
            description = raw.get("description", "").strip(),
            yes_price   = yes_price,
            no_price    = no_price,
            volume      = volume,
            liquidity   = yes_price * no_price * volume,
            closes_at   = _parse_datetime(raw.get("end_date_iso")),
            active      = bool(raw.get("active", False)),
        )

    except (KeyError, TypeError, ValueError) as e:
        print(f"[Normalizer] Failed to normalize Polymarket market "
              f"{raw.get('condition_id', 'unknown')}: {e}")
        return None


# ------------------------------------------------------------------
# Kalshi
# ------------------------------------------------------------------

def normalize_kalshi(raw: dict) -> NormalizedMarket | None:
    """
    Convert a raw Kalshi market dict into a NormalizedMarket.

    Key conversions:
      - Prices are decimal dollar strings e.g. "0.4200" (API migrated from cents)
      - Use midpoint of bid/ask for yes_price and no_price
      - volume_fp is the float contract volume
    """
    try:
        # Kalshi gives bid AND ask — use midpoint for a stable price
        yes_price = _dollars_midpoint(raw.get("yes_bid_dollars"), raw.get("yes_ask_dollars"))
        no_price  = _dollars_midpoint(raw.get("no_bid_dollars"),  raw.get("no_ask_dollars"))
        volume    = float(raw.get("volume_fp", 0) or 0)

        return NormalizedMarket(
            source      = "kalshi",
            external_id = raw["ticker"],
            title       = raw.get("title", "").strip(),
            description = raw.get("rules_primary", "").strip(),
            yes_price   = yes_price,
            no_price    = no_price,
            volume      = volume,
            liquidity   = yes_price * no_price * volume,
            closes_at   = _parse_datetime(raw.get("close_time")),
            active      = raw.get("status") == "open",
        )

    except (KeyError, TypeError, ValueError) as e:
        print(f"[Normalizer] Failed to normalize Kalshi market "
              f"{raw.get('ticker', 'unknown')}: {e}")
        return None


# ------------------------------------------------------------------
# Batch helpers — these are what the poller will actually call
# ------------------------------------------------------------------

def normalize_polymarket_batch(raw_markets: list[dict]) -> list[NormalizedMarket]:
    """
    Normalize a full batch of Polymarket markets.
    Skips any that fail — never crashes the whole batch.
    """
    results = []
    for raw in raw_markets:
        normalized = normalize_polymarket(raw)
        if normalized is not None:
            results.append(normalized)
    return results


def normalize_kalshi_batch(raw_markets: list[dict]) -> list[NormalizedMarket]:
    """
    Normalize a full batch of Kalshi markets.
    Skips any that fail — never crashes the whole batch.
    """
    results = []
    for raw in raw_markets:
        normalized = normalize_kalshi(raw)
        if normalized is not None:
            results.append(normalized)
    return results


# ------------------------------------------------------------------
# Private helpers
# ------------------------------------------------------------------

def _dollars_midpoint(bid: str | None, ask: str | None) -> float:
    """
    Convert Kalshi dollar string prices to a 0.0–1.0 midpoint.
    Prices are decimal strings e.g. "0.4200".

    Cases:
      - Both present → average them
      - Only one present → use whichever exists
      - Neither present → return 0.0 (caller should handle this)
    """
    bid_f = float(bid) if bid is not None else None
    ask_f = float(ask) if ask is not None else None
    if bid_f is not None and ask_f is not None:
        return (bid_f + ask_f) / 2
    if bid_f is not None:
        return bid_f
    if ask_f is not None:
        return ask_f
    return 0.0


def _parse_datetime(value: str | None) -> datetime:
    """
    Parse an ISO 8601 datetime string into a timezone-aware datetime.
    Returns a far-future datetime if parsing fails so the market
    isn't incorrectly treated as expired.

    Handles both:
      "2025-03-19T00:00:00Z"        (Polymarket)
      "2025-03-19T00:00:00+00:00"   (Kalshi)
    """
    if not value:
        return datetime(9999, 12, 31, tzinfo=timezone.utc)
    try:
        # Python 3.11+ handles Z natively, for 3.10 we replace manually
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        print(f"[Normalizer] Could not parse datetime: {value!r}")
        return datetime(9999, 12, 31, tzinfo=timezone.utc)

#TODO: Fix liquidity logic