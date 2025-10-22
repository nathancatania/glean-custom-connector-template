"""Vendor API client implementation.

IMPLEMENT YOUR VENDOR API CLIENT HERE.

Extend VendorClientBase and implement all abstract methods to fetch
data from your vendor's API.

See src/examples/example_client.py for a complete reference implementation.
"""

from collections.abc import AsyncIterator
from typing import Any

from ..config import Settings
from ..core.vendor_client_base import VendorClientBase

# TODO: Import your vendor models
# from .models import VendorUser, VendorGroup, VendorDocument


class VendorClient(VendorClientBase):
    """YOUR VENDOR API client implementation.

    TODO: Implement this class following the example in src/examples/example_client.py

    Steps:
    1. Initialize authentication in __init__()
    2. Implement test_connection() to verify API access
    3. Implement fetch_users() to get all users
    4. Implement fetch_groups() to get all groups/teams
    5. Implement fetch_documents() to get all documents to index
    """

    def __init__(self, settings: Settings):
        """Initialize the vendor client.

        TODO: Set up authentication and base configuration
        """
        super().__init__(settings)
        # TODO: Add your initialization code
        # self.base_url = str(settings.vendor_base_url)
        # self.api_key = settings.vendor_api_key
        # self.headers = {"Authorization": f"Bearer {self.api_key}"}
        raise NotImplementedError("VendorClient.__init__() must be implemented")

    async def test_connection(self) -> bool:
        """Test connection to vendor API.

        TODO: Implement API health check
        """
        raise NotImplementedError("VendorClient.test_connection() must be implemented")

    async def fetch_users(self) -> AsyncIterator[Any]:
        """Fetch all users from vendor API.

        TODO: Implement user fetching with pagination
        """
        raise NotImplementedError("VendorClient.fetch_users() must be implemented")
        # Make the linter happy
        if False:
            yield

    async def fetch_groups(self) -> AsyncIterator[Any]:
        """Fetch all groups from vendor API.

        TODO: Implement group fetching with pagination
        """
        raise NotImplementedError("VendorClient.fetch_groups() must be implemented")
        # Make the linter happy
        if False:
            yield

    async def fetch_documents(self, document_type: str | None = None) -> AsyncIterator[Any]:
        """Fetch documents from vendor API.

        TODO: Implement document fetching with pagination
        """
        raise NotImplementedError("VendorClient.fetch_documents() must be implemented")
        # Make the linter happy
        if False:
            yield
