#!/usr/bin/env python3
"""Validate Xray-core JSON Schemas, $ref links, dist bundle, and examples."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from bundle import DIST_SCHEMA_PATH, REPO_ROOT, SCHEMAS_DIR, check_bundle

EXAMPLES_DIR = REPO_ROOT / "examples"


def _load_json(path: Path) -> Any:
    """Parse a JSON file and return the decoded object."""
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _resolve_pointer(doc: Any, pointer: str) -> Any:
    """Resolve a JSON Pointer (e.g., '#/definitions/log') within a document."""
    if pointer in ("", "#"):
        return doc
    if not pointer.startswith("#/"):
        raise KeyError(f"Unsupported JSON Pointer: {pointer!r}")

    current = doc
    for raw_part in pointer[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list):
            index = int(part)
            current = current[index]
        else:
            raise KeyError(f"Pointer segment {part!r} not found in {pointer!r}")
    return current


def _collect_refs(node: Any) -> list[str]:
    """Collect all $ref strings inside a JSON schema tree."""
    refs: list[str] = []
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str):
            refs.append(ref)
        for value in node.values():
            refs.extend(_collect_refs(value))
    elif isinstance(node, list):
        for item in node:
            refs.extend(_collect_refs(item))
    return refs


def check_json_syntax() -> list[Path]:
    """Parse every JSON file under schemas/, dist/, and examples/."""
    json_files: list[Path] = []
    for base_dir in (SCHEMAS_DIR, DIST_SCHEMA_PATH.parent, EXAMPLES_DIR):
        if base_dir.exists():
            json_files.extend(sorted(base_dir.rglob("*.json")))

    for path in json_files:
        _load_json(path)
    return json_files


def check_schema_refs() -> int:
    """Verify every local $ref in schemas/ resolves to an existing file and pointer."""
    ref_count = 0
    for schema_path in sorted(SCHEMAS_DIR.rglob("*.json")):
        schema_doc = _load_json(schema_path)
        for ref in _collect_refs(schema_doc):
            if ref.startswith(("http://", "https://", "urn:")):
                continue
            ref_count += 1
            file_part, has_hash, fragment = ref.partition("#")
            target_doc = schema_doc
            target_path = schema_path
            if file_part:
                target_path = (schema_path.parent / file_part).resolve()
                if not target_path.is_file():
                    raise FileNotFoundError(
                        f"Broken $ref {ref!r} in {schema_path.relative_to(REPO_ROOT)}"
                    )
                target_doc = _load_json(target_path)
            if has_hash and fragment:
                try:
                    _resolve_pointer(target_doc, f"#{fragment}")
                except (KeyError, ValueError) as exc:
                    raise ValueError(
                        f"Broken $ref fragment {ref!r} in "
                        f"{schema_path.relative_to(REPO_ROOT)}: {exc}"
                    ) from exc
    return ref_count


def _matches_json_type(value: Any, expected_type: str) -> bool:
    """Check whether a Python value matches a JSON Schema primitive type."""
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected_type == "null":
        return value is None
    raise ValueError(f"Unsupported JSON Schema type: {expected_type!r}")


def _validate_subset(
    instance: Any,
    schema: Any,
    root_schema: dict[str, Any],
    path: str = "$",
) -> list[str]:
    """Validate an instance against a Draft-07 subset (fallback without jsonschema)."""
    if schema is True:
        return []
    if schema is False:
        return [f"{path}: value is disallowed by false schema"]
    if not isinstance(schema, dict):
        return [f"{path}: invalid schema node {schema!r}"]

    if "$ref" in schema:
        target = _resolve_pointer(root_schema, schema["$ref"])
        return _validate_subset(instance, target, root_schema, path)

    errors: list[str] = []

    if "oneOf" in schema:
        branch_matches = 0
        branch_errors: list[list[str]] = []
        for subschema in schema["oneOf"]:
            sub_errs = _validate_subset(instance, subschema, root_schema, path)
            if not sub_errs:
                branch_matches += 1
            else:
                branch_errors.append(sub_errs)
        if branch_matches != 1:
            errors.append(
                f"{path}: expected exactly 1 oneOf branch to match, got {branch_matches}"
            )
        return errors

    if "type" in schema:
        expected = schema["type"]
        allowed = expected if isinstance(expected, list) else [expected]
        if not any(_matches_json_type(instance, item) for item in allowed):
            errors.append(
                f"{path}: expected type {expected!r}, got {type(instance).__name__}"
            )
            return errors

    if isinstance(instance, dict):
        properties = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        for key, value in instance.items():
            child_path = f"{path}.{key}"
            if key in properties:
                errors.extend(
                    _validate_subset(value, properties[key], root_schema, child_path)
                )
            elif additional is False:
                errors.append(f"{child_path}: additional property {key!r} is not allowed")
            elif isinstance(additional, dict):
                errors.extend(
                    _validate_subset(value, additional, root_schema, child_path)
                )

    if isinstance(instance, list) and "items" in schema:
        items_schema = schema["items"]
        if isinstance(items_schema, dict):
            for idx, item in enumerate(instance):
                errors.extend(
                    _validate_subset(item, items_schema, root_schema, f"{path}[{idx}]")
                )

    return errors


def validate_examples(strict: bool) -> None:
    """Validate schemas and valid/invalid example configs."""
    dist_schema = _load_json(DIST_SCHEMA_PATH)
    valid_files = sorted((EXAMPLES_DIR / "valid").glob("*.json"))
    invalid_files = sorted((EXAMPLES_DIR / "invalid").glob("*.json"))

    if not valid_files:
        raise RuntimeError("No valid example files found under examples/valid/")
    if not invalid_files:
        raise RuntimeError("No invalid example files found under examples/invalid/")

    try:
        from jsonschema import Draft7Validator  # type: ignore[import-not-found]
    except ImportError:
        if strict:
            raise RuntimeError(
                "The 'jsonschema' package is required in --strict mode. "
                "Install it with: pip install jsonschema"
            )
        print(
            "Note: 'jsonschema' is not installed; using built-in Draft-07 subset "
            "validator. Install 'jsonschema' for full meta-schema checks."
        )
        for path in valid_files:
            errs = _validate_subset(_load_json(path), dist_schema, dist_schema)
            if errs:
                raise AssertionError(
                    f"Valid example failed validation ({path.name}): {errs}"
                )
        for path in invalid_files:
            errs = _validate_subset(_load_json(path), dist_schema, dist_schema)
            if not errs:
                raise AssertionError(
                    f"Invalid example unexpectedly passed validation ({path.name})"
                )
    else:
        for schema_path in sorted(SCHEMAS_DIR.rglob("*.json")):
            Draft7Validator.check_schema(_load_json(schema_path))
        Draft7Validator.check_schema(dist_schema)

        validator = Draft7Validator(dist_schema)
        for path in valid_files:
            errs = sorted(validator.iter_errors(_load_json(path)), key=lambda e: e.path)
            if errs:
                details = "; ".join(e.message for e in errs)
                raise AssertionError(
                    f"Valid example failed validation ({path.name}): {details}"
                )
        for path in invalid_files:
            errs = list(validator.iter_errors(_load_json(path)))
            if not errs:
                raise AssertionError(
                    f"Invalid example unexpectedly passed validation ({path.name})"
                )

    print(
        f"Validated {len(valid_files)} valid example(s) and "
        f"{len(invalid_files)} invalid example(s)."
    )


def main() -> int:
    """CLI entry point for repository validation."""
    parser = argparse.ArgumentParser(
        description="Validate Xray-core JSON Schemas, bundle freshness, and examples."
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Require the 'jsonschema' package for full Draft-07 meta-schema checks.",
    )
    args = parser.parse_args()

    json_files = check_json_syntax()
    print(f"Parsed {len(json_files)} JSON file(s) successfully.")

    ref_count = check_schema_refs()
    print(f"Verified {ref_count} local $ref link(s).")

    bundle_ok, bundle_msg = check_bundle()
    print(bundle_msg)
    if not bundle_ok:
        return 1

    validate_examples(strict=args.strict)
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
