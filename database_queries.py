"""
ORION - Database Query and Mission Reconstruction
==================================================

Purpose:
    Tests the Ground Station database interface and demonstrates
    how stored UAV telemetry and mission events can be retrieved,
    analysed and reconstructed.

Database:
    SQLite

Responsibilities:
    - Retrieve registered missions.
    - Select a mission for historical reconstruction.
    - Retrieve mission performance statistics.
    - Retrieve historical telemetry and mission events.
    - Decode stored event data.
    - Display a chronological mission event timeline.
    - Combine telemetry and events into one mission timeline.
    - Generate a historical mission reconstruction summary.
    - Retrieve the latest UAV status.
"""

import json

from database import (
    get_all_missions,
    get_mission,
    get_mission_performance,
    get_all_events,
    get_telemetry,
    get_latest_telemetry,
    get_telemetry_history
)


# ============================================================
# CONFIGURATION
# ============================================================

DATABASE_FILE = "ground_station.db"

# Set this to a mission ID to inspect a particular mission.
# Leave as None to select the latest registered mission.

MISSION_ID = None


# ============================================================
# 1. RETRIEVE REGISTERED MISSIONS
# ============================================================

missions = get_all_missions(DATABASE_FILE)

print("\n==== Registered Missions ====")

if missions:

    for mission in missions:

        print(
            f"Mission ID: {mission[0]} | "
            f"Source: {mission[2]} | "
            f"Telemetry: {mission[6]} | "
            f"Events: {mission[7]}"
        )

else:
    print("No missions found in the database.")


# ============================================================
# 2. SELECT MISSION
# ============================================================

if not missions:
    raise SystemExit("\nNo missions available for reconstruction.")

if MISSION_ID is None:
    selected_mission_id = missions[-1][0]

else:
    selected_mission_id = MISSION_ID

selected_mission = get_mission(
    DATABASE_FILE,
    selected_mission_id
)

if selected_mission is None:
    raise SystemExit(
        f"\nMission ID {selected_mission_id} was not found."
    )

print("\n==== Selected Mission ====")
print(f"Mission ID: {selected_mission[0]}")
print(f"Source File: {selected_mission[2]}")
print(f"Created: {selected_mission[3]}")
print(f"Start Time: {selected_mission[4]}")
print(f"End Time: {selected_mission[5]}")


# ============================================================
# 3. MISSION PERFORMANCE
# ============================================================

performance = get_mission_performance(
    DATABASE_FILE,
    selected_mission_id
)

print("\n==== Mission Performance ====")

if performance is not None:

    for key, value in performance.items():
        print(f"{key}: {value}")

else:
    print("No mission performance data available.")


# ============================================================
# 4. RETRIEVE HISTORICAL DATA
# ============================================================

events = get_all_events(
    DATABASE_FILE,
    selected_mission_id
)

telemetry = get_telemetry(
    DATABASE_FILE,
    selected_mission_id
)

print("\n==== Historical Mission Events ====")

if events:

    for event in events:
        print(event)

else:
    print("No mission events found.")


# ============================================================
# 5. DISPLAY DECODED EVENT DATA
# ============================================================

print("\n==== Decoded Event Data ====")

for event in events:

    event_time = event[0]
    event_type = event[1]
    event_data = json.loads(event[3])

    print(f"\nT+{event_time:.0f}s | {event_type}")
    print(event_data)


# ============================================================
# 6. DISPLAY MISSION EVENT TIMELINE
# ============================================================

def display_mission_timeline(events):
    """Display mission events with their decoded information."""

    print("\n==== Mission Timeline ====")

    for event in events:

        event_time = event[0]
        event_type = event[1]
        event_details = event[2]
        event_data = json.loads(event[3])

        print(f"\nT+{event_time:.0f}s | {event_type}")

        if event_type == "FLIGHT_STATE_CHANGED":

            print(
                f"Flight state: "
                f"{event_data['previous_state']} -> "
                f"{event_data['current_state']}"
            )

        elif event_type == "FLIGHT_MODE_CHANGED":

            print(
                f"Flight mode: "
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

        elif event_type == "ANOMALY_DETECTED":

            print(
                f"Anomaly: "
                f"{event_data['anomaly_type']}"
            )

            print(f"Value: {event_data['value']}")

        print(f"Event details: {event_details}")


display_mission_timeline(events)


# ============================================================
# 7. BUILD COMBINED MISSION TIMELINE
# ============================================================

def build_combined_timeline(telemetry, events):
    """
    Combine telemetry records and mission events into one
    chronologically ordered timeline.
    """

    timeline = []

    # --------------------------------------------------------
    # Add telemetry records.
    # --------------------------------------------------------

    for record in telemetry:

        entry = {
            "time": record[1],
            "type": "TELEMETRY",
            "latitude": record[2],
            "longitude": record[3],
            "altitude": record[4],
            "speed": record[5],
            "battery": record[6],
            "heading": record[7],
            "flight_state": record[10],
            "flight_mode": record[11]
        }

        timeline.append(entry)

    # --------------------------------------------------------
    # Add mission events.
    # --------------------------------------------------------

    for event in events:

        entry = {
            "time": event[0],
            "type": "EVENT",
            "details": event[2],
            "event_type": event[1],
            "data": json.loads(event[3])
        }

        timeline.append(entry)

    # --------------------------------------------------------
    # Sort all entries by simulation time.
    # --------------------------------------------------------

    timeline.sort(
        key=lambda entry: entry["time"]
    )

    return timeline


# ============================================================
# 8. GENERATE MISSION RECONSTRUCTION SUMMARY
# ============================================================

def generate_reconstruction_summary(timeline):
    """Generate a summary of the reconstructed mission."""

    telemetry_records = [
        entry for entry in timeline
        if entry["type"] == "TELEMETRY"
    ]

    event_records = [
        entry for entry in timeline
        if entry["type"] == "EVENT"
    ]

    if not telemetry_records:
        return None

    summary = {
        "total_records": len(telemetry_records),
        "total_events": len(event_records),

        "mission_start": telemetry_records[0]["time"],
        "mission_end": telemetry_records[-1]["time"],

        "start_position": (
            telemetry_records[0]["latitude"],
            telemetry_records[0]["longitude"]
        ),

        "end_position": (
            telemetry_records[-1]["latitude"],
            telemetry_records[-1]["longitude"]
        ),

        "chronological": all(
            timeline[index]["time"]
            <= timeline[index + 1]["time"]
            for index in range(len(timeline) - 1)
        )
    }

    return summary


# ============================================================
# 9. DISPLAY COMBINED MISSION RECONSTRUCTION
# ============================================================

def display_combined_timeline(timeline):
    """Display telemetry and mission events chronologically."""

    print("\n==== Combined Mission Reconstruction ====")

    for entry in timeline:

        if entry["type"] == "TELEMETRY":

            print(
                f"T+{entry['time']:.0f}s | TELEMETRY | "
                f"Altitude: {entry['altitude']:.1f}m | "
                f"Speed: {entry['speed']:.1f}m/s | "
                f"Battery: {entry['battery']:.2f}% | "
                f"Heading: {entry['heading']:.1f}°"
            )

        elif entry["type"] == "EVENT":

            print(
                f"T+{entry['time']:.0f}s | EVENT | "
                f"{entry['event_type']} | "
                f"{entry['details']}"
            )


# ============================================================
# 10. RUN HISTORICAL MISSION RECONSTRUCTION
# ============================================================

combined_timeline = build_combined_timeline(
    telemetry,
    events
)

display_combined_timeline(combined_timeline)

reconstruction_summary = generate_reconstruction_summary(
    combined_timeline
)

print("\n==== Mission Reconstruction Summary ====")

if reconstruction_summary is not None:

    for key, value in reconstruction_summary.items():
        print(f"{key}: {value}")

else:
    print("No telemetry records available for reconstruction.")


# ============================================================
# 11. RETRIEVE LATEST UAV STATUS
# ============================================================

latest_telemetry = get_latest_telemetry(
    DATABASE_FILE,
    selected_mission_id
)

print("\n==== Latest UAV Status ====")

if latest_telemetry is not None:

    print(f"Simulation Time: {latest_telemetry[0]}s")
    print(f"Latitude: {latest_telemetry[1]}")
    print(f"Longitude: {latest_telemetry[2]}")
    print(f"Altitude: {latest_telemetry[3]}m")
    print(f"Speed: {latest_telemetry[4]}m/s")
    print(f"Battery: {latest_telemetry[5]}%")
    print(f"Heading: {latest_telemetry[6]}°")
    print(f"Flight State: {latest_telemetry[7]}")
    print(f"Flight Mode: {latest_telemetry[8]}")

else:
    print("No telemetry records found.")


# ============================================================
# 12. RETRIEVE HISTORICAL TELEMETRY
# ============================================================

telemetry_history = get_telemetry_history(
    DATABASE_FILE,
    selected_mission_id
)

print("\n==== Telemetry History ====")

print(f"Records retrieved: {len(telemetry_history)}")

if telemetry_history:

    print("\nFirst record:")
    print(telemetry_history[0])

    print("\nLast record:")
    print(telemetry_history[-1])

else:
    print("No historical telemetry records found.")