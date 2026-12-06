"""Tests for CSV validation."""

import codecs
import io

from schemaguard.config import Config
from schemaguard.csv_validator import validate_csv


def _validate(data: bytes, **config_kwargs):
    return validate_csv(io.BytesIO(data), Config(**config_kwargs))


def test_valid_csv_returns_dataframe():
    result = _validate(b"id,name\n1,Alice\n2,Bob\n")
    assert result.ok is True
    assert result.metadata is not None
    assert result.metadata.row_count == 2
    assert result.metadata.column_count == 2
    assert result.metadata.encoding == "utf-8"
    assert list(result.dataframe.columns) == ["id", "name"]
    assert result.dataframe.shape == (2, 2)


def test_utf8_bom_is_stripped():
    result = _validate(codecs.BOM_UTF8 + b"id,name\n1,Alice\n")
    assert result.ok is True
    assert result.metadata.encoding == "utf-8-sig"
    assert result.metadata.header == ["id", "name"]


def test_empty_file_is_rejected():
    result = _validate(b"")
    assert result.ok is False
    assert result.errors[0].code == "E_FILE_EMPTY"


def test_header_only_csv_is_allowed_with_warning():
    result = _validate(b"id,name\n")
    assert result.ok is True
    assert result.metadata.row_count == 0
    assert result.dataframe.empty
    assert any(w.code == "W_NO_DATA_ROWS" for w in result.warnings)


def test_duplicate_header_is_rejected():
    result = _validate(b"id,id\n1,2\n")
    assert result.ok is False
    assert result.errors[0].code == "E_DUPLICATE_COLUMN"


def test_empty_header_is_rejected():
    result = _validate(b"id,,name\n1,2,3\n")
    assert result.ok is False
    assert result.errors[0].code == "E_EMPTY_HEADER"


def test_row_with_too_many_fields_is_rejected():
    result = _validate(b"id,name\n1,Alice,extra\n")
    assert result.ok is False
    assert result.errors[0].code == "E_ROW_LENGTH_MISMATCH"
    assert result.errors[0].row == 2
    assert result.errors[0].details["actual_fields"] == 3


def test_row_with_too_few_fields_is_rejected():
    result = _validate(b"id,name\n1\n")
    assert result.ok is False
    assert result.errors[0].code == "E_ROW_LENGTH_MISMATCH"
    assert result.errors[0].details["actual_fields"] == 1


def test_quoted_comma_is_one_field():
    result = _validate(b'id,note\n1,"a,b"\n')
    assert result.ok is True
    assert result.dataframe.iloc[0, 1] == "a,b"


def test_quoted_newline_is_one_field():
    result = _validate(b'id,note\n1,"line1\nline2"\n')
    assert result.ok is True
    assert result.metadata.row_count == 1
    assert result.dataframe.iloc[0, 1] == "line1\nline2"


def test_utf16_is_rejected():
    result = _validate("id,name\n1,Alice\n".encode("utf-16"))
    assert result.ok is False
    assert result.errors[0].code == "E_ENCODING"


def test_semicolon_delimiter_is_rejected():
    result = _validate(b"id;name\n1;Alice\n")
    assert result.ok is False
    assert result.errors[0].code == "E_DELIMITER"


def test_max_rows_limit():
    result = _validate(b"id\n1\n2\n3\n", max_rows=2)
    assert result.ok is False
    assert result.errors[0].code == "E_TOO_MANY_ROWS"


def test_max_columns_limit():
    result = _validate(b"a,b,c\n1,2,3\n", max_columns=2)
    assert result.ok is False
    assert result.errors[0].code == "E_TOO_MANY_COLUMNS"


def test_all_null_column_warning():
    result = _validate(b"id,email\n1,NA\n2,\n")
    assert result.ok is True
    assert any(w.code == "W_ALL_NULL_COLUMN" and w.column == "email" for w in result.warnings)
    assert result.dataframe.iloc[0, 1] == "NA"


def test_crlf_and_trailing_blank_line():
    result = _validate(b"id,name\r\n1,Alice\r\n\r\n")
    assert result.ok is True
    assert result.metadata.row_count == 1
    assert result.dataframe.iloc[0, 1] == "Alice"


def test_header_whitespace_is_trimmed():
    result = _validate(b" id , name \n1,Alice\n")
    assert result.ok is True
    assert result.metadata.header == ["id", "name"]


def test_control_character_in_header_is_rejected():
    result = _validate(b"id,\x01name\n1,Alice\n")
    assert result.ok is False
    assert result.errors[0].code == "E_INVALID_HEADER"


def test_duplicate_after_trim_is_rejected():
    result = _validate(b"id, id\n1,2\n")
    assert result.ok is False
    assert result.errors[0].code == "E_DUPLICATE_COLUMN"


def test_missing_file(tmp_path):
    result = validate_csv(tmp_path / "missing.csv")
    assert result.ok is False
    assert result.errors[0].code == "E_FILE_NOT_FOUND"


def test_whitespace_only_file_has_no_header():
    result = _validate(b"   \n\t\n")
    assert result.ok is False
    assert result.errors[0].code == "E_NO_HEADER"


def test_malformed_quote_is_rejected():
    result = _validate(b'id,name\n1,"unclosed\n')
    assert result.ok is False
    assert result.errors[0].code == "E_ROW_LENGTH_MISMATCH"


def test_invalid_config_is_rejected():
    result = _validate(b"id\n1\n", max_rows=0)
    assert result.ok is False
    assert result.errors[0].code == "E_INVALID_CONFIG"


def test_file_too_large_is_rejected():
    result = _validate(b"a" * (1024 * 1024 + 1), max_file_size_mb=1)
    assert result.ok is False
    assert result.errors[0].code == "E_FILE_TOO_LARGE"


def test_long_header_warning():
    header = "a" * 201
    result = _validate((header + ",b\n1,2\n").encode("utf-8"))
    assert result.ok is True
    assert any(w.code == "W_LONG_HEADER" for w in result.warnings)


def test_source_name_from_path(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text("id,name\n1,Alice\n", encoding="utf-8")
    result = validate_csv(path)
    assert result.ok is True
    assert result.source_name == "sample.csv"


def test_directory_path_is_rejected(tmp_path):
    result = validate_csv(tmp_path)
    assert result.ok is False
    assert result.errors[0].code == "E_FILE_NOT_FOUND"


def test_invalid_utf8_is_rejected():
    result = _validate(b"id,name\n1,\xff\n")
    assert result.ok is False
    assert result.errors[0].code == "E_ENCODING"


def test_stream_returning_unsupported_type_is_internal_error():
    class BadStream:
        def read(self):
            return 123

    result = validate_csv(BadStream())
    assert result.ok is False
    assert result.errors[0].code == "E_INTERNAL"


def test_blank_line_before_semicolon_header_is_rejected():
    result = _validate(b"\nid;name\n1;Alice\n")
    assert result.ok is False
    assert result.errors[0].code == "E_DELIMITER"


def test_text_stream_is_supported():
    result = validate_csv(io.StringIO("id,name\n1,Alice\n"))
    assert result.ok is True
    assert result.metadata.row_count == 1
    assert result.dataframe.iloc[0, 1] == "Alice"


def test_flat_compatibility_module_exposes_same_function():
    from csv_validator import validate_csv as flat_validate_csv
    from schemaguard.csv_validator import validate_csv as package_validate_csv

    assert flat_validate_csv is package_validate_csv


def test_custom_null_tokens_are_used():
    result = _validate(b"id,code\n1,MISSING\n2,MISSING\n", null_tokens=("MISSING",))
    assert result.ok is True
    assert any(w.code == "W_ALL_NULL_COLUMN" and w.column == "code" for w in result.warnings)


def test_header_case_is_preserved():
    result = _validate(b"id,ID\n1,2\n")
    assert result.ok is True
    assert result.metadata.header == ["id", "ID"]


def test_tab_delimiter_is_rejected():
    result = _validate(b"id\tname\n1\tAlice\n")
    assert result.ok is False
    assert result.errors[0].code == "E_DELIMITER"


def test_whitespace_only_header_is_rejected():
    result = _validate(b"id,   \n1,2\n")
    assert result.ok is False
    assert result.errors[0].code == "E_EMPTY_HEADER"


def test_flat_compatibility_module_validates_csv():
    from csv_validator import validate_csv as flat_validate_csv

    result = flat_validate_csv(io.BytesIO(b"id,name\n1,Alice\n"))
    assert result.ok is True
    assert result.metadata.row_count == 1
