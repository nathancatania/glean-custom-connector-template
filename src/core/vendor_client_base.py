"""Abstract base class for vendor API clients.

All custom connector implementations must extend this class and implement
the abstract methods to fetch data from their specific vendor API.
"""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import Any

from ..config import Settings


class VendorClientBase(ABC):
    """Abstract base class for vendor API clients.

    Extend this class to implement your vendor-specific API client.
    You MUST implement all abstract methods marked with @abstractmethod.

    Example:
        ```python
        from src.core.vendor_client_base import VendorClientBase

        class MyVendorClient(VendorClientBase):
            def __init__(self, settings: Settings):
                super().__init__(settings)
                self.api_key = settings.vendor_api_key

            async def test_connection(self) -> bool:
                # Implement connection test
                pass
        ```
    """

    def __init__(self, settings: Settings):
        """Initialize the vendor client.

        Args:
            settings: Application settings containing vendor configuration
        """
        self.settings = settings

    @abstractmethod
    async def test_connection(self) -> bool:
        """Test connection to the vendor API.

        This method should verify that:
        - The API endpoint is reachable
        - Authentication credentials are valid
        - Basic API operations are functional

        Returns:
            True if connection successful, False otherwise

        Example:
            ```python
            async def test_connection(self) -> bool:
                try:
                    response = await self.client.get("/api/v1/health")
                    return response.status_code == 200
                except Exception:
                    return False
            ```
        """
        pass

    @abstractmethod
    async def fetch_users(self) -> AsyncIterator[Any]:
        """Fetch all users from the vendor API.

        This method should:
        - Handle pagination automatically
        - Yield user objects one at a time
        - Handle rate limiting
        - Log progress

        Yields:
            User objects in your vendor's format (as Pydantic models)

        Example:
            ```python
            async def fetch_users(self) -> AsyncIterator[UserModel]:
                offset = 0
                while True:
                    response = await self.client.get(
                        "/api/users",
                        params={"limit": 100, "offset": offset}
                    )
                    users = response.json()
                    if not users:
                        break
                    for user in users:
                        yield UserModel(**user)
                    offset += len(users)
            ```
        """
        pass

    @abstractmethod
    async def fetch_groups(self) -> AsyncIterator[Any]:
        """Fetch all groups/teams from the vendor API.

        This method should:
        - Handle pagination automatically
        - Yield group objects one at a time
        - Include group membership information
        - Handle rate limiting

        Yields:
            Group objects in your vendor's format (as Pydantic models)

        Example:
            ```python
            async def fetch_groups(self) -> AsyncIterator[GroupModel]:
                for group in await self.client.get_all_groups():
                    yield GroupModel(**group)
            ```
        """
        pass

    @abstractmethod
    async def fetch_documents(self, document_type: str | None = None) -> AsyncIterator[Any]:
        """Fetch documents/entities from the vendor API.

        This is the main method for fetching data to be indexed in Glean.
        Documents could be: tickets, conversations, projects, pages, etc.

        Args:
            document_type: Optional filter for specific document types
                          (e.g., "ticket", "conversation", "project")

        Yields:
            Document objects in your vendor's format (as Pydantic models)

        Example:
            ```python
            async def fetch_documents(self, document_type: str | None = None) -> AsyncIterator[DocumentModel]:
                endpoint = f"/api/{document_type}s" if document_type else "/api/items"
                async for item in self._paginate(endpoint):
                    yield DocumentModel(**item)
            ```
        """
        pass

    async def fetch_all_users(self) -> list[Any]:
        """Convenience method to fetch all users as a list.

        Returns:
            List of all user objects
        """
        users = []
        async for user in self.fetch_users():
            users.append(user)
        return users

    async def fetch_all_groups(self) -> list[Any]:
        """Convenience method to fetch all groups as a list.

        Returns:
            List of all group objects
        """
        groups = []
        async for group in self.fetch_groups():
            groups.append(group)
        return groups

    async def fetch_all_documents(self, document_type: str | None = None) -> list[Any]:
        """Convenience method to fetch all documents as a list.

        Args:
            document_type: Optional filter for specific document types

        Returns:
            List of all document objects
        """
        documents = []
        async for doc in self.fetch_documents(document_type):
            documents.append(doc)
        return documents
