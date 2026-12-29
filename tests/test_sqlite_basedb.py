# -*- coding: utf-8 -*-

import collections
import sqlite3
from contextlib import closing

import pytest

from src.sqlitefid.libs.GenerateBaselineDBClass import GenerateBaselineDB

FIDDatabase = collections.namedtuple("FIDDatabase", "baseline cursor")


@pytest.fixture(scope="function")
def database():
    """Create a baseline database for each of the tests below.

    :returns: Yielded named tuple containing a baseline db object
        (GenerateBaselineDB) and database cursor object (sqlite3.Cursor)
    """
    basedb = GenerateBaselineDB("export.csv", in_memory=True)
    basedb.tooltype = "droid"
    connection = FIDDatabase(basedb, basedb.dbsetup())
    yield connection


def test_unused_database(tmp_path, monkeypatch):
    """Preparing metadata and closing without a loader must not create a file."""
    monkeypatch.chdir(tmp_path)
    basedb = GenerateBaselineDB("export.csv")
    basedb.tooltype = "droid"
    assert basedb.conn is None
    assert basedb.cursor is None
    basedb.closedb()
    assert not (tmp_path / "export.db").exists()


@pytest.fixture
def previous_report(tmp_path, monkeypatch):
    """Set up a report that must survive until setup succeeds."""
    monkeypatch.chdir(tmp_path)
    with closing(sqlite3.connect("export.db")) as conn:
        conn.execute("CREATE TABLE FILEDATA (NAME)")
        conn.execute("INSERT INTO FILEDATA VALUES ('previous.txt')")
        conn.commit()
    return tmp_path / "export.db"


def test_existing_database(previous_report, monkeypatch):
    """Only setup replaces the earlier report, even after a directory change."""
    basedb = GenerateBaselineDB("export.csv")
    with closing(sqlite3.connect(previous_report)) as conn:
        assert conn.execute("SELECT NAME FROM FILEDATA").fetchone() == ("previous.txt",)

    other = previous_report.parent / "other"
    other.mkdir()
    monkeypatch.chdir(other)
    cursor = basedb.getcursor()
    assert cursor.execute("SELECT NAME FROM FILEDATA").fetchall() == []
    basedb.closedb()
    assert not (other / "export.db").exists()
    with closing(sqlite3.connect(previous_report)) as conn:
        assert conn.execute("SELECT NAME FROM FILEDATA").fetchall() == []


def test_reuse_database():
    """Repeated setup must keep the same in-memory report and its rows."""
    basedb = GenerateBaselineDB("export.csv", in_memory=True)
    assert basedb.conn is None
    cursor = basedb.getcursor()
    cursor.execute("INSERT INTO FILEDATA (NAME) VALUES ('current.txt')")
    assert basedb.dbsetup() is cursor
    assert basedb.getcursor() is cursor
    assert basedb.get_database() is cursor.connection
    assert cursor.execute("SELECT NAME FROM FILEDATA").fetchall() == [("current.txt",)]
    basedb.closedb()


def test_closed_database(tmp_path, monkeypatch):
    """A closed baseline must never reopen and clear its saved report."""
    monkeypatch.chdir(tmp_path)
    basedb = GenerateBaselineDB("export.csv")
    timestamp = "2022-04-10T12:00:00"
    basedb.timestamp = timestamp
    conn = basedb.get_database()
    assert conn is basedb.conn
    assert basedb.getcursor() is basedb.cursor
    conn.execute("INSERT INTO FILEDATA (NAME) VALUES ('saved.txt')")
    basedb.closedb()
    basedb.closedb()

    with pytest.raises(sqlite3.ProgrammingError):
        basedb.getcursor()
    with pytest.raises(sqlite3.ProgrammingError):
        basedb.get_database()
    with closing(sqlite3.connect("export.db")) as saved:
        assert saved.execute("SELECT NAME FROM FILEDATA").fetchall() == [("saved.txt",)]
        assert saved.execute("SELECT TIMESTAMP FROM DBMD").fetchone() == (timestamp,)


def test_setup_failure(previous_report):
    """An index conflict must roll back table replacement and allow a retry."""
    with closing(sqlite3.connect(previous_report)) as conn:
        conn.execute("CREATE TABLE OTHER (VALUE)")
        conn.execute("CREATE INDEX HASH ON OTHER (VALUE)")
        conn.commit()

    basedb = GenerateBaselineDB("export.csv")
    with pytest.raises(sqlite3.OperationalError, match="HASH"):
        basedb.dbsetup()
    assert basedb.conn is None
    assert basedb.cursor is None
    with closing(sqlite3.connect(previous_report)) as conn:
        assert conn.execute("SELECT NAME FROM FILEDATA").fetchone() == ("previous.txt",)
        conn.execute("DROP INDEX HASH")
        conn.commit()

    cursor = basedb.dbsetup()
    assert cursor.execute("SELECT NAME FROM FILEDATA").fetchall() == []
    basedb.closedb()


def test_direct_metadata_creation():
    """An explicit metadata write can still be the first database operation."""
    basedb = GenerateBaselineDB("export.csv", in_memory=True)
    basedb.tooltype = "droid"
    basedb.createDBMD()
    with closing(basedb.conn) as conn:
        assert conn.execute("SELECT TOOL_TYPE FROM DBMD").fetchone() == ("droid",)


def test_base_db(database):
    """Ensure that the baseline database is created correctly."""

    basedb = database.baseline
    cursor = database.cursor

    res = cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table';"
    ).fetchall()

    assert res == [("FILEDATA",), ("IDDATA",), ("IDRESULTS",), ("NSDATA",)]

    res = cursor.execute("PRAGMA table_info(FILEDATA)").fetchall()

    assert res == [
        (0, "FILE_ID", "INTEGER", 0, None, 1),
        (1, "INPUT_ID", "INTEGER", 0, None, 0),
        (2, "PARENT_ID", "INTEGER", 0, None, 0),
        (3, "URI", "", 0, None, 0),
        (4, "URI_SCHEME", "", 0, None, 0),
        (5, "FILE_PATH", "", 0, None, 0),
        (6, "DIR_NAME", "", 0, None, 0),
        (7, "NAME", "", 0, None, 0),
        (8, "SIZE", "INTEGER", 0, None, 0),
        (9, "TYPE", "", 0, None, 0),
        (10, "EXT", "", 0, None, 0),
        (11, "LAST_MODIFIED", "TIMESTAMP", 0, None, 0),
        (12, "YEAR", "INTEGER", 0, None, 0),
        (13, "HASH", "", 0, None, 0),
        (14, "ERROR", "", 0, None, 0),
    ]

    res = cursor.execute("PRAGMA table_info(IDDATA)").fetchall()

    assert res == [
        (0, "ID_ID", "INTEGER", 0, None, 1),
        (1, "NS_ID", "INTEGER", 0, None, 0),
        (2, "METHOD", "", 0, None, 0),
        (3, "STATUS", "", 0, None, 0),
        (4, "ID", "", 0, None, 0),
        (5, "BASIS", "", 0, None, 0),
        (6, "MIME_TYPE", "", 0, None, 0),
        (7, "FORMAT_NAME", "", 0, None, 0),
        (8, "FORMAT_VERSION", "", 0, None, 0),
        (9, "EXTENSION_MISMATCH", "BOOLEAN", 0, None, 0),
        (10, "WARNING", "", 0, None, 0),
        (11, "CLASSIFICATION", "", 0, None, 0),
    ]

    res = cursor.execute("PRAGMA table_info(IDRESULTS)").fetchall()

    assert res == [
        (0, "FILE_ID", "INTEGER", 0, None, 1),
        (1, "ID_ID", "INTEGER", 0, None, 2),
    ]

    res = cursor.execute("PRAGMA table_info(NSDATA)").fetchall()

    assert res == [
        (0, "NS_ID", "INTEGER", 0, None, 1),
        (1, "NS_NAME", "", 0, None, 0),
        (2, "NS_DETAILS", "", 0, None, 0),
    ]

    res = cursor.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index';"
    ).fetchall()

    assert res == [("sqlite_autoindex_IDRESULTS_1",), ("HASH",), ("NAME",), ("PUID",)]

    basedb.timestamp = "timestamp_value"
    basedb.hashtype = "hashtype_value"
    basedb.tooltype = "identification_tool"

    basedb.createDBMD()

    res = cursor.execute("PRAGMA table_info(DBMD)").fetchall()

    assert res == [
        (0, "TIMESTAMP", "TIMESTAMP", 0, None, 0),
        (1, "HASH_TYPE", "", 0, None, 0),
        (2, "TOOL_TYPE", "", 0, None, 0),
    ]

    res = cursor.execute("SELECT * from DBMD").fetchall()

    assert res == [("timestamp_value", "hashtype_value", "identification_tool")]
