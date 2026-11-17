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
        INSERT INTO events (
            time,
            type,
            details,
            data
        )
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
        ORDER BY simulation_time
    """)

    rows = cursor.fetchall()

    connection.close()

    return rows