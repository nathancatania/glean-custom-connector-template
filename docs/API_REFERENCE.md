# API Reference: Custom Glean Connector Template

Complete API documentation for the custom Glean connector template.

## Table of Contents

1. [VendorClientBase](#vendorclientbase)
2. [MapperBase](#mapperbase)
3. [GleanClient](#gleanclient)
4. [Settings](#settings)
5. [CLI Commands](#cli-commands)
6. [Glean Data Models](#glean-data-models)

---

## VendorClientBase

**Module**: `src.core.vendor_client_base`

**Purpose**: Abstract base class for vendor API clients. All vendor-specific clients must extend this class.

### Constructor

```python
def __init__(self, settings: Settings):
    """Initialize the vendor client.

    Args:
        settings: Application settings containing vendor API configuration

    Attributes:
        settings: Stored settings instance
        logger: Pre-configured logger for this client
    """
```

### Abstract Methods

These methods **must** be implemented by your vendor client.

#### test_connection

```python
@abstractmethod
async def test_connection(self) -> bool:
    """Test connection to vendor API.

    Returns:
        bool: True if connection successful, False otherwise

    Example:
        async def test_connection(self) -> bool:
            try:
                response = await self.client.get("/health")
                return response.status_code == 200
            except Exception as e:
                self.logger.error(f"Connection failed: {e}")
                return False
    """
```

#### fetch_users

```python
@abstractmethod
async def fetch_users(self) -> AsyncIterator[Any]:
    """Fetch all users from vendor API with pagination.

    Yields:
        User objects (your vendor's user model)

    Example:
        async def fetch_users(self) -> AsyncIterator[VendorUser]:
            offset = 0
            while True:
                response = await self.client.get(
                    "/users",
                    params={"limit": 100, "offset": offset}
                )
                data = response.json()

                for user_data in data["users"]:
                    yield VendorUser(**user_data)

                if len(data["users"]) < 100:
                    break
                offset += 100
    """
```

#### fetch_groups

```python
@abstractmethod
async def fetch_groups(self) -> AsyncIterator[Any]:
    """Fetch all groups/teams from vendor API with pagination.

    Yields:
        Group objects (your vendor's group model)

    Example:
        async def fetch_groups(self) -> AsyncIterator[VendorGroup]:
            offset = 0
            while True:
                response = await self.client.get(
                    "/groups",
                    params={"limit": 100, "offset": offset}
                )
                data = response.json()

                for group_data in data["groups"]:
                    yield VendorGroup(**group_data)

                if len(data["groups"]) < 100:
                    break
                offset += 100
    """
```

#### fetch_documents

```python
@abstractmethod
async def fetch_documents(
    self,
    document_type: str | None = None
) -> AsyncIterator[Any]:
    """Fetch documents from vendor API with pagination.

    Args:
        document_type: Optional filter for document type
                      (e.g., "ticket", "article", "all")

    Yields:
        Document objects (your vendor's document model)

    Example:
        async def fetch_documents(
            self,
            document_type: str | None = None
        ) -> AsyncIterator[VendorDocument]:
            offset = 0
            while True:
                params = {"limit": 100, "offset": offset}
                if document_type and document_type != "all":
                    params["type"] = document_type

                response = await self.client.get("/documents", params=params)
                data = response.json()

                for doc_data in data["documents"]:
                    yield VendorDocument(**doc_data)

                if len(data["documents"]) < 100:
                    break
                offset += 100
    """
```

### Convenience Methods

These methods are provided by the base class.

#### fetch_all_users

```python
async def fetch_all_users(self) -> list[Any]:
    """Fetch all users as a list (convenience wrapper).

    Returns:
        List of all users

    Note:
        This loads all users into memory. For large datasets,
        prefer using fetch_users() directly.
    """
```

#### fetch_all_groups

```python
async def fetch_all_groups(self) -> list[Any]:
    """Fetch all groups as a list (convenience wrapper).

    Returns:
        List of all groups

    Note:
        This loads all groups into memory.
    """
```

#### fetch_all_documents

```python
async def fetch_all_documents(self, document_type: str | None = None) -> list[Any]:
    """Fetch all documents as a list (convenience wrapper).

    Args:
        document_type: Optional filter for document type

    Returns:
        List of all documents

    Note:
        This loads all documents into memory. For large datasets,
        prefer using fetch_documents() directly.
    """
```

---

## MapperBase

**Module**: `src.core.mapper_base`

**Purpose**: Abstract base class for data mappers. Transforms vendor data to Glean format.

### Constructor

```python
def __init__(self, datasource_id: str, settings: Settings | None = None):
    """Initialize the mapper.

    Args:
        datasource_id: Glean datasource identifier
        settings: Optional application settings

    Attributes:
        datasource_id: Stored datasource ID
        settings: Stored settings instance
    """
```

### Abstract Methods

These methods **must** be implemented by your mapper.

#### map_user_to_glean

```python
@abstractmethod
def map_user_to_glean(self, user: Any) -> models.DatasourceUserDefinition:
    """Map vendor user to Glean format.

    Args:
        user: Vendor user object

    Returns:
        DatasourceUserDefinition: Glean user definition

    Required fields:
        - email: User's email (for identity matching)
        - user_id: Unique user ID from vendor
        - datasource: Use self.datasource_id

    Optional fields:
        - name: User's display name
        - profile_url: Link to user profile
        - photo_url: User avatar URL

    Example:
        def map_user_to_glean(
            self, user: VendorUser
        ) -> models.DatasourceUserDefinition:
            return models.DatasourceUserDefinition(
                email=user.email,
                user_id=str(user.id),
                datasource=self.datasource_id,
                name=user.display_name,
                profile_url=f"{self.vendor_url}/users/{user.id}",
                photo_url=user.avatar_url,
            )
    """
```

#### map_group_to_glean

```python
@abstractmethod
def map_group_to_glean(self, group: Any) -> models.DatasourceGroupDefinition:
    """Map vendor group to Glean format.

    Args:
        group: Vendor group object

    Returns:
        DatasourceGroupDefinition: Glean group definition

    Required fields:
        - name: Unique group identifier
        - datasource: Use self.datasource_id

    Optional fields:
        - group_id: Group ID from vendor (defaults to name)

    Example:
        def map_group_to_glean(
            self, group: VendorGroup
        ) -> models.DatasourceGroupDefinition:
            return models.DatasourceGroupDefinition(
                name=f"team_{group.id}",
                datasource=self.datasource_id,
                group_id=str(group.id),
            )
    """
```

#### map_group_memberships

```python
@abstractmethod
def map_group_memberships(
    self,
    users: list[Any],
    groups: list[Any]
) -> list[models.DatasourceMembershipDefinition]:
    """Map user-group relationships to Glean format.

    Args:
        users: List of vendor user objects
        groups: List of vendor group objects

    Returns:
        List of membership definitions

    Example:
        def map_group_memberships(
            self,
            users: list[VendorUser],
            groups: list[VendorGroup]
        ) -> list[models.DatasourceMembershipDefinition]:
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
    """
```

#### map_document_to_glean

```python
@abstractmethod
def map_document_to_glean(self, document: Any) -> models.DocumentDefinition:
    """Map vendor document to Glean format.

    Args:
        document: Vendor document object

    Returns:
        DocumentDefinition: Glean document definition

    Required fields:
        - datasource: Use self.datasource_id
        - id: Unique document ID
        - title: Document title
        - view_url: URL to view in vendor system
        - permissions: Who can see this in search

    Optional fields:
        - object_type: Document type (must match object_types.json)
        - body: Document content
        - author: Document author
        - created_at: Creation timestamp (Unix epoch)
        - updated_at: Last update timestamp (Unix epoch)
        - custom_properties: Vendor-specific metadata

    Example:
        def map_document_to_glean(
            self, document: VendorDocument
        ) -> models.DocumentDefinition:
            return models.DocumentDefinition(
                datasource=self.datasource_id,
                id=str(document.id),
                title=document.title,
                body=models.ContentDefinition(
                    mimeType="text/plain",
                    textContent=document.content,
                ),
                view_url=document.url,
                object_type="document",
                updated_at=int(document.updated_at.timestamp()),
                author=models.PersonDefinition(
                    datasource_user_id=str(document.author_id),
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
                ],
            )
    """
```

---

## GleanClient

**Module**: `src.core.glean_client`

**Purpose**: Handles all interactions with the Glean Indexing API.

### Constructor

```python
def __init__(self, settings: Settings):
    """Initialize Glean client.

    Args:
        settings: Application settings with Glean configuration
    """
```

### Methods

#### ensure_datasource

```python
async def ensure_datasource(self) -> None:
    """Create or update datasource in Glean.

    Creates the datasource if it doesn't exist, or updates it if it does.
    Includes object type definitions from config/object_types.json.

    Raises:
        Exception: If datasource creation/update fails
    """
```

#### sync_users

```python
async def sync_users(
    self,
    users: list[models.DatasourceUserDefinition],
    dry_run: bool = False
) -> None:
    """Upload users to Glean.

    Args:
        users: List of Glean user definitions
        dry_run: If True, don't actually upload (default: False)

    Note:
        Uses bulk upload API for efficiency.
    """
```

#### sync_groups

```python
async def sync_groups(
    self,
    groups: list[models.DatasourceGroupDefinition],
    dry_run: bool = False
) -> None:
    """Upload groups to Glean.

    Args:
        groups: List of Glean group definitions
        dry_run: If True, don't actually upload (default: False)
    """
```

#### sync_memberships

```python
async def sync_memberships(
    self,
    memberships: list[models.DatasourceMembershipDefinition],
    dry_run: bool = False
) -> None:
    """Upload group memberships to Glean.

    Args:
        memberships: List of membership definitions
        dry_run: If True, don't actually upload (default: False)
    """
```

#### index_documents

```python
async def index_documents(
    self,
    documents: list[models.DocumentDefinition],
    is_first_page: bool = False,
    is_last_page: bool = False,
    dry_run: bool = False
) -> None:
    """Upload documents to Glean.

    Args:
        documents: List of document definitions
        is_first_page: True if this is the first batch
        is_last_page: True if this is the last batch
        dry_run: If True, don't actually upload (default: False)

    Note:
        - Use is_first_page=True for the first batch
        - Use is_last_page=True for the final batch
        - These flags help Glean manage document deletion
    """
```

---

## Settings

**Module**: `src.config`

**Purpose**: Application configuration using Pydantic settings.

### Environment Variables

#### Vendor Configuration

```python
# Vendor API base URL (required)
VENDOR_BASE_URL: HttpUrl

# Vendor API key or token (optional, depends on auth method)
VENDOR_API_KEY: str | None = None

# Page size for vendor API pagination
VENDOR_PAGE_SIZE: int = 100

# Document types to sync (list, comma-separated in .env)
SYNC_DOCUMENT_TYPES: list[str] = ["all"]
```

**Example .env:**

```bash
VENDOR_BASE_URL=https://api.myvendor.com
VENDOR_API_KEY=sk-abc123
VENDOR_PAGE_SIZE=50
SYNC_DOCUMENT_TYPES=tickets,articles
```

#### Glean Configuration

```python
# Glean instance name (required)
# For https://mycompany-be.glean.com, use "mycompany"
GLEAN_INSTANCE_NAME: str

# Glean Indexing API key (required)
GLEAN_INDEXING_API_KEY: str

# Datasource ID (unique identifier for this connector)
GLEAN_DATASOURCE_ID: str = "custom-vendor"

# Display name shown in Glean UI
GLEAN_DATASOURCE_DISPLAY_NAME: str = "Custom Vendor"
```

**Example .env:**

```bash
GLEAN_INSTANCE_NAME=acmecorp
GLEAN_INDEXING_API_KEY=sk-glean-xyz789
GLEAN_DATASOURCE_ID=zendesk
GLEAN_DATASOURCE_DISPLAY_NAME=Zendesk Support
```

#### Sync Configuration

```python
# Batch size for document uploads to Glean
SYNC_BATCH_SIZE: int = 50

# Default permissions for documents
DEFAULT_PERMISSIONS: str = "datasource-users"

# Verify SSL certificates
VERIFY_SSL: bool = True
```

**Example .env:**

```bash
SYNC_BATCH_SIZE=100
DEFAULT_PERMISSIONS=all-users
VERIFY_SSL=true
```

### Using Settings

```python
from src.config import get_settings

# Get settings (cached via lru_cache)
settings = get_settings()

# Access settings
print(settings.vendor_base_url)
print(settings.glean_instance_name)
```

### Adding Custom Settings

To add vendor-specific settings:

1. **Edit `src/config.py`:**

```python
class Settings(BaseSettings):
    # ... existing fields ...

    # Add your custom field
    vendor_custom_option: bool = Field(
        default=True,
        description="Custom vendor option"
    )
```

2. **Add to `.env`:**

```bash
VENDOR_CUSTOM_OPTION=false
```

3. **Use in your code:**

```python
if self.settings.vendor_custom_option:
    # Do something
```

---

## CLI Commands

**Module**: `src.cli`

**Command**: `glean-connector`

### Global Options

```bash
--env-file PATH    # Load environment from file (default: .env)
--help             # Show help message
```

### test-connection

Test connection to vendor API.

```bash
uv run glean-connector test-connection

# With custom env file
uv run glean-connector --env-file .env.prod test-connection
```

**Output:**

```
✓ Connection successful
```

or

```
✗ Connection failed: [error message]
```

### show-config

Display current configuration.

```bash
uv run glean-connector show-config
```

**Output:**

```
Configuration
┏━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Setting                  ┃ Value                      ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Vendor Base URL          │ https://api.vendor.com     │
│ Vendor Page Size         │ 100                        │
│ Glean Instance           │ mycompany                  │
│ Datasource ID            │ my-vendor                  │
│ Datasource Display Name  │ My Vendor                  │
│ Sync Batch Size          │ 50                         │
└──────────────────────────┴────────────────────────────┘
```

### sync

Run full sync from vendor to Glean.

```bash
# Run sync
uv run glean-connector sync

# Dry-run (fetch and transform, but don't upload)
uv run glean-connector sync --dry-run

# Output JSON instead of pretty tables
uv run glean-connector sync --dry-run --output-json

# Save JSON to file
uv run glean-connector sync --dry-run --output-json > sync_result.json
```

**Options:**

- `--dry-run`: Preview sync without uploading to Glean
- `--output-json`: Output results as JSON

**Output (normal):**

```
Starting sync for datasource: my-vendor

Syncing Users
✓ Synced 150 users

Syncing Groups
✓ Synced 25 groups

Syncing Memberships
✓ Synced 300 memberships

Indexing Documents
[████████████████████] 100% 1,234 documents

✓ Sync completed successfully
```

**Output (dry-run with JSON):**

```json
{
  "datasource_id": "my-vendor",
  "users": 150,
  "groups": 25,
  "memberships": 300,
  "documents": 1234,
  "dry_run": true
}
```

### init-env

Generate a `.env` template file.

```bash
uv run glean-connector init-env
```

Creates `.env.example` with all available configuration options.

---

## Glean Data Models

Key Glean SDK models used in the connector.

### DatasourceUserDefinition

**Purpose**: Represents a user in the datasource.

```python
from glean.api_client import models

user = models.DatasourceUserDefinition(
    email="alice@company.com",          # REQUIRED: User's email
    user_id="123",                       # REQUIRED: Vendor user ID
    datasource="my-vendor",              # REQUIRED: Datasource ID
    name="Alice Smith",                  # OPTIONAL: Display name
    profile_url="https://vendor.com/users/123",  # OPTIONAL
    photo_url="https://vendor.com/avatars/123.jpg"  # OPTIONAL
)
```

### DatasourceGroupDefinition

**Purpose**: Represents a group/team in the datasource.

```python
group = models.DatasourceGroupDefinition(
    name="engineering",                  # REQUIRED: Unique group name
    datasource="my-vendor",              # REQUIRED: Datasource ID
    group_id="456"                       # OPTIONAL: Vendor group ID
)
```

### DatasourceMembershipDefinition

**Purpose**: Represents a user's membership in a group.

```python
membership = models.DatasourceMembershipDefinition(
    user_id="123",                       # REQUIRED: Vendor user ID
    group_id="engineering",              # REQUIRED: Group name
    datasource="my-vendor"               # REQUIRED: Datasource ID
)
```

### DocumentDefinition

**Purpose**: Represents a document to be indexed.

```python
document = models.DocumentDefinition(
    datasource="my-vendor",              # REQUIRED
    id="doc-789",                        # REQUIRED: Unique document ID
    title="My Document",                 # REQUIRED
    view_url="https://vendor.com/docs/789",  # REQUIRED

    # Optional fields
    object_type="article",               # Must match object_types.json
    body=models.ContentDefinition(
        mimeType="text/html",
        textContent="<p>Document content</p>"
    ),
    author=models.PersonDefinition(
        datasource_user_id="123",
        datasource="my-vendor"
    ),
    created_at=1640000000,               # Unix timestamp
    updated_at=1640000000,               # Unix timestamp

    # Permissions
    permissions=models.DocumentPermissionsDefinition(
        allow_all_datasource_users_access=True
    ),

    # Custom properties
    custom_properties=[
        models.CustomProperty(
            name="status",
            value="published"
        )
    ]
)
```

### ContentDefinition

**Purpose**: Document body/content.

```python
# Plain text
body = models.ContentDefinition(
    mimeType="text/plain",
    textContent="Plain text content"
)

# HTML
body = models.ContentDefinition(
    mimeType="text/html",
    textContent="<h1>HTML content</h1>"
)

# Markdown
body = models.ContentDefinition(
    mimeType="text/markdown",
    textContent="# Markdown content"
)
```

### DocumentPermissionsDefinition

**Purpose**: Controls who can see the document in search.

```python
# All datasource users
permissions = models.DocumentPermissionsDefinition(
    allow_all_datasource_users_access=True
)

# Specific users
permissions = models.DocumentPermissionsDefinition(
    allowed_users=[
        models.UserReferenceDefinition(
            datasource_user_id="123",
            datasource="my-vendor"
        )
    ]
)

# Specific groups
permissions = models.DocumentPermissionsDefinition(
    allowed_groups=[
        models.GroupReferenceDefinition(
            datasource_group_id="engineering",
            datasource="my-vendor"
        )
    ]
)

# Combined
permissions = models.DocumentPermissionsDefinition(
    allowed_users=[...],
    allowed_groups=[...]
)

# All Glean users (not just datasource users)
permissions = models.DocumentPermissionsDefinition(
    allow_anonymous_access=True
)
```

### PersonDefinition

**Purpose**: Reference to a person (for author, owner, etc.).

```python
person = models.PersonDefinition(
    datasource_user_id="123",            # User ID from datasource
    datasource="my-vendor"               # Datasource ID
)

# Or reference by email
person = models.PersonDefinition(
    email="alice@company.com"
)
```

### CustomProperty

**Purpose**: Vendor-specific metadata.

```python
# Text property
prop = models.CustomProperty(
    name="status",
    value="published"
)

# Must match property_definitions in object_types.json
```

---

## Error Responses

### VendorClientBase Errors

```python
# Connection failure
ConnectionError: "Failed to connect to vendor API"

# Authentication failure
AuthenticationError: "Invalid API credentials"

# Rate limit
RateLimitError: "API rate limit exceeded"
```

### MapperBase Errors

```python
# Invalid data
ValidationError: "Invalid user data: email is required"
```

### GleanClient Errors

```python
# Invalid datasource
GleanError: "Datasource not found: my-vendor"

# Permission denied
GleanError: "Invalid API key"

# Invalid document
GleanError: "Document missing required field: title"
```

---

## Type Hints

The template uses Python type hints throughout:

```python
from typing import Any
from collections.abc import AsyncIterator
from glean.api_client import models

async def fetch_users(self) -> AsyncIterator[VendorUser]:
    """Return type is AsyncIterator of VendorUser."""
    ...

def map_user_to_glean(
    self, user: VendorUser
) -> models.DatasourceUserDefinition:
    """Takes VendorUser, returns DatasourceUserDefinition."""
    ...
```

Use a type checker (mypy, pyright) to validate types:

```bash
uv run mypy src/
```

---

## Logging

The template uses Python's standard logging:

```python
import logging

# In VendorClientBase
self.logger = logging.getLogger(__name__)

# Usage
self.logger.info("Fetching users...")
self.logger.warning("Rate limit approaching")
self.logger.error(f"API error: {error}")
self.logger.exception("Unexpected error")  # Includes stack trace
```

**Log Levels:**

- `DEBUG`: Detailed diagnostic info
- `INFO`: General informational messages
- `WARNING`: Something unexpected but recoverable
- `ERROR`: Error occurred but execution continues
- `CRITICAL`: Critical error, execution may stop

**Configure log level:**

```bash
export LOG_LEVEL=DEBUG
uv run glean-connector sync
```

---

## Complete Example

Minimal working connector:

```python
# src/vendor/models.py
from pydantic import BaseModel, EmailStr

class VendorUser(BaseModel):
    id: int
    email: EmailStr
    name: str

# src/vendor/client.py
from ..core.vendor_client_base import VendorClientBase
from .models import VendorUser

class VendorClient(VendorClientBase):
    async def test_connection(self) -> bool:
        return True

    async def fetch_users(self):
        yield VendorUser(id=1, email="test@example.com", name="Test")

    async def fetch_groups(self):
        if False: yield

    async def fetch_documents(self, document_type=None):
        if False: yield

# src/vendor/mapper.py
from glean.api_client import models
from ..core.mapper_base import MapperBase
from .models import VendorUser

class VendorMapper(MapperBase):
    def map_user_to_glean(self, user: VendorUser):
        return models.DatasourceUserDefinition(
            email=user.email,
            user_id=str(user.id),
            datasource=self.datasource_id,
            name=user.name
        )

    def map_group_to_glean(self, group):
        return models.DatasourceGroupDefinition(
            name="default",
            datasource=self.datasource_id
        )

    def map_group_memberships(self, users, groups):
        return []

    def map_document_to_glean(self, document):
        return models.DocumentDefinition(
            datasource=self.datasource_id,
            id="doc-1",
            title="Test",
            view_url="https://example.com"
        )
```

This minimal implementation satisfies all abstract methods and can be tested.
