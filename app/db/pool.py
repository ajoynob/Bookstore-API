"""Connection pool.

Opening a PostgreSQL connection is expensive. A pool keeps a few open and
reuses them, and caps how many this process can use.
"""
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import Config


def create_pool(config: Config) -> ConnectionPool:
    return ConnectionPool(
        conninfo=config.database_url,
        min_size=config.db_pool_min_size,
        max_size=config.db_pool_max_size,
        kwargs={"row_factory": dict_row},
        check=ConnectionPool.check_connection,  # replace dead connections
        timeout=5,  # seconds to wait for a free connection
        open=True,
    )


def ping(pool: ConnectionPool) -> bool:
    try:
        with pool.connection(timeout=2) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False
