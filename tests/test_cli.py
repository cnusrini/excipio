# SPDX-License-Identifier: Apache-2.0
import json

import pytest
from typer.testing import CliRunner

from excipio.cli import app

runner = CliRunner()


def test_help():
    for command in ([], ["--help"], ["compile", "--help"], ["screen", "--help"]):
        result = runner.invoke(app, command)
        assert result.exit_code in (0, 2)
        assert "Usage" in result.output


def test_cli_workflow(source, tmp_path):
    path = str(tmp_path / "bundle")
    result = runner.invoke(app, ["compile", str(source), path, "--release-date", "2026-12-25"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["counts"]["products"] == 3
    result = runner.invoke(app, ["inspect", "--bundle", path, "--verify"])
    assert result.exit_code == 0
    assert json.loads(result.stdout)["schema_version"] == "1"
    result = runner.invoke(app, ["inspect", "--bundle", path, "--ndc", "12345-1234-01"])
    assert result.exit_code == 0
    assert json.loads(result.stdout)[0]["name"] == "Synthetic cream"
    result = runner.invoke(
        app, ["screen", "12345-1234-01", "-a", "PG", "-b", path, "--no-cross-reactors"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)[0]["status"] == "FLAGGED"
    result = runner.invoke(app, ["alternatives", "12345-1234-01", "-a", "PG", "-b", path])
    assert result.exit_code == 0, result.output
    assert len(json.loads(result.stdout)) == 1
    result = runner.invoke(
        app, ["bench", str(source), "--release-date", "2026-12-25", "--iterations", "2"]
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["batch_size"] == 3


@pytest.mark.parametrize(
    "args",
    [
        ["compile", "missing", "out", "--release-date", "2026-12-25"],
        ["inspect", "-b", "missing"],
        ["screen", "12345123401", "-a", "PG", "-b", "missing"],
        ["alternatives", "12345123401", "-a", "PG", "-b", "missing"],
        ["bench", "missing", "--release-date", "2026-12-25"],
        ["bench", ".", "--release-date", "2026-12-25", "--iterations", "0"],
    ],
)
def test_errors_are_nonzero(args):
    result = runner.invoke(app, args)
    assert result.exit_code == 2, result.output
    assert "Error:" in result.output
