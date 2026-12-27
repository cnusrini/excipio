# SPDX-License-Identifier: Apache-2.0
"""Reproducible local benchmark; no timing assertions in CI."""

import platform
import statistics
import tempfile
import time
from importlib.metadata import version
from pathlib import Path
from typing import Any

from excipio.compiler import compile_bundle
from excipio.engine import ExcipioEngine


def benchmark(source: Path, release_date: str, iterations: int = 20) -> dict[str, Any]:
    if iterations < 1:
        raise ValueError("iterations must be positive")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "bundle"
        start = time.perf_counter()
        manifest = compile_bundle(source, path, dailymed_release_date=release_date)
        compile_seconds = time.perf_counter() - start
        start = time.perf_counter()
        engine = ExcipioEngine.load(path)
        load_ms = (time.perf_counter() - start) * 1000
        with engine:
            ndcs = [ndc for p in engine.products() for ndc in p.ndcs][:10]
            if not ndcs:
                raise ValueError("Benchmark needs products with package NDCs")
            engine.screen_medication_list(ndcs, ["propylene glycol"])
            elapsed = []
            for _ in range(iterations):
                start = time.perf_counter()
                engine.screen_medication_list(ndcs, ["propylene glycol"])
                elapsed.append((time.perf_counter() - start) * 1000)
        return {
            "python": platform.python_version(),
            "versions": {
                name: version(name)
                for name in ("excipio", "duckdb", "pyarrow", "lxml", "pydantic", "typer", "PyYAML")
            },
            "platform": platform.platform(),
            "compile_seconds": compile_seconds,
            "load_ms": load_ms,
            "labels_per_second": int(manifest["parsed_xml_count"]) / compile_seconds,
            "batch_size": len(ndcs),
            "iterations": iterations,
            "warm_batch_median_ms": statistics.median(elapsed),
            "warm_batch_max_ms": max(elapsed),
            "source_manifest": manifest["sources"],
            "dailymed_release_date": release_date,
        }
