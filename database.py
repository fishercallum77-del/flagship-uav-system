"""
ORION - Ground Station Database
================================

Purpose:
    Provides the database interface for storing, managing and retrieving
    UAV telemetry, mission events and historical mission information.

Database:
    SQLite

Tables:
    missions   - Stores mission identity and summary information.
    telemetry  - Stores UAV flight telemetry linked to a mission.
    events     - Stores mission events linked to a mission.

Responsibilities:
    - Create and initialise the database.
    - Safely migrate the previous database structure.
    - Register and identify individual missions.
    - Prevent duplicate mission imports.
    - Store telemetry and mission events against a mission ID.
    - Retrieve current and historical mission telemetry.
    - Retrieve mission events.
    - Generate mission performance statistics.

Design:
    Every telemetry record and event belongs to a mission.
    A mission key uniquely identifies an imported telemetry dataset.
"""

import json
import sqlite3

from contextlib import contextmanager


# ============================================================
# DATABASE CONNECTION
# ============================================================

@contextmanager
def get_connection(filename):
    """
    Open a database connection and ensure it is closed afterwards.

    Foreign-key enforcement is enabled for every connection.
    """

    connection = sqlite3.connect(filename)
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ============================================================
# DATABASE INITIALISATION AND MIGRATION
# ============================================================

def table_exists(connection, table_name):
    """Check whether a table exists in the database."""

    result = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name = ?
        """,
        (table_name,)
    ).fetchone()

    return result is not None


def get_table_columns(connection, table_name):
    """Return the column names belonging to a database table."""

    result = connection.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    return [column[1] for column in result]


def create_database(filename):
    """
    Create the ORION database and initialise its schema.

    If the previous database structure is detected, its existing
    telemetry and events are migrated into a legacy mission.

    The original tables are retained under legacy table names.
    """

    with get_connection(filename) as connection:

        # ----------------------------------------------------
        # Detect and preserve the previous database structure.
        # ----------------------------------------------------

        if table_exists(connection, "telemetry"):

            telemetry_columns = get_table_columns(
                connection,
                "telemetry"
            )

            if "mission_id" not in telemetry_columns:

                if not table_exists(connection, "telemetry_legacy"):

                    connection.execute(
                        """
                        ALTER TABLE telemetry
                        RENAME TO telemetry_legacy
                        """
                    )

        if table_exists(connection, "events"):

            event_columns = get_table_columns(
                connection,
                "events"
            )

            if "mission_id" not in event_columns:

                if not table_exists(connection, "events_legacy"):

                    connection.execute(
                        """
                        ALTER TABLE events
                        RENAME TO events_legacy
                        """
                    )

        # ----------------------------------------------------
        # Create the missions table.
        # ----------------------------------------------------

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS missions (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                mission_key TEXT NOT NULL UNIQUE,

                source_file TEXT,

                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                start_time REAL,

                end_time REAL,

                telemetry_count INTEGER NOT NULL DEFAULT 0,

                event_count INTEGER NOT NULL DEFAULT 0
            )
            """
        )

        # ----------------------------------------------------
        # Create the telemetry table.
        # ----------------------------------------------------

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS telemetry (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                mission_id INTEGER NOT NULL,

                simulation_time REAL NOT NULL,

                latitude REAL NOT NULL,

                longitude REAL NOT NULL,

                altitude REAL NOT NULL,

                speed REAL NOT NULL,

                battery REAL NOT NULL,

                heading REAL NOT NULL,

                target_heading REAL NOT NULL,

                heading_difference REAL NOT NULL,

                flight_state TEXT NOT NULL,

                flight_mode TEXT NOT NULL,

                current_waypoint INTEGER NOT NULL,

                distance_to_waypoint REAL NOT NULL,

                FOREIGN KEY (mission_id)
                    REFERENCES missions(id)
                    ON DELETE CASCADE,

                UNIQUE (mission_id, simulation_time)
            )
            """
        )

        # ----------------------------------------------------
        # Create the events table.
        # ----------------------------------------------------

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS events (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                mission_id INTEGER NOT NULL,

                time REAL NOT NULL,

                type TEXT NOT NULL,

                details TEXT NOT NULL,

                data TEXT NOT NULL,

                FOREIGN KEY (mission_id)
                    REFERENCES missions(id)
                    ON DELETE CASCADE,

                UNIQUE (mission_id, time, type, details, data)
            )
            """
        )

        # ----------------------------------------------------
        # Create indexes for mission-specific retrieval.
        # ----------------------------------------------------

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_telemetry_mission_time
            ON telemetry(mission_id, simulation_time)
            """
        )

        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_events_mission_time
            ON events(mission_id, time)
            """
        )

        # ----------------------------------------------------
        # Migrate previous telemetry and events if present.
        # ----------------------------------------------------

        migrate_legacy_database(connection)


def migrate_legacy_database(connection):
    """
    Migrate records from the previous database structure.

    Existing records are assigned to one legacy mission.
    Duplicate telemetry timestamps and identical events are
    ignored during migration.
    """

    has_legacy_telemetry = table_exists(
        connection,
        "telemetry_legacy"
    )

    has_legacy_events = table_exists(
        connection,
        "events_legacy"
    )

    if not has_legacy_telemetry and not has_legacy_events:
        return

    mission_key = "legacy-database-migration-v1"

    connection.execute(
        """
        INSERT OR IGNORE INTO missions (mission_key, source_file)
        VALUES (?, ?)
        """,
        (mission_key, "Previous database records")
    )

    mission = connection.execute(
        """
        SELECT id
        FROM missions
        WHERE mission_key = ?
        """,
        (mission_key,)
    ).fetchone()

    mission_id = mission[0]

    # --------------------------------------------------------
    # Migrate previous telemetry.
    # --------------------------------------------------------

    if has_legacy_telemetry:

        legacy_columns = get_table_columns(
            connection,
            "telemetry_legacy"
        )

        required_columns = [
            "simulation_time",
            "latitude",
            "longitude",
            "altitude",
            "speed",
            "battery",
            "heading",
            "target_heading",
            "heading_difference",
            "flight_state",
            "flight_mode",
            "current_waypoint",
            "distance_to_waypoint"
        ]

        if all(
            column in legacy_columns
            for column in required_columns
        ):

            rows = connection.execute(
                """
                SELECT DISTINCT
                    simulation_time,
                    latitude,
                    longitude,
                    altitude,
                    speed,
                    battery,
                    heading,
                    target_heading,
                    heading_difference,
                    flight_state,
                    flight_mode,
                    current_waypoint,
                    distance_to_waypoint
                FROM telemetry_legacy
                ORDER BY simulation_time
                """
            ).fetchall()

            for row in rows:

                connection.execute(
                    """
                    INSERT OR IGNORE INTO telemetry (
                        mission_id,
                        simulation_time,
                        latitude,
                        longitude,
                        altitude,
                        speed,
                        battery,
                        heading,
                        target_heading,
                        heading_difference,
                        flight_state,
                        flight_mode,
                        current_waypoint,
                        distance_to_waypoint
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (mission_id, *row)
                )

    # --------------------------------------------------------
    # Migrate previous events.
    # --------------------------------------------------------

    if has_legacy_events:

        legacy_columns = get_table_columns(
            connection,
            "events_legacy"
        )

        required_columns = [
            "time",
            "type",
            "details",
            "data"
        ]

        if all(
            column in legacy_columns
            for column in required_columns
        ):

            rows = connection.execute(
                """
                SELECT DISTINCT time, type, details, data
                FROM events_legacy
                ORDER BY time
                """
            ).fetchall()

            for row in rows:

                connection.execute(
                    """
                    INSERT OR IGNORE INTO events (
                        mission_id,
                        time,
                        type,
                        details,
                        data
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (mission_id, *row)
                )

    # --------------------------------------------------------
    # Update the legacy mission summary.
    # --------------------------------------------------------

    _update_mission_summary(connection, mission_id)


# ============================================================
# MISSION MANAGEMENT
# ============================================================

def create_mission(
    filename,
    mission_key,
    source_file,
    start_time,
    end_time,
    telemetry_count
):
    """
    Register a mission using its unique dataset fingerprint.

    Returns:
        (mission_id, created)

        created is True when a new mission is registered.
        created is False when the mission already exists.
    """

    with get_connection(filename) as connection:

        existing_mission = connection.execute(
            """
            SELECT id
            FROM missions
            WHERE mission_key = ?
            """,
            (mission_key,)
        ).fetchone()

        if existing_mission is not None:
            return existing_mission[0], False

        cursor = connection.execute(
            """
            INSERT INTO missions (
                mission_key,
                source_file,
                start_time,
                end_time,
                telemetry_count
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                mission_key,
                source_file,
                start_time,
                end_time,
                telemetry_count
            )
        )

        return cursor.lastrowid, True


def get_all_missions(filename):
    """Retrieve all registered missions."""

    with get_connection(filename) as connection:

        return connection.execute(
            """
            SELECT
                id,
                mission_key,
                source_file,
                created_at,
                start_time,
                end_time,
                telemetry_count,
                event_count
            FROM missions
            ORDER BY id
            """
        ).fetchall()


def get_mission(filename, mission_id):
    """Retrieve information about one mission."""

    with get_connection(filename) as connection:

        return connection.execute(
            """
            SELECT
                id,
                mission_key,
                source_file,
                created_at,
                start_time,
                end_time,
                telemetry_count,
                event_count
            FROM missions
            WHERE id = ?
            """,
            (mission_id,)
        ).fetchone()


def _update_mission_summary(connection, mission_id):
    """Update stored telemetry counts and time range using an open connection."""

    telemetry_summary = connection.execute(
        """
        SELECT
            COUNT(*),
            MIN(simulation_time),
            MAX(simulation_time)
        FROM telemetry
        WHERE mission_id = ?
        """,
        (mission_id,)
    ).fetchone()

    event_count = connection.execute(
        """
        SELECT COUNT(*)
        FROM events
        WHERE mission_id = ?
        """,
        (mission_id,)
    ).fetchone()[0]

    connection.execute(
        """
        UPDATE missions
        SET
            telemetry_count = ?,
            event_count = ?,
            start_time = ?,
            end_time = ?
        WHERE id = ?
        """,
        (
            telemetry_summary[0],
            event_count,
            telemetry_summary[1],
            telemetry_summary[2],
            mission_id
        )
    )


def update_mission_summary(filename, mission_id):
    """Refresh the stored summary information for one mission."""

    with get_connection(filename) as connection:
        _update_mission_summary(connection, mission_id)


# ============================================================
# TELEMETRY STORAGE
# ============================================================

def insert_telemetry(filename, mission_id, telemetry):
    """Insert one telemetry record for a specific mission."""

    with get_connection(filename) as connection:

        connection.execute(
            """
            INSERT INTO telemetry (
                mission_id,
                simulation_time,
                latitude,
                longitude,
                altitude,
                speed,
                battery,
                heading,
                target_heading,
                heading_difference,
                flight_state,
                flight_mode,
                current_waypoint,
                distance_to_waypoint
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(mission_id, simulation_time) DO NOTHING
            """,
            (
                mission_id,
                telemetry["simulation_time"],
                telemetry["latitude"],
                telemetry["longitude"],
                telemetry["altitude"],
                telemetry["speed"],
                telemetry["battery"],
                telemetry["heading"],
                telemetry["target_heading"],
                telemetry["heading_difference"],
                telemetry["flight_state"],
                telemetry["flight_mode"],
                telemetry["current_waypoint"],
                telemetry["distance_to_waypoint"]
            )
        )


def insert_event(filename, mission_id, event):
    """Insert one mission event and serialise its associated data."""

    event_data = json.dumps(
        event["data"],
        sort_keys=True
    )

    with get_connection(filename) as connection:

        connection.execute(
            """
            INSERT INTO events (
                mission_id,
                time,
                type,
                details,
                data
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(
                mission_id,
                time,
                type,
                details,
                data
            ) DO NOTHING
            """,
            (
                mission_id,
                event["time"],
                event["type"],
                event["details"],
                event_data
            )
        )


# ============================================================
# TELEMETRY RETRIEVAL
# ============================================================

def get_telemetry(filename, mission_id):
    """Retrieve all telemetry records for one mission."""

    with get_connection(filename) as connection:

        return connection.execute(
            """
            SELECT
                id,
                simulation_time,
                latitude,
                longitude,
                altitude,
                speed,
                battery,
                heading,
                target_heading,
                heading_difference,
                flight_state,
                flight_mode,
                current_waypoint,
                distance_to_waypoint
            FROM telemetry
            WHERE mission_id = ?
            ORDER BY simulation_time
            """,
            (mission_id,)
        ).fetchall()


def get_latest_telemetry(filename, mission_id):
    """Retrieve the latest UAV status for one mission."""

    with get_connection(filename) as connection:

        return connection.execute(
            """
            SELECT
                simulation_time,
                latitude,
                longitude,
                altitude,
                speed,
                battery,
                heading,
                flight_state,
                flight_mode
            FROM telemetry
            WHERE mission_id = ?
            ORDER BY simulation_time DESC
            LIMIT 1
            """,
            (mission_id,)
        ).fetchone()


def get_telemetry_history(filename, mission_id):
    """Retrieve the key historical telemetry fields for one mission."""

    with get_connection(filename) as connection:

        return connection.execute(
            """
            SELECT
                simulation_time,
                altitude,
                speed,
                battery,
                heading
            FROM telemetry
            WHERE mission_id = ?
            ORDER BY simulation_time
            """,
            (mission_id,)
        ).fetchall()


def get_telemetry_after_time(
    filename,
    mission_id,
    start_time,
    limit=100
):
    """Retrieve telemetry after a specified mission time."""

    with get_connection(filename) as connection:

        return connection.execute(
            """
            SELECT
                id,
                simulation_time,
                latitude,
                longitude,
                altitude,
                speed,
                battery,
                heading,
                target_heading,
                heading_difference,
                flight_state,
                flight_mode,
                current_waypoint,
                distance_to_waypoint
            FROM telemetry
            WHERE mission_id = ?
            AND simulation_time > ?
            ORDER BY simulation_time
            LIMIT ?
            """,
            (mission_id, start_time, limit)
        ).fetchall()


# ============================================================
# EVENT RETRIEVAL
# ============================================================

def get_all_events(filename, mission_id):
    """Retrieve all events for one mission in chronological order."""

    with get_connection(filename) as connection:

        return connection.execute(
            """
            SELECT time, type, details, data
            FROM events
            WHERE mission_id = ?
            ORDER BY time
            """,
            (mission_id,)
        ).fetchall()


def get_events_after_time(filename, mission_id, start_time):
    """Retrieve mission events after a specified simulation time."""

    with get_connection(filename) as connection:

        return connection.execute(
            """
            SELECT time, type, details, data
            FROM events
            WHERE mission_id = ?
            AND time > ?
            ORDER BY time
            """,
            (mission_id, start_time)
        ).fetchall()


# ============================================================
# MISSION PERFORMANCE
# ============================================================

def get_mission_performance(filename, mission_id):
    """Calculate performance statistics for one mission."""

    with get_connection(filename) as connection:

        telemetry_summary = connection.execute(
            """
            SELECT
                COUNT(*),
                MIN(simulation_time),
                MAX(simulation_time),
                MAX(altitude),
                AVG(speed)
            FROM telemetry
            WHERE mission_id = ?
            """,
            (mission_id,)
        ).fetchone()

        if telemetry_summary[0] == 0:
            return None

        battery_summary = connection.execute(
            """
            SELECT
                (
                    SELECT battery
                    FROM telemetry
                    WHERE mission_id = ?
                    ORDER BY simulation_time
                    LIMIT 1
                ),
                (
                    SELECT battery
                    FROM telemetry
                    WHERE mission_id = ?
                    ORDER BY simulation_time DESC
                    LIMIT 1
                )
            """,
            (mission_id, mission_id)
        ).fetchone()

        event_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM events
            WHERE mission_id = ?
            """,
            (mission_id,)
        ).fetchone()[0]

        distance_summary = connection.execute(
            """
            SELECT latitude, longitude
            FROM telemetry
            WHERE mission_id = ?
            ORDER BY simulation_time
            """,
            (mission_id,)
        ).fetchall()

        total_distance = 0.0

        for index in range(1, len(distance_summary)):

            previous = distance_summary[index - 1]
            current = distance_summary[index]

            north_difference = (
                current[0] - previous[0]
            ) * 111000

            east_difference = (
                current[1] - previous[1]
            ) * 111000

            total_distance += (
                north_difference ** 2
                + east_difference ** 2
            ) ** 0.5

        starting_battery = battery_summary[0]
        current_battery = battery_summary[1]

        return {
            "telemetry_records": telemetry_summary[0],
            "mission_duration": (
                telemetry_summary[2] - telemetry_summary[1]
            ),
            "starting_battery": starting_battery,
            "current_battery": current_battery,
            "battery_consumed": (
                starting_battery - current_battery
            ),
            "highest_altitude": telemetry_summary[3],
            "average_speed": telemetry_summary[4],
            "total_distance": total_distance,
            "total_events": event_count
        }