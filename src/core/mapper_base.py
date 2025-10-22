"""Abstract base class for data mappers.

All custom connector implementations must extend this class and implement
the abstract methods to map vendor data to Glean's format.
"""

from abc import ABC, abstractmethod
from typing import Any

from glean.api_client import models

from ..config import Settings


class MapperBase(ABC):
    """Abstract base class for mapping vendor data to Glean format.

    Extend this class to implement vendor-specific data mapping logic.
    You MUST implement all abstract methods marked with @abstractmethod.

    The mapper is responsible for transforming vendor-specific data structures
    into Glean's standardized format for indexing.

    Example:
        ```python
        from src.core.mapper_base import MapperBase

        class MyVendorMapper(MapperBase):
            def map_user_to_glean(self, user):
                return models.DatasourceUserDefinition(
                    email=user.email,
                    name=user.full_name,
                    user_id=str(user.id),
                    datasource=self.datasource_id,
                )
        ```
    """

    def __init__(self, datasource_id: str, settings: Settings | None = None):
        """Initialize the mapper.

        Args:
            datasource_id: Glean datasource identifier
            settings: Optional application settings
        """
        self.datasource_id = datasource_id
        self.settings = settings

    @abstractmethod
    def map_user_to_glean(self, user: Any) -> models.DatasourceUserDefinition:
        """Map a vendor user to Glean user format.

        REQUIRED FIELDS:
        - email: User's email address (used for identity matching)
        - user_id: Unique identifier from vendor system
        - datasource: The datasource ID (use self.datasource_id)

        OPTIONAL FIELDS:
        - name: User's display name
        - profile_url: URL to user's profile in vendor system
        - photo_url: URL to user's profile photo

        Args:
            user: User object from vendor API (your Pydantic model)

        Returns:
            DatasourceUserDefinition for Glean

        Example:
            ```python
            def map_user_to_glean(self, user: VendorUser) -> models.DatasourceUserDefinition:
                return models.DatasourceUserDefinition(
                    email=user.email,
                    name=user.display_name,
                    user_id=str(user.id),
                    profile_url=f"https://vendor.com/users/{user.id}",
                    photo_url=user.avatar_url,
                    datasource=self.datasource_id,
                )
            ```
        """
        pass

    @abstractmethod
    def map_group_to_glean(self, group: Any) -> models.DatasourceGroupDefinition:
        """Map a vendor group/team to Glean group format.

        REQUIRED FIELDS:
        - name: Unique group identifier (will be used in permissions)
        - datasource: The datasource ID (use self.datasource_id)

        OPTIONAL FIELDS:
        - display_name: Human-readable group name

        Args:
            group: Group object from vendor API (your Pydantic model)

        Returns:
            DatasourceGroupDefinition for Glean

        Example:
            ```python
            def map_group_to_glean(self, group: VendorGroup) -> models.DatasourceGroupDefinition:
                return models.DatasourceGroupDefinition(
                    name=group.id,
                    display_name=group.name,
                    datasource=self.datasource_id,
                )
            ```
        """
        pass

    @abstractmethod
    def map_group_memberships(
        self, users: list[Any], groups: list[Any]
    ) -> list[models.DatasourceMembershipDefinition]:
        """Map user-group relationships to Glean membership format.

        This method establishes which users belong to which groups.
        Glean uses this information for permission-based search.

        Args:
            users: List of user objects from vendor API
            groups: List of group objects from vendor API

        Returns:
            List of DatasourceMembershipDefinition objects

        Example:
            ```python
            def map_group_memberships(self, users, groups):
                memberships = []
                for user in users:
                    for group_id in user.group_ids:
                        memberships.append(
                            models.DatasourceMembershipDefinition(
                                group_name=str(group_id),
                                member_user_id=str(user.id),
                            )
                        )
                return memberships
            ```
        """
        pass

    @abstractmethod
    def map_document_to_glean(self, document: Any) -> models.DocumentDefinition:
        """Map a vendor document to Glean document format.

        This is the most important mapping method. It transforms your vendor's
        documents (tickets, conversations, projects, etc.) into Glean's format.

        REQUIRED FIELDS:
        - datasource: The datasource ID (use self.datasource_id)
        - id: Unique document identifier
        - title: Document title (shows in search results)
        - view_url: URL to view document in vendor system

        IMPORTANT FIELDS:
        - content: Main document text content
        - summary: Short summary/description
        - object_type: Document type (must match object_types.json)
        - permissions: Who can see this document in search
        - owner: Document owner (for "owner" permission mode)
        - custom_properties: Key-value metadata
        - tags: List of tags/labels
        - created_at: Document creation timestamp
        - updated_at: Last update timestamp

        Args:
            document: Document object from vendor API (your Pydantic model)

        Returns:
            DocumentDefinition for Glean

        Example:
            ```python
            def map_document_to_glean(self, doc: VendorDocument) -> models.DocumentDefinition:
                # Build permissions
                permissions = models.DocumentPermissionsDefinition()
                if self.settings.default_permissions == "datasource-users":
                    permissions.allow_all_datasource_users_access = True
                elif doc.is_public:
                    permissions.allow_anonymous_access = True
                else:
                    permissions.allowed_users = [
                        models.UserReferenceDefinition(
                            datasource_user_id=str(doc.owner_id),
                            datasource=self.datasource_id,
                        )
                    ]

                return models.DocumentDefinition(
                    datasource=self.datasource_id,
                    id=f"doc-{doc.id}",
                    title=doc.title,
                    view_url=f"https://vendor.com/docs/{doc.id}",
                    content=models.ContentDefinition(
                        mime_type="text/plain",
                        text_content=doc.body,
                    ),
                    summary=models.ContentDefinition(
                        mime_type="text/plain",
                        text_content=doc.summary,
                    ),
                    object_type="document",
                    permissions=permissions,
                    owner=models.UserReferenceDefinition(
                        datasource_user_id=str(doc.owner_id),
                        datasource=self.datasource_id,
                    ),
                    custom_properties=[
                        models.CustomProperty(name="status", value=doc.status),
                        models.CustomProperty(name="priority", value=doc.priority),
                    ],
                    tags=doc.tags,
                    created_at=doc.created_at,
                    updated_at=doc.updated_at,
                )
            ```
        """
        pass
