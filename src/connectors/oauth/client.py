
import httpx
from typing import Any
from urllib.parse import urlencode


class OAuthClient:

    def __init__(
        self,
        base_url: str,
        client_id: str,
        client_secret: str,
        token_url: str,
        access_token: str | None = None,
        refresh_token: str | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.client_id = client_id
        self.client_secret = client_secret
        self.token_url = token_url
        self.access_token = access_token
        self.refresh_token = refresh_token

        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=30.0,
        )

    def authorization_url(
        self,
        authorization_endpoint: str,
        redirect_uri: str,
        state: str,
        scope: str = "",
    ) -> str:

        params = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "state": state,
        }

        if scope:
            params["scope"] = scope

        return (
            f"{authorization_endpoint}?"
            f"{urlencode(params)}"
        )

    async def exchange_authorization_code(
        self,
        code: str,
        redirect_uri: str,
    ) -> dict:

        async with httpx.AsyncClient(
            timeout=30.0
        ) as client:

            response = await client.post(
                self.token_url,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": redirect_uri,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                },
            )

            response.raise_for_status()
            token_data = response.json()

        self.access_token = token_data["access_token"]
        self.refresh_token = token_data.get(
            "refresh_token",
            self.refresh_token,
        )

        return token_data

    async def authenticate_client_credentials(
        self,
        scope: str = "",
    ) -> dict:

        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }

        if scope:
            data["scope"] = scope

        async with httpx.AsyncClient(
            timeout=30.0
        ) as client:

            response = await client.post(
                self.token_url,
                data=data,
            )

            response.raise_for_status()
            token_data = response.json()

        self.access_token = token_data["access_token"]

        return token_data

    async def get_access_token(self) -> str:

        if not self.access_token:
            raise ValueError(
                "Access token is not available"
            )

        return self.access_token

    async def refresh_access_token(self) -> str:

        if not self.refresh_token:
            raise ValueError(
                "Refresh token is not available"
            )

        async with httpx.AsyncClient(
            timeout=30.0
        ) as client:

            response = await client.post(
                self.token_url,
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": self.refresh_token,
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                },
            )

            response.raise_for_status()
            token_data = response.json()

        self.access_token = token_data["access_token"]

        self.refresh_token = token_data.get(
            "refresh_token",
            self.refresh_token,
        )

        return self.access_token

    async def request(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> httpx.Response:

        if not self.access_token:
            await self.refresh_access_token()

        token = await self.get_access_token()

        headers = dict(kwargs.pop("headers", {}))
        headers["Authorization"] = f"Bearer {token}"

        response = await self.client.request(
            method,
            endpoint,
            headers=headers,
            **kwargs,
        )

        if response.status_code == 401:
            await self.refresh_access_token()

            token = await self.get_access_token()
            headers["Authorization"] = f"Bearer {token}"

            response = await self.client.request(
                method,
                endpoint,
                headers=headers,
                **kwargs,
            )

        response.raise_for_status()

        return response

    async def get(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> httpx.Response:

        return await self.request(
            "GET",
            endpoint,
            **kwargs,
        )

    async def post(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> httpx.Response:

        return await self.request(
            "POST",
            endpoint,
            **kwargs,
        )

    async def close(self):

        await self.client.aclose()
