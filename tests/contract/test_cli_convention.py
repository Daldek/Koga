"""The command line keeps the convention of the ecosystem (Nogat AGI §3, AGI-3.21).

The checks are Nogat's reference module, ``szkarpawa.nogat_cli``, which runs the program
as a user does. Koga has no old names: no release carried them.
"""

import sys

import pytest
from szkarpawa.nogat_cli import CHECKS, Program, problems

DAYS = ("--start", "2017-01-01", "--end", "2017-01-31")
PROGRAM = Program(
    tool="koga",
    argv=(sys.executable, "-m", "koga.cli"),
    call=("fields", "download", "--product", "gtsm", *DAYS, "--check"),
    single=("--product", "gtsm"),
    missing_file=("domain", "validate", "--config-file", "none.yaml"),
    write=("commands", "guide", "--format", "llms", "--output", "llms.txt"),
)


@pytest.mark.parametrize("check", CHECKS)
def test_the_program_keeps_the_convention(check):
    assert problems(PROGRAM, check) == []
