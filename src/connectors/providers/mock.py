
from typing import Any

from src.connectors.providers.base import BaseConnectorProvider


class MockConnectorProvider(BaseConnectorProvider):

    async def test_connection(self) -> bool:
        return True

    async def fetch_records(self) -> list[dict[str, Any]]:
        return [
            {
                "external_id": "MOCK-001",
                "name": "Sample Customer One",
                "email": "customer1@example.com",
            },
            {
                "external_id": "MOCK-002",
                "name": "Sample Customer Two",
                "email": "customer2@example.com",
            },
        ]
