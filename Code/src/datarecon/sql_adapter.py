"""Restricted SQL-dump ingestion for the individual study.

This module parses a single-table dump containing CREATE TABLE and
INSERT INTO ... VALUES statements, without connecting to a database or
executing SQL.
"""
from __future__ import annotations

import re
from typing import Any

import pandas as pd


class SqlParseError(ValueError):
    """Raised when a dump is outside the supported subset."""


def _strip_comments(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    sql = re.sub(r"--[^\n]*", "", sql)
    return sql


def _split_top_level(text: str) -> list[str]:
    parts: list[str] = []
    start = 0
    depth = 0
    quote = False
    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "'":
                if i + 1 < len(text) and text[i + 1] == "'":
                    i += 2
                    continue
                quote = False
            i += 1
            continue
        if ch == "'":
            quote = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(text[start:i])
            start = i + 1
        i += 1
    if quote or depth != 0:
        raise SqlParseError("Unbalanced quote or parenthesis in SQL value list.")
    parts.append(text[start:])
    return parts


def _parse_atom(token: str) -> Any:
    token = token.strip()
    if not token:
        raise SqlParseError("Empty SQL value.")
    if token.upper() == "NULL":
        return None
    if len(token) >= 2 and token[0] == "'" and token[-1] == "'":
        return token[1:-1].replace("''", "'")
    if len(token) >= 2 and token[0] == '"' and token[-1] == '"':
        return token[1:-1].replace('""', '"')
    return token


def _column_name(definition: str) -> str | None:
    text = definition.strip()
    if not text:
        return None
    upper = text.upper()
    if upper.startswith(("PRIMARY ", "UNIQUE ", "KEY ", "CONSTRAINT ", "FOREIGN ", "CHECK ")):
        return None
    return text.split()[0].strip('"[]')


def parse_sql_dump(sql_text: str) -> pd.DataFrame:
    """Parse a restricted single-table SQL dump into a DataFrame."""
    text = _strip_comments(sql_text).strip()
    if not text:
        raise SqlParseError("Empty SQL file.")

    create_match = re.search(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?\"?([A-Za-z_][\w]*)\"?\s*\((.*?)\)\s*;",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    create_table = None
    create_columns: list[str] = []
    if create_match:
        create_table = create_match.group(1)
        for definition in _split_top_level(create_match.group(2)):
            name = _column_name(definition)
            if name:
                create_columns.append(name)

    insert_matches = list(
        re.finditer(
            r"INSERT\s+INTO\s+\"?([A-Za-z_][\w]*)\"?\s*(?:\(([^)]*)\))?\s*VALUES\s*(.*?);",
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )
    )
    if not insert_matches:
        raise SqlParseError("No supported INSERT INTO ... VALUES statement found.")

    logical_table = create_table
    columns: list[str] | None = None
    rows: list[dict[str, Any]] = []

    for match in insert_matches:
        table = match.group(1)
        if logical_table is None:
            logical_table = table
        elif table.lower() != logical_table.lower():
            raise SqlParseError("Multiple tables are not supported.")

        if match.group(2) is not None:
            local_columns = [c.strip().strip('"[]') for c in match.group(2).split(",")]
        elif create_columns:
            local_columns = create_columns
        else:
            raise SqlParseError("INSERT has no column list and no CREATE TABLE columns.")

        if any(not c for c in local_columns):
            raise SqlParseError("Empty column name in INSERT.")
        if columns is None:
            columns = local_columns
        elif columns != local_columns:
            raise SqlParseError("INSERT statements use different column orders.")

        value_text = match.group(3)
        i = 0
        n = len(value_text)
        while i < n:
            while i < n and (value_text[i].isspace() or value_text[i] == ","):
                i += 1
            if i >= n:
                break
            if value_text[i] != "(":
                raise SqlParseError("Expected '(' before SQL values.")
            depth = 1
            j = i + 1
            quote = False
            while j < n:
                ch = value_text[j]
                if quote:
                    if ch == "'":
                        if j + 1 < n and value_text[j + 1] == "'":
                            j += 2
                            continue
                        quote = False
                    j += 1
                    continue
                if ch == "'":
                    quote = True
                elif ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            if depth != 0:
                raise SqlParseError("Unbalanced value group.")
            group = value_text[i + 1:j]
            values = [_parse_atom(v) for v in _split_top_level(group)]
            if len(values) != len(local_columns):
                raise SqlParseError("Value count does not match column count.")
            rows.append(dict(zip(local_columns, values)))
            i = j + 1

    if columns is None or not rows:
        raise SqlParseError("Dump contains no data rows.")
    return pd.DataFrame(rows, columns=columns)


def _sql_literal(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "NULL"
    text = str(value)
    return "'" + text.replace("'", "''") + "'"


def dataframe_to_sql_dump(
    frame: pd.DataFrame,
    *,
    table: str = "orders",
    include_create_table: bool = True,
    include_column_list: bool = True,
) -> str:
    """Serialise a DataFrame as a supported single-table SQL dump."""
    columns = [str(c) for c in frame.columns]
    if not columns:
        raise ValueError("DataFrame has no columns.")
    body: list[str] = []
    if include_create_table:
        defs = ",\n  ".join(f"{c} TEXT" for c in columns)
        body.append(f"CREATE TABLE {table} (\n  {defs}\n);")
    col_sql = f" ({', '.join(columns)})" if include_column_list else ""
    value_groups = []
    for _, row in frame.iterrows():
        value_groups.append("(" + ", ".join(_sql_literal(row[c]) for c in columns) + ")")
    if not value_groups:
        raise ValueError("Cannot serialise an empty DataFrame.")
    body.append(f"INSERT INTO {table}{col_sql} VALUES\n" + ",\n".join(value_groups) + ";")
    return "\n".join(body) + "\n"
