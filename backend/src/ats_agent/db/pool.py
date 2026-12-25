from psycopg_pool import AsyncConnectionPool


def make_pool(conninfo: str) -> AsyncConnectionPool:
    # open=False: you must `await pool.open()` explicitly (the constructor
    # can't await). The scheduler and API will do that at startup.
    return AsyncConnectionPool(conninfo, min_size=1, max_size=5, open=False)