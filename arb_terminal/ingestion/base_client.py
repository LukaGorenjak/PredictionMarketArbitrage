import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

class BaseClient:
    def __init__(self, base_url: str, api_key: str = None, timeout: float = 10.0):
        self.base_url = base_url
        self.api_key = api_key
        self.client = httpx.Client(base_url=self.base_url, timeout=timeout)

    @retry(stop=stop_after_attempt(5), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get(self, endpoint: str, params: dict = None) -> dict:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        try:
            response = self.client.get(endpoint, params=params, headers=headers)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            status = e.response.status_code
            if status in (429, 503):
                raise  # let tenacity retry
            raise RuntimeError(f"HTTP {status} on {endpoint}") from e

    def close(self):
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

#TODO: Add async methods