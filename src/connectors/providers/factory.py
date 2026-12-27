
from src.core.config import settings

from src.connectors.providers.base import BaseConnectorProvider
from src.connectors.providers.mock import MockConnectorProvider
from src.connectors.providers.salesforce import (
    SalesforceConnectorProvider,
)


def get_connector_provider(
    connector=None,
) -> BaseConnectorProvider:

    sync_mode = settings.CONNECTOR_SYNC_MODE.lower()

    if sync_mode == "mock":
        return MockConnectorProvider()

    if sync_mode == "salesforce":

        if connector is None:
            raise ValueError(
                "Connector configuration is required"
            )

        if connector.provider != "salesforce":
            raise ValueError(
                "Salesforce mode only supports Salesforce connectors"
            )

        return SalesforceConnectorProvider(
            connector_config=connector.config
        )

    raise ValueError(
        f"Unsupported connector sync mode: {sync_mode}"
    )
