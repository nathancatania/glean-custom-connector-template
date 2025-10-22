# Implementation Guide: Custom Glean Connector

This guide walks you through implementing a custom Glean connector from scratch using this template.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Step 1: Setup](#step-1-setup)
3. [Step 2: Define Models](#step-2-define-models)
4. [Step 3: Implement Client](#step-3-implement-client)
5. [Step 4: Implement Mapper](#step-4-implement-mapper)
6. [Step 5: Configure Object Types](#step-5-configure-object-types)
7. [Step 6: Configure Settings](#step-6-configure-settings)
8. [Step 7: Test](#step-7-test)
9. [Step 8: Deploy](#step-8-deploy)
10. [Troubleshooting](#troubleshooting)

---

## Prerequisites

Before starting, ensure you have:

- **Python 3.13+** installed
- **UV package manager** installed (`pip install uv`)
- **Glean instance** with admin access
- **Glean Indexing API key** (from your Glean instance)
- **Vendor API credentials** (API key, OAuth tokens, etc.)
- **Basic understanding** of:
  - Python async/await
  - REST APIs and pagination
  - Pydantic data validation

---

## Step 1: Setup

### 1.1 Clone and Install

```bash
# Clone the template
git clone <your-template-repo>
cd custom-connector-template

# Install dependencies
uv sync

# Verify installation
uv run glean-connector --help
```

### 1.2 Create Environment Configuration

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your credentials
# Required fields:
# - VENDOR_BASE_URL
# - VENDOR_API_KEY
# - GLEAN_INSTANCE_NAME
# - GLEAN_INDEXING_API_KEY
# - GLEAN_DATASOURCE_ID
```

**Example `.env`:**

```bash
# Vendor API Configuration
VENDOR_BASE_URL=https://api.yourvendor.com
VENDOR_API_KEY=your-api-key-here
VENDOR_PAGE_SIZE=100

# Glean Configuration
GLEAN_INSTANCE_NAME=mycompany
GLEAN_INDEXING_API_KEY=your-glean-indexing-key
GLEAN_DATASOURCE_ID=my-vendor
GLEAN_DATASOURCE_DISPLAY_NAME=My Vendor System

# Sync Configuration
SYNC_BATCH_SIZE=50
DEFAULT_PERMISSIONS=datasource-users
VERIFY_SSL=true
```

---

## Step 2: Define Models

### 2.1 Study Your Vendor's API

Before writing code, understand your vendor's data structures:

1. Review API documentation
2. Make sample API calls to see response formats
3. Identify key entities: users, groups, documents
4. Note required vs optional fields

### 2.2 Create Pydantic Models

Edit `src/vendor/models.py` to define your vendor's data models.

**Example:**

```python
"""Vendor-specific Pydantic models."""

from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class VendorUser(BaseModel):
    """User model from vendor API."""

    id: int
    email: EmailStr
    name: str
    display_name: str | None = None
    avatar_url: str | None = None
    team_ids: list[int] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class VendorTeam(BaseModel):
    """Team/group model from vendor API."""

    id: int
    name: str
    description: str | None = None
    member_ids: list[int] = Field(default_factory=list)


class VendorTicket(BaseModel):
    """Ticket/document model from vendor API."""

    id: str
    title: str
    description: str
    status: str  # e.g., "open", "closed"
    priority: str | None = None
    owner_id: int
    created_at: datetime
    updated_at: datetime
    url: str
    tags: list[str] = Field(default_factory=list)
```

**Tips:**

- Use `EmailStr` for email validation
- Use `datetime` for timestamps
- Use `Field(default_factory=list)` for empty lists
- Mark optional fields with `| None` and provide defaults
- Study `src/examples/example_models.py` for reference

---

## Step 3: Implement Client

### 3.1 Understand VendorClientBase

The `VendorClientBase` abstract class requires you to implement:

- `test_connection()`: Verify API credentials
- `fetch_users()`: Fetch all users with pagination
- `fetch_groups()`: Fetch all groups/teams with pagination
- `fetch_documents()`: Fetch all documents with pagination

### 3.2 Implement Your Client

Edit `src/vendor/client.py`:

```python
"""Vendor API client implementation."""

from collections.abc import AsyncIterator
from typing import Any
import httpx

from ..config import Settings
from ..core.vendor_client_base import VendorClientBase
from .models import VendorUser, VendorTeam, VendorTicket


class VendorClient(VendorClientBase):
    """Vendor API client implementation."""

    def __init__(self, settings: Settings):
        """Initialize the vendor client."""
        super().__init__(settings)

        self.base_url = str(settings.vendor_base_url)
        self.api_key = settings.vendor_api_key
        self.page_size = settings.vendor_page_size

        # Setup HTTP client with authentication
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
            },
            timeout=30.0,
        )

    async def test_connection(self) -> bool:
        """Test connection to vendor API."""
        try:
            response = await self.client.get("/health")
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Connection test failed: {e}")
            return False

    async def fetch_users(self) -> AsyncIterator[VendorUser]:
        """Fetch all users from vendor API."""
        offset = 0

        while True:
            response = await self.client.get(
                "/users",
                params={"limit": self.page_size, "offset": offset}
            )
            response.raise_for_status()
            data = response.json()

            users = [VendorUser(**user) for user in data["users"]]

            for user in users:
                yield user

            # Check if we've fetched all users
            if len(users) < self.page_size:
                break

            offset += self.page_size

    async def fetch_groups(self) -> AsyncIterator[VendorTeam]:
        """Fetch all groups from vendor API."""
        offset = 0

        while True:
            response = await self.client.get(
                "/teams",
                params={"limit": self.page_size, "offset": offset}
            )
            response.raise_for_status()
            data = response.json()

            teams = [VendorTeam(**team) for team in data["teams"]]

            for team in teams:
                yield team

            if len(teams) < self.page_size:
                break

            offset += self.page_size

    async def fetch_documents(self, document_type: str | None = None) -> AsyncIterator[VendorTicket]:
        """Fetch documents from vendor API."""
        offset = 0

        while True:
            params = {"limit": self.page_size, "offset": offset}

            # Add document type filter if specified
            if document_type and document_type != "all":
                params["type"] = document_type

            response = await self.client.get("/tickets", params=params)
            response.raise_for_status()
            data = response.json()

            tickets = [VendorTicket(**ticket) for ticket in data["tickets"]]

            for ticket in tickets:
                yield ticket

            if len(tickets) < self.page_size:
                break

            offset += self.page_size

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
```

**Tips:**

- Use `httpx.AsyncClient` for async HTTP requests
- Implement proper pagination (offset, cursor, page-based)
- Add rate limiting if your vendor API requires it
- Handle errors gracefully with try/except
- Log important events for debugging
- Study `src/examples/example_client.py` for reference

---

## Step 4: Implement Mapper

### 4.1 Understand MapperBase

The `MapperBase` abstract class requires you to implement:

- `map_user_to_glean()`: Convert vendor user → Glean user
- `map_group_to_glean()`: Convert vendor group → Glean group
- `map_group_memberships()`: Extract user-group relationships
- `map_document_to_glean()`: Convert vendor document → Glean document

### 4.2 Implement Your Mapper

Edit `src/vendor/mapper.py`:

```python
"""Vendor data mapper implementation."""

from typing import Any
from glean.api_client import models

from ..config import Settings
from ..core.mapper_base import MapperBase
from .models import VendorUser, VendorTeam, VendorTicket


class VendorMapper(MapperBase):
    """Vendor data mapper implementation."""

    def __init__(self, datasource_id: str, settings: Settings | None = None):
        """Initialize the mapper."""
        super().__init__(datasource_id, settings)
        self.vendor_base_url = str(settings.vendor_base_url) if settings else ""

    def map_user_to_glean(self, user: VendorUser) -> models.DatasourceUserDefinition:
        """Map vendor user to Glean format."""
        return models.DatasourceUserDefinition(
            email=user.email,
            user_id=str(user.id),
            datasource=self.datasource_id,
            name=user.display_name or user.name,
            profile_url=f"{self.vendor_base_url}/users/{user.id}",
            photo_url=user.avatar_url,
        )

    def map_group_to_glean(self, group: VendorTeam) -> models.DatasourceGroupDefinition:
        """Map vendor group to Glean format."""
        return models.DatasourceGroupDefinition(
            name=f"team_{group.id}",
            datasource=self.datasource_id,
            group_id=str(group.id),
        )

    def map_group_memberships(
        self, users: list[VendorUser], groups: list[VendorTeam]
    ) -> list[models.DatasourceMembershipDefinition]:
        """Map user-group relationships to Glean format."""
        memberships = []

        for user in users:
            for team_id in user.team_ids:
                memberships.append(
                    models.DatasourceMembershipDefinition(
                        user_id=str(user.id),
                        group_id=f"team_{team_id}",
                        datasource=self.datasource_id,
                    )
                )

        return memberships

    def map_document_to_glean(self, document: VendorTicket) -> models.DocumentDefinition:
        """Map vendor document to Glean format."""
        return models.DocumentDefinition(
            datasource=self.datasource_id,
            id=str(document.id),
            title=document.title,
            body=models.ContentDefinition(
                mimeType="text/plain",
                textContent=document.description,
            ),
            view_url=document.url,
            object_type="ticket",
            updated_at=int(document.updated_at.timestamp()),
            created_at=int(document.created_at.timestamp()),
            author=models.PersonDefinition(
                datasource_user_id=str(document.owner_id),
                datasource=self.datasource_id,
            ),
            permissions=models.DocumentPermissionsDefinition(
                allow_all_datasource_users_access=True,
            ),
            custom_properties=[
                models.CustomProperty(
                    name="status",
                    value=document.status,
                ),
                models.CustomProperty(
                    name="priority",
                    value=document.priority or "none",
                ),
            ],
        )
```

**Tips:**

- **Required fields**: datasource, id, title, view_url, permissions
- **Permissions patterns**:
  - `allow_all_datasource_users_access=True`: All synced users can see
  - `allowed_users`: Specific users can see
  - `allowed_groups`: Specific groups can see
  - Multiple patterns can be combined
- Use `custom_properties` for vendor-specific metadata
- Study `src/examples/example_mapper.py` for reference

---

## Step 5: Configure Object Types

### 5.1 Understand Object Types

Glean object types define:

- What types of documents you're indexing (tickets, articles, etc.)
- What custom properties each type has
- How documents are displayed in search results
- What facets are available for filtering

### 5.2 Create Object Type Definition

Edit `config/object_types.json`:

```json
{
  "objectTypes": [
    {
      "name": "ticket",
      "display_label": "Ticket",
      "doc_category": "KNOWLEDGE_HUB",
      "summarizable": true,
      "property_definitions": [
        {
          "name": "status",
          "display_label": "Status",
          "property_type": "TEXT",
          "ui_options": "SEARCH_RESULT"
        },
        {
          "name": "priority",
          "display_label": "Priority",
          "property_type": "TEXT",
          "ui_options": "SEARCH_RESULT"
        }
      ]
    }
  ]
}
```

**Property Types:**

- `TEXT`: String values
- `DATE`: Date/timestamp values
- `NUMBER`: Numeric values
- `BOOLEAN`: True/false values

**UI Options:**

- `SEARCH_RESULT`: Show in search results
- `FILTER`: Allow filtering by this property
- `SEARCH_RESULT,FILTER`: Both

**Document Categories:**

- `KNOWLEDGE_HUB`: Articles, docs, wikis
- `PEOPLE`: User profiles
- `STRUCTURED_DATA`: Tickets, tasks, records
- `ANNOUNCEMENTS`: News, updates
- `MESSAGES`: Chat, email

---

## Step 6: Configure Settings

### 6.1 Review Settings Class

The `Settings` class in `src/config.py` uses Pydantic settings management.

Add vendor-specific settings if needed:

```python
# In src/config.py

class Settings(BaseSettings):
    # ... existing fields ...

    # Add vendor-specific settings
    vendor_include_archived: bool = Field(
        default=False,
        description="Include archived items in sync"
    )

    vendor_custom_field: str = Field(
        default="default_value",
        description="Custom vendor configuration"
    )
```

### 6.2 Update .env

Add corresponding environment variables:

```bash
VENDOR_INCLUDE_ARCHIVED=false
VENDOR_CUSTOM_FIELD=my-value
```

---

## Step 7: Test

### 7.1 Test API Connection

```bash
uv run glean-connector test-connection
```

This verifies:
- Vendor API credentials are valid
- API endpoint is reachable
- Authentication works

### 7.2 Run Dry-Run

```bash
uv run glean-connector sync --dry-run
```

This will:
- Fetch all data from vendor API
- Transform data to Glean format
- Show what would be synced (without actually syncing)
- Display statistics and any errors

**Check for:**
- All expected users/groups/documents are found
- Data transformations look correct
- No Python exceptions or errors

### 7.3 Run Dry-Run with JSON Output

```bash
uv run glean-connector sync --dry-run --output-json > sync_preview.json
```

Review the JSON to verify data structure.

### 7.4 View Current Configuration

```bash
uv run glean-connector show-config
```

Verify all settings are correct before syncing.

---

## Step 8: Deploy

### 8.1 First Sync

Once dry-run looks good, run the actual sync:

```bash
uv run glean-connector sync
```

**What happens:**

1. Datasource is created/updated in Glean
2. Users are synced
3. Groups are synced
4. Memberships are synced
5. Documents are indexed in batches

**Monitor for:**

- API rate limits (adjust `VENDOR_PAGE_SIZE` if needed)
- Memory usage (adjust `SYNC_BATCH_SIZE` if needed)
- Errors or warnings in logs

### 8.2 Verify in Glean

1. Log into your Glean instance
2. Go to Admin → Data Sources
3. Find your datasource
4. Check sync status and document count
5. Search for documents to verify they're indexed

### 8.3 Schedule Regular Syncs

For production, schedule the connector to run periodically:

**Using cron (Linux/Mac):**

```bash
# Run sync every 6 hours
0 */6 * * * cd /path/to/connector && uv run glean-connector sync >> sync.log 2>&1
```

**Using systemd timer (Linux):**

Create `/etc/systemd/system/glean-connector.service`:

```ini
[Unit]
Description=Glean Custom Connector Sync

[Service]
Type=oneshot
WorkingDirectory=/path/to/connector
ExecStart=/usr/local/bin/uv run glean-connector sync
User=youruser
```

Create `/etc/systemd/system/glean-connector.timer`:

```ini
[Unit]
Description=Run Glean Connector every 6 hours

[Timer]
OnBootSec=10min
OnUnitActiveSec=6h

[Install]
WantedBy=timers.target
```

Enable:

```bash
sudo systemctl enable glean-connector.timer
sudo systemctl start glean-connector.timer
```

---

## Troubleshooting

### Connection Errors

**Problem:** `test-connection` fails

**Solutions:**

- Verify `VENDOR_BASE_URL` is correct
- Check `VENDOR_API_KEY` is valid and not expired
- Ensure network can reach vendor API (firewall/proxy)
- Check API endpoint in vendor documentation

### Authentication Errors

**Problem:** 401 Unauthorized

**Solutions:**

- Regenerate API key in vendor system
- Check if API key has required permissions
- Verify authentication header format in `client.py`

### Pagination Issues

**Problem:** Not all data is fetched

**Solutions:**

- Review vendor API pagination docs (offset vs cursor)
- Check if `page_size` exceeds API limits
- Add logging to see pagination behavior
- Verify loop termination condition in `fetch_*` methods

### Rate Limiting

**Problem:** 429 Too Many Requests

**Solutions:**

- Reduce `VENDOR_PAGE_SIZE`
- Add rate limiting in client.py:

```python
import asyncio

async def fetch_users(self):
    async for user in self._paginate("/users"):
        yield user
        await asyncio.sleep(0.1)  # 100ms delay
```

### Permission Errors

**Problem:** Documents not visible in Glean search

**Solutions:**

- Verify user email in Glean matches vendor email
- Check permission mapping in `map_document_to_glean()`
- Ensure users are synced before documents
- Review Glean permissions documentation

### Memory Issues

**Problem:** Connector runs out of memory

**Solutions:**

- Reduce `SYNC_BATCH_SIZE` in `.env`
- Use generators/AsyncIterator (already implemented)
- Process documents in smaller batches
- Monitor memory usage during sync

### Glean API Errors

**Problem:** Glean API returns errors during sync

**Solutions:**

- Verify `GLEAN_INDEXING_API_KEY` is valid
- Check `GLEAN_INSTANCE_NAME` is correct
- Ensure datasource ID doesn't conflict with existing ones
- Review Glean API response for specific error details

### Data Validation Errors

**Problem:** Pydantic validation errors

**Solutions:**

- Review actual API responses vs your models
- Make optional fields properly optional (`| None`)
- Add default values where appropriate
- Use `Field(default_factory=list)` for empty lists

### Getting Help

If you're stuck:

1. Check logs for detailed error messages
2. Review example implementation in `src/examples/`
3. Consult Glean API documentation
4. Review vendor API documentation
5. File an issue in the template repository

---

## Next Steps

Once your connector is working:

- Set up monitoring and alerting for sync failures
- Create dashboards to track sync metrics
- Document vendor-specific quirks for your team
- Consider adding incremental sync support
- Optimize performance for large datasets
