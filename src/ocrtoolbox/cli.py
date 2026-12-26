"""Minimal CLI skeleton for ocrtoolbox.

The published package is a scaffold; the MCP server implementation will be added
in the next release. `--dry-run` works offline for cost estimation.
"""
import os
import sys

import click


@click.group()
def main():
    """Batch OCR CLI with pluggable HTTP backends."""


@main.command()
@click.argument("image", type=click.Path(exists=True))
@click.option("--backend", default=None, help="Backend name (e.g. zndjs, http_generic).")
@click.option("--method", type=click.Choice(["1", "2"]), default="1", help="1=text, 2=text+boxes.")
@click.option("--dry-run", is_flag=True, help="Print plan without sending the image.")
@click.option("--format", "fmt", type=click.Choice(["json", "text"]), default="json")
def ocr(image, backend, method, dry_run, fmt):
    """Recognize one image."""
    backend = backend or os.environ.get("OCR_BACKEND")
    if not backend:
        raise click.UsageError("Set OCR_BACKEND or pass --backend")
    if dry_run:
        click.echo(f"backend={backend} image={image} method={method} cost_units={method} (dry-run)")
        return
    click.echo("error: live OCR calls are not implemented in this scaffold", err=True)
    sys.exit(2)


@main.command()
def mcp():
    """Run stdio MCP server."""
    from .mcp_server import main as run_mcp
    run_mcp()


if __name__ == "__main__":
    main()
