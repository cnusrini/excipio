# SPDX-License-Identifier: Apache-2.0
"""Public, actionable errors raised by excipio."""


class ExcipioError(Exception):
    """Base error for invalid inputs or unavailable data."""


class SPLParseError(ExcipioError):
    """An SPL document is malformed, unsafe, or missing its identity."""


class BundleValidationError(ExcipioError):
    """A bundle is incomplete, corrupt, or incompatible."""


class UnknownAllergenError(ExcipioError):
    """An allergen name cannot be resolved without guessing."""


class InvalidNDCError(ExcipioError):
    """An NDC is invalid or ambiguous."""
