
import asyncio
import random
import httpx


class RetryClient:
    def __init__(
        self,
        client: httpx.AsyncClient,
        max_retries: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
    ):
        self.client = client
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay

    async def request(self, method: str, url: str, **kwargs):
        for attempt in range(self.max_retries + 1):
            response = await self.client.request(
                method,
                url,
                **kwargs,
            )

            if response.status_code not in (429, 500, 502, 503, 504):
                response.raise_for_status()
                return response

            if attempt == self.max_retries:
                response.raise_for_status()

            retry_after = response.headers.get("Retry-After")

            if retry_after:
                try:
                    delay = float(retry_after)
                except ValueError:
                    delay = self.base_delay * (2 ** attempt)
            else:
                delay = self.base_delay * (2 ** attempt)

            delay = min(delay, self.max_delay)
            delay += random.uniform(0, 0.5)

            await asyncio.sleep(delay)

        raise RuntimeError("Maximum retries exceeded.")
