"""Example vendor client implementation.

This is a reference implementation showing how to extend VendorClientBase.
Replace this with your actual vendor API integration.
"""

from collections.abc import AsyncIterator
from typing import Any

import httpx

from ..config import Settings
from ..core.vendor_client_base import VendorClientBase
from ..logging import log_debug, log_error, log_info, log_warning
from .example_models import ExampleDocument, ExampleTeam, ExampleUser


class ExampleVendorClient(VendorClientBase):
    """Example implementation of a vendor API client.

    This demonstrates:
    - Authentication setup
    - Pagination handling
    - Rate limiting
    - Error handling
    - Async iteration

    Replace this with your actual vendor API client.
    """

    def __init__(self, settings: Settings):
        """Initialize the example vendor client."""
        super().__init__(settings)

        # TODO: Replace with your vendor's configuration
        self.base_url = str(settings.vendor_base_url)
        self.api_key = settings.vendor_api_key
        self.page_size = settings.vendor_page_size

        # Setup headers for API requests
        self.headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        # Add authentication
        if self.api_key:
            # TODO: Replace with your vendor's auth method
            # Options: Bearer token, API key header, Basic auth, OAuth, etc.
            self.headers["Authorization"] = f"Bearer {self.api_key}"
            # Alternative examples:
            # self.headers["X-API-Key"] = self.api_key
            # self.headers["Authorization"] = f"Basic {base64_credentials}"

    async def test_connection(self) -> bool:
        """Test connection to the vendor API.

        Returns:
            True if connection successful, False otherwise
        """
        try:
            async with httpx.AsyncClient(verify=self.settings.verify_ssl) as client:
                # TODO: Replace with your vendor's health/status endpoint
                url = f"{self.base_url}/api/v1/status"
                response = await client.get(url, headers=self.headers)
                response.raise_for_status()
                log_info("Successfully connected to vendor API")
                return True
        except httpx.HTTPError as e:
            log_error(f"Failed to connect to vendor API: {e}")
            return False

    async def fetch_users(self) -> AsyncIterator[ExampleUser]:
        """Fetch all users from the vendor API.

        Yields:
            ExampleUser objects
        """
        # TODO: Replace with your vendor's user endpoint
        endpoint = "/api/v1/users"

        async for user_data in self._paginate(endpoint):
            try:
                yield ExampleUser(**user_data)
            except Exception as e:
                log_warning(f"Failed to parse user: {e}")
                continue

    async def fetch_groups(self) -> AsyncIterator[ExampleTeam]:
        """Fetch all teams/groups from the vendor API.

        Yields:
            ExampleTeam objects
        """
        # TODO: Replace with your vendor's teams/groups endpoint
        endpoint = "/api/v1/teams"

        async for team_data in self._paginate(endpoint):
            try:
                yield ExampleTeam(**team_data)
            except Exception as e:
                log_warning(f"Failed to parse team: {e}")
                continue

    async def fetch_documents(self, document_type: str | None = None) -> AsyncIterator[ExampleDocument]:
        """Fetch documents from the vendor API.

        Args:
            document_type: Optional filter for document types
                          (e.g., "ticket", "conversation", "project")

        Yields:
            ExampleDocument objects
        """
        # TODO: Replace with your vendor's documents endpoint
        # Adjust the endpoint based on document_type if your vendor supports it
        if document_type:
            endpoint = f"/api/v1/{document_type}s"
        else:
            endpoint = "/api/v1/documents"

        async for doc_data in self._paginate(endpoint):
            try:
                yield ExampleDocument(**doc_data)
            except Exception as e:
                log_warning(f"Failed to parse document: {e}")
                continue

    async def _paginate(self, endpoint: str, params: dict[str, Any] | None = None) -> AsyncIterator[dict]:
        """Generic pagination helper for vendor API.

        This is a helper method that handles pagination for any endpoint.
        Adjust the pagination logic based on your vendor's API.

        Args:
            endpoint: API endpoint path (e.g., "/api/v1/users")
            params: Additional query parameters

        Yields:
            Individual items from paginated responses
        """
        if params is None:
            params = {}

        async with httpx.AsyncClient(
            verify=self.settings.verify_ssl,
            timeout=httpx.Timeout(30.0),
        ) as client:
            # TODO: Adjust pagination logic for your vendor
            # Common patterns:
            # 1. Offset-based: ?offset=0&limit=100
            # 2. Page-based: ?page=1&per_page=100
            # 3. Cursor-based: ?cursor=abc123&limit=100

            # Example: Offset-based pagination
            offset = 0

            while True:
                # Build request params
                request_params = {
                    **params,
                    "limit": self.page_size,
                    "offset": offset,
                }

                url = f"{self.base_url}{endpoint}"

                try:
                    log_debug(f"Fetching from {url} with params: {request_params}")
                    response = await client.get(url, headers=self.headers, params=request_params)
                    response.raise_for_status()

                    data = response.json()

                    # TODO: Adjust based on your vendor's response format
                    # Common patterns:
                    # 1. Array: [item1, item2, ...]
                    # 2. Object with items: {"items": [...], "total": 100}
                    # 3. Object with data: {"data": [...], "meta": {...}}

                    # Example: Handle both array and object responses
                    if isinstance(data, list):
                        items = data
                    elif isinstance(data, dict) and "items" in data:
                        items = data["items"]
                    elif isinstance(data, dict) and "data" in data:
                        items = data["data"]
                    else:
                        log_error(f"Unexpected API response format: {type(data)}")
                        break

                    if not items:
                        break

                    # Yield individual items
                    for item in items:
                        yield item

                    # Check if we've fetched all items
                    if len(items) < self.page_size:
                        break

                    offset += len(items)

                    # TODO: Add rate limiting if needed
                    # await asyncio.sleep(0.1)  # Simple rate limiting

                except httpx.HTTPError as e:
                    log_error(f"Failed to fetch from {endpoint}: {e}")
                    break
