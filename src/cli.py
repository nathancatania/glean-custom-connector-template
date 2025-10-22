"""Command-line interface for custom Glean connector."""

import asyncio
import sys

import click
from rich.console import Console
from rich.live import Live
from rich.spinner import Spinner
from rich.table import Table

from .config import get_settings
from .logging import log_error
from .sync import VendorGleanSync

console = Console()


@click.group()
@click.version_option(version="1.0.0", prog_name="glean-connector")
def cli():
    """Custom Glean connector for indexing vendor data."""
    pass


@cli.command()
@click.option(
    "--dry-run",
    is_flag=True,
    help="Preview what would be synced without pushing to Glean",
)
@click.option(
    "--output-json",
    is_flag=True,
    help="Save JSON files of data that would be sent to Glean (requires --dry-run)",
)
def sync(dry_run: bool, output_json: bool):
    """Sync vendor data to Glean."""
    try:
        settings = get_settings()
        if dry_run:
            settings.dry_run = True
            if output_json:
                settings.output_json = True
                console.print(f"[yellow]JSON output will be saved to: {settings.output_json_dir}/[/yellow]")
        elif output_json:
            console.print("[red]Error: --output-json requires --dry-run flag[/red]")
            sys.exit(1)

        sync_instance = VendorGleanSync(settings)
        success = asyncio.run(sync_instance.run_sync())

        if not success:
            console.print("[bold red]Sync failed[/bold red]")
            sys.exit(1)

        console.print("[bold green]Sync completed successfully[/bold green]")

    except Exception as e:
        console.print(f"[bold red]Error: {e}[/bold red]")
        log_error(f"Sync command failed: {e}", exception=e)
        sys.exit(1)


@cli.command()
def test_connection():
    """Test connections to vendor and Glean APIs."""
    try:
        settings = get_settings()

        # Create a table for test results
        table = Table(title="Connection Test Results")
        table.add_column("Service", style="cyan", no_wrap=True)
        table.add_column("Status", style="bold")
        table.add_column("Details", style="dim")

        # Test with spinner
        with Live(
            Spinner("dots", text="Testing connections...", style="cyan"),
            console=console,
            refresh_per_second=10,
        ) as live:
            sync_instance = VendorGleanSync(settings)

            # Test vendor
            live.update(Spinner("dots", text="Testing vendor connection...", style="cyan"))
            vendor_ok, vendor_msg = asyncio.run(sync_instance.test_vendor_detailed())

            # Test Glean
            live.update(Spinner("dots", text="Testing Glean connection...", style="cyan"))
            glean_ok, glean_msg = asyncio.run(sync_instance.test_glean_detailed())

        # Add results to table
        table.add_row(
            "Vendor API",
            "✅ Connected" if vendor_ok else "❌ Failed",
            vendor_msg
        )
        table.add_row(
            "Glean API",
            "✅ Connected" if glean_ok else "❌ Failed",
            glean_msg
        )

        console.print(table)

        if vendor_ok and glean_ok:
            console.print("\n[bold green]All connections successful![/bold green]")
        else:
            console.print("\n[bold red]Some connections failed[/bold red]")
            sys.exit(1)

    except Exception as e:
        log_error(f"Connection test failed: {e}", exception=e)
        sys.exit(1)


@cli.command()
@click.option(
    "--output-json",
    is_flag=True,
    help="Save JSON files of data that would be sent to Glean",
)
def dry_run(output_json: bool):
    """Preview what would be synced without pushing to Glean."""
    try:
        settings = get_settings()
        if output_json:
            settings.output_json = True
            console.print(f"[yellow]JSON output will be saved to: {settings.output_json_dir}/[/yellow]")
        sync_instance = VendorGleanSync(settings)

        # Show what will be synced
        console.print("[bold yellow]DRY RUN MODE[/bold yellow] - No data will be pushed to Glean\n")

        with Live(
            Spinner("dots", text="Running dry run analysis...", style="cyan"),
            console=console,
            refresh_per_second=10,
        ):
            success, summary = asyncio.run(sync_instance.run_dry_run_with_summary())

        if not success:
            console.print("[bold red]Dry run failed[/bold red]")
            sys.exit(1)

    except Exception as e:
        log_error(f"Dry run failed: {e}", exception=e)
        sys.exit(1)


@cli.command()
def show_config():
    """Display current configuration settings."""
    try:
        settings = get_settings()

        # Create a table for configuration display
        table = Table(title="Glean Connector Configuration")
        table.add_column("Setting", style="cyan", no_wrap=True)
        table.add_column("Value", style="green")

        # Vendor settings
        table.add_row("Vendor URL", str(settings.vendor_base_url))
        table.add_row("Vendor API Key", "***" if settings.vendor_api_key else "Not set")
        table.add_row("Vendor Page Size", str(settings.vendor_page_size))

        # Glean settings
        table.add_row("Glean Instance", settings.glean_instance_name)
        table.add_row("Glean Datasource", settings.glean_datasource_id)
        table.add_row("Glean Indexing Key", "***" if settings.glean_indexing_api_key else "Not set")

        # Sync settings
        table.add_row("Batch Size", str(settings.sync_batch_size))
        table.add_row("Sync Users", "✓" if settings.sync_users_enabled else "✗")
        table.add_row("Sync Groups", "✓" if settings.sync_groups_enabled else "✗")
        table.add_row("Sync Documents", "✓" if settings.sync_documents_enabled else "✗")
        table.add_row("Document Types", ", ".join(settings.sync_document_types))

        # Other settings
        table.add_row("Verify SSL", "✓" if settings.verify_ssl else "✗")
        table.add_row("Default Permissions", settings.default_permissions)

        console.print(table)

    except Exception as e:
        log_error(f"Failed to show config: {e}", exception=e)
        sys.exit(1)


@cli.command()
def init_env():
    """Create a sample .env file with required configuration."""
    sample_env = """# ------------------ REQUIRED ---------------- #
# Vendor API Configuration (CUSTOMIZE FOR YOUR VENDOR)
VENDOR_BASE_URL=https://api.yourvendor.com
VENDOR_API_KEY=your-api-key
VENDOR_PAGE_SIZE=100

# Glean Configuration
GLEAN_INSTANCE_NAME=mycompany  # If your Glean backend domain is mycompany-prod-be.glean.com, your instance name will be 'mycompany-prod'
GLEAN_INDEXING_API_KEY=your-glean-indexing-api-key

# Default Permissions Settings
# What permissions to apply to items that don't have a specific permissions mapping to them.
# You will likely want to set this to 'datasource-users' or 'all-users'.
# Can be:
#    'datasource-users' -> Indexed items without explicit permissions are visible in Glean to any user with vendor access (default).
#    'all-users'        -> Indexed items without explicit permissions are visible in Glean to ALL users; regardless of whether they have vendor access or not.
#    'owner'            -> Indexed items without explicit permissions are visible only to the owner (if specified, and only if the owner is a user, not a group); otherwise this is the same as none.
#    'none'             -> Indexed items without explicit permissions are visible to no one (there shouldn't really be a reason why you would want this).
DEFAULT_PERMISSIONS=datasource-users


# ------------------ OPTIONAL ---------------- #

# Test Mode Configuration
# - Hides the datasource in search from all users except test users
# - Disables search ranking signals for all pushed data
GLEAN_DATASOURCE_IS_TEST_MODE=true

# Test Users
# - If TEST MODE is enabled (above), you can provide a comma-separated list of test user emails here.
# - Default: No test users defined (can also be added in the UI)
# GLEAN_DATASOURCE_TEST_USER_EMAILS=user1@company.com,user2@company.com


# ------------------ ADVANCED ---------------- #
# Don't change these unless you know what you're doing!

# Datasource Configuration
GLEAN_DATASOURCE_ID=custom-vendor
GLEAN_DATASOURCE_DISPLAY_NAME=Custom Vendor

# Sync Configuration
SYNC_USERS_ENABLED=true
SYNC_GROUPS_ENABLED=true
SYNC_DOCUMENTS_ENABLED=true
# Document types to sync (use ["all"] to sync all types, or specify specific types like ["tickets", "conversations"])
SYNC_DOCUMENT_TYPES=["all"]

# Sync batch size
SYNC_BATCH_SIZE=50

# Other Settings
VERIFY_SSL=true


# ------------------ DATASOURCE SETUP ---------------- #
# Only needed for the initial setup of the Datasource
# Don't change these unless you have a specific reason to.

GLEAN_DATASOURCE_HOME_URL=${VENDOR_BASE_URL}/home
GLEAN_DATASOURCE_URL_REGEX=${VENDOR_BASE_URL}/.*
GLEAN_DATASOURCE_CATEGORY=KNOWLEDGE_HUB

# Icon Configuration (use either filenames or URLs)
# 'icon-lightmode.png' and 'icon-darkmode.png' are used by default if present
# GLEAN_DATASOURCE_ICON_FILENAME_LIGHTMODE=icon_lightmode.png
# GLEAN_DATASOURCE_ICON_URL_LIGHTMODE=https://myapp.com/logo.png
# GLEAN_DATASOURCE_ICON_FILENAME_DARKMODE=icon_darkmode.png
# GLEAN_DATASOURCE_ICON_URL_DARKMODE=https://myapp.com/logo-dark.png

# Identity Configuration
GLEAN_DATASOURCE_USER_REFERENCED_BY_EMAIL=false"""

    try:
        with open(".env", "w") as f:
            f.write(sample_env)

        console.print("[bold green]Created .env file with sample configuration[/bold green]")
        console.print("Please edit the .env file and add your actual API keys and URLs")

    except Exception as e:
        log_error(f"Failed to create .env file: {e}", exception=e)
        sys.exit(1)


if __name__ == "__main__":
    cli()
