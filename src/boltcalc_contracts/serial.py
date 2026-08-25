"""Wire format for contract dataclasses: JSON-safe dicts + version migration.

Generic, introspection-driven, stdlib-only.  Supported field types:
dataclasses, float/int/bool/str/None, X | None, tuple[X, ...],
tuple[str, float] (fixed pairs), dict[str, float] / dict[str, str].

Top-level types carry a ``format_version`` field; ``from_json_dict`` runs any
registered migrations before construction so old persisted blobs (e.g. NX
attributes written by an earlier release) keep loading.
"""

from __future__ import annotations

import dataclasses
import types
import typing
from typing import Any, Callable, TypeVar

T = TypeVar("T")

# {(cls_name, from_version): migration(dict) -> dict bumped one version}
_MIGRATIONS: dict[tuple[str, int], Callable[[dict], dict]] = {}


def register_migration(cls_name: str, from_version: int,
                       fn: Callable[[dict], dict]) -> None:
    _MIGRATIONS[(cls_name, from_version)] = fn


def to_json_dict(obj: Any) -> Any:
    """Dataclass instance -> JSON-safe structure (dicts/lists/primitives)."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {f.name: to_json_dict(getattr(obj, f.name))
                for f in dataclasses.fields(obj)}
    if isinstance(obj, (list, tuple)):
        return [to_json_dict(v) for v in obj]
    if isinstance(obj, dict):
        return {str(k): to_json_dict(v) for k, v in obj.items()}
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    raise TypeError(f"unserializable type {type(obj).__name__}: {obj!r}")


def from_json_dict(cls: type[T], data: dict) -> T:
    """JSON dict -> dataclass instance, applying registered migrations."""
    data = _migrate(cls, dict(data))
    return _build(cls, data)


def _migrate(cls: type, data: dict) -> dict:
    current = data.get("format_version")
    if not isinstance(current, int):
        return data
    target = _declared_format_version(cls)
    while target is not None and current < target:
        fn = _MIGRATIONS.get((cls.__name__, current))
        if fn is None:
            raise ValueError(
                f"{cls.__name__} format_version {current} has no migration "
                f"path to {target}")
        data = fn(data)
        if data.get("format_version") == current:
            raise ValueError(
                f"migration for {cls.__name__} v{current} did not bump version")
        current = data["format_version"]
    return data


def _declared_format_version(cls: type) -> int | None:
    for f in dataclasses.fields(cls):
        if f.name == "format_version":
            if f.default is not dataclasses.MISSING:
                return int(f.default)
    return None


def _build(tp: Any, value: Any) -> Any:
    if value is None:
        return None

    origin = typing.get_origin(tp)

    # X | None  /  Optional[X]
    if origin in (typing.Union, types.UnionType):
        args = [a for a in typing.get_args(tp) if a is not type(None)]
        if len(args) != 1:
            raise TypeError(f"unsupported union {tp}")
        return _build(args[0], value)

    if dataclasses.is_dataclass(tp):
        hints = typing.get_type_hints(tp)
        if not isinstance(value, dict):
            raise TypeError(f"expected dict for {tp.__name__}, got {type(value).__name__}")
        known = {f.name for f in dataclasses.fields(tp)}
        kwargs = {k: _build(hints[k], v) for k, v in value.items() if k in known}
        return tp(**kwargs)

    if origin is tuple:
        args = typing.get_args(tp)
        if len(args) == 2 and args[1] is Ellipsis:
            return tuple(_build(args[0], v) for v in value)
        return tuple(_build(a, v) for a, v in zip(args, value))

    if origin is dict:
        _, vt = typing.get_args(tp)
        return {str(k): _build(vt, v) for k, v in value.items()}

    if tp is float:
        return float(value)
    if tp is int:
        return int(value)
    if tp is bool:
        return bool(value)
    if tp is str:
        return str(value)
    if tp is Any:
        return value
    raise TypeError(f"unsupported field type {tp!r}")
