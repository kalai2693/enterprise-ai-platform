
from typing import Any
import httpx


class PaginationClient:
    def __init__(
        self,
        client: httpx.AsyncClient,
        max_pages: int = 100,
    ):
        self.client = client
        self.max_pages = max_pages

    async def fetch_offset_pages(
        self,
        endpoint: str,
        limit: int = 100,
        params: dict | None = None,
    ) -> list[dict[str, Any]]:
        results = []
        offset = 0
        params = params or {}

        for _ in range(self.max_pages):
            response = await self.client.get(
                endpoint,
                params={
                    **params,
                    "limit": limit,
                    "offset": offset,
                },
            )
            response.raise_for_status()

            data = response.json()
            items = data.get("results", data.get("data", []))

            if not items:
                break

            results.extend(items)

            if len(items) < limit:
                break

            offset += limit

        return results

    async def fetch_cursor_pages(
        self,
        endpoint: str,
        params: dict | None = None,
    ) -> list[dict[str, Any]]:
        results = []
        next_cursor = None
        params = params or {}

        for _ in range(self.max_pages):
            request_params = dict(params)

            if next_cursor:
                request_params["cursor"] = next_cursor

            response = await self.client.get(
                endpoint,
                params=request_params,
            )
            response.raise_for_status()

            data = response.json()
            items = data.get("results", data.get("data", []))

            if not items:
                break

            results.extend(items)

            next_cursor = data.get("next_cursor")

            if not next_cursor:
                break

        return results
