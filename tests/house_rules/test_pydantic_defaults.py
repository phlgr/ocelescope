"""A pydantic field must not default to a model instance (#95).

Use ``Field(default_factory=Model)``, so no two instances can ever share one
default object, whatever pydantic's copy semantics are.
"""

from __future__ import annotations

import importlib
import pkgutil

import pytest
from pydantic import BaseModel

PACKAGES = (
    "ocelescope",
    "ocelescope_backend",
    "ocelescope_module_filter",
    "ocelescope_module_ocel",
    "ocelescope_module_plugin",
)


def _import_all() -> None:
    for name in PACKAGES:
        package = importlib.import_module(name)
        for module in pkgutil.walk_packages(package.__path__, f"{name}."):
            importlib.import_module(module.name)


def _models(root: type[BaseModel] = BaseModel) -> set[type[BaseModel]]:
    found: set[type[BaseModel]] = set()
    for sub in root.__subclasses__():
        found.add(sub)
        found |= _models(sub)
    return found


def _shared_defaults() -> list[str]:
    _import_all()
    return sorted(
        f"{model.__module__}.{model.__qualname__}.{field_name}"
        for model in _models()
        if model.__module__.split(".")[0] in PACKAGES
        for field_name, field in model.model_fields.items()
        if isinstance(field.default, BaseModel)
    )


def test_no_model_instance_defaults() -> None:
    shared = _shared_defaults()
    if shared:
        pytest.fail(
            "Use Field(default_factory=...) instead of a model instance default:\n"
            + "\n".join(shared)
        )
