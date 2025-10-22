# Custom Connector Template for Glean

> [!WARNING]  
> This has not yet been tested. It may be missing parts and should be used for vibe-coding only currently.

---

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![UV](https://img.shields.io/badge/package%20manager-uv-purple.svg)](https://github.com/astral-sh/uv)

A production-ready template for building custom Glean connectors that integrate third-party applications (Intercom, Salesforce, Slack, etc.) with Glean's enterprise search platform.

## 🎯 What is This?

This template provides a structured framework for building Glean custom connectors. It handles:
- ✅ Glean API integration (Indexing API, permissions, documents)
- ✅ Rate limiting and pagination
- ✅ Async data fetching
- ✅ Permission mapping (users, groups, memberships)
- ✅ CLI with dry-run, testing, and sync modes
- ✅ Pydantic validation
- ✅ Comprehensive error handling and logging

**You implement:**
1. Vendor API client (authentication, data fetching)
2. Data mapping logic (vendor schema → Glean schema)
3. Object type definitions

## 🏗️ Architecture

```
┌─────────────────┐         ┌──────────────────┐         ┌───────────────┐
│  Vendor API     │         │   Your Connector │         │    Glean      │
│  (Intercom,     │ ──API──▶│                  │ ──API──▶│               │
│   Salesforce,   │         │ • Vendor Client  │         │ • Documents   │
│   Slack, etc.)  │         │ • Mapper         │         │ • Identity    │
│                 │         │ • Glean Client   │         │ • Permissions │
└─────────────────┘         └──────────────────┘         └───────────────┘
```

## 🚀 Quick Start

### 1. Clone the Template
```bash
git clone https://github.com/nathancatania/custom-connector-template.git my-vendor-connector
cd my-vendor-connector
```

### 2. Install Dependencies
```bash
uv sync
```

### 3. Review the Example Implementation
Check `src/examples/` for a reference implementation:
- `examples/example_client.py` - Vendor API client example
- `examples/example_mapper.py` - Data mapping example
- `examples/example_models.py` - Pydantic models example

### 4. Implement Your Connector
Follow the implementation guide: [docs/IMPLEMENTATION_GUIDE.md](docs/IMPLEMENTATION_GUIDE.md)

### 5. Test Your Connector
```bash
# Test API connections
uv run glean-connector test-connection

# Dry run (fetch data without pushing to Glean)
uv run glean-connector sync --dry-run

# Full sync
uv run glean-connector sync
```

## 📚 Documentation

- **[Implementation Guide](docs/IMPLEMENTATION_GUIDE.md)** - Step-by-step guide to building your connector
- **[Architecture Guide](docs/ARCHITECTURE.md)** - Deep dive into the connector architecture
- **[API Reference](docs/API_REFERENCE.md)** - Complete API documentation
- **[Examples](src/examples/)** - Working reference implementation

## 📁 Project Structure

```
custom-connector-template/
├── src/
│   ├── core/                    # Core framework (DO NOT MODIFY)
│   │   ├── vendor_client_base.py   # Abstract base for vendor clients
│   │   ├── mapper_base.py          # Abstract base for mappers
│   │   └── glean_client.py         # Glean API client (ready to use)
│   ├── examples/                # Reference implementation
│   │   ├── example_client.py       # Example vendor client
│   │   ├── example_mapper.py       # Example mapper
│   │   └── example_models.py       # Example Pydantic models
│   ├── vendor/                  # YOUR IMPLEMENTATION GOES HERE
│   │   ├── client.py               # Implement your vendor API client
│   │   ├── mapper.py               # Implement your data mapper
│   │   └── models.py               # Define your Pydantic models
│   ├── config.py                # Configuration (customize for your vendor)
│   ├── cli.py                   # CLI (minimal changes needed)
│   └── sync.py                  # Orchestration (minimal changes needed)
├── docs/                        # Documentation
├── tests/                       # Test suite
└── config/
    ├── object_types.json        # Define your Glean object types
    └── .env.example             # Environment variable template
```

## 🎓 Learning Path

1. **Start Here:** Read [docs/IMPLEMENTATION_GUIDE.md](docs/IMPLEMENTATION_GUIDE.md)
2. **Understand the Flow:** Review [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
3. **Study the Example:** Examine `src/examples/example_client.py`
4. **Build Your Client:** Implement `src/vendor/client.py`
5. **Build Your Mapper:** Implement `src/vendor/mapper.py`
6. **Define Object Types:** Configure `config/object_types.json`
7. **Test:** Use `test-connection` and `--dry-run` modes
8. **Deploy:** Run full sync and schedule

## 🔧 What You Need to Implement

### 1. Vendor Client (`src/vendor/client.py`)
Extend `VendorClientBase` to:
- Authenticate to your vendor API
- Fetch data (documents, users, groups)
- Handle pagination and rate limiting
- Test connection validity

### 2. Data Mapper (`src/vendor/mapper.py`)
Extend `MapperBase` to:
- Map vendor users → Glean user format
- Map vendor groups → Glean group format
- Map vendor documents → Glean document format
- Handle permissions and ownership

### 3. Pydantic Models (`src/vendor/models.py`)
Define models for vendor data structures

### 4. Object Types (`config/object_types.json`)
Define Glean object types for your vendor's entities

### 5. Configuration (`src/config.py`)
Add vendor-specific settings to `Settings` class

## ⚙️ Configuration

Create a `.env` file:

```bash
# Vendor API Configuration (customize for your vendor)
VENDOR_BASE_URL=https://api.yourvendor.com
VENDOR_API_KEY=your-api-key

# Glean Configuration (required)
GLEAN_INSTANCE_NAME=mycompany
GLEAN_INDEXING_API_KEY=your-glean-indexing-api-key
GLEAN_DATASOURCE_ID=my-vendor
GLEAN_DATASOURCE_DISPLAY_NAME=My Vendor

# Sync Configuration
SYNC_BATCH_SIZE=50
DEFAULT_PERMISSIONS=datasource-users
```

## 📖 CLI Reference

```bash
# Test API connections
uv run glean-connector test-connection

# Show current configuration
uv run glean-connector show-config

# Dry run (fetch without pushing to Glean)
uv run glean-connector sync --dry-run

# Dry run with JSON output
uv run glean-connector sync --dry-run --output-json

# Full sync
uv run glean-connector sync
```

## 🔒 Security Best Practices

- Store API keys in `.env` (never commit!)
- Use minimal required permissions for vendor API
- Review permission mappings before first sync
- Test with `--dry-run` before production sync
- Audit synced data using JSON output

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Follow existing code style
5. Submit a pull request

## 📝 License

MIT License - see [LICENSE](LICENSE) for details

## 🆘 Support

- [Documentation](docs/)
- [Issues](https://github.com/nathancatania/custom-connector-template/issues)
- [Glean API Docs](https://developers.glean.com/api-info/indexing)

---

**Note:** This is a template project. Remove/replace this README once you've built your connector.
