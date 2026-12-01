from functools import lru_cache

import clickhouse_connect

from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from pharmacy_segmentation.config import (
    get_sql_settings,
    get_ch_settings,
)


@lru_cache
def get_engine():

    settings = get_sql_settings()

    connection_url = URL.create(
        "mssql+pyodbc",
        username=settings.username,
        password=settings.password,
        host=settings.server,
        database=settings.db,
        query={
            "driver": settings.driver,
            "TrustServerCertificate": (
                "yes" if settings.trust_server_certificate else "no"
            ),
        },
    )

    return create_engine(
        connection_url,
        pool_pre_ping=True,
    )


@lru_cache
def get_ch_client():

    settings = get_ch_settings()

    return clickhouse_connect.get_client(
        host=settings.server,
        port=settings.port,
        username=settings.username,
        password=settings.password,
        database=settings.db,
    )