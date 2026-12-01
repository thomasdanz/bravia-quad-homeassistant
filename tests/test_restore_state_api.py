"""Guard: restore state goes through the public RestoreEntity API only."""

from __future__ import annotations

import ast
from pathlib import Path

INTEGRATION_DIR = Path(__file__).parents[1] / "custom_components" / "bravia_quad"
RESTORE_STATE_MODULE = "homeassistant.helpers.restore_state"
# RestoreStateData internals (e.g. ``last_states``, removed in HA 2026.11) are
# not public API; only these names may be imported from the module.
ALLOWED_IMPORTS = frozenset({"ExtraStoredData", "RestoredExtraData", "RestoreEntity"})


def _python_sources() -> list[Path]:
    return sorted(INTEGRATION_DIR.rglob("*.py"))


def test_integration_imports_only_public_restore_state_names() -> None:
    offenders: list[str] = []
    for path in _python_sources():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == RESTORE_STATE_MODULE:
                offenders.extend(
                    f"{path.name}: {alias.name}"
                    for alias in node.names
                    if alias.name not in ALLOWED_IMPORTS
                )
            elif isinstance(node, ast.Import):
                offenders.extend(
                    f"{path.name}: import {alias.name}"
                    for alias in node.names
                    if alias.name == RESTORE_STATE_MODULE
                )
    assert not offenders


def test_integration_does_not_access_restore_state_data_internals() -> None:
    offenders = [
        f"{path.name}:{node.lineno}"
        for path in _python_sources()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Attribute)
        and node.attr in {"last_states", "last_states_by_entity_id"}
    ]
    assert not offenders
