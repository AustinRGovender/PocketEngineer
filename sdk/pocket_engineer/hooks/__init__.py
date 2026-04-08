"""PocketEngineer hook packages.

Hooks wrap agent/tool execution with cross-cutting concerns such as
audit logging and quality-gate enforcement.
"""

from .audit import AuditHook
from .quality_gates import QualityGateHook

__all__ = ["AuditHook", "QualityGateHook"]
