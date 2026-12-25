"""The examples in the docstrings run: every module of Koga.

``pytest tests`` does not collect the docstrings of ``src/``; this test runs the
examples of every module of the package. A module with examples must run them all,
and none may fail.
"""

import doctest
import importlib
import pkgutil

import pytest

import koga

MODULES = ("koga",) + tuple(
    module.name for module in pkgutil.walk_packages(koga.__path__, "koga.")
)


def test_the_modules_are_found():
    assert {"koga.store", "koga.fields.planning", "koga.operations.fields"} <= set(
        MODULES
    )


@pytest.mark.parametrize("name", MODULES)
def test_the_examples_of_the_module_run(name, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module(name)

    found = doctest.testmod(module, optionflags=doctest.ELLIPSIS, verbose=False)

    assert found.failed == 0
