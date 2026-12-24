"""Run a numbered SQL file: substitute parameters, execute statements, evaluate checks.

A statement that starts with ``-- @check <name>`` is a reconciliation check: it must return
zero rows. Every other statement is executed in order. Statements end with ``;`` at a line end.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

PARAM = re.compile(r"\{\{(\w+)\}\}")
CHECK = re.compile(r"^\s*--\s*@check\s+(\S+)", re.M)


@dataclass
class CheckResult:
    name: str
    rows: list

    @property
    def passed(self) -> bool:
        return not self.rows


def render(sql: str, params: dict) -> str:
    def sub(match):
        key = match.group(1)
        if key not in params:
            raise KeyError(f"missing SQL parameter {key!r}")
        return str(params[key]).replace("\\", "/").replace("'", "''")

    return PARAM.sub(sub, sql)


def statements(sql: str) -> list[str]:
    return [
        s
        for s in re.split(r";[ \t]*(?:\r?\n|$)", sql)
        if s.strip()
        and any(ln.strip() and not ln.strip().startswith("--") for ln in s.splitlines())
    ]


def run_sql_file(con, path: Path, params: dict) -> list[CheckResult]:
    checks: list[CheckResult] = []
    for stmt in statements(render(path.read_text(encoding="utf-8"), params)):
        match = CHECK.search(stmt)
        if match:
            checks.append(CheckResult(match.group(1), con.execute(stmt).fetchall()))
        else:
            con.execute(stmt)
    return checks
