# Architecture: Custom Glean Connector Template

This document provides a deep dive into the architecture of the custom Glean connector template.

## Table of Contents

1. [Overview](#overview)
2. [Core Framework](#core-framework)
3. [Data Flow](#data-flow)
4. [Authentication](#authentication)
5. [Pagination](#pagination)
6. [Rate Limiting](#rate-limiting)
7. [Error Handling](#error-handling)
8. [Permission Mapping](#permission-mapping)
9. [Testing Strategy](#testing-strategy)

---

## Overview

### Design Philosophy

The connector template follows these core principles:

1. **Separation of Concerns**: Vendor-specific logic is isolated from the Glean integration
2. **Abstraction**: Core framework provides base classes that define contracts
3. **Extensibility**: Easy to add new features without modifying core code
4. **Type Safety**: Pydantic models ensure data validation at runtime
5. **Async-First**: All I/O operations use async/await for performance
6. **DRY**: Reusable components minimize code duplication

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         CLI Layer                            │
│                       (src/cli.py)                           │
│  Commands: test-connection, sync, show-config, etc.         │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Orchestration Layer                       │
│                      (src/sync.py)                           │
│  VendorGleanSync: Coordinates vendor → Glean sync           │
└─────────────────────────────────────────────────────────────┘
                              │
                ┌─────────────┼─────────────┐
                ▼             ▼             ▼
    ┌──────────────┐  ┌─────────────┐  ┌──────────────┐
    │ VendorClient │  │   Mapper    │  │ GleanClient  │
    │ (user impl)  │  │ (user impl) │  │   (core)     │
    └──────────────┘  └─────────────┘  └──────────────┘
           │                 │                 │
           ▼                 ▼                 ▼
    ┌──────────────┐  ┌─────────────┐  ┌──────────────┐
    │  Vendor API  │  │Transform    │  │  Glean API   │
    └──────────────┘  └─────────────┘  └──────────────┘
```

### Directory Structure

```
src/
├── core/                       # Core framework (DO NOT MODIFY)
│   ├── vendor_client_base.py   # Abstract vendor client
│   ├── mapper_base.py          # Abstract data mapper
│   └── glean_client.py         # Glean API client
│
├── examples/                   # Reference implementation
│   ├── example_models.py       # Example Pydantic models
│   ├── example_client.py       # Example vendor client
│   └── example_mapper.py       # Example data mapper
│
├── vendor/                     # User implementation (MODIFY THIS)
│   ├── models.py               # Vendor-specific models
│   ├── client.py               # Vendor API client
│   └── mapper.py               # Data transformation logic
│
├── config.py                   # Settings management
├── sync.py                     # Sync orchestration
└── cli.py                      # Command-line interface
```

---

## Core Framework

### VendorClientBase

**Purpose**: Abstract base class defining the contract for vendor API clients.

**Location**: `src/core/vendor_client_base.py`

**Abstract Methods**:

```python
@abstractmethod
async def test_connection(self) -> bool:
    """Test connection to vendor API."""
    pass

@abstractmethod
async def fetch_users(self) -> AsyncIterator[Any]:
    """Fetch all users with pagination."""
    pass

@abstractmethod
async def fetch_groups(self) -> AsyncIterator[Any]:
    """Fetch all groups with pagination."""
    pass

@abstractmethod
async def fetch_documents(self, document_type: str | None = None) -> AsyncIterator[Any]:
    """Fetch documents with pagination."""
    pass
```

**Convenience Methods**:

```python
async def fetch_all_users(self) -> list[Any]:
    """Fetch all users as a list (convenience wrapper)."""
    return [user async for user in self.fetch_users()]
```

**Design Decisions**:

- Uses `AsyncIterator` for memory efficiency (streaming vs loading all into memory)
- Takes `Settings` in constructor for configuration
- Provides both streaming and list-based APIs
- Logger is pre-configured and available as `self.logger`

### MapperBase

**Purpose**: Abstract base class defining the contract for data mappers.

**Location**: `src/core/mapper_base.py`

**Abstract Methods**:

```python
@abstractmethod
def map_user_to_glean(self, user: Any) -> models.DatasourceUserDefinition:
    """Transform vendor user to Glean format."""
    pass

@abstractmethod
def map_group_to_glean(self, group: Any) -> models.DatasourceGroupDefinition:
    """Transform vendor group to Glean format."""
    pass

@abstractmethod
def map_group_memberships(
    self, users: list[Any], groups: list[Any]
) -> list[models.DatasourceMembershipDefinition]:
    """Extract user-group relationships."""
    pass

@abstractmethod
def map_document_to_glean(self, document: Any) -> models.DocumentDefinition:
    """Transform vendor document to Glean format."""
    pass
```

**Design Decisions**:

- Methods take `Any` to support different vendor models
- Returns Glean SDK models for type safety
- Stateless transformations (pure functions)
- Access to `Settings` via `self.settings` for configuration-based mapping

### GleanClient

**Purpose**: Handles all interactions with the Glean Indexing API.

**Location**: `src/core/glean_client.py`

**Key Methods**:

```python
async def ensure_datasource(self) -> None:
    """Create or update datasource in Glean."""

async def sync_users(self, users: list[models.DatasourceUserDefinition]) -> None:
    """Upload users to Glean."""

async def sync_groups(self, groups: list[models.DatasourceGroupDefinition]) -> None:
    """Upload groups to Glean."""

async def sync_memberships(self, memberships: list[models.DatasourceMembershipDefinition]) -> None:
    """Upload group memberships to Glean."""

async def index_documents(self, documents: list[models.DocumentDefinition], is_first_page: bool, is_last_page: bool) -> None:
    """Upload documents to Glean."""
```

**Features**:

- Automatic datasource creation/update
- Batch processing for efficient uploads
- Progress tracking with Rich
- Error handling and retry logic
- Dry-run mode for testing

**Design Decisions**:

- Single responsibility: only talks to Glean
- Batch uploads to avoid API rate limits
- Idempotent operations (safe to retry)
- Uses Glean Python SDK for type safety

---

## Data Flow

### Sync Process Overview

```
1. CLI invokes sync command
        ↓
2. VendorGleanSync orchestrates
        ↓
3. VendorClient fetches data from vendor API
        ↓
4. Mapper transforms vendor data → Glean format
        ↓
5. GleanClient uploads to Glean
        ↓
6. Results displayed to user
```

### Detailed Sync Flow

#### Phase 1: Datasource Setup

```python
# In VendorGleanSync.run_sync()

await self.glean_client.ensure_datasource()
# Creates or updates datasource in Glean
# Defines object types, permissions, etc.
```

#### Phase 2: User Sync

```python
# Fetch users from vendor
vendor_users = []
async for user in self.vendor_client.fetch_users():
    vendor_users.append(user)

# Transform to Glean format
glean_users = [self.mapper.map_user_to_glean(u) for u in vendor_users]

# Upload to Glean
await self.glean_client.sync_users(glean_users)
```

**Why users first?**
- Documents reference users (authors, owners)
- Permissions may reference users
- Glean needs users to exist before documents

#### Phase 3: Group Sync

```python
# Fetch groups from vendor
vendor_groups = []
async for group in self.vendor_client.fetch_groups():
    vendor_groups.append(group)

# Transform to Glean format
glean_groups = [self.mapper.map_group_to_glean(g) for g in vendor_groups]

# Upload to Glean
await self.glean_client.sync_groups(glean_groups)
```

#### Phase 4: Membership Sync

```python
# Extract memberships from users and groups
memberships = self.mapper.map_group_memberships(vendor_users, vendor_groups)

# Upload to Glean
await self.glean_client.sync_memberships(memberships)
```

**Why separate from groups?**
- Many-to-many relationships
- Memberships can change independently
- Efficient bulk updates

#### Phase 5: Document Sync

```python
# Fetch and process documents in batches
batch = []
is_first_page = True

async for doc in self.vendor_client.fetch_documents():
    # Transform to Glean format
    glean_doc = self.mapper.map_document_to_glean(doc)
    batch.append(glean_doc)

    # Upload when batch is full
    if len(batch) >= self.settings.sync_batch_size:
        await self.glean_client.index_documents(
            batch,
            is_first_page=is_first_page,
            is_last_page=False
        )
        batch = []
        is_first_page = False

# Upload final batch
if batch:
    await self.glean_client.index_documents(
        batch,
        is_first_page=is_first_page,
        is_last_page=True
    )
```

**Key Features**:

- Streaming processing (memory efficient)
- Batch uploads (API efficient)
- First/last page flags for Glean
- Progress tracking

---

## Authentication

### Vendor Authentication

The template supports multiple authentication patterns:

#### 1. Bearer Token

```python
class VendorClient(VendorClientBase):
    def __init__(self, settings: Settings):
        self.client = httpx.AsyncClient(
            headers={"Authorization": f"Bearer {settings.vendor_api_key}"}
        )
```

#### 2. API Key Header

```python
self.client = httpx.AsyncClient(
    headers={"X-API-Key": settings.vendor_api_key}
)
```

#### 3. Basic Auth

```python
self.client = httpx.AsyncClient(
    auth=(settings.vendor_username, settings.vendor_password)
)
```

#### 4. OAuth 2.0

```python
class VendorClient(VendorClientBase):
    async def _get_access_token(self) -> str:
        """Obtain OAuth access token."""
        response = await self.auth_client.post(
            "/oauth/token",
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            }
        )
        return response.json()["access_token"]

    async def _ensure_authenticated(self):
        """Refresh token if needed."""
        if self._token_expired():
            self.access_token = await self._get_access_token()
```

### Glean Authentication

Glean uses API keys for authentication:

```python
# In config.py
glean_indexing_api_key: str  # For indexing operations

# In glean_client.py
self.sdk = Glean(
    bearer_auth=settings.glean_indexing_api_key,
    server_url=f"https://{settings.glean_instance_name}-be.glean.com/api/index/v1"
)
```

**Security Best Practices**:

- Store credentials in environment variables (never in code)
- Use `.env` file for local development
- Use secrets management in production (AWS Secrets Manager, etc.)
- Rotate API keys regularly
- Use least-privilege API keys

---

## Pagination

### Common Pagination Patterns

#### 1. Offset-Based Pagination

```python
async def fetch_users(self) -> AsyncIterator[VendorUser]:
    offset = 0
    page_size = self.settings.vendor_page_size

    while True:
        response = await self.client.get(
            "/users",
            params={"limit": page_size, "offset": offset}
        )
        data = response.json()

        for user in data["users"]:
            yield VendorUser(**user)

        # Stop if we got fewer results than requested
        if len(data["users"]) < page_size:
            break

        offset += page_size
```

**When to use**: Simple APIs, SQL-backed systems

**Pros**: Easy to implement, can jump to arbitrary pages

**Cons**: Slow for large offsets, inconsistent if data changes

#### 2. Cursor-Based Pagination

```python
async def fetch_users(self) -> AsyncIterator[VendorUser]:
    cursor = None

    while True:
        params = {"limit": self.settings.vendor_page_size}
        if cursor:
            params["cursor"] = cursor

        response = await self.client.get("/users", params=params)
        data = response.json()

        for user in data["users"]:
            yield VendorUser(**user)

        # Check for next cursor
        cursor = data.get("next_cursor")
        if not cursor:
            break
```

**When to use**: Modern APIs, real-time data, large datasets

**Pros**: Consistent results, efficient for large datasets

**Cons**: Cannot jump to arbitrary pages

#### 3. Page-Based Pagination

```python
async def fetch_users(self) -> AsyncIterator[VendorUser]:
    page = 1

    while True:
        response = await self.client.get(
            "/users",
            params={"page": page, "per_page": self.settings.vendor_page_size}
        )
        data = response.json()

        for user in data["users"]:
            yield VendorUser(**user)

        # Check if there's a next page
        if not data.get("has_more") or page >= data.get("total_pages", 0):
            break

        page += 1
```

**When to use**: Traditional REST APIs

**Pros**: Human-friendly page numbers

**Cons**: Same issues as offset-based

#### 4. Link Header Pagination

```python
async def fetch_users(self) -> AsyncIterator[VendorUser]:
    url = "/users"

    while url:
        response = await self.client.get(url)
        data = response.json()

        for user in data["users"]:
            yield VendorUser(**user)

        # Parse Link header for next URL
        url = self._parse_next_link(response.headers.get("Link"))

def _parse_next_link(self, link_header: str | None) -> str | None:
    """Extract next page URL from Link header."""
    if not link_header:
        return None

    for link in link_header.split(","):
        if 'rel="next"' in link:
            return link.split(";")[0].strip("<>")

    return None
```

**When to use**: GitHub-style APIs

**Pros**: Server controls pagination logic, handles URL encoding

**Cons**: Must parse Link headers

---

## Rate Limiting

### Detection

APIs may return rate limit errors:

- HTTP 429 Too Many Requests
- HTTP 503 Service Unavailable
- Custom headers: `X-RateLimit-Remaining`, `Retry-After`

### Implementation Strategies

#### 1. Fixed Delay

```python
async def fetch_users(self) -> AsyncIterator[VendorUser]:
    async for user in self._paginate("/users"):
        yield user
        await asyncio.sleep(0.1)  # 100ms between requests
```

**When to use**: Simple rate limits, low-volume syncs

**Pros**: Easy to implement

**Cons**: Inefficient, may be too slow or too fast

#### 2. Adaptive Backoff

```python
async def _make_request(self, method: str, url: str, **kwargs):
    """Make request with exponential backoff on rate limit."""
    max_retries = 5
    base_delay = 1.0

    for attempt in range(max_retries):
        try:
            response = await self.client.request(method, url, **kwargs)
            response.raise_for_status()
            return response

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                # Exponential backoff: 1s, 2s, 4s, 8s, 16s
                delay = base_delay * (2 ** attempt)

                # Check for Retry-After header
                retry_after = e.response.headers.get("Retry-After")
                if retry_after:
                    delay = int(retry_after)

                self.logger.warning(f"Rate limited. Retrying in {delay}s...")
                await asyncio.sleep(delay)
            else:
                raise

    raise Exception(f"Max retries exceeded for {url}")
```

**When to use**: APIs with 429 responses

**Pros**: Handles bursts, respects Retry-After

**Cons**: More complex

#### 3. Token Bucket

```python
import asyncio
import time

class RateLimiter:
    def __init__(self, rate: float, capacity: int):
        """
        rate: tokens per second
        capacity: max tokens in bucket
        """
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_update = time.monotonic()
        self.lock = asyncio.Lock()

    async def acquire(self):
        """Wait until a token is available."""
        async with self.lock:
            now = time.monotonic()
            elapsed = now - self.last_update

            # Refill tokens based on elapsed time
            self.tokens = min(
                self.capacity,
                self.tokens + elapsed * self.rate
            )
            self.last_update = now

            # Wait if no tokens available
            if self.tokens < 1:
                wait_time = (1 - self.tokens) / self.rate
                await asyncio.sleep(wait_time)
                self.tokens = 0
            else:
                self.tokens -= 1

# Usage in VendorClient
class VendorClient(VendorClientBase):
    def __init__(self, settings: Settings):
        super().__init__(settings)
        # 10 requests per second, burst of 20
        self.rate_limiter = RateLimiter(rate=10.0, capacity=20)

    async def _make_request(self, method: str, url: str, **kwargs):
        await self.rate_limiter.acquire()
        return await self.client.request(method, url, **kwargs)
```

**When to use**: Strict rate limits, high-volume syncs

**Pros**: Smooth request rate, handles bursts

**Cons**: Most complex

---

## Error Handling

### Error Categories

1. **Transient Errors**: Network glitches, temporary API unavailability
2. **Rate Limits**: Too many requests
3. **Authentication**: Expired tokens, invalid credentials
4. **Data Validation**: Invalid data from vendor or to Glean
5. **Business Logic**: Missing required data, unexpected formats

### Handling Strategy

```python
class VendorClient(VendorClientBase):
    async def fetch_users(self) -> AsyncIterator[VendorUser]:
        """Fetch users with error handling."""
        offset = 0

        while True:
            try:
                response = await self._make_request_with_retry(
                    "GET",
                    "/users",
                    params={"limit": self.page_size, "offset": offset}
                )
                data = response.json()

                # Validate and yield users
                for user_data in data["users"]:
                    try:
                        user = VendorUser(**user_data)
                        yield user
                    except ValidationError as e:
                        # Log validation error but continue
                        self.logger.error(
                            f"Invalid user data at offset {offset}: {e}"
                        )
                        continue

                # Check pagination
                if len(data["users"]) < self.page_size:
                    break

                offset += self.page_size

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 401:
                    # Authentication failed - stop sync
                    self.logger.error("Authentication failed")
                    raise
                elif e.response.status_code == 404:
                    # Endpoint not found - configuration error
                    self.logger.error(f"Endpoint not found: {e.request.url}")
                    raise
                else:
                    # Other HTTP errors
                    self.logger.error(f"HTTP error {e.response.status_code}")
                    raise

            except httpx.NetworkError as e:
                # Network error - retry with backoff
                self.logger.warning(f"Network error: {e}")
                await asyncio.sleep(5)
                continue

            except Exception as e:
                # Unexpected error - log and re-raise
                self.logger.exception(f"Unexpected error fetching users: {e}")
                raise

    async def _make_request_with_retry(
        self, method: str, url: str, max_retries: int = 3, **kwargs
    ):
        """Make HTTP request with retry logic."""
        for attempt in range(max_retries):
            try:
                response = await self.client.request(method, url, **kwargs)
                response.raise_for_status()
                return response

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    # Rate limited - wait and retry
                    delay = 2 ** attempt
                    self.logger.warning(f"Rate limited, retrying in {delay}s")
                    await asyncio.sleep(delay)
                elif e.response.status_code >= 500:
                    # Server error - retry
                    delay = 2 ** attempt
                    self.logger.warning(f"Server error, retrying in {delay}s")
                    await asyncio.sleep(delay)
                else:
                    # Client error - don't retry
                    raise

            except httpx.NetworkError:
                # Network error - retry
                delay = 2 ** attempt
                self.logger.warning(f"Network error, retrying in {delay}s")
                await asyncio.sleep(delay)

        raise Exception(f"Max retries exceeded for {method} {url}")
```

### Logging Best Practices

```python
# In sync.py
self.logger.info(f"Starting sync for datasource: {self.settings.glean_datasource_id}")
self.logger.info(f"Synced {len(users)} users")
self.logger.warning(f"Skipped {skipped_count} invalid documents")
self.logger.error(f"Failed to sync users: {error}")
self.logger.exception("Unexpected error during sync")  # Includes stack trace
```

---

## Permission Mapping

### Glean Permission Model

Glean uses a **positive permissions model**: you specify who **can** see a document.

### Permission Patterns

#### 1. All Datasource Users

**Use case**: Public documents everyone can see

```python
permissions=models.DocumentPermissionsDefinition(
    allow_all_datasource_users_access=True
)
```

#### 2. Specific Users

**Use case**: Private documents owned by specific users

```python
permissions=models.DocumentPermissionsDefinition(
    allowed_users=[
        models.UserReferenceDefinition(
            datasource_user_id=str(document.owner_id),
            datasource=self.datasource_id
        )
    ]
)
```

#### 3. Specific Groups

**Use case**: Documents shared with teams

```python
permissions=models.DocumentPermissionsDefinition(
    allowed_groups=[
        models.GroupReferenceDefinition(
            datasource_group_id=f"team_{document.team_id}",
            datasource=self.datasource_id
        )
    ]
)
```

#### 4. Combined Permissions

**Use case**: Owner + team members

```python
permissions=models.DocumentPermissionsDefinition(
    allowed_users=[
        models.UserReferenceDefinition(
            datasource_user_id=str(document.owner_id),
            datasource=self.datasource_id
        )
    ],
    allowed_groups=[
        models.GroupReferenceDefinition(
            datasource_group_id=f"team_{document.team_id}",
            datasource=self.datasource_id
        )
    ]
)
```

#### 5. Glean-Wide Users

**Use case**: Documents visible to all Glean users (not just datasource users)

```python
permissions=models.DocumentPermissionsDefinition(
    allow_anonymous_access=True  # All Glean users
)
```

### Identity Mapping

**Critical**: User emails must match between vendor and Glean.

```python
def map_user_to_glean(self, user: VendorUser) -> models.DatasourceUserDefinition:
    return models.DatasourceUserDefinition(
        email=user.email,  # MUST match user's Glean email
        user_id=str(user.id),  # Vendor's user ID
        datasource=self.datasource_id
    )
```

**How Glean matches users:**

1. User searches in Glean with email `alice@company.com`
2. Document permission references datasource user ID `123`
3. Glean looks up: datasource user `123` → email `alice@company.com`
4. Emails match → user can see document

**If emails don't match:**
- Users won't see documents they should have access to
- No error is shown (permissions are silent)

---

## Testing Strategy

### Unit Tests

Test individual components in isolation:

```python
# tests/test_vendor_mapper.py

def test_map_user_to_glean():
    """Test user mapping."""
    mapper = VendorMapper(datasource_id="test-vendor")

    vendor_user = VendorUser(
        id=123,
        email="alice@company.com",
        name="Alice Smith"
    )

    glean_user = mapper.map_user_to_glean(vendor_user)

    assert glean_user.email == "alice@company.com"
    assert glean_user.user_id == "123"
    assert glean_user.datasource == "test-vendor"
```

### Integration Tests

Test with mocked vendor API:

```python
# tests/test_vendor_client.py

@pytest.mark.asyncio
async def test_fetch_users_pagination(mock_vendor_api):
    """Test user fetching with pagination."""
    client = VendorClient(test_settings)

    users = []
    async for user in client.fetch_users():
        users.append(user)

    assert len(users) == 250  # Across 3 pages
    assert users[0].email == "user1@company.com"
```

### End-to-End Tests

Test full sync with dry-run:

```bash
# Set test credentials in .env.test
cp .env.example .env.test

# Run dry-run against test vendor
uv run glean-connector sync --dry-run --env-file .env.test
```

### Test Data

Create fixture data for vendor responses:

```python
# tests/fixtures/vendor_responses.py

MOCK_USERS_PAGE_1 = {
    "users": [
        {"id": 1, "email": "user1@company.com", "name": "User 1"},
        {"id": 2, "email": "user2@company.com", "name": "User 2"}
    ],
    "next_cursor": "cursor_page_2"
}

MOCK_USERS_PAGE_2 = {
    "users": [
        {"id": 3, "email": "user3@company.com", "name": "User 3"}
    ],
    "next_cursor": None
}
```

---

## Performance Considerations

### Memory Efficiency

**Use AsyncIterator for large datasets:**

```python
# Good: Streaming (constant memory)
async def fetch_users(self) -> AsyncIterator[VendorUser]:
    async for user in self._paginate("/users"):
        yield user

# Bad: Loading all into memory
async def fetch_users(self) -> list[VendorUser]:
    users = []
    async for user in self._paginate("/users"):
        users.append(user)  # Memory grows unbounded
    return users
```

### Batch Processing

**Upload to Glean in batches:**

```python
batch = []
async for doc in self.vendor_client.fetch_documents():
    batch.append(self.mapper.map_document_to_glean(doc))

    if len(batch) >= 50:
        await self.glean_client.index_documents(batch)
        batch = []
```

### Concurrency

**Fetch different entity types concurrently:**

```python
async def run_sync(self):
    # Fetch users and groups concurrently
    users_task = asyncio.create_task(self.fetch_all_users())
    groups_task = asyncio.create_task(self.fetch_all_groups())

    users, groups = await asyncio.gather(users_task, groups_task)

    # Now process them
    await self.sync_users(users)
    await self.sync_groups(groups)
```

**Caution**: Don't exceed vendor API rate limits

---

## Security Considerations

### Credential Management

- **Never commit credentials** to version control
- Use environment variables for all secrets
- Use `.env` for local development
- Use secrets management in production (AWS Secrets Manager, Azure Key Vault, etc.)

### SSL/TLS Verification

```python
# In production
self.client = httpx.AsyncClient(verify=True)

# For testing with self-signed certs (NOT production)
self.client = httpx.AsyncClient(verify=False)  # Only if VERIFY_SSL=false in config
```

### Input Validation

Pydantic models provide automatic validation:

```python
class VendorUser(BaseModel):
    email: EmailStr  # Validates email format
    id: int  # Type checking
    name: str = Field(min_length=1)  # Non-empty string
```

### Logging Sensitive Data

```python
# Good: Redact sensitive data
self.logger.info(f"Authenticated as user: {user.email}")

# Bad: Logging tokens
self.logger.info(f"Using token: {api_key}")  # DON'T DO THIS
```

---

## Extending the Template

### Adding Custom Entity Types

To add support for additional entity types (e.g., "projects"):

1. **Add model** in `src/vendor/models.py`:

```python
class VendorProject(BaseModel):
    id: int
    name: str
    description: str
```

2. **Add fetch method** in `src/vendor/client.py`:

```python
async def fetch_projects(self) -> AsyncIterator[VendorProject]:
    async for project in self._paginate("/projects"):
        yield VendorProject(**project)
```

3. **Add mapper** in `src/vendor/mapper.py`:

```python
def map_project_to_glean(self, project: VendorProject) -> models.DocumentDefinition:
    return models.DocumentDefinition(
        datasource=self.datasource_id,
        id=f"project_{project.id}",
        title=project.name,
        object_type="project",
        # ... other fields
    )
```

4. **Add object type** in `config/object_types.json`

5. **Update sync** in `src/sync.py` to include projects

### Adding Incremental Sync

To sync only changed documents:

1. **Add last_sync_time tracking**
2. **Filter by updated_at in vendor client**
3. **Use Glean's upload_id for continuity**

See Glean documentation for incremental indexing details.

---

## Conclusion

This architecture provides:

- **Flexibility**: Easy to adapt to any vendor API
- **Maintainability**: Clear separation of concerns
- **Type Safety**: Pydantic validation throughout
- **Performance**: Async I/O, streaming, batching
- **Reliability**: Error handling, retry logic, logging

For implementation details, see the [Implementation Guide](IMPLEMENTATION_GUIDE.md).
