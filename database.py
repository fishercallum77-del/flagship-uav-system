
import sqlite3
import json


def create_database(filename):
    connection = sqlite3.connect(filename)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            simulation_time REAL,
            latitude REAL,
            longitude REAL,
            altitude REAL,
            speed REAL,
            battery REAL,
            heading REAL,
            target_heading REAL,
            heading_difference REAL,
            flight_state TEXT,
            flight_mode TEXT,
            current_waypoint INTEGER,
            distance_to_waypoint REAL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time REAL,
            type TEXT,
            details TEXT,
            data TEXT
        )
    """)

    connection.commit()
    connection.close()


def insert_telemetry(filename, telemetry):
    connection = sqlite3.connect(filename)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO telemetry (
            simulation_time, latitude, longitude, altitude, speed,
            battery, heading, target_heading, heading_difference,
            flight_state, flight_mode, current_waypoint,
            distance_to_waypoint
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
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
    ))

    connection.commit()
    connection.close()


def insert_event(filename, event):
    connection = sqlite3.connect(filename)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO events (time, type, details, data)
        VALUES (?, ?, ?, ?)
    """, (
        event["time"],
        event["type"],
        event["details"],
        json.dumps(event["data"])
    ))

    connection.commit()
    connection.close()


def get_telemetry(filename):
    connection = sqlite3.connect(filename)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            id, simulation_time, latitude, longitude,
            altitude, speed, battery, heading,
            target_heading, heading_difference,
            flight_state, flight_mode, current_waypoint,
            distance_to_waypoint
        FROM telemetry
        ORDER BY simulation_time
    """)

    rows = cursor.fetchall()
    connection.close()

    return rows


def get_events_after_time(filename, start_time):
    connection = sqlite3.connect(filename)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT time, type, details
        FROM events
        WHERE time > ?
        ORDER BY time
    """, (start_time,))

    rows = cursor.fetchall()
    connection.close()

    return rows


def get_telemetry_after_time(filename, start_time, limit):
    connection = sqlite3.connect(filename)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            simulation_time,
            altitude,
            speed,
            battery,
            heading,
            flight_state
        FROM telemetry
        WHERE simulation_time >= ?
        ORDER BY simulation_time
        LIMIT ?
    """, (start_time, limit))

    rows = cursor.fetchall()
    connection.close()

    return rows


def get_mission_performance(filename):
    connection = sqlite3.connect(filename)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            COUNT(*),
            MIN(simulation_time),
            MAX(simulation_time),
            AVG(speed),
            MAX(altitude),

            (SELECT battery
             FROM telemetry
             ORDER BY simulation_time ASC
             LIMIT 1),

            (SELECT battery
             FROM telemetry
             ORDER BY simulation_time DESC
             LIMIT 1),

            (SELECT COUNT(*)
             FROM events)

        FROM telemetry
    """)

    result = cursor.fetchone()
    connection.close()

    if result[0] == 0:
        return None

    return {
        "telemetry_records": result[0],
        "mission_start": result[1],
        "mission_end": result[2],
        "mission_duration": result[2] - result[1],
        "average_speed": result[3],
        "maximum_altitude": result[4],
        "starting_battery": result[5],
        "ending_battery": result[6],
        "battery_consumed": result[5] - result[6],
        "event_count": result[7]
    }


def get_all_events(filename):
    connection = sqlite3.connect(filename)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            time,
            type,
            details,
            data
        FROM events
        ORDER BY time ASC
    """)

    rows = cursor.fetchall()
    connection.close()

    return rows

def display_mission_timeline(events):
    print("\n==== Misstion Timeline ====")

    for event in events:
        event_time = event[0]
        event_type = event[1]
        event_details = event[2]
        event_data = json.loads(event[3])

        print(f"\nT+{event_time:.0f}s | {event_type}")

        if event_type == "FLIGHT_STATE_CHANGED":
            print(
                f"Flight State: "
                f"{event_data['previous_state']} -> "
            )

        elif event_type == "FLIGHT_MODE_CHANGED":
            print(
                f"Flight Mode: "
                f"{event_data['previous_mode']} -> "
                f"{event_data['current_mode']}"
            )

        elif event_type == "WAYPOINT_REACHED":
            print(f"Waypoint: {event_data['waypoint']}")
            print(
                f"Position: "
                f"{event_data['latitude']:.6f}, "
                f"{event_data['longitude']:.6f}"
            )
            print(f"Battery: {event_data['battery']:.2f}%")
            print(
                f"Distance from waypoint: "
                f"{event_data['distance_to_waypoint']:.2f}m"
            )
        print(f"Event Details: {event_details}")