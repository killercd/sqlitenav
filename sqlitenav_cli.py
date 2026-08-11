#!/usr/bin/env python3
"""Command-line navigator for SQLite databases."""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path
from typing import Iterable, Sequence


def quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def format_value(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bytes):
        return "0x" + value.hex()
    return str(value)


def print_table(headers: Sequence[str], rows: Iterable[Sequence[object]]) -> None:
    rendered_rows = [[format_value(value) for value in row] for row in rows]
    rendered_headers = list(headers)
    widths = [
        max(len(rendered_headers[index]), *(len(row[index]) for row in rendered_rows))
        for index in range(len(rendered_headers))
    ]

    header_line = "  ".join(
        rendered_headers[index].ljust(widths[index])
        for index in range(len(rendered_headers))
    )
    separator = "  ".join("-" * width for width in widths)

    print(header_line)
    print(separator)
    for row in rendered_rows:
        print("  ".join(row[index].ljust(widths[index]) for index in range(len(row))))


def connect_database(database: Path) -> sqlite3.Connection:
    if not database.exists():
        raise ValueError(f"Database file not found: {database}")
    if not database.is_file():
        raise ValueError(f"Database path is not a file: {database}")

    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def list_tables(connection: sqlite3.Connection) -> int:
    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_schema
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    ).fetchall()

    if not rows:
        print("No tables found.")
        return 0

    print_table(["table"], [(row["name"],) for row in rows])
    return 0


def get_table_columns(connection: sqlite3.Connection, table: str) -> list[sqlite3.Row]:
    columns = connection.execute(
        f"PRAGMA table_info({quote_identifier(table)})"
    ).fetchall()
    if not columns:
        raise ValueError(f"Table not found: {table}")
    return columns


def list_columns(connection: sqlite3.Connection, table: str) -> int:
    columns = get_table_columns(connection, table)
    print_table(
        ["column", "type"],
        [(column["name"], column["type"] or "") for column in columns],
    )
    return 0


def parse_columns(raw_columns: str | None) -> list[str] | None:
    if raw_columns is None:
        return None

    columns = [column.strip() for column in raw_columns.split(",")]
    columns = [column for column in columns if column]
    if not columns:
        raise ValueError("--columns must contain at least one column name")
    return columns


def list_rows(
    connection: sqlite3.Connection,
    table: str,
    selected_columns: list[str] | None,
) -> int:
    table_columns = get_table_columns(connection, table)
    available_columns = {column["name"] for column in table_columns}

    if selected_columns is None:
        output_columns = [column["name"] for column in table_columns]
    else:
        missing_columns = [
            column for column in selected_columns if column not in available_columns
        ]
        if missing_columns:
            missing = ", ".join(missing_columns)
            raise ValueError(f"Column not found in table {table}: {missing}")
        output_columns = selected_columns

    column_sql = ", ".join(quote_identifier(column) for column in output_columns)
    query = f"SELECT {column_sql} FROM {quote_identifier(table)}"
    rows = connection.execute(query).fetchall()

    if not rows:
        print("No rows found.")
        return 0

    print_table(output_columns, rows)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sqlitenav.py",
        description="Navigate SQLite databases from the command line.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    tables_parser = subparsers.add_parser("tables", help="List database tables.")
    tables_parser.add_argument("database", type=Path, help="Path to the SQLite file.")

    columns_parser = subparsers.add_parser(
        "columns", help="List columns and types for a table."
    )
    columns_parser.add_argument("database", type=Path, help="Path to the SQLite file.")
    columns_parser.add_argument(
        "--table", required=True, help="Table name to inspect."
    )

    rows_parser = subparsers.add_parser("rows", help="List rows from a table.")
    rows_parser.add_argument("database", type=Path, help="Path to the SQLite file.")
    rows_parser.add_argument("--table", required=True, help="Table name to read.")
    rows_parser.add_argument(
        "--columns",
        help="Comma-separated column names to include, for example: id,name,email.",
    )

    return parser


def run(args: argparse.Namespace) -> int:
    with connect_database(args.database) as connection:
        if args.command == "tables":
            return list_tables(connection)
        if args.command == "columns":
            return list_columns(connection, args.table)
        if args.command == "rows":
            return list_rows(connection, args.table, parse_columns(args.columns))

    raise ValueError(f"Unknown command: {args.command}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        return run(args)
    except (OSError, sqlite3.Error, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
