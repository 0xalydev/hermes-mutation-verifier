"""CLI interface for Hermes Mutation Verifier."""

from __future__ import annotations

from pathlib import Path
import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from rich.table import Table

from hermes_mutation.mutator import generate_mutants_for_source
from hermes_mutation.reporter import generate_markdown_matrix
from hermes_mutation.runner import run_mutation_suite

console = Console()


@click.group()
def main():
    """Hermes Mutation Verifier — Autonomous mutation-testing and regression assurance engine."""
    pass


@main.command()
@click.option("--file", "-f", "target_file", required=True, type=click.Path(exists=True), help="Source file to mutate.")
@click.option("--test", "-t", "test_cmd", required=True, type=str, help="Test command to run (e.g. 'pytest tests/test_foo.py').")
@click.option("--output", "-o", "output_file", default="mutation_report.md", type=click.Path(), help="Markdown report output path.")
def audit(target_file: str, test_cmd: str, output_file: str):
    """Synthesize mutants for target file and verify test suite kills them."""
    path = Path(target_file).resolve()
    console.print(
        Panel.fit(
            f"[bold cyan]Hermes Mutation Verifier[/bold cyan]\n"
            f"[dim]Powered by Nous Research Hermes Agent Assurance Framework[/dim]\n\n"
            f"🎯 Target Source : [green]{path.name}[/green]\n"
            f"🧪 Test Command  : [yellow]{test_cmd}[/yellow]",
            border_style="cyan",
        )
    )

    source_code = path.read_text(encoding="utf-8")
    mutants = generate_mutants_for_source(source_code)

    if not mutants:
        console.print("[bold yellow]No mutable comparison/boolean/return AST nodes found in source file.[/bold yellow]")
        return

    console.print(f"[bold]Synthesized [cyan]{len(mutants)}[/cyan] targeted mutants across source AST.[/bold]\n")

    results = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Evaluating mutants...", total=len(mutants))

        def progress_cb(idx, total, res):
            results.append(res)
            progress.update(task, advance=1, description=f"[cyan]Evaluated mutant {res.mutant.mutant_id} ({res.status})...")

        run_mutation_suite(
            target_file=path,
            mutants=mutants,
            test_command=test_cmd,
            on_progress=progress_cb,
        )

    # Print summary table in terminal
    table = Table(title=f"Mutation Results: {path.name}", border_style="dim")
    table.add_column("ID", style="bold cyan")
    table.add_column("Type", style="magenta")
    table.add_column("Line", style="dim")
    table.add_column("Status", style="bold")
    table.add_column("Duration", justify="right")

    killed = sum(1 for r in results if r.status == "KILLED")
    survived = sum(1 for r in results if r.status == "SURVIVED")

    for r in results:
        status_style = "green" if r.status == "KILLED" else "red" if r.status == "SURVIVED" else "yellow"
        table.add_row(
            r.mutant.mutant_id,
            r.mutant.mutation_type,
            f"L{r.mutant.line_number}",
            f"[{status_style}]{r.status}[/{status_style}]",
            f"{r.duration_seconds}s",
        )

    console.print(table)

    score = (killed / len(results) * 100) if results else 0.0
    score_color = "green" if score >= 80 else "yellow" if score >= 50 else "red"
    console.print(f"\n[bold]Final Mutation Score:[/bold] [{score_color}]{score:.1f}%[/{score_color}] ({killed}/{len(results)} killed)\n")

    # Generate Markdown report
    md_content = generate_markdown_matrix(results, path.name, test_cmd)
    Path(output_file).write_text(md_content, encoding="utf-8")
    console.print(f"📄 Markdown matrix saved to [bold cyan]{output_file}[/bold cyan]")


if __name__ == "__main__":
    main()
