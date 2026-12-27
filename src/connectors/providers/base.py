
from abc import ABC, abstractmethod
from typing import Any


class BaseConnectorProvider(ABC):

    @abstractmethod
    async def test_connection(self) -> bool:
        """Check whether the external provider is reachable."""
        pass

    @abstractmethod
    async def fetch_records(self) -> list[dict[str, Any]]:
        """Fetch records from the external provider."""
        pass
