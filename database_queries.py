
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