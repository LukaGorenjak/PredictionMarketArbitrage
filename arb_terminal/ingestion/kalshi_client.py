from .base_client import BaseClient

KALSHI_URL = "https://api.elections.kalshi.com/trade-api/v2"


class KalshiClient(BaseClient):
    """
    Client for fetching market data from Kalshi.

    Prices come back in cents (integers), e.g. 63 = $0.63.
    No auth needed for read-only market data.

    Key difference from Polymarket:
      - Prices are integers (cents), divide by 100 to normalize
      - Response is wrapped: response["markets"], not a bare list
      - Both yes_bid and yes_ask are returned directly on the market object
    """

    def __init__(self):
        super().__init__(base_url=KALSHI_URL)

    # ------------------------------------------------------------------
    # Market discovery
    # ------------------------------------------------------------------

    def get_markets(
        self,
        limit: int = 50,
        status: str = "open",
    ) -> list[dict]:
        """
        Fetch active markets from Kalshi.

        Args:
            limit:  how many markets to return (max 1000)
            status: "open", "closed", "settled" — only one at a time

        Note: /markets does not support a category filter directly.
        Filter by category via event_ticker or series_ticker instead.

        Returns:
            list of raw market dicts from Kalshi
        """
        params = {
            "limit": limit,
            "status": status,
        }
        # Kalshi wraps the list: {"markets": [...], "cursor": "..."}
        response = self.get("/markets", params=params)
        return response.get("markets", [])

    def get_market_by_ticker(self, ticker: str) -> dict:
        """
        Fetch a single market by its ticker.

        Args:
            ticker: e.g. "FED-25MAR19-B450"

        Returns:
            the market dict directly (not wrapped)
        """
        response = self.get(f"/markets/{ticker}")
        return response.get("market", {})

    def get_events(
        self,
        limit: int = 50,
        status: str = "open",
        with_nested_markets: bool = True,
    ) -> list[dict]:
        """
        Fetch events with their nested markets in one call.
        More efficient than get_markets() when you want
        context about what the market belongs to.

        Args:
            with_nested_markets: if True, each event includes
                                 its list of markets — saves extra calls
        """
        params = {
            "limit": limit,
            "status": status,
            "with_nested_markets": str(with_nested_markets).lower(),
        }
        response = self.get("/events", params=params)
        return response.get("events", [])

    # ------------------------------------------------------------------
    # Orderbook
    # ------------------------------------------------------------------

    def get_orderbook(self, ticker: str) -> dict:
        """
        Get the full orderbook for a market.
        Not needed for Phase 1 but here for completeness.

        Note: Kalshi only returns bids, not asks.
        YES ask = 100 - best NO bid
        NO ask  = 100 - best YES bid
        """
        return self.get(f"/markets/{ticker}/orderbook")

    # ------------------------------------------------------------------
    # Combined helper — the one the normalizer will call
    # ------------------------------------------------------------------

    def get_markets_with_prices(self, limit: int = 50) -> list[dict]:
        """
        Fetch open economics markets with prices already attached.
        Prices (yes_bid, yes_ask) come directly on the market object
        from Kalshi — no extra calls needed unlike Polymarket.

        The normalizer will divide prices by 100 to convert cents → decimal.

        Returns:
            list of raw market dicts, each containing:
              - ticker, title, category
              - yes_bid, yes_ask, no_bid, no_ask  (all in cents)
              - volume
              - close_time
              - status
        """
        markets = self.get_markets(limit=limit)
        valid = []

        for market in markets:
            # Skip markets missing price data (API now returns _dollars suffix)
            if market.get("yes_bid_dollars") is None or market.get("yes_ask_dollars") is None:
                print(f"[KalshiClient] Skipping {market.get('ticker')} — no price data")
                continue
            valid.append(market)

        return valid