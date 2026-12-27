# SPDX-License-Identifier: Apache-2.0
"""Unambiguous legacy package NDC normalization."""

import re

from excipio.exceptions import InvalidNDCError


def normalize_ndc(value: str) -> str:
    """Return NDC-11; bare NDC-10 is ambiguous and must retain its hyphens."""
    value = value.strip()
    if re.fullmatch(r"[0-9]{11}", value):
        return value
    parts = value.split("-")
    if tuple(map(len, parts)) in {(4, 4, 2), (5, 3, 2), (5, 4, 1), (5, 4, 2)} and all(
        re.fullmatch(r"[0-9]+", p) for p in parts
    ):
        return "".join(p.zfill(n) for p, n in zip(parts, (5, 4, 2), strict=True))
    raise InvalidNDCError(f"Invalid or ambiguous package NDC: {value!r}; use hyphens or NDC-11")
