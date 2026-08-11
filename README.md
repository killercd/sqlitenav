# sqlitenav

`sqlitenav` is a small Python command-line tool for inspecting SQLite database files.
It can list tables, show table columns with their declared types, and print table rows.

## Installation

Install the project from this directory with `pipx`:

```sh
pipx install .
```

The package installs two equivalent commands:

```sh
sqlitenav.py
sqlitenav
```

## Usage

List all user tables in a database:

```sh
sqlitenav.py tables file.db
```

List all columns and declared types for a table:

```sh
sqlitenav.py columns file.db --table table1
```

List all rows from a table:

```sh
sqlitenav.py rows file.db --table table1
```

List rows from a table with only selected columns:

```sh
sqlitenav.py rows file.db --table table1 --columns col1,col2,col3
```

## Notes

- The SQLite file is opened in read-only mode.
- Internal SQLite tables such as `sqlite_sequence` are hidden from the `tables` command.
- `NULL` values are printed as `NULL`.
- BLOB values are printed as hexadecimal strings.
