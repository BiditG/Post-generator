#!/usr/bin/env python3
"""
mcq_poster_cli.py

Command-line interface for the MCQ post generator. Uses the existing
`generate_posts.compose_image` and `generate_posts.read_csv` utilities and
adds a nicer CLI using Click + Rich.

Commands:
  render-row  - render a single CSV row to an output image
  render-batch - render all rows (or a slice) to an outdir
  info - show a quick summary of a CSV row

"""
import os
import sys
import tempfile
import click
from rich.console import Console
from rich.table import Table

console = Console()

try:
    from generate_posts import read_csv, compose_image
except Exception as e:
    console.print("[red]Could not import generate_posts.py:[/red]", e)
    sys.exit(1)


@click.group()
def cli():
    """MCQ Poster CLI"""
    pass


@cli.command()
@click.option("--csv", "csv_path", required=True, help="CSV file with questions")
@click.option("--row", "row_index", default=1, show_default=True, help="1-based row index to render")
@click.option("--template", "template", default="template.png", help="Template image path")
@click.option("--outdir", "outdir", default="posts_final5", help="Output directory")
@click.option("--font", "font", default=None, help="Path to a .ttf font")
@click.option("--font-size", "font_size", default=32, show_default=True, help="Base font size")
@click.option("--no-bg", "no_bg", is_flag=True, default=False, help="Do not draw background boxes")
@click.option("--light-bg", "light_bg", is_flag=True, default=False, help="Use a light overlay")
@click.option("--transparent", "transparent", is_flag=True, default=False, help="Produce PNG with transparency when possible")
@click.option("--debug", "debug", is_flag=True, default=False, help="Print debug info")
def render_row(csv_path, row_index, template, outdir, font, font_size, no_bg, light_bg, transparent, debug):
    """Render a single row from CSV (1-based)"""
    rows = read_csv(csv_path)
    if not rows:
        console.print("[red]No rows found in CSV[/red]")
        sys.exit(1)
    if row_index < 1 or row_index > len(rows):
        console.print(f"[red]Row index {row_index} out of range (1..{len(rows)})[/red]")
        sys.exit(1)

    row = rows[row_index - 1]
    qid = row.get("id") or (row.get("question") or "")[:20]
    safe = ''.join(c for c in str(qid) if c.isalnum() or c in (' ', '_', '-')).rstrip()
    os.makedirs(outdir, exist_ok=True)
    ext = '.png' if (transparent or light_bg or no_bg) else '.jpg'
    out_name = f"post_row{row_index}_{safe}{ext}"
    out_path = os.path.join(outdir, out_name)

    console.print(f"Generating [green]{out_path}[/green]...")
    compose_image(template, out_path, row, font_path=font, font_size=font_size, transparent=transparent, light_bg=light_bg, no_bg=no_bg, debug=debug)
    console.print(f"[bold green]Wrote[/bold green] {out_path}")


@cli.command()
@click.option("--csv", "csv_path", required=True, help="CSV file with questions")
@click.option("--template", "template", default="template.png", help="Template image path")
@click.option("--outdir", "outdir", default="posts_final5", help="Output directory")
@click.option("--start", "start", default=1, show_default=True, help="1-based start row")
@click.option("--end", "end", default=None, help="1-based end row (inclusive). If omitted, render all rows")
@click.option("--font", "font", default=None, help="Path to a .ttf font")
@click.option("--font-size", "font_size", default=32, show_default=True, help="Base font size")
@click.option("--no-bg", "no_bg", is_flag=True, default=False, help="Do not draw background boxes")
@click.option("--light-bg", "light_bg", is_flag=True, default=False, help="Use a light overlay")
@click.option("--transparent", "transparent", is_flag=True, default=False, help="Produce PNG with transparency when possible")
@click.option("--debug", "debug", is_flag=True, default=False, help="Print debug info")
def render_batch(csv_path, template, outdir, start, end, font, font_size, no_bg, light_bg, transparent, debug):
    """Render a batch (range or all) of rows from CSV."""
    rows = read_csv(csv_path)
    if not rows:
        console.print("[red]No rows found in CSV[/red]")
        sys.exit(1)
    total = len(rows)
    start_idx = max(1, start)
    end_idx = min(total, end) if end is not None else total
    if start_idx > end_idx:
        console.print("[red]Invalid start/end range[/red]")
        sys.exit(1)

    os.makedirs(outdir, exist_ok=True)
    console.print(f"Rendering rows [cyan]{start_idx}[/cyan]..[cyan]{end_idx}[/cyan] to [green]{outdir}[/green]")
    for i in range(start_idx, end_idx + 1):
        row = rows[i - 1]
        qid = row.get("id") or (row.get("question") or "")[:20]
        safe = ''.join(c for c in str(qid) if c.isalnum() or c in (' ', '_', '-')).rstrip()
        ext = '.png' if (transparent or light_bg or no_bg) else '.jpg'
        out_name = f"post_row{i}_{safe}{ext}"
        out_path = os.path.join(outdir, out_name)
        compose_image(template, out_path, row, font_path=font, font_size=font_size, transparent=transparent, light_bg=light_bg, no_bg=no_bg, debug=debug)
        console.print(f"Wrote {out_path}")


@cli.command()
@click.option("--csv", "csv_path", required=True, help="CSV file with questions")
@click.option("--row", "row_index", default=1, show_default=True, help="1-based row index to inspect")
def info(csv_path, row_index):
    """Show a quick summary table for a CSV row."""
    rows = read_csv(csv_path)
    if not rows:
        console.print("[red]No rows found in CSV[/red]")
        sys.exit(1)
    if row_index < 1 or row_index > len(rows):
        console.print(f"[red]Row index {row_index} out of range (1..{len(rows)})[/red]")
        sys.exit(1)

    row = rows[row_index - 1]
    table = Table(title=f"Row {row_index}")
    table.add_column("Field")
    table.add_column("Value")
    for k, v in sorted(row.items()):
        table.add_row(str(k), str(v or ""))
    console.print(table)


if __name__ == '__main__':
    cli()
