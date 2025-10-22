"""Example data mapper implementation.

This is a reference implementation showing how to extend MapperBase.
Replace this with your actual data mapping logic.
"""

from typing import Any

from glean.api_client import models

from ..config import Settings
from ..core.mapper_base import MapperBase
from ..logging import log_warning
from .example_models import ExampleDocument, ExampleTeam, ExampleUser


class ExampleMapper(MapperBase):
    """Example implementation of a data mapper.

    This demonstrates:
    - User mapping with all optional fields
    - Group mapping
    - Membership extraction from user data
    - Document mapping with all permission patterns
    - Custom properties and tags

    Replace this with your actual mapping logic.
    """

    def __init__(self, datasource_id: str, settings: Settings | None = None):
        """Initialize the example mapper."""
        super().__init__(datasource_id, settings)

    def map_user_to_glean(self, user: ExampleUser) -> models.DatasourceUserDefinition:
        """Map an example user to Glean format.

        Args:
            user: ExampleUser object from vendor API

        Returns:
            DatasourceUserDefinition for Glean
        """
        # Build profile URL
        # TODO: Replace with your vendor's user profile URL pattern
        profile_url = f"https://vendor.com/users/{user.id}"

        return models.DatasourceUserDefinition(
            email=user.email,
            name=user.display_name or user.name,
            user_id=str(user.id),
            profile_url=profile_url,
            photo_url=user.avatar_url,
            datasource=self.datasource_id,
        )

    def map_group_to_glean(self, group: ExampleTeam) -> models.DatasourceGroupDefinition:
        """Map an example team to Glean format.

        Args:
            group: ExampleTeam object from vendor API

        Returns:
            DatasourceGroupDefinition for Glean
        """
        return models.DatasourceGroupDefinition(
            name=str(group.id),  # Use ID as unique identifier
            display_name=group.display_name,
            datasource=self.datasource_id,
        )

    def map_group_memberships(
        self, users: list[ExampleUser], groups: list[ExampleTeam]
    ) -> list[models.DatasourceMembershipDefinition]:
        """Map user-group relationships to Glean format.

        This example extracts membership from the user's team_ids field.
        Adjust based on how your vendor represents group membership.

        Args:
            users: List of ExampleUser objects
            groups: List of ExampleTeam objects

        Returns:
            List of DatasourceMembershipDefinition objects
        """
        memberships = []

        for user in users:
            for team_id in user.team_ids:
                memberships.append(
                    models.DatasourceMembershipDefinition(
                        group_name=str(team_id),
                        member_user_id=str(user.id),
                    )
                )

        return memberships

    def map_document_to_glean(self, document: ExampleDocument) -> models.DocumentDefinition:
        """Map an example document to Glean format.

        This demonstrates all major document mapping patterns including:
        - Different permission configurations
        - Custom properties
        - Tags
        - Timestamps

        Args:
            document: ExampleDocument object from vendor API

        Returns:
            DocumentDefinition for Glean
        """
        # Build permissions based on configuration and document properties
        permissions = self._build_permissions(document)

        # Build document URL
        # The document.url field already contains the full URL in our example
        doc_url = document.url

        # Create the base document
        glean_doc = models.DocumentDefinition(
            datasource=self.datasource_id,
            id=f"doc-{document.id}",  # Prefix with type for uniqueness
            title=document.title,
            view_url=doc_url,
            content=models.ContentDefinition(
                mime_type="text/plain",
                text_content=document.body,
            ),
            permissions=permissions,
            object_type="document",  # TODO: Map to your object types from object_types.json
            created_at=document.created_at,
            updated_at=document.updated_at,
        )

        # Add optional summary if available
        if document.summary:
            glean_doc.summary = models.ContentDefinition(
                mime_type="text/plain",
                text_content=document.summary,
            )

        # Add owner
        glean_doc.owner = models.UserReferenceDefinition(
            datasource_user_id=str(document.owner_id),
            datasource=self.datasource_id,
        )

        # Add custom properties
        glean_doc.custom_properties = [
            models.CustomProperty(name="status", value=document.status),
            models.CustomProperty(name="priority", value=document.priority),
        ]

        # Add team as custom property if present
        if document.team_id:
            glean_doc.custom_properties.append(
                models.CustomProperty(name="team_id", value=str(document.team_id))
            )

        # Add tags
        if document.tags:
            glean_doc.tags = document.tags

        return glean_doc

    def _build_permissions(self, document: ExampleDocument) -> models.DocumentPermissionsDefinition:
        """Build permission definition based on document and settings.

        This demonstrates all permission patterns supported by Glean:
        1. datasource-users: All users with access to the datasource
        2. all-users: All users in the organization
        3. owner: Only the document owner
        4. none: No one (except via explicit user/group grants)
        5. Custom: Specific users or groups

        Args:
            document: ExampleDocument object

        Returns:
            DocumentPermissionsDefinition
        """
        permissions = models.DocumentPermissionsDefinition()

        # Check if document has explicit public flag
        if document.is_public:
            # Public documents are visible to all users
            permissions.allow_anonymous_access = True
            return permissions

        # Apply default permissions from settings
        if self.settings and self.settings.default_permissions:
            if self.settings.default_permissions == "all-users":
                permissions.allow_anonymous_access = True

            elif self.settings.default_permissions == "datasource-users":
                permissions.allow_all_datasource_users_access = True

            elif self.settings.default_permissions == "owner":
                # Only the owner can see
                permissions.allowed_users = [
                    models.UserReferenceDefinition(
                        datasource_user_id=str(document.owner_id),
                        datasource=self.datasource_id,
                    )
                ]

            elif self.settings.default_permissions == "none":
                # No default permissions - document is private unless explicitly shared
                # You could add specific users/groups here based on document fields
                pass

            else:
                log_warning(f"Unknown default_permissions: {self.settings.default_permissions}")
                # Fallback to datasource-users
                permissions.allow_all_datasource_users_access = True
        else:
            # No settings - default to datasource-users
            permissions.allow_all_datasource_users_access = True

        # Example: Add assignees as allowed users
        # Uncomment if you want assignees to always have access regardless of default permissions
        # if document.assignee_ids and self.settings.default_permissions not in ["all-users", "datasource-users"]:
        #     if not permissions.allowed_users:
        #         permissions.allowed_users = []
        #     for assignee_id in document.assignee_ids:
        #         permissions.allowed_users.append(
        #             models.UserReferenceDefinition(
        #                 datasource_user_id=str(assignee_id),
        #                 datasource=self.datasource_id,
        #             )
        #         )

        # Example: Add team as allowed group
        # Uncomment if you want the document's team to always have access
        # if document.team_id and self.settings.default_permissions not in ["all-users", "datasource-users"]:
        #     if not permissions.allowed_groups:
        #         permissions.allowed_groups = []
        #     permissions.allowed_groups.append(str(document.team_id))

        return permissions
