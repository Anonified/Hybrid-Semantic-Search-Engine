"""CLI for the Semantic Search Engine
Commands: index, search, watch, status
"""
from __future__ import annotations

import sys
import time
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.panel import Panel
from rich.text import Text
from rich import print as rprint

app = Console()
cli = typer.Typer(name="semantic-search", help="🔍 AI-Powered Semantic File System Search Engine")


# index
@cli.command()
def index(
    directory: str = typer.Argument(..., help="Directory to index"),
    force: bool    = typer.Option(False, "--force", "-f", help="Force re-index all files"),
):
    """Crawl and index a directory for semantic search."""
    from embeddings.indexer import Indexer

    rprint(Panel.fit(
        f"[bold purple]Indexing[/] [cyan]{directory}[/]\n"
        f"Force re-index: [yellow]{force}[/]",
        title="🔍 Semantic Search — Indexer",
        border_style="purple",
    ))

    indexer   = Indexer()
    state     = {"indexed": 0, "total": 0, "file": ""}

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        console=Console(),
        transient=True,
    ) as progress:
        task = progress.add_task("Indexing…", total=None)

        def cb(indexed, total, current):
            state.update({"indexed": indexed, "total": total, "file": current})
            progress.update(task, description=f"[cyan]{Path(current).name}[/]", total=total, completed=indexed)

        stats = indexer.index_directory(directory, force_reindex=force, progress_cb=cb)

    rprint(f"\n[bold green]✅ Done![/] Indexed [yellow]{stats['indexed']}[/] files | "
           f"Failed: [red]{stats['failed']}[/]")


# search
@cli.command()
def search(
    query:     str = typer.Argument(..., help="Natural language search query"),
    top_k:     int = typer.Option(10,    "--top",  "-n", help="Number of results"),
    extension: str = typer.Option("",   "--ext",  "-e", help="Filter by extension (e.g. .pdf)"),
):
    """Search for files using natural language."""
    from embeddings.vector_store import VectorStore
    from search.query_expander import expand_query
    from search.hybrid_retriever import HybridRetriever
    from search.reranker import rerank
    from search.highlighter import highlight_passage
    import re

    rprint(f"\n[bold purple]🔍 Searching:[/] [italic]{query}[/]\n")

    expanded = expand_query(query)
    if expanded != query:
        rprint(f"[dim]↳ Expanded: {expanded[:120]}[/]\n")

    vs     = VectorStore()
    hybrid = HybridRetriever(vs)
    candidates = hybrid.search(expanded, top_k=top_k * 2)

    if extension:
        ext = extension if extension.startswith(".") else f".{extension}"
        candidates = [c for c in candidates if c.get("metadata", {}).get("extension") == ext]

    reranked = rerank(query, candidates, top_k=top_k)

    if not reranked:
        rprint("[yellow]No results found. Try indexing more directories.[/]")
        raise typer.Exit()

    table = Table(show_header=True, header_style="bold purple", border_style="dim", expand=True)
    table.add_column("#",       style="dim", width=3)
    table.add_column("File",    style="bold", min_width=20)
    table.add_column("Type",    width=8)
    table.add_column("Score",   width=8)
    table.add_column("Snippet", min_width=40)

    for i, r in enumerate(reranked, 1):
        meta    = r.get("metadata", {})
        fpath   = meta.get("file_path", "?")
        ext_str = meta.get("extension", "")
        score   = r.get("cross_score", r.get("rrf_score", 0))

        raw_snippet = r.get("document", "")[:200]
        snippet     = re.sub(r'\s+', ' ', raw_snippet).strip()
        if len(snippet) > 80:
            snippet = snippet[:80] + "…"

        table.add_row(
            str(i),
            Path(fpath).name,
            ext_str,
            f"{score:.3f}",
            snippet,
        )

    Console().print(table)
    rprint(f"\n[dim]Use [cyan]semantic-search preview <path>[/dim] to read a file.[/]\n")


# watch
@cli.command()
def watch(
    directory: str = typer.Argument(..., help="Directory to watch for changes"),
):
    """Watch a directory and incrementally re-index on changes."""
    from embeddings.indexer import Indexer
    from crawler.watcher import FilesystemWatcher
    import config

    indexer = Indexer()

    def on_change(event_type: str, file_path: str):
        ext = Path(file_path).suffix.lower()
        if ext not in config.ALL_SUPPORTED:
            return
        if event_type in ("created", "modified"):
            rprint(f"[cyan]↻[/] Re-indexing: {Path(file_path).name}")
            try:
                from crawler.crawler import FileRecord
                from utils.utils import file_hash, get_mime_type
                stat = Path(file_path).stat()
                record = FileRecord(
                    path=file_path, extension=ext,
                    mime_type=get_mime_type(file_path),
                    size_bytes=stat.st_size, mtime=stat.st_mtime,
                    file_hash=file_hash(file_path),
                )
                indexer._index_file(record)
                rprint(f"[green]✓[/] Indexed: {Path(file_path).name}")
            except Exception as exc:
                rprint(f"[red]✗[/] Failed: {exc}")
        elif event_type == "deleted":
            indexer.remove_file(file_path)
            rprint(f"[yellow]−[/] Removed: {Path(file_path).name}")

    watcher = FilesystemWatcher(directory, on_change)
    watcher.start()
    rprint(f"[bold purple]👁 Watching:[/] [cyan]{directory}[/]  •  Press [bold]Ctrl+C[/] to stop\n")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        watcher.stop()
        rprint("\n[dim]Watcher stopped.[/]")


# status
@cli.command()
def status():
    """Show index statistics."""
    from embeddings.metadata_db import MetadataDB
    from embeddings.vector_store import VectorStore

    db    = MetadataDB()
    vs    = VectorStore()
    stats = db.stats()

    rprint(Panel(
        f"[bold]Files indexed:[/]  [yellow]{stats['total_files']}[/]\n"
        f"[bold]Text chunks:[/]   [yellow]{stats['total_chunks']}[/]\n"
        f"[bold]Vector store:[/]  [yellow]{vs.count()}[/] embeddings",
        title="📊 Index Status",
        border_style="purple",
    ))


# preview
@cli.command()
def preview(
    path: str = typer.Argument(..., help="Path to the file to preview"),
    max_chars: int = typer.Option(3000, "--max", "-m", help="Max characters to display"),
):
    """Read and display the text content of a file."""
    from crawler.extractors import extract_text
    from rich.syntax import Syntax
    from rich.rule import Rule

    p = Path(path)
    if not p.exists():
        rprint(f"[red]File not found:[/] {path}")
        raise typer.Exit(1)

    rprint(Panel.fit(
        f"[bold]{p.name}[/]  [dim]{p.suffix}  {p.stat().st_size / 1024:.1f} KB[/]",
        title="📄 File Preview",
        border_style="blue",
    ))

    try:
        text = extract_text(path) or ""
    except Exception as exc:
        rprint(f"[red]Could not extract text: {exc}[/]")
        raise typer.Exit(1)

    if not text.strip():
        rprint("[yellow]No text content found in this file.[/]")
        raise typer.Exit()

    truncated = text[:max_chars]
    if len(text) > max_chars:
        truncated += f"\n\n[dim]… {len(text) - max_chars} more characters (use --max to increase)[/]"

    # Use syntax highlighting for code files
    code_exts = {".py", ".js", ".ts", ".json", ".yaml", ".yml", ".html", ".css",
                 ".sh", ".sql", ".xml", ".toml", ".ini", ".cpp", ".c", ".java", ".go", ".rs"}
    if p.suffix.lower() in code_exts:
        lang = p.suffix.lstrip(".")
        Console().print(Syntax(truncated, lang, theme="monokai", line_numbers=True, word_wrap=True))
    else:
        Console().print(truncated)

    Console().print(Rule(style="dim"))
    rprint(f"[dim]Path: {path}[/]")


# clear
@cli.command(name="clear")
def clear_index():
    """Wipe all indexed data (ChromaDB + SQLite) for a fresh start."""
    from embeddings.vector_store import VectorStore
    from embeddings.metadata_db import MetadataDB

    confirm = typer.confirm("⚠️  This will delete ALL indexed files and vectors. Continue?")
    if not confirm:
        rprint("[dim]Aborted.[/]")
        raise typer.Exit()

    vs = VectorStore()
    db = MetadataDB()
    vs.clear_all()
    db.clear_all()
    rprint("[bold green]✅ Index cleared.[/] Ready for a fresh start.")


if __name__ == "__main__":
    cli()
