import urllib.parse
import ast
import re
import time
import pandas as pd
from functools import lru_cache
from typing import Tuple, Optional, Any
from langchain_community.utilities import SQLDatabase
from config.settings import settings


class QueryValidationError(Exception):
    """Raised when SQL query fails validation checks."""
    pass


class QueryExecutionError(Exception):
    """Raised when SQL query execution fails."""
    pass


class ConnectionError(Exception):
    """Raised when database connection fails."""
    pass


# Blocked SQL keywords for safety
BLOCKED_KEYWORDS = ['DROP', 'DELETE', 'TRUNCATE', 'UPDATE', 'INSERT', 'ALTER', 'CREATE', 'GRANT', 'REVOKE']

# Cache for database connection
_db_connection_cache = None
_db_cache_timestamp = 0
DB_CACHE_TTL = 300  # 5 minutes

# Cache for schema
_schema_cache = None
_schema_cache_timestamp = 0
SCHEMA_CACHE_TTL = 600  # 10 minutes

# Cache for query results
_query_cache = {}
QUERY_CACHE_TTL = 120  # 2 minutes
MAX_QUERY_CACHE_SIZE = 50


def get_snowflake_db():
    """Get Snowflake database connection with caching."""
    global _db_connection_cache, _db_cache_timestamp

    current_time = time.time()

    # Return cached connection if still valid
    if _db_connection_cache is not None and (current_time - _db_cache_timestamp) < DB_CACHE_TTL:
        return _db_connection_cache

    try:
        safe_password = urllib.parse.quote_plus(settings.SNOWFLAKE_PASSWORD)
        snowflake_url = (
            f"snowflake://{settings.SNOWFLAKE_USERNAME}:{safe_password}"
            f"@{settings.SNOWFLAKE_ACCOUNT}/{settings.SNOWFLAKE_DATABASE}"
            f"/{settings.SNOWFLAKE_SCHEMA}?warehouse={settings.SNOWFLAKE_WAREHOUSE}"
            f"&role={settings.SNOWFLAKE_ROLE}"
        )

        _db_connection_cache = SQLDatabase.from_uri(snowflake_url)
        _db_cache_timestamp = current_time
        return _db_connection_cache
    except Exception as e:
        raise ConnectionError(f"Failed to connect to Snowflake: {str(e)}")


def get_schema(_) -> str:
    """Get database schema with caching."""
    global _schema_cache, _schema_cache_timestamp

    current_time = time.time()

    # Return cached schema if still valid
    if _schema_cache is not None and (current_time - _schema_cache_timestamp) < SCHEMA_CACHE_TTL:
        return _schema_cache

    try:
        db = get_snowflake_db()
        all_tables = db.get_usable_table_names()
        _schema_cache = db.get_table_info(all_tables)
        _schema_cache_timestamp = current_time
        return _schema_cache
    except ConnectionError:
        raise
    except Exception as e:
        raise QueryExecutionError(f"Failed to fetch schema: {str(e)}")


def validate_query(query: str) -> Tuple[bool, Optional[str]]:
    """
    Validate SQL query for safety and correctness.
    Returns (is_valid, error_message).
    """
    if not query or not query.strip():
        return False, "Query is empty"

    # Clean the query
    clean_query = query.strip().upper()

    # Check for blocked keywords
    for keyword in BLOCKED_KEYWORDS:
        # Use word boundary to avoid false positives (e.g., "UPDATED_AT" column)
        pattern = r'\b' + keyword + r'\b'
        if re.search(pattern, clean_query):
            return False, f"Query contains blocked keyword: {keyword}. Only SELECT queries are allowed."

    # Check if it starts with SELECT or WITH (for CTEs)
    if not (clean_query.startswith('SELECT') or clean_query.startswith('WITH')):
        return False, "Only SELECT queries are allowed"

    # Basic syntax checks
    if clean_query.count('(') != clean_query.count(')'):
        return False, "Mismatched parentheses in query"

    return True, None


def _get_cache_key(query: str) -> str:
    """Generate a cache key for a query."""
    return query.strip().lower()


def _cleanup_query_cache():
    """Remove expired entries from query cache."""
    global _query_cache
    current_time = time.time()
    expired_keys = [
        key for key, (_, _, _, timestamp) in _query_cache.items()
        if current_time - timestamp > QUERY_CACHE_TTL
    ]
    for key in expired_keys:
        del _query_cache[key]

    # If cache is still too large, remove oldest entries
    if len(_query_cache) > MAX_QUERY_CACHE_SIZE:
        sorted_items = sorted(_query_cache.items(), key=lambda x: x[1][3])
        _query_cache = dict(sorted_items[-MAX_QUERY_CACHE_SIZE:])


def run_query(query: str, max_retries: int = 2, use_cache: bool = True) -> Tuple[Any, pd.DataFrame, str]:
    """
    Execute SQL query with validation, caching, and retry logic.

    Args:
        query: SQL query to execute
        max_retries: Number of retry attempts on failure
        use_cache: Whether to use query result caching

    Returns:
        Tuple of (raw_response, dataframe, query)

    Raises:
        QueryValidationError: If query fails validation
        QueryExecutionError: If query execution fails after retries
    """
    # Validate query first
    is_valid, error_message = validate_query(query)
    if not is_valid:
        raise QueryValidationError(error_message)

    # Check cache
    cache_key = _get_cache_key(query)
    if use_cache and cache_key in _query_cache:
        cached_data, cached_df, cached_query, timestamp = _query_cache[cache_key]
        if time.time() - timestamp < QUERY_CACHE_TTL:
            return cached_data, cached_df.copy(), cached_query

    # Cleanup old cache entries periodically
    _cleanup_query_cache()

    last_error = None
    for attempt in range(max_retries + 1):
        try:
            db = get_snowflake_db()
            data_without_columns = db.run(query)
            data = db.run(query, include_columns=True)

            if isinstance(data, str):
                try:
                    data = ast.literal_eval(data)
                except (ValueError, SyntaxError) as e:
                    raise QueryExecutionError(f"Failed to parse query results: {str(e)}")

            result_df = pd.DataFrame(data)

            # Cache the result
            if use_cache:
                _query_cache[cache_key] = (data_without_columns, result_df.copy(), query, time.time())

            return data_without_columns, result_df, query

        except QueryValidationError:
            raise
        except ConnectionError as e:
            last_error = e
            # Reset connection cache on connection errors
            global _db_connection_cache
            _db_connection_cache = None
            if attempt < max_retries:
                time.sleep(1 * (attempt + 1))  # Exponential backoff
                continue
            raise QueryExecutionError(f"Connection failed after {max_retries + 1} attempts: {str(e)}")
        except Exception as e:
            last_error = e
            if attempt < max_retries:
                time.sleep(0.5 * (attempt + 1))
                continue

    raise QueryExecutionError(f"Query failed after {max_retries + 1} attempts: {str(last_error)}")


def clear_cache():
    """Clear all caches. Useful for testing or manual refresh."""
    global _db_connection_cache, _schema_cache, _query_cache
    global _db_cache_timestamp, _schema_cache_timestamp

    _db_connection_cache = None
    _db_cache_timestamp = 0
    _schema_cache = None
    _schema_cache_timestamp = 0
    _query_cache = {}