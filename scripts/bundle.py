#!/usr/bin/env python3
"""Bundle modular Xray-core JSON Schemas into a single Draft-07 schema."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = REPO_ROOT / "schemas"
ROOT_SCHEMA_PATH = SCHEMAS_DIR / "xray-config.schema.json"
DIST_SCHEMA_PATH = REPO_ROOT / "dist" / "xray-config.schema.json"
DIST_SCHEMA_ID = (
    "https://raw.githubusercontent.com/YolineWu/xray-config-schema/"
    "main/dist/xray-config.schema.json"
)


def definition_key_for_path(schema_path: Path) -> str:
    """Return the definitions key for a module schema file path."""
    name = schema_path.name
    if name.endswith(".schema.json"):
        return name[: -len(".schema.json")]
    return schema_path.stem


def _is_external_ref(ref: str) -> bool:
    """Return True if a $ref targets a remote or non-file URI."""
    return ref.startswith(("http://", "https://", "urn:"))


def _resolve_local_ref(
    ref: str,
    current_file: Path,
    definitions: dict[str, Any],
    loading: set[Path],
) -> str:
    """Load a referenced local schema into definitions and return its $ref."""
    if ref.startswith("#"):
        return ref

    file_part, _, fragment = ref.partition("#")
    target_path = (current_file.parent / file_part).resolve()

    if not target_path.is_file():
        raise FileNotFoundError(
            f"Referenced schema not found: {ref!r} (from {current_file})"
        )

    def_key = definition_key_for_path(target_path)
    if def_key not in definitions:
        if target_path in loading:
            raise ValueError(f"Circular $ref detected involving {target_path}")
        loading.add(target_path)
        try:
            with target_path.open("r", encoding="utf-8") as fh:
                target_schema = json.load(fh)
            inlined = _inline_schema(target_schema, target_path, definitions, loading)
            inlined.pop("$schema", None)
            inlined.pop("$id", None)
            definitions[def_key] = inlined
        finally:
            loading.remove(target_path)

    if fragment:
        clean_fragment = fragment.lstrip("/")
        return f"#/definitions/{def_key}/{clean_fragment}"
    return f"#/definitions/{def_key}"


def _inline_schema(
    node: Any,
    current_file: Path,
    definitions: dict[str, Any],
    loading: set[Path],
) -> Any:
    """Recursively rewrite local $ref values inside a schema node."""
    if isinstance(node, list):
        return [
            _inline_schema(item, current_file, definitions, loading) for item in node
        ]
    if not isinstance(node, dict):
        return copy.deepcopy(node)

    result: dict[str, Any] = {}
    for key, value in node.items():
        if key == "$ref" and isinstance(value, str) and not _is_external_ref(value):
            result[key] = _resolve_local_ref(value, current_file, definitions, loading)
        else:
            result[key] = _inline_schema(value, current_file, definitions, loading)
    return result


def build_bundled_schema(root_schema_path: Path = ROOT_SCHEMA_PATH) -> dict[str, Any]:
    """Build and return the bundled Draft-07 schema dictionary."""
    with root_schema_path.open("r", encoding="utf-8") as fh:
        root_schema = json.load(fh)

    definitions: dict[str, Any] = {}
    loading: set[Path] = {root_schema_path.resolve()}

    bundled = _inline_schema(root_schema, root_schema_path.resolve(), definitions, loading)
    bundled["$id"] = DIST_SCHEMA_ID

    existing_defs = bundled.get("definitions")
    merged_defs: dict[str, Any] = {}
    if isinstance(existing_defs, dict):
        merged_defs.update(existing_defs)
    for key in sorted(definitions):
        merged_defs[key] = definitions[key]

    if merged_defs:
        bundled["definitions"] = merged_defs

    return bundled


def render_bundled_json(root_schema_path: Path = ROOT_SCHEMA_PATH) -> str:
    """Render the bundled schema deterministically as formatted JSON."""
    bundled = build_bundled_schema(root_schema_path)
    return json.dumps(bundled, indent=2, ensure_ascii=False) + "\n"


def check_bundle(
    root_schema_path: Path = ROOT_SCHEMA_PATH,
    dist_schema_path: Path = DIST_SCHEMA_PATH,
) -> tuple[bool, str]:
    """Check whether dist schema exists and matches the freshly bundled output."""
    expected = render_bundled_json(root_schema_path)
    if not dist_schema_path.is_file():
        return False, f"Missing bundled schema: {dist_schema_path}"

    actual = dist_schema_path.read_text(encoding="utf-8")
    if actual != expected:
        return (
            False,
            f"Bundled schema is out of date: {dist_schema_path}. "
            "Run 'python3 scripts/bundle.py' to regenerate.",
        )
    return True, f"Bundled schema is up to date: {dist_schema_path}"


def main() -> int:
    """CLI entry point for bundling or checking the bundled schema."""
    parser = argparse.ArgumentParser(
        description="Bundle modular Xray-core JSON Schemas into dist/xray-config.schema.json."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that dist/xray-config.schema.json is up to date without writing.",
    )
    args = parser.parse_args()

    if args.check:
        ok, message = check_bundle()
        print(message)
        return 0 if ok else 1

    rendered = render_bundled_json()
    DIST_SCHEMA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DIST_SCHEMA_PATH.write_text(rendered, encoding="utf-8")
    print(f"Generated {DIST_SCHEMA_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
