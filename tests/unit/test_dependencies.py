from __future__ import annotations

import importlib

import nautilus_trader
import pytest

from nautilus_moomoo import __version__ as package_version


@pytest.mark.parametrize(
    "module_name",
    ["cryptography", "httpx", "pydantic", "websockets"],
)
def test_moomoo_extra_dependencies_are_importable(module_name: str) -> None:
    importlib.import_module(module_name)


def test_package_version() -> None:
    assert package_version == "0.1.0"


def test_nautilus_trader_major_version() -> None:
    assert nautilus_trader.__version__.startswith("2.")
