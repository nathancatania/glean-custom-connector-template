"""Example reference implementation.

Study these files to understand how to build your connector:
- example_models.py: Pydantic models for vendor data
- example_client.py: Vendor API client implementation
- example_mapper.py: Data mapping to Glean format

Copy these patterns to src/vendor/ and customize for your vendor.
"""

from .example_client import ExampleVendorClient
from .example_mapper import ExampleMapper
from .example_models import ExampleDocument, ExampleTeam, ExampleUser

__all__ = [
    "ExampleVendorClient",
    "ExampleMapper",
    "ExampleUser",
    "ExampleTeam",
    "ExampleDocument",
]
