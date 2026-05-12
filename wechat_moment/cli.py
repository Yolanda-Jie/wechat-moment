"""wechat-moment command line interface."""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import click

from . import __version__
from .config import ConfigError, load_config, load_keys
from .db import DatabaseCache
from .exporter import export_posts, write_posts
from .timeutils import default_range, parse_time


@click.group()
@click.version_option(version=__version__, prog_name="wechat-moment")
@click.option("--config", "config_path", default=None, envvar="WECHAT_CLI_CONFIG", help="Path to wechat-cli config.json.")
@click.pass_context
def cli(ctx: click.Context, config_path: str | None) -> None:
    """Export local WeChat Moments for analysis."""
    ctx.ensure_object(dict)
    ctx.obj["config_path"] = config_path


@cli.command()
@click.option("--start-time", default=None, help="Start time, e.g. 2026-05-01 or 2026-05-01 12:30.")
@click.option("--end-time", default=None, help="End time, e.g. 2026-05-12 or 2026-05-12 23:59.")
@click.option("--user", "users", multiple=True, help="Filter by nickname, remark, or wxid. Repeatable.")
@click.option("--format", "output_format", type=click.Choice(["jsonl", "json", "markdown"]), default="jsonl", show_default=True)
@click.option("--output", type=click.Path(path_type=Path), default=None, help="Output path. Defaults to stdout.")
@click.option("--limit", type=int, default=None, help="Maximum number of posts to export.")
@click.option("--fetch-links", is_flag=True, help="Fetch linked page title, description, and excerpt.")
@click.option("--include-ads", is_flag=True, help="Include ad-like Moments rows.")
@click.pass_context
def export(
    ctx: click.Context,
    start_time: str | None,
    end_time: str | None,
    users: tuple[str, ...],
    output_format: str,
    output: Path | None,
    limit: int | None,
    fetch_links: bool,
    include_ads: bool,
) -> None:
    """Export Moments from SnsTimeLine."""
    try:
        default_start, default_end = default_range()
        start = parse_time(start_time, default=default_start)
        end = parse_time(end_time, default=default_end, end_of_day=True)
        if start > end:
            raise click.ClickException("--start-time must be earlier than --end-time.")
        config = load_config(ctx.obj.get("config_path"))
        keys = load_keys(config.keys_file)
        cache = DatabaseCache(config.db_dir, keys)
        posts = export_posts(
            cache,
            start_time=start,
            end_time=end,
            users=users,
            limit=limit,
            include_ads=include_ads,
            fetch_links=fetch_links,
        )
        write_posts(posts, output_format, output)
    except ConfigError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc


if __name__ == "__main__":
    cli()
