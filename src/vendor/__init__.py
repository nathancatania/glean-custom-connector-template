"""Vendor-specific implementation.

IMPLEMENT YOUR CONNECTOR HERE.

This package contains your vendor-specific code:
- models.py: Pydantic models for vendor data
- client.py: API client to fetch vendor data
- mapper.py: Logic to transform vendor data to Glean format

Follow the examples in src/examples/ to implement your connector.
"""

from .client import VendorClient
from .mapper import VendorMapper

__all__ = ["VendorClient", "VendorMapper"]
