from __future__ import annotations

import pandas as pd
import pytest

from datarecon.sql_adapter import SqlParseError, dataframe_to_sql_dump, parse_sql_dump


def test_round_trip_with_create_and_column_list():
    frame = pd.DataFrame(
        {
            "order_id": ["O-1", "O-2"],
            "customer": ["Alice", "Bob"],
            "amount": ["100", "200"],
            "status": ["paid", "pending"],
        }
    )
    dump = dataframe_to_sql_dump(frame)
    parsed = parse_sql_dump(dump)
    assert list(parsed.columns) == list(frame.columns)
    assert parsed.fillna("").to_dict("records") == frame.fillna("").to_dict("records")


def test_insert_without_column_list_uses_create_columns():
    dump = """CREATE TABLE orders (order_id TEXT, customer TEXT, amount TEXT, status TEXT);
INSERT INTO orders VALUES ('O-1', 'Alice', '100', 'paid'), ('O-2', 'Bob', '200', 'pending');
"""
    parsed = parse_sql_dump(dump)
    assert list(parsed.columns) == ["order_id", "customer", "amount", "status"]
    assert len(parsed) == 2


def test_quoted_comma_and_escaped_quote():
    dump = """INSERT INTO orders (order_id, customer, amount, status) VALUES
('O-1', 'Alice, Inc.', '100', 'paid'),
('O-2', 'Bob''s Shop', '200', 'pending');
"""
    parsed = parse_sql_dump(dump)
    assert parsed.loc[0, "customer"] == "Alice, Inc."
    assert parsed.loc[1, "customer"] == "Bob's Shop"


def test_null_and_empty_string_are_distinct():
    dump = """CREATE TABLE orders (order_id TEXT, customer TEXT, amount TEXT, status TEXT);
INSERT INTO orders VALUES ('O-1', NULL, '', 'paid');
"""
    parsed = parse_sql_dump(dump)
    assert parsed.loc[0, "customer"] is None
    assert parsed.loc[0, "amount"] == ""


def test_multiple_tables_rejected():
    dump = """INSERT INTO a (id) VALUES ('1');
INSERT INTO b (id) VALUES ('2');
"""
    with pytest.raises(SqlParseError):
        parse_sql_dump(dump)


def test_unsupported_statement_rejected():
    with pytest.raises(SqlParseError):
        parse_sql_dump("SELECT * FROM orders;")
