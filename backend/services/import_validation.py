import csv
from dataclasses import dataclass
import hashlib
import math
import ntpath
import os
from pathlib import Path
import re
import sys
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils.cell import coordinate_to_tuple
from openpyxl.utils.exceptions import InvalidFileException


@dataclass(frozen=True)
class ImportLimits:
    max_file_bytes: int = 100_000_000
    multipart_overhead_bytes: int = 1_000_000
    max_archive_bytes: int = 128_000_000
    max_archive_members: int = 2048
    max_compression_ratio: int = 250
    max_rows: int = 250_000
    max_columns: int = 512
    max_memory_bytes: int = 128_000_000

    def __post_init__(self):
        for value in vars(self).values():
            if type(value) is not int or value <= 0:
                raise ValueError("Import limits must be positive integers.")

    @property
    def max_request_bytes(self):
        return self.max_file_bytes + self.multipart_overhead_bytes


class ImportValidationError(ValueError):
    def __init__(self, code, message, status=422, **details):
        super().__init__(message)
        self.code = code
        self.status = status
        self.details = details

    def response(self):
        return {
            "success": False,
            "data": None,
            "error": {"code": self.code, "message": str(self), "details": self.details},
        }


def source_format(filename):
    if (
        not filename or len(filename) > 255 or filename != filename.strip()
        or ntpath.basename(filename) != filename or ntpath.isreserved(filename)
        or any(ord(character) < 32 or ord(character) == 127 for character in filename)
    ):
        raise ImportValidationError("UNSAFE_FILENAME", "Supply a plain, safe filename.")
    extension = Path(filename).suffix.lower()
    if extension not in {".csv", ".xlsx"}:
        raise ImportValidationError("UNSUPPORTED_FORMAT", "Upload a CSV or XLSX file.", 415)
    return extension[1:]


def _too_large(limits, actual=None, observed=None):
    return ImportValidationError(
        "FILE_TOO_LARGE", "The file exceeds the configured upload limit.", 413,
        actual_size_bytes=actual, maximum_size_bytes=limits.max_file_bytes,
        observed_size_bytes=observed,
    )


def copy_source(stream, target, limits, known_size=None):
    if known_size is not None and known_size > limits.max_file_bytes:
        raise _too_large(limits, actual=known_size)
    checksum = hashlib.sha256()
    size = 0
    with target.open("xb") as output:
        while chunk := stream.read(min(1024 * 1024, limits.max_file_bytes - size + 1)):
            size += len(chunk)
            if size > limits.max_file_bytes:
                raise _too_large(
                    limits, actual=known_size if known_size and known_size >= size else None,
                    observed=size,
                )
            checksum.update(chunk)
            output.write(chunk)
        output.flush()
        os.fsync(output.fileno())
    if size == 0:
        raise ImportValidationError("EMPTY_FILE", "The uploaded file is empty.")
    return checksum.hexdigest(), size


def _resource(message="The dataset exceeds an import resource limit."):
    return ImportValidationError("RESOURCE_LIMIT", message)


def _csv_encoding(path, selected):
    allowed = {"utf-8", "utf-8-sig", "utf-16", "cp1252", "latin-1"}
    if selected is not None:
        if not isinstance(selected, str) or selected not in allowed:
            raise ImportValidationError("INVALID_ENCODING", "Select a supported CSV encoding.")
        return selected
    with path.open("rb") as stream:
        prefix = stream.read(4)
    if prefix.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"
    return "utf-8-sig"


def _csv_lines(stream, limits):
    while line := stream.readline(limits.max_memory_bytes // 4 + 1):
        if len(line) > limits.max_memory_bytes // 4:
            raise _resource("A CSV line exceeds the input memory limit.")
        if any(ord(character) < 32 and character not in "\t\r\n" for character in line):
            raise ImportValidationError("INVALID_CSV", "The file contains non-text content.")
        yield line


def _frame(rows, limits, *, infer_csv=False):
    header = next(rows, None)
    if not header or not any(cell is not None and str(cell).strip() for cell in header):
        raise ImportValidationError("EMPTY_DATASET", "A dataset needs a header and at least one data row.")
    width = len(header)
    if width > limits.max_columns:
        raise _resource("The dataset has too many columns.")
    names = [str(cell).strip() if cell is not None else "" for cell in header]
    if not all(names) or len(names) != len(set(names)):
        raise ImportValidationError("INVALID_HEADER", "Column names must be non-empty and unique.")
    records = []
    memory = sys.getsizeof(names) + sum(sys.getsizeof(name) for name in names)
    for row in rows:
        if not row or all(cell in (None, "") for cell in row):
            continue
        if len(row) > limits.max_columns or len(records) >= limits.max_rows:
            raise _resource()
        if len(row) > width or (infer_csv and len(row) != width):
            raise ImportValidationError("INVALID_ROW", "A data row does not match the header width.")
        memory += 64 + width * 8 + sum(sys.getsizeof(cell) for cell in row)
        if memory > limits.max_memory_bytes:
            raise _resource("The dataset exceeds the estimated working memory limit.")
        records.append(tuple(row) + (None,) * (width - len(row)))
    if not records:
        raise ImportValidationError("EMPTY_DATASET", "A dataset needs at least one data row.")
    frame = pd.DataFrame(records, columns=names)
    if infer_csv:
        for name in names:
            column = frame[name].replace("", None)
            values = column.dropna()
            if len(values) and not values.str.match(r"^[+-]?0\d").any():
                numeric = pd.to_numeric(values, errors="coerce")
                if numeric.notna().all() and numeric.map(math.isfinite).all():
                    # Keep integer text when numeric inference would round it.
                    rounded = pd.api.types.is_float_dtype(numeric) and any(
                        re.fullmatch(r"[+-]?\d+", value)
                        and len(value.lstrip("+-")) >= 16
                        for value in values
                    )
                    if not rounded:
                        column = numeric.convert_dtypes().reindex(column.index)
            frame[name] = column
    frame = frame.convert_dtypes()
    validate_frame(frame, limits)
    return frame


def validate_frame(frame, limits):
    if frame.empty:
        raise ImportValidationError("EMPTY_DATASET", "A dataset needs columns and at least one row.")
    if len(frame) > limits.max_rows or len(frame.columns) > limits.max_columns:
        raise _resource()
    if frame.memory_usage(index=True, deep=True).sum() > limits.max_memory_bytes:
        raise _resource("The DataFrame exceeds the configured memory limit.")
    if not frame.columns.is_unique or any(
        not isinstance(name, str) or not name.strip() for name in frame.columns
    ):
        raise ImportValidationError("INVALID_HEADER", "Column names must be unique non-empty strings.")


def _read_csv(path, limits, options):
    encoding = _csv_encoding(path, options.get("encoding"))
    delimiter = options.get("delimiter")
    if delimiter is not None and delimiter not in (",", ";", "\t", "|"):
        raise ImportValidationError("INVALID_DELIMITER", "Select comma, semicolon, tab or pipe.")
    try:
        with path.open(encoding=encoding, newline="") as stream:
            if delimiter is None:
                sample = stream.read(8192)
                stream.seek(0)
                try:
                    delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
                except csv.Error:
                    if any(character in sample for character in ";\t|") and "," not in sample:
                        raise ImportValidationError(
                            "DELIMITER_REQUIRED", "Select a CSV delimiter explicitly."
                        ) from None
                    delimiter = ","
            reader = csv.reader(_csv_lines(stream, limits), delimiter=delimiter, strict=True)
            frame = _frame((row for row in reader if row), limits, infer_csv=True)
    except UnicodeError:
        raise ImportValidationError(
            "ENCODING_REQUIRED", "The CSV cannot be decoded with this encoding.",
            encodings=["utf-8", "utf-16", "cp1252", "latin-1"],
        ) from None
    except csv.Error:
        raise ImportValidationError("INVALID_CSV", "Malformed CSV content or field size.") from None
    return frame, {"encoding": encoding, "delimiter": delimiter}


class _SafeXml:
    """Reject entity declarations before the streaming worksheet parser sees them."""

    def __init__(self, stream):
        self.stream = stream
        self.tail = b""

    def read(self, size):
        chunk = self.stream.read(size)
        contents = self.tail + chunk
        if b"\0" in contents or re.search(rb"<!\s*(DOCTYPE|ENTITY)", contents, re.I):
            raise ImportValidationError("UNSAFE_XLSX", "The workbook contains unsupported XML.")
        self.tail = contents[-32:]
        return chunk


def _scan_xml(archive, member, limits):
    with archive.open(member) as raw:
        stream = _SafeXml(raw)
        stack = []
        root = None
        row_number = cell_number = shared_strings = string_memory = 0
        for event, element in ElementTree.iterparse(stream, events=("start", "end")):
            tag = element.tag.rsplit("}", 1)[-1]
            if event == "start":
                stack.append(element)
                if root is None:
                    root = tag
                if root == "worksheet" and tag == "row":
                    row_number = int(element.get("r", row_number + 1))
                    cell_number = 0
                    if not 1 <= row_number <= limits.max_rows + 1:
                        raise _resource("A worksheet exceeds the row limit.")
                if root == "worksheet" and tag == "c":
                    cell_number += 1
                    row, column = coordinate_to_tuple(element.get("r")) if element.get("r") else (row_number, cell_number)
                    if not (1 <= row <= limits.max_rows + 1 and 1 <= column <= limits.max_columns):
                        raise _resource("A worksheet cell exceeds the supported dimensions.")
                    cell_number = column
                if root == "sst" and tag == "si":
                    shared_strings += 1
                    if shared_strings * 64 + string_memory > limits.max_memory_bytes:
                        raise _resource("Workbook shared strings exceed the memory limit.")
            else:
                if root == "sst" and tag == "t":
                    string_memory += sys.getsizeof(element.text or "")
                    if shared_strings * 64 + string_memory > limits.max_memory_bytes:
                        raise _resource("Workbook shared strings exceed the memory limit.")
                stack.pop()
                if stack:
                    stack[-1].remove(element)
                element.clear()


def validate_xlsx(path, limits):
    try:
        with ZipFile(path) as archive:
            members = archive.infolist()
            if len(members) > limits.max_archive_members:
                raise _resource("The workbook has too many ZIP members.")
            names = set()
            total = 0
            for member in members:
                name = member.filename
                total += member.file_size
                if (
                    name in names or name.startswith("/") or "\\" in name
                    or ".." in name.split("/") or ntpath.splitdrive(name)[0]
                    or member.flag_bits & 1 or "vbaproject" in name.lower()
                ):
                    raise ImportValidationError("UNSAFE_XLSX", "The workbook contains unsupported ZIP members.")
                names.add(name)
                if (
                    total > limits.max_archive_bytes
                    or member.file_size > max(1, member.compress_size) * limits.max_compression_ratio
                ):
                    raise _resource("The workbook ZIP expansion exceeds configured limits.")
            if not {"[Content_Types].xml", "xl/workbook.xml"}.issubset(names):
                raise ImportValidationError("INVALID_XLSX", "The file is not an XLSX workbook.")
            for member in members:
                if member.filename.lower().endswith((".xml", ".rels")):
                    _scan_xml(archive, member, limits)
    except (BadZipFile, ElementTree.ParseError, ValueError, IndexError, RuntimeError, NotImplementedError) as error:
        if isinstance(error, ImportValidationError):
            raise
        raise ImportValidationError("INVALID_XLSX", "The workbook is corrupt or unsupported.") from None


def _workbook(path, limits):
    validate_xlsx(path, limits)
    try:
        stream = path.open("rb")
        try:
            return load_workbook(stream, read_only=True, data_only=True, keep_links=False), stream
        except BaseException:
            stream.close()
            raise
    except (BadZipFile, ElementTree.ParseError, InvalidFileException, ValueError, KeyError, IndexError, TypeError):
        raise ImportValidationError("INVALID_XLSX", "The workbook is corrupt or unsupported.") from None


def worksheet_names(path, limits):
    workbook, stream = _workbook(path, limits)
    try:
        return [sheet.title for sheet in workbook.worksheets]
    finally:
        workbook.close()
        stream.close()


def parse_source(path, kind, limits, options=None):
    options = options or {}
    if kind == "csv":
        if set(options) - {"encoding", "delimiter"}:
            raise ImportValidationError("INVALID_OPTIONS", "These options are unavailable for CSV.")
        return _read_csv(path, limits, options)
    if set(options) - {"worksheet"}:
        raise ImportValidationError("INVALID_OPTIONS", "These options are unavailable for XLSX.")
    workbook, stream = _workbook(path, limits)
    try:
        names = [sheet.title for sheet in workbook.worksheets]
        selected = options.get("worksheet")
        if selected is None and len(names) == 1:
            selected = names[0]
        if selected not in names:
            raise ImportValidationError(
                "WORKSHEET_REQUIRED", "Select one available worksheet.", worksheets=names
            )
        sheet = workbook[selected]
        sheet.reset_dimensions()
        try:
            return _frame(sheet.values, limits), {"worksheet": selected}
        except (BadZipFile, ElementTree.ParseError, ValueError, KeyError, TypeError, IndexError) as error:
            if isinstance(error, ImportValidationError):
                raise
            raise ImportValidationError("INVALID_XLSX", "Unable to read the selected worksheet.") from None
    finally:
        workbook.close()
        stream.close()
