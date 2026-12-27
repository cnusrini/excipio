# SPDX-License-Identifier: Apache-2.0
"""Run with the same arguments as `excipio bench`."""

import sys

from excipio.cli import app

app(["bench", *sys.argv[1:]])
