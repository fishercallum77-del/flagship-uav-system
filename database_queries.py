
import database
import json


# ==========================================
# MISSION PERFORMANCE REPORT
# ==========================================

performance = database.get_mission_performance(
    "ground_station.db"
)

print("\n==== Mission Performance ====")

if performance is None:
    print("No mission telemetry available.")

else:
    print(
        f"Telemetry Records: "
        f"{performance['telemetry_records']}"
    )

    print(
        f"Mission Duration: "
        f"{performance['mission_duration']:.1f} seconds"
    )

    print(
        f"Average Speed: "
        f"{performance['average_speed']:.2f} m/s"
    )

    print(
        f"Maximum Altitude: "
        f"{performance['maximum_altitude']:.2f} m"
    )

    print(
        f"Starting Battery: "
        f"{performance['starting_battery']:.2f}%"
    )

    print(
        f"Ending Battery: "
        f"{performance['ending_battery']:.2f}%"
    )

    print(
        f"Battery Consumed: "
        f"{performance['battery_consumed']:.2f}%"
    )

    print(
        f"Mission Events: "
        f"{performance['event_count']}"
    )


# ==========================================
# RETRIEVE HISTORICAL EVENTS
# ==========================================

events = database.get_all_events(
    "ground_station.db"
)

telemetry = database.get_telemetry(
    "ground_station.db"
)


# ==========================================
# DISPLAY RAW HISTORICAL EVENTS
# ==========================================

print("\n==== Historical Mission Events ====")

for event in events:
    print(event)


# ==========================================
# DISPLAY DECODED EVENT DATA
# ==========================================

print("\n==== Decoded Event Data ====")

for event in events:
    event_data = json.loads(event[3])

    print(event[1])
    print(event_data)


# ==========================================
# MISSION TIMELINE FUNCTION
# ==========================================

def display_mission_timeline(events):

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

            print(
                f"Waypoint: "
                f"{event_data['waypoint']}"
            )

            print(
                f"Position: "
                f"{event_data['latitude']:.6f}, "
                f"{event_data['longitude']:.6f}"
            )

            print(
                f"Battery: "
                f"{event_data['battery']:.2f}%"
            )

            print(
                f"Distance from waypoint: "
                f"{event_data['distance_to_waypoint']:.2f}m"
            )

        print(f"Event details: {event_details}")


# ==========================================
# RUN MISSION TIMELINE
# ==========================================

display_mission_timeline(events)

def build_combined_timeline(telemetry, events):

    timeline = []

    # Add telemetry records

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

    # Add historical events

    for event in events:

        entry = {
            "time": event[0],
            "type": "EVENT",
            "details": event[2],
            "event_type": event[1],
            "data": json.loads(event[3])
        }

        timeline.append(entry)

    # Sort all records chronologically

    timeline.sort(
        key=lambda entry: entry["time"]
    )

    return timeline


def generate_reconstruction_summary(timeline):

    telemetry_records = []
    mission_events = []

    for entry in timeline:

        if entry["type"] == "TELEMETRY":

            telemetry_records.append(entry)

        elif entry["type"] == "EVENT":

            mission_events.append(entry)

    summary = {
        "total_records": len(telemetry_records),
        "total_events": len(mission_events),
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
            timeline[i]["time"] <= timeline[i + 1]["time"]
            for i in range(len(timeline) - 1)
        )
    }

    return summary

def display_combined_timeline(timeline):
    print("\n==== Combined Mission Reconstruction ====")

    for entry in timeline:

        if entry["type"] == "TELEMETRY":

            print(
                f"T+{entry['time']:.0f}s | TELEMETRY | "
                f"Altitude: {entry['altitude']:.1f}m | "
                f"Speed: {entry['speed']:.1f}m/s | "
                f"Battery: {entry['battery']:.2f}% | "
                f"Heading: {entry['heading']:.1f}° | "
            )

        elif entry["type"] == "EVENT":

            print(
                f"T+{entry['time']:.0f}s | EVENT | "
                f"{entry['event_type']} | "
                f"{entry['details']} | "
            )

combined_timeline = build_combined_timeline(
    telemetry,
    events
)

display_combined_timeline(combined_timeline)
reconstruction_summary = generate_reconstruction_summary(
    combined_timeline
)

print("\n==== Mission Reconstruction Summary ====")

for key, value in reconstruction_summary.items():
    print(f"{key}: {value}")