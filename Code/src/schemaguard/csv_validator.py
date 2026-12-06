"""CSV reading and structural validation for SchemaGuard Lite."""

from __future__ import annotations

import codecs
import csv
import io
import os
from pathlib import Path
from typing import BinaryIO, List, Optional, Tuple, Union

import pandas as pd

from .config import Config
from .models import (
    CsvMetadata,
    ValidationError,
    ValidationResult,
    ValidationWarning,
)

CsvSource = Union[str, os.PathLike, BinaryIO]

MAX_HEADER_LENGTH = 200


def validate_csv(source: CsvSource, config: Optional[Config] = None) -> ValidationResult:
    """Validate one CSV source and return a structured result.

    The function never raises for known validation failures. It returns
    ``ValidationResult.ok == False`` with one or more ``ValidationError``
    entries instead. Unexpected failures are reported as ``E_INTERNAL``.
    """
    config = config or Config()
    source_name = _source_name(source)

    if config.max_file_size_mb <= 0 or config.max_rows <= 0 or config.max_columns <= 0:
        return _error_result(
            source_name,
            "E_INVALID_CONFIG",
            "max_file_size_mb, max_rows, and max_columns must be positive.",
        )

    try:
        raw, source_name = _read_bytes(source)
    except FileNotFoundError:
        return _error_result(source_name, "E_FILE_NOT_FOUND", "CSV file was not found.")
    except IsADirectoryError:
        return _error_result(source_name, "E_FILE_NOT_FOUND", "CSV path is not a file.")
    except OSError as exc:
        return _error_result(source_name, "E_FILE_NOT_FOUND", f"Could not read CSV file: {exc}")
    except TypeError:
        return _error_result(source_name, "E_INTERNAL", "CSV source did not return bytes or text.")

    if len(raw) == 0:
        return _error_result(source_name, "E_FILE_EMPTY", "CSV file is empty.")

    max_bytes = config.max_file_size_mb * 1024 * 1024
    if len(raw) > max_bytes:
        return _error_result(
            source_name,
            "E_FILE_TOO_LARGE",
            f"CSV file exceeds the configured limit of {config.max_file_size_mb} MB.",
            details={"size_bytes": len(raw), "limit_bytes": max_bytes},
        )

    try:
        text, encoding = _decode_utf8(raw)
    except UnicodeDecodeError:
        return _error_result(source_name, "E_ENCODING", "CSV must be UTF-8 or UTF-8 with BOM.")
    except UnicodeError:
        return _error_result(source_name, "E_ENCODING", "CSV must be UTF-8 or UTF-8 with BOM.")

    if not text.strip():
        return _error_result(source_name, "E_NO_HEADER", "CSV has no header row.")

    delimiter_error = _check_delimiter(text)
    if delimiter_error is not None:
        return _error_result(source_name, delimiter_error.code, delimiter_error.message)

    try:
        rows, line_numbers = _parse_rows(text)
    except csv.Error as exc:
        return _error_result(
            source_name,
            "E_ROW_LENGTH_MISMATCH",
            f"Malformed CSV near line {getattr(exc, 'line_num', 0)}: {exc}",
        )

    if not rows:
        return _error_result(source_name, "E_NO_HEADER", "CSV has no header row.")

    raw_header = rows[0]
    header = [cell.strip() for cell in raw_header]
    header_line = line_numbers[0]
    warnings: List[ValidationWarning] = []

    for index, cell in enumerate(raw_header):
        if not cell.strip():
            return _error_result(source_name, "E_EMPTY_HEADER", f"Header column {index + 1} is empty.", row=header_line, column=str(index + 1))
        if any(ord(char) < 32 or ord(char) == 127 for char in cell):
            return _error_result(source_name, "E_INVALID_HEADER", "Header contains a control character.", row=header_line, column=header[index])
        if len(header[index]) > MAX_HEADER_LENGTH:
            warnings.append(
                ValidationWarning(
                    code="W_LONG_HEADER",
                    message=f"Header column {index + 1} is longer than {MAX_HEADER_LENGTH} characters.",
                    row=header_line,
                    column=header[index],
                )
            )

    seen = set()
    for name in header:
        if name in seen:
            return _error_result(source_name, "E_DUPLICATE_COLUMN", f"Duplicate header column: {name}", row=header_line, column=name)
        seen.add(name)

    if len(header) > config.max_columns:
        return _error_result(
            source_name,
            "E_TOO_MANY_COLUMNS",
            f"CSV has {len(header)} columns; the limit is {config.max_columns}.",
        )

    data_rows = rows[1:]
    data_lines = line_numbers[1:]
    if len(data_rows) > config.max_rows:
        return _error_result(
            source_name,
            "E_TOO_MANY_ROWS",
            f"CSV has {len(data_rows)} data rows; the limit is {config.max_rows}.",
        )

    expected_columns = len(header)
    for row, line_number in zip(data_rows, data_lines):
        if len(row) != expected_columns:
            return _error_result(
                source_name,
                "E_ROW_LENGTH_MISMATCH",
                f"Row {line_number} has {len(row)} fields; expected {expected_columns}.",
                row=line_number,
                details={"actual_fields": len(row), "expected_fields": expected_columns},
            )

    dataframe = _build_dataframe(data_rows, header)
    row_count = len(data_rows)

    if row_count == 0:
        warnings.append(
            ValidationWarning(
                code="W_NO_DATA_ROWS",
                message="CSV contains a header but no data rows.",
            )
        )
    else:
        null_tokens = {token.lower() for token in config.null_tokens}
        for column in header:
            values = dataframe[column].tolist()
            if all(_is_null(value, null_tokens) for value in values):
                warnings.append(
                    ValidationWarning(
                        code="W_ALL_NULL_COLUMN",
                        message=f"Column {column!r} contains only null values.",
                        column=column,
                    )
                )

    metadata = CsvMetadata(
        encoding=encoding,
        delimiter=",",
        has_header=True,
        row_count=row_count,
        column_count=len(header),
        header=header,
        file_size_bytes=len(raw),
        null_tokens=list(config.null_tokens),
    )

    return ValidationResult(
        ok=True,
        source_name=source_name,
        metadata=metadata,
        dataframe=dataframe,
        errors=[],
        warnings=warnings,
    )


def _source_name(source: CsvSource) -> str:
    """Return a display name for a path or file-like source."""
    if isinstance(source, (str, os.PathLike)):
        return Path(source).name
    raw_name = getattr(source, "name", "<stream>")
    return Path(str(raw_name)).name or "<stream>"


def _read_bytes(source: CsvSource) -> Tuple[bytes, str]:
    """Read raw bytes from a path or a binary file-like object."""
    if isinstance(source, (str, os.PathLike)):
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(str(path))
        if not path.is_file():
            raise IsADirectoryError(str(path))
        return path.read_bytes(), path.name

    data = source.read()
    if isinstance(data, str):
        raw = data.encode("utf-8")
    elif isinstance(data, (bytes, bytearray)):
        raw = bytes(data)
    else:
        raise TypeError("source.read() must return bytes or text")
    raw_name = getattr(source, "name", "<stream>")
    name = Path(str(raw_name)).name or "<stream>"
    return raw, name


def _decode_utf8(raw: bytes) -> Tuple[str, str]:
    """Decode UTF-8 or UTF-8-sig and reject UTF-16/UTF-32 BOMs."""
    if raw.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE, codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        raise UnicodeError("UTF-16/UTF-32 is not supported")
    if raw.startswith(codecs.BOM_UTF8):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    return raw.decode("utf-8"), "utf-8"


def _check_delimiter(text: str) -> Optional[ValidationError]:
    """Reject semicolon- or tab-separated files when no comma is present."""
    for line in text.splitlines():
        if not line.strip():
            continue
        if "," not in line and (";" in line or "\t" in line):
            return ValidationError(
                code="E_DELIMITER",
                message="Only comma-separated CSV files are supported.",
            )
        return None
    return None


def _parse_rows(text: str) -> Tuple[List[List[str]], List[int]]:
    """Parse all non-blank rows and keep their physical line numbers."""
    reader = csv.reader(io.StringIO(text), strict=True)
    rows: List[List[str]] = []
    line_numbers: List[int] = []
    for row in reader:
        if _is_blank_row(row):
            continue
        rows.append(row)
        line_numbers.append(reader.line_num)
    return rows, line_numbers


def _is_blank_row(row: List[str]) -> bool:
    """Return True for a physically blank or whitespace-only line."""
    if not row:
        return True
    return len(row) == 1 and row[0].strip() == ""


def _build_dataframe(rows: List[List[str]], header: List[str]) -> pd.DataFrame:
    """Build a string-preserving DataFrame from parsed CSV rows."""
    if not rows:
        return pd.DataFrame(columns=header, dtype=object)
    return pd.DataFrame(rows, columns=header, dtype=object)


def _is_null(value: object, null_tokens: set[str]) -> bool:
    """Return True when a value is empty or a configured null token."""
    if value is None:
        return True
    text = str(value).strip()
    if text == "":
        return True
    return text.lower() in null_tokens


def _error_result(
    source_name: str,
    code: str,
    message: str,
    row: Optional[int] = None,
    column: Optional[str] = None,
    details: Optional[dict] = None,
    warnings: Optional[List[ValidationWarning]] = None,
) -> ValidationResult:
    """Build a failed ValidationResult with one structured error."""
    return ValidationResult(
        ok=False,
        source_name=source_name,
        metadata=None,
        dataframe=None,
        errors=[
            ValidationError(
                code=code,
                message=message,
                row=row,
                column=column,
                details=details or {},
            )
        ],
        warnings=warnings or [],
    )
