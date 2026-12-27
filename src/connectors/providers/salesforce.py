
import re
from typing import Any
from urllib.parse import urlencode

from src.core.config import settings
from src.connectors.oauth.client import OAuthClient
from src.connectors.providers.base import BaseConnectorProvider


class SalesforceConnectorProvider(BaseConnectorProvider):

    def __init__(self, connector_config: dict | None = None):
        self.config = connector_config or {}

        required_settings = {
            "SALESFORCE_CLIENT_ID": settings.SALESFORCE_CLIENT_ID,
            "SALESFORCE_CLIENT_SECRET": settings.SALESFORCE_CLIENT_SECRET,
            "SALESFORCE_INSTANCE_URL": settings.SALESFORCE_INSTANCE_URL,
            "SALESFORCE_REFRESH_TOKEN": settings.SALESFORCE_REFRESH_TOKEN,
        }

        missing = [
            key for key, value in required_settings.items()
            if not value
        ]

        if missing:
            raise ValueError(
                "Missing Salesforce configuration: "
                + ", ".join(missing)
            )

        instance_url = settings.SALESFORCE_INSTANCE_URL.rstrip("/")

        if not instance_url.startswith("https://"):
            raise ValueError(
                "Salesforce instance URL must use HTTPS"
            )

        self.api_version = settings.SALESFORCE_API_VERSION
        self.object_name = self.config.get(
            "object_name", "Account"
        )
        self.fields = self.config.get(
            "fields", ["Id", "Name"]
        )

        if not re.fullmatch(
            r"[A-Za-z][A-Za-z0-9_]*",
            self.object_name
        ):
            raise ValueError("Invalid Salesforce object name")

        if (
            not isinstance(self.fields, list)
            or not self.fields
        ):
            raise ValueError(
                "Salesforce fields must be a non-empty list"
            )

        for field in self.fields:
            if not isinstance(field, str) or not re.fullmatch(
                r"[A-Za-z][A-Za-z0-9_]*",
                field
            ):
                raise ValueError(
                    "Invalid Salesforce field name"
                )

        if "Id" not in self.fields:
            self.fields.insert(0, "Id")

        self.client = OAuthClient(
            base_url=instance_url,
            client_id=settings.SALESFORCE_CLIENT_ID,
            client_secret=settings.SALESFORCE_CLIENT_SECRET,
            token_url=(
                settings.SALESFORCE_LOGIN_URL.rstrip("/")
                + "/services/oauth2/token"
            ),
            refresh_token=settings.SALESFORCE_REFRESH_TOKEN,
        )

    async def test_connection(self) -> bool:
        response = await self.client.get(
            f"/services/data/{self.api_version}/limits"
        )

        return response.status_code == 200

    async def fetch_records(self) -> list[dict[str, Any]]:
        query = (
            f"SELECT {', '.join(self.fields)} "
            f"FROM {self.object_name}"
        )

        endpoint = (
            f"/services/data/{self.api_version}/query?"
            f"{urlencode({'q': query})}"
        )

        records = []

        while endpoint:
            response = await self.client.get(endpoint)
            data = response.json()

            for item in data.get("records", []):
                external_id = item.get("Id")

                if not external_id:
                    continue

                item.pop("attributes", None)

                records.append({
                    "external_id": str(external_id),
                    **item,
                })

            if data.get("done", True):
                break

            next_url = data.get("nextRecordsUrl")

            expected_prefix = (
                f"/services/data/{self.api_version}/query/"
            )

            if (
                not isinstance(next_url, str)
                or not next_url.startswith(expected_prefix)
                or "://" in next_url
                or ".." in next_url
            ):
                raise ValueError(
                    "Invalid Salesforce pagination URL"
                )

            endpoint = next_url

        return records

    async def close(self):
        await self.client.close()
