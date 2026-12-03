"""Postgres connection with the sqlite3 interface the store relies on.

Callers use one error vocabulary: driver errors surface as sqlite3.IntegrityError or sqlite3.OperationalError.
"""
import sqlite3

import psycopg
from psycopg.rows import dict_row


class Connection:
    def __init__(self, dsn):
        try:
            self.raw = psycopg.connect(dsn, row_factory=dict_row, prepare_threshold=None, connect_timeout=10)
        except psycopg.Error as exc:
            raise sqlite3.OperationalError('Workspace database unavailable.') from exc

    def execute(self, sql, params=()):
        try:
            return self.raw.execute(sql.replace('?', '%s'), params)
        except psycopg.IntegrityError as exc:
            raise sqlite3.IntegrityError(str(exc)) from exc
        except psycopg.Error as exc:
            raise sqlite3.OperationalError(str(exc)) from exc

    def rollback(self):
        self.raw.rollback()

    def close(self):
        self.raw.close()

    def __enter__(self):
        return self

    def __exit__(self, kind, *_):
        if kind is None:
            self.raw.commit()
        else:
            self.raw.rollback()
