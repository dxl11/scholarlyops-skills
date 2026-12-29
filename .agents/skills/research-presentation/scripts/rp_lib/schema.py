"""Minimal JSON Schema subset validator used by this skill.

Supported keywords: type, required, properties, items, enum, minItems,
additionalProperties, and local ``$defs`` / ``$ref``.
"""

from __future__ import annotations

from typing import Any

from .errors import ResearchPresentationError


def _resolve_ref(schema: dict, root: dict) -> dict:
    """解析本地 $ref。

    Args:
        schema: 当前 schema 节点。
        root: 根 schema。

    Returns:
        解析后的 schema 节点。

    Raises:
        ResearchPresentationError: $ref 无法解析。
    """
    ref = schema.get("$ref")
    if not ref:
        return schema
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise ResearchPresentationError(
            f"Unsupported $ref: {ref}",
            code="SCHEMA_REF_UNSUPPORTED",
        )
    node: Any = root
    for part in ref[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            raise ResearchPresentationError(
                f"Unresolvable $ref: {ref}",
                code="SCHEMA_REF_MISSING",
            )
        node = node[part]
    if not isinstance(node, dict):
        raise ResearchPresentationError(
            f"$ref does not point to an object: {ref}",
            code="SCHEMA_REF_INVALID",
        )
    return node


def _check_type(value: Any, expected: str) -> bool:
    """检查 JSON 类型。

    Args:
        value: 实例值。
        expected: schema type 字符串。

    Returns:
        是否匹配。
    """
    mapping = {
        "object": dict,
        "array": list,
        "string": str,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
        "null": type(None),
    }
    py_type = mapping.get(expected)
    if py_type is None:
        return True
    if expected == "number" and isinstance(value, bool):
        return False
    if expected == "integer" and isinstance(value, bool):
        return False
    return isinstance(value, py_type)


def validate_instance(instance: Any, schema: dict, root: dict | None = None, path: str = "$") -> list[str]:
    """按受支持的 JSON Schema 子集校验实例。

    Args:
        instance: 待校验对象。
        schema: schema 节点。
        root: 根 schema；缺省为 schema 自身。
        path: 当前 JSON 路径，用于错误定位。

    Returns:
        错误信息列表；空列表表示通过。
    """
    root = root or schema
    schema = _resolve_ref(schema, root)
    errors: list[str] = []

    expected_type = schema.get("type")
    if isinstance(expected_type, str) and not _check_type(instance, expected_type):
        errors.append(f"{path}: expected type {expected_type}")
        return errors

    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: value {instance!r} not in enum")

    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{path}: missing required property '{key}'")
        properties = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        for key, value in instance.items():
            child_path = f"{path}.{key}"
            if key in properties:
                errors.extend(validate_instance(value, properties[key], root, child_path))
            elif additional is False:
                errors.append(f"{child_path}: additional property not allowed")
            elif isinstance(additional, dict):
                errors.extend(validate_instance(value, additional, root, child_path))

    if isinstance(instance, list):
        min_items = schema.get("minItems")
        if isinstance(min_items, int) and len(instance) < min_items:
            errors.append(f"{path}: expected at least {min_items} items")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(instance):
                errors.extend(
                    validate_instance(item, item_schema, root, f"{path}[{index}]")
                )
    return errors


def assert_valid(instance: Any, schema: dict) -> None:
    """校验失败时抛出统一异常。

    Args:
        instance: 待校验对象。
        schema: schema。

    Raises:
        ResearchPresentationError: 校验失败。
    """
    errors = validate_instance(instance, schema)
    if errors:
        raise ResearchPresentationError(
            "JSON Schema validation failed",
            code="SCHEMA_INVALID",
            details={"errors": errors[:50], "error_count": len(errors)},
        )
