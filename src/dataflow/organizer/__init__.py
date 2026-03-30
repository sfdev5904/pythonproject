"""Smart File Organizer — strategy-based file categorization and organization."""

from dataflow.organizer.base import OrganizationRule
from dataflow.organizer.engine import OrganizeResult, OrganizerEngine
from dataflow.organizer.rules import ByDateCreated, ByExtension, ByFileSize, ByMimeType

__all__ = [
    "ByDateCreated",
    "ByExtension",
    "ByFileSize",
    "ByMimeType",
    "OrganizationRule",
    "OrganizeResult",
    "OrganizerEngine",
]
