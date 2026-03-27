import httpx
import requests
from .base_client import BaseClient
from ..config import settings

from .base_client import BaseClient

GAMMA_URL = "https://gamma-api.polymarket.com"
CLOB_URL  = "https://clob.polymarket.com"


class PolymarketClient(BaseClient):
    """
    Client for fetching market data from Polymarket.
    Uses two APIs internally:
      - Gamma: market metadata (titles, volume, close dates)
      - CLOB:  live prices per token
    """

    def __init__(self):
        # BaseClient is initialized with CLOB as the primary URL
        # because that's where live prices come from
        super().__init__(base_url=CLOB_URL)

        # Gamma is a separate client — different base URL
        self._gamma = BaseClient(base_url=GAMMA_URL)

    # ------------------------------------------------------------------
    # Gamma methods — market discovery
    # ------------------------------------------------------------------

    def get_markets(self, limit: int = 50, tag: str = "economics") -> list[dict]:
        """
        Fetch active markets from Gamma API.
        
        Args:
            limit: how many markets to return (max ~100 per page)
            tag:   category filter — "economics", "politics", "sports", etc.
        
        Returns:
            list of raw market dicts from Polymarket
        """
        params = {
            "active": "true",
            "closed": "false",
            "limit": limit,
            "tag": tag,
        }
        # Gamma returns a list directly
        return self._gamma.get("/markets", params=params)

    def get_market_by_id(self, condition_id: str) -> dict:
        """Fetch a single market by its condition_id."""
        return self._gamma.get(f"/markets/{condition_id}")

    # ------------------------------------------------------------------
    # CLOB methods — live prices
    # ------------------------------------------------------------------

    def get_price(self, token_id: str, side: str = "BUY") -> dict:
        """
        Get the current best price for a token.
        
        Args:
            token_id: the Yes or No token id (from market data)
            side:     "BUY" or "SELL"
        
        Returns:
            {"price": "0.62"}
        """
        return self.get("/price", params={"token_id": token_id, "side": side})

    def get_midpoint(self, token_id: str) -> dict:
        """
        Get the midpoint price (average of best bid and ask).
        More stable than BUY/SELL price alone.
        
        Returns:
            {"mid": "0.615"}
        """
        return self.get("/midpoint", params={"token_id": token_id})

    def get_orderbook(self, token_id: str) -> dict:
        """
        Get the full order book for a token.
        Not needed for Phase 1 but here for completeness.
        """
        return self.get("/book", params={"token_id": token_id})

    # ------------------------------------------------------------------
    # Combined helper — the one you'll actually call in the normalizer
    # ------------------------------------------------------------------

    def get_markets_with_prices(self, limit: int = 50, tag: str = "economics") -> list[dict]:
        """
        Fetch markets AND attach live prices in one call.
        This is the main method the normalizer will use.
        
        For each market, we pull the Yes token price from CLOB
        and attach it to the market dict before returning.
        """
        markets = self.get_markets(limit=limit, tag=tag)
        enriched = []
        print(markets)
        for market in markets:
            try:
                # Each market has a "tokens" list: [yes_token, no_token]
                tokens = market.get("clobTokenIds", [])
                if len(tokens) < 2:
                    continue  # skip malformed markets
                    
                print(tokens)
                yes_token_id = tokens[0]
                no_token_id  = tokens[1]
                print("YES token:", yes_token_id, "NO token:", no_token_id)
                # Fetch live midpoint prices from CLOB
                yes_price = float(self.get_midpoint(yes_token_id)["mid"])
                no_price  = float(self.get_midpoint(no_token_id)["mid"])
                print("YES price:", yes_price, "NO price:", no_price)

                # Attach prices directly to the market dict
                market["yes_price"] = yes_price
                market["no_price"]  = no_price
                enriched.append(market)

            except Exception as e:
                # Don't crash the whole batch if one market fails
                print(f"[PolymarketClient] Skipping market {market.get('condition_id')}: {e}")
                continue

        return enriched

    def close(self):
        """Close both HTTP sessions."""
        super().close()
        self._gamma.close()