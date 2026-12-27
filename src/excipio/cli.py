# SPDX-License-Identifier: Apache-2.0
"""Offline Typer CLI. JSON goes to stdout; actionable errors go to stderr."""

import json
from pathlib import Path
from typing import Annotated, Any

import typer
from rich.console import Console

from excipio.benchmark import benchmark
from excipio.compiler import compile_bundle
from excipio.engine import ExcipioEngine
from excipio.exceptions import ExcipioError
from excipio.substitution import find_alternatives

app = typer.Typer(
    no_args_is_help=True, help="Offline SPL ingredient and contact-allergen auditing."
)
Allergens = Annotated[list[str], typer.Option("--allergen", "-a", help="Repeat for each allergen")]
Bundle = Annotated[Path, typer.Option("--bundle", "-b")]


def _emit(value: Any) -> None:
    typer.echo(json.dumps(value, indent=2))


def _error(exc: Exception) -> None:
    Console(stderr=True).print(f"Error: {exc}", markup=False)
    raise typer.Exit(2)


@app.command("compile")
def compile_command(
    source: Path,
    output: Path,
    release_date: Annotated[str, typer.Option("--release-date")],
    force: bool = False,
) -> None:
    """Compile XML/ZIP inputs; require an explicit source release date."""
    try:
        _emit(compile_bundle(source, output, dailymed_release_date=release_date, force=force))
    except (ExcipioError, OSError, ValueError) as exc:
        _error(exc)


@app.command("inspect")
def inspect_command(bundle: Bundle, ndc: str | None = None, verify: bool = False) -> None:
    """Inspect provenance, or product data for an NDC; optionally verify hashes."""
    try:
        with ExcipioEngine.load(bundle, verify_integrity=verify) as engine:
            _emit([p.model_dump() for p in engine.inspect_ndc(ndc)] if ndc else engine.manifest)
    except (ExcipioError, OSError, ValueError) as exc:
        _error(exc)


@app.command("screen")
def screen_command(
    ndcs: list[str],
    allergens: Allergens,
    bundle: Bundle,
    cross_reactors: bool = True,
    ontology: Path | None = None,
) -> None:
    """Screen one or more package NDCs, preserving input order."""
    try:
        with ExcipioEngine.load(bundle, ontology=ontology) as engine:
            _emit(
                [
                    r.model_dump()
                    for r in engine.screen_medication_list(ndcs, allergens, cross_reactors)
                ]
            )
    except (ExcipioError, OSError, ValueError) as exc:
        _error(exc)


@app.command("alternatives")
def alternatives_command(
    ndc: str,
    allergens: Allergens,
    bundle: Bundle,
    cross_reactors: bool = True,
    ontology: Path | None = None,
) -> None:
    """List same-formulation candidates; therapeutic equivalence is unverified."""
    try:
        with ExcipioEngine.load(bundle, ontology=ontology) as engine:
            _emit(
                [
                    r.model_dump()
                    for r in find_alternatives(
                        engine, ndc, allergens, include_cross_reactors=cross_reactors
                    )
                ]
            )
    except (ExcipioError, OSError, ValueError) as exc:
        _error(exc)


@app.command("bench")
def bench_command(
    source: Path,
    release_date: Annotated[str, typer.Option("--release-date")],
    iterations: int = 20,
) -> None:
    """Measure compile, load, and warm ten-NDC batch query times."""
    try:
        _emit(benchmark(source, release_date, iterations))
    except (ExcipioError, OSError, ValueError) as exc:
        _error(exc)


if __name__ == "__main__":
    app()
