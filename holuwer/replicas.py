"""Connections to the Wiki Replicas. These work only inside Toolforge."""

import configparser
import os
from pathlib import Path


def credentials():
    """Return (user, password) for the replicas, or None outside Toolforge."""
    if "TOOL_REPLICA_USER" in os.environ:
        return os.environ["TOOL_REPLICA_USER"], os.environ["TOOL_REPLICA_PASSWORD"]
    config_path = Path.home() / "replica.my.cnf"
    if config_path.exists():
        parser = configparser.ConfigParser()
        parser.read(config_path)
        return parser["client"]["user"].strip("'\""), parser["client"]["password"].strip("'\"")
    return None


def is_available():
    return credentials() is not None


def query_scalar(dbname, sql, params=()):
    import pymysql

    user, password = credentials()
    connection = pymysql.connect(
        host=f"{dbname}.analytics.db.svc.wikimedia.cloud",
        database=f"{dbname}_p",
        user=user,
        password=password,
        connect_timeout=30,
        read_timeout=600,
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()[0]
    finally:
        connection.close()
