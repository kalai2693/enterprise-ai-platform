
import asyncio

import pytest

from src.core.config import settings
from src.connectors.providers import factory
from src.connectors.providers import salesforce


class FakeResponse:
    def __init__(self, data=None, status_code=200):
        self.data = data or {}
        self.status_code = status_code

    def json(self):
        return self.data


class FakeOAuthClient:
    def __init__(self, **kwargs):
        self.config = kwargs
        self.calls = []
        self.closed = False

    async def get(self, endpoint):
        self.calls.append(endpoint)

        if endpoint.endswith("/limits"):
            return FakeResponse(status_code=200)

        if "next-page" in endpoint:
            return FakeResponse({
                "done": True,
                "records": [
                    {
                        "Id": "ACC002",
                        "Name": "Second Customer",
                        "attributes": {"type": "Account"},
                    }
                ],
            })

        if "/query?" in endpoint:
            return FakeResponse({
                "done": False,
                "nextRecordsUrl": (
                    "/services/data/v60.0/query/next-page"
                ),
                "records": [
                    {
                        "Id": "ACC001",
                        "Name": "First Customer",
                        "attributes": {"type": "Account"},
                    }
                ],
            })

        raise AssertionError(f"Unexpected endpoint: {endpoint}")

    async def close(self):
        self.closed = True


@pytest.fixture
def salesforce_settings(monkeypatch):
    monkeypatch.setattr(
        settings, "SALESFORCE_CLIENT_ID", "test-client-id"
    )
    monkeypatch.setattr(
        settings, "SALESFORCE_CLIENT_SECRET", "test-secret"
    )
    monkeypatch.setattr(
        settings, "SALESFORCE_INSTANCE_URL",
        "https://example.salesforce.com"
    )
    monkeypatch.setattr(
        settings, "SALESFORCE_REFRESH_TOKEN", "test-refresh-token"
    )
    monkeypatch.setattr(
        settings, "SALESFORCE_LOGIN_URL",
        "https://login.salesforce.com"
    )
    monkeypatch.setattr(
        settings, "SALESFORCE_API_VERSION", "v60.0"
    )


def test_salesforce_provider_initialization(
    monkeypatch,
    salesforce_settings,
):
    monkeypatch.setattr(
        salesforce,
        "OAuthClient",
        FakeOAuthClient,
    )

    provider = salesforce.SalesforceConnectorProvider()

    assert provider.object_name == "Account"
    assert "Id" in provider.fields
    assert provider.client.config["refresh_token"] == (
        "test-refresh-token"
    )

    asyncio.run(provider.close())


def test_salesforce_rejects_missing_configuration(monkeypatch):
    monkeypatch.setattr(settings, "SALESFORCE_CLIENT_ID", None)

    with pytest.raises(ValueError, match="Missing Salesforce configuration"):
        salesforce.SalesforceConnectorProvider()


def test_salesforce_rejects_non_https_instance_url(
    monkeypatch,
    salesforce_settings,
):
    monkeypatch.setattr(
        settings,
        "SALESFORCE_INSTANCE_URL",
        "http://example.salesforce.com",
    )

    with pytest.raises(ValueError, match="must use HTTPS"):
        salesforce.SalesforceConnectorProvider()


def test_salesforce_rejects_invalid_object_name(
    monkeypatch,
    salesforce_settings,
):
    monkeypatch.setattr(
        salesforce,
        "OAuthClient",
        FakeOAuthClient,
    )

    with pytest.raises(ValueError, match="Invalid Salesforce object name"):
        salesforce.SalesforceConnectorProvider({
            "object_name": "Account WHERE Name='test'",
        })


def test_salesforce_connection(
    monkeypatch,
    salesforce_settings,
):
    monkeypatch.setattr(
        salesforce,
        "OAuthClient",
        FakeOAuthClient,
    )

    provider = salesforce.SalesforceConnectorProvider()

    result = asyncio.run(provider.test_connection())

    assert result is True
    assert provider.client.calls[0].endswith("/limits")

    asyncio.run(provider.close())


def test_salesforce_fetch_records_with_pagination(
    monkeypatch,
    salesforce_settings,
):
    monkeypatch.setattr(
        salesforce,
        "OAuthClient",
        FakeOAuthClient,
    )

    provider = salesforce.SalesforceConnectorProvider()

    records = asyncio.run(provider.fetch_records())

    assert len(records) == 2
    assert records[0]["external_id"] == "ACC001"
    assert records[1]["external_id"] == "ACC002"

    assert "attributes" not in records[0]
    assert "attributes" not in records[1]

    assert len(provider.client.calls) == 2

    asyncio.run(provider.close())


def test_salesforce_rejects_invalid_pagination_url(
    monkeypatch,
    salesforce_settings,
):
    class InvalidPaginationClient(FakeOAuthClient):
        async def get(self, endpoint):
            return FakeResponse({
                "done": False,
                "nextRecordsUrl": (
                    "https://malicious.example.com/steal"
                ),
                "records": [
                    {"Id": "ACC001", "Name": "Test"}
                ],
            })

    monkeypatch.setattr(
        salesforce,
        "OAuthClient",
        InvalidPaginationClient,
    )

    provider = salesforce.SalesforceConnectorProvider()

    with pytest.raises(
        ValueError,
        match="Invalid Salesforce pagination URL",
    ):
        asyncio.run(provider.fetch_records())

    asyncio.run(provider.close())


def test_factory_returns_mock_provider(monkeypatch):
    monkeypatch.setattr(
        settings,
        "CONNECTOR_SYNC_MODE",
        "mock",
    )

    provider = factory.get_connector_provider()

    from src.connectors.providers.mock import MockConnectorProvider

    assert isinstance(provider, MockConnectorProvider)


def test_factory_rejects_missing_salesforce_connector(
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "CONNECTOR_SYNC_MODE",
        "salesforce",
    )

    with pytest.raises(
        ValueError,
        match="Connector configuration is required",
    ):
        factory.get_connector_provider()


def test_factory_rejects_unsupported_mode(monkeypatch):
    monkeypatch.setattr(
        settings,
        "CONNECTOR_SYNC_MODE",
        "invalid",
    )

    with pytest.raises(
        ValueError,
        match="Unsupported connector sync mode",
    ):
        factory.get_connector_provider()


def test_salesforce_rejects_invalid_fields(
    monkeypatch,
    salesforce_settings,
):
    monkeypatch.setattr(
        salesforce,
        "OAuthClient",
        FakeOAuthClient,
    )

    with pytest.raises(
        ValueError,
        match="Salesforce fields must be a non-empty list",
    ):
        salesforce.SalesforceConnectorProvider({
            "fields": [],
        })

    with pytest.raises(
        ValueError,
        match="Invalid Salesforce field name",
    ):
        salesforce.SalesforceConnectorProvider({
            "fields": ["Name FROM Account"],
        })


def test_salesforce_skips_records_without_id(
    monkeypatch,
    salesforce_settings,
):
    class MissingIdClient(FakeOAuthClient):
        async def get(self, endpoint):
            return FakeResponse({
                "done": True,
                "records": [
                    {"Name": "Invalid Customer"},
                    {"Id": "ACC003", "Name": "Valid Customer"},
                ],
            })

    monkeypatch.setattr(
        salesforce,
        "OAuthClient",
        MissingIdClient,
    )

    provider = salesforce.SalesforceConnectorProvider()

    records = asyncio.run(provider.fetch_records())

    assert len(records) == 1
    assert records[0]["external_id"] == "ACC003"

    asyncio.run(provider.close())


def test_salesforce_query_uses_configured_fields_and_object(
    monkeypatch,
    salesforce_settings,
):
    class QueryClient(FakeOAuthClient):
        async def get(self, endpoint):
            self.calls.append(endpoint)

            return FakeResponse({
                "done": True,
                "records": [],
            })

    monkeypatch.setattr(
        salesforce,
        "OAuthClient",
        QueryClient,
    )

    provider = salesforce.SalesforceConnectorProvider({
        "object_name": "Contact",
        "fields": ["Name", "Email"],
    })

    asyncio.run(provider.fetch_records())

    from urllib.parse import parse_qs, urlparse

    query = parse_qs(
        urlparse(provider.client.calls[0]).query
    )["q"][0]

    assert query == "SELECT Id, Name, Email FROM Contact"

    asyncio.run(provider.close())
