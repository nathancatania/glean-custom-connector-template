"""Vendor data mapper implementation.

IMPLEMENT YOUR DATA MAPPING LOGIC HERE.

Extend MapperBase and implement all abstract methods to transform
your vendor's data into Glean's format.

See src/examples/example_mapper.py for a complete reference implementation.
"""

from typing import Any

from glean.api_client import models

from ..config import Settings
from ..core.mapper_base import MapperBase

# TODO: Import your vendor models
# from .models import VendorUser, VendorGroup, VendorDocument


class VendorMapper(MapperBase):
    """YOUR VENDOR data mapper implementation.

    TODO: Implement this class following the example in src/examples/example_mapper.py

    Steps:
    1. Implement map_user_to_glean() - map vendor users to Glean format
    2. Implement map_group_to_glean() - map vendor groups to Glean format
    3. Implement map_group_memberships() - extract user-group relationships
    4. Implement map_document_to_glean() - map vendor documents to Glean format
    """

    def __init__(self, datasource_id: str, settings: Settings | None = None):
        """Initialize the mapper."""
        super().__init__(datasource_id, settings)

    def map_user_to_glean(self, user: Any) -> models.DatasourceUserDefinition:
        """Map vendor user to Glean format.

        TODO: Implement user mapping

        Required fields:
        - email: User's email (for identity matching)
        - user_id: Unique user ID from vendor
        - datasource: Use self.datasource_id
        """
        raise NotImplementedError("VendorMapper.map_user_to_glean() must be implemented")

    def map_group_to_glean(self, group: Any) -> models.DatasourceGroupDefinition:
        """Map vendor group to Glean format.

        TODO: Implement group mapping

        Required fields:
        - name: Unique group identifier
        - datasource: Use self.datasource_id
        """
        raise NotImplementedError("VendorMapper.map_group_to_glean() must be implemented")

    def map_group_memberships(
        self, users: list[Any], groups: list[Any]
    ) -> list[models.DatasourceMembershipDefinition]:
        """Map user-group relationships to Glean format.

        TODO: Implement membership extraction
        """
        raise NotImplementedError("VendorMapper.map_group_memberships() must be implemented")

    def map_document_to_glean(self, document: Any) -> models.DocumentDefinition:
        """Map vendor document to Glean format.

        TODO: Implement document mapping

        Required fields:
        - datasource: Use self.datasource_id
        - id: Unique document ID
        - title: Document title
        - view_url: URL to view in vendor system
        - permissions: Who can see this in search
        """
        raise NotImplementedError("VendorMapper.map_document_to_glean() must be implemented")
