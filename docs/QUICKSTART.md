# Quick Start: Custom Glean Connector

Get from zero to first sync in under 30 minutes.

## Prerequisites

- Python 3.13+
- UV package manager (`pip install uv`)
- Glean Indexing API key
- Vendor API credentials

---

## Step 1: Setup (5 minutes)

```bash
# Clone and install
git clone <your-repo>
cd custom-connector-template
uv sync

# Configure environment
cp .env.example .env
nano .env  # Edit with your credentials
```

**Minimum .env configuration:**

```bash
VENDOR_BASE_URL=https://api.yourvendor.com
VENDOR_API_KEY=your-vendor-key
GLEAN_INSTANCE_NAME=yourcompany
GLEAN_INDEXING_API_KEY=your-glean-key
GLEAN_DATASOURCE_ID=my-vendor
```

---

## Step 2: Define Models (5 minutes)

Edit `src/vendor/models.py`:

```python
from pydantic import BaseModel, EmailStr

class VendorUser(BaseModel):
    id: int
    email: EmailStr
    name: str

class VendorGroup(BaseModel):
    id: int
    name: str

class VendorDocument(BaseModel):
    id: str
    title: str
    content: str
    url: str
    author_id: int
```

**Tip**: Match your vendor's API response structure.

---

## Step 3: Implement Client (10 minutes)

Edit `src/vendor/client.py`:

```python
import httpx
from collections.abc import AsyncIterator
from ..core.vendor_client_base import VendorClientBase
from .models import VendorUser, VendorGroup, VendorDocument

class VendorClient(VendorClientBase):
    def __init__(self, settings):
        super().__init__(settings)
        self.client = httpx.AsyncClient(
            base_url=str(settings.vendor_base_url),
            headers={"Authorization": f"Bearer {settings.vendor_api_key}"}
        )

    async def test_connection(self) -> bool:
        try:
            response = await self.client.get("/health")
            return response.status_code == 200
        except:
            return False

    async def fetch_users(self) -> AsyncIterator[VendorUser]:
        response = await self.client.get("/users")
        for user in response.json()["users"]:
            yield VendorUser(**user)

    async def fetch_groups(self) -> AsyncIterator[VendorGroup]:
        response = await self.client.get("/groups")
        for group in response.json()["groups"]:
            yield VendorGroup(**group)

    async def fetch_documents(self, document_type=None) -> AsyncIterator[VendorDocument]:
        response = await self.client.get("/documents")
        for doc in response.json()["documents"]:
            yield VendorDocument(**doc)
```

**Note**: This is a simplified version without pagination. Add pagination for production use.

---

## Step 4: Implement Mapper (10 minutes)

Edit `src/vendor/mapper.py`:

```python
from glean.api_client import models
from ..core.mapper_base import MapperBase
from .models import VendorUser, VendorGroup, VendorDocument

class VendorMapper(MapperBase):
    def map_user_to_glean(self, user: VendorUser):
        return models.DatasourceUserDefinition(
            email=user.email,
            user_id=str(user.id),
            datasource=self.datasource_id,
            name=user.name
        )

    def map_group_to_glean(self, group: VendorGroup):
        return models.DatasourceGroupDefinition(
            name=f"group_{group.id}",
            datasource=self.datasource_id
        )

    def map_group_memberships(self, users, groups):
        # TODO: Implement if your vendor has group memberships
        return []

    def map_document_to_glean(self, document: VendorDocument):
        return models.DocumentDefinition(
            datasource=self.datasource_id,
            id=str(document.id),
            title=document.title,
            body=models.ContentDefinition(
                mimeType="text/plain",
                textContent=document.content
            ),
            view_url=document.url,
            author=models.PersonDefinition(
                datasource_user_id=str(document.author_id),
                datasource=self.datasource_id
            ),
            permissions=models.DocumentPermissionsDefinition(
                allow_all_datasource_users_access=True
            )
        )
```

---

## Step 5: Test & Sync (5 minutes)

```bash
# Test connection
uv run glean-connector test-connection

# Preview sync (no upload)
uv run glean-connector sync --dry-run

# Run actual sync
uv run glean-connector sync
```

**Expected output:**

```
Starting sync for datasource: my-vendor

Syncing Users
✓ Synced 10 users

Syncing Groups
✓ Synced 2 groups

Indexing Documents
[████████████████████] 100% 50 documents

✓ Sync completed successfully
```

---

## Verify in Glean

1. Log into your Glean instance
2. Go to **Admin** → **Data Sources**
3. Find your datasource (`my-vendor`)
4. Check sync status
5. Search for documents to verify indexing

---

## Next Steps

Now that you have a working connector:

### Production-Ready Improvements

1. **Add pagination** (see `src/examples/example_client.py`)
2. **Add error handling** (retry logic, rate limiting)
3. **Configure object types** (`config/object_types.json`)
4. **Implement group memberships** (if applicable)
5. **Add custom properties** (vendor-specific metadata)

### Schedule Regular Syncs

**Cron (Linux/Mac):**

```bash
# Every 6 hours
0 */6 * * * cd /path/to/connector && uv run glean-connector sync
```

**Systemd Timer (Linux):**

See [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md#step-8-deploy) for details.

### Advanced Features

- **Incremental sync**: Only sync changed documents
- **Permission mapping**: Fine-grained access control
- **Multiple document types**: Tickets, articles, conversations
- **Custom object types**: Vendor-specific document types

---

## Troubleshooting

### Connection Test Fails

```bash
# Check credentials
uv run glean-connector show-config

# Test vendor API manually
curl -H "Authorization: Bearer YOUR_KEY" https://api.vendor.com/health
```

### No Documents Synced

- Check if `fetch_documents()` is returning data
- Add logging: `self.logger.info(f"Fetched {doc.id}")`
- Run with `--dry-run --output-json` to see data

### Users Not Matched

Ensure user emails in vendor match Glean:

```python
# In map_user_to_glean()
email=user.email  # Must match user's Glean email exactly
```

---

## Full Documentation

- **[Implementation Guide](IMPLEMENTATION_GUIDE.md)**: Detailed step-by-step guide
- **[Architecture](ARCHITECTURE.md)**: Deep dive into design
- **[API Reference](API_REFERENCE.md)**: Complete API docs

---

## Example Repository

See `src/examples/` for a complete reference implementation:

- `example_models.py`: Pydantic models
- `example_client.py`: Full client with pagination
- `example_mapper.py`: Complete mapper with all features

Copy these patterns to `src/vendor/` and customize for your vendor.

---

## Common Patterns

### Pagination (Offset-Based)

```python
async def fetch_users(self) -> AsyncIterator[VendorUser]:
    offset = 0
    page_size = 100

    while True:
        response = await self.client.get(
            "/users",
            params={"limit": page_size, "offset": offset}
        )
        data = response.json()

        for user in data["users"]:
            yield VendorUser(**user)

        if len(data["users"]) < page_size:
            break

        offset += page_size
```

### Pagination (Cursor-Based)

```python
async def fetch_users(self) -> AsyncIterator[VendorUser]:
    cursor = None

    while True:
        params = {"limit": 100}
        if cursor:
            params["cursor"] = cursor

        response = await self.client.get("/users", params=params)
        data = response.json()

        for user in data["users"]:
            yield VendorUser(**user)

        cursor = data.get("next_cursor")
        if not cursor:
            break
```

### Rate Limiting

```python
import asyncio

async def fetch_users(self) -> AsyncIterator[VendorUser]:
    async for user in self._paginate("/users"):
        yield user
        await asyncio.sleep(0.1)  # 100ms delay
```

### Permission: Owner Only

```python
permissions=models.DocumentPermissionsDefinition(
    allowed_users=[
        models.UserReferenceDefinition(
            datasource_user_id=str(doc.owner_id),
            datasource=self.datasource_id
        )
    ]
)
```

### Permission: Team Members

```python
permissions=models.DocumentPermissionsDefinition(
    allowed_groups=[
        models.GroupReferenceDefinition(
            datasource_group_id=f"team_{doc.team_id}",
            datasource=self.datasource_id
        )
    ]
)
```

---

## Quick Reference

### CLI Commands

```bash
# Test connection
uv run glean-connector test-connection

# Show configuration
uv run glean-connector show-config

# Dry-run sync
uv run glean-connector sync --dry-run

# Run sync
uv run glean-connector sync

# Output JSON
uv run glean-connector sync --dry-run --output-json
```

### File Structure

```
src/
├── core/              # Framework (don't modify)
├── examples/          # Reference implementation
└── vendor/            # Your implementation
    ├── models.py      # Pydantic models
    ├── client.py      # API client
    └── mapper.py      # Data mapper
```

### Required Fields

**User:**
- `email` (must match Glean)
- `user_id`
- `datasource`

**Group:**
- `name`
- `datasource`

**Document:**
- `datasource`
- `id`
- `title`
- `view_url`
- `permissions`

---

## Getting Help

1. Check [Implementation Guide](IMPLEMENTATION_GUIDE.md#troubleshooting)
2. Review [example implementation](../src/examples/)
3. Check Glean API docs: https://developers.glean.com
4. File an issue in the template repository

---

**Ready to build? Let's go!** 🚀
