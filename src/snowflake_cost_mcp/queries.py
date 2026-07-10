"""Parameterized SQL templates against Snowflake ACCOUNT_USAGE / metadata.

All templates here are read-only by construction. User-controlled values
(day windows, limits, query ids) are always passed as bind parameters,
never string-interpolated into the SQL text.

Note: ACCOUNT_USAGE views are eventually consistent -- Snowflake documents
latency of up to ~45 minutes to a few hours for these views, so results
here reflect recent history, not real-time state.
"""

SHOW_WAREHOUSES = "SHOW WAREHOUSES"

WAREHOUSE_CREDIT_USAGE = """
    SELECT
        warehouse_name,
        ROUND(SUM(credits_used), 2) AS total_credits_used,
        ROUND(SUM(credits_used_compute), 2) AS compute_credits_used,
        ROUND(SUM(credits_used_cloud_services), 2) AS cloud_services_credits_used,
        COUNT(*) AS metering_intervals
    FROM snowflake.account_usage.warehouse_metering_history
    WHERE start_time >= DATEADD('day', %s, CURRENT_TIMESTAMP())
    GROUP BY warehouse_name
    ORDER BY total_credits_used DESC
"""

EXPENSIVE_QUERIES = """
    SELECT
        query_id,
        warehouse_name,
        user_name,
        ROUND(total_elapsed_time / 1000.0, 2) AS elapsed_seconds,
        ROUND(bytes_scanned / POWER(1024, 3), 3) AS gb_scanned,
        ROUND(credits_used_cloud_services, 4) AS cloud_services_credits,
        execution_status,
        start_time,
        LEFT(query_text, 300) AS query_text_preview
    FROM snowflake.account_usage.query_history
    WHERE start_time >= DATEADD('day', %s, CURRENT_TIMESTAMP())
      AND execution_status = 'SUCCESS'
    ORDER BY total_elapsed_time DESC
    LIMIT %s
"""

WAREHOUSE_LOAD_PROFILE = """
    SELECT
        warehouse_name,
        COUNT(*) AS query_count,
        ROUND(AVG(total_elapsed_time) / 1000.0, 2) AS avg_elapsed_seconds,
        ROUND(AVG(queued_provisioning_time) / 1000.0, 2) AS avg_queued_provisioning_seconds,
        ROUND(AVG(queued_overload_time) / 1000.0, 2) AS avg_queued_overload_seconds,
        ROUND(SUM(bytes_scanned) / POWER(1024, 3), 2) AS total_gb_scanned
    FROM snowflake.account_usage.query_history
    WHERE start_time >= DATEADD('day', %s, CURRENT_TIMESTAMP())
    GROUP BY warehouse_name
"""

QUERY_DETAIL = """
    SELECT
        query_id,
        query_text,
        warehouse_name,
        warehouse_size,
        user_name,
        role_name,
        database_name,
        schema_name,
        start_time,
        end_time,
        ROUND(total_elapsed_time / 1000.0, 2) AS elapsed_seconds,
        ROUND(bytes_scanned / POWER(1024, 3), 3) AS gb_scanned,
        rows_produced,
        execution_status,
        error_message
    FROM snowflake.account_usage.query_history
    WHERE query_id = %s
"""
