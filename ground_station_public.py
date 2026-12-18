"""
ORION - Ground Station
======================

Purpose:
    Processes UAV telemetry, validates flight data, analyses mission
    performance and identifies significant mission events.

Responsibilities:
    - Load and parse UAV telemetry from CSV.
    - Validate telemetry records and their consistency.
    - Calculate mission performance statistics.
    - Analyse flight states and movement.
    - Identify waypoint transitions and anomalies.
    - Generate mission events.
    - Register missions in the ORION database.
    - Store telemetry and events against the correct mission.
    - Prevent repeated imports of an unchanged telemetry dataset.
"""

import csv
import hashlib
import math

import database


# ============================================================
# CONFIGURATION
# ============================================================

TELEMETRY_FILE = "telemetry_hayle.csv"
DATABASE_FILE = "ground_station_public.db"


# ============================================================
# TELEMETRY PARSING AND VALIDATION
# ============================================================

def parse_telemetry(telemetry):
    """Convert CSV telemetry fields into their correct data types."""

    telemetry["simulation_time"] = float(
        telemetry["simulation_time"]
    )
    telemetry["latitude"] = float(telemetry["latitude"])
    telemetry["longitude"] = float(telemetry["longitude"])
    telemetry["altitude"] = float(telemetry["altitude"])
    telemetry["speed"] = float(telemetry["speed"])
    telemetry["battery"] = float(telemetry["battery"])
    telemetry["heading"] = float(telemetry["heading"])
    telemetry["target_heading"] = float(
        telemetry["target_heading"]
    )
    telemetry["heading_difference"] = float(
        telemetry["heading_difference"]
    )
    telemetry["current_waypoint"] = int(
        telemetry["current_waypoint"]
    )
    telemetry["distance_to_waypoint"] = float(
        telemetry["distance_to_waypoint"]
    )

    return telemetry


def validate_telemetry(telemetry):
    """Check that a telemetry record contains valid values."""

    required_fields = [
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

    errors = []

    for field in required_fields:

        if field not in telemetry:
            errors.append(f"Missing field: {field}")

    if errors:
        return errors

    if not 0 <= telemetry["battery"] <= 100:
        errors.append("Battery must be between 0 and 100")

    if not 0 <= telemetry["heading"] < 360:
        errors.append(
            "Heading must be between 0 and 359.99 degrees"
        )

    if not 0 <= telemetry["target_heading"] < 360:
        errors.append(
            "Target heading must be between 0 and 359.99 degrees"
        )

    if telemetry["altitude"] < 0:
        errors.append("Altitude cannot be negative")

    if telemetry["speed"] < 0:
        errors.append("Speed cannot be negative")

    if telemetry["simulation_time"] < 0:
        errors.append("Simulation time cannot be negative")

    if telemetry["distance_to_waypoint"] < 0:
        errors.append("Distance to waypoint cannot be negative")

    return errors


def validate_telemetry_consistency(
    previous_telemetry,
    telemetry
):
    """Check that simulation time progresses correctly."""

    errors = []

    expected_time = (
        previous_telemetry["simulation_time"] + 1
    )

    if telemetry["simulation_time"] != expected_time:
        errors.append(
            "Simulation time is not progressing correctly"
        )

    return errors


def load_telemetry(filename):
    """Load, parse and validate telemetry records from a CSV file."""

    telemetry_history = []
    previous_telemetry = None

    with open(filename, "r", newline="") as file:

        reader = csv.DictReader(file)

        for row in reader:

            try:
                telemetry = parse_telemetry(row)

            except (ValueError, TypeError, KeyError) as error:
                print(f"Unable to parse telemetry record: {error}")
                continue

            validation_errors = validate_telemetry(telemetry)

            if validation_errors:

                print("Invalid telemetry record:")

                for error in validation_errors:
                    print(f"  - {error}")

                continue

            if previous_telemetry is not None:

                consistency_errors = (
                    validate_telemetry_consistency(
                        previous_telemetry,
                        telemetry
                    )
                )

                if consistency_errors:

                    print("Telemetry consistency error:")

                    for error in consistency_errors:
                        print(f"  - {error}")

                    continue

            previous_telemetry = telemetry
            telemetry_history.append(telemetry)

    return telemetry_history


# ============================================================
# MISSION IDENTIFICATION
# ============================================================

def generate_mission_key(filename):
    """
    Generate a unique fingerprint for a telemetry dataset.

    The SHA-256 hash changes whenever the contents of the
    telemetry file change.
    """

    file_hash = hashlib.sha256()

    with open(filename, "rb") as file:

        for chunk in iter(
            lambda: file.read(4096),
            b""
        ):
            file_hash.update(chunk)

    return file_hash.hexdigest()


# ============================================================
# UAV STATUS AND MISSION SUMMARY
# ============================================================

def get_current_uav_status(telemetry_history):
    """Return the latest UAV status."""

    if not telemetry_history:
        return None

    latest_telemetry = telemetry_history[-1]

    return {
        "latitude": latest_telemetry["latitude"],
        "longitude": latest_telemetry["longitude"],
        "altitude": latest_telemetry["altitude"],
        "speed": latest_telemetry["speed"],
        "heading": latest_telemetry["heading"],
        "battery": latest_telemetry["battery"],
        "flight_state": latest_telemetry["flight_state"],
        "flight_mode": latest_telemetry["flight_mode"],
        "current_waypoint": latest_telemetry["current_waypoint"],
        "distance_to_waypoint": (
            latest_telemetry["distance_to_waypoint"]
        )
    }


def calculate_total_distance(telemetry_history):
    """Calculate total distance travelled using consecutive positions."""

    if len(telemetry_history) < 2:
        return 0

    total_distance = 0

    for index in range(1, len(telemetry_history)):

        previous = telemetry_history[index - 1]
        current = telemetry_history[index]

        north_difference = (
            current["latitude"] - previous["latitude"]
        ) * 111000

        east_difference = (
            current["longitude"] - previous["longitude"]
        ) * 111000

        distance = math.sqrt(
            north_difference ** 2
            + east_difference ** 2
        )

        total_distance += distance

    return total_distance


def get_mission_summary(telemetry_history):
    """Calculate the main performance statistics for a mission."""

    if not telemetry_history:
        return None

    first_telemetry = telemetry_history[0]
    latest_telemetry = telemetry_history[-1]

    mission_duration = (
        latest_telemetry["simulation_time"]
        - first_telemetry["simulation_time"]
    )

    starting_battery = first_telemetry["battery"]
    current_battery = latest_telemetry["battery"]

    battery_consumed = starting_battery - current_battery

    highest_altitude = max(
        telemetry["altitude"]
        for telemetry in telemetry_history
    )

    total_distance = calculate_total_distance(
        telemetry_history
    )

    return {
        "telemetry_records": len(telemetry_history),
        "mission_duration": mission_duration,
        "starting_position": (
            first_telemetry["latitude"],
            first_telemetry["longitude"]
        ),
        "current_position": (
            latest_telemetry["latitude"],
            latest_telemetry["longitude"]
        ),
        "starting_battery": starting_battery,
        "current_battery": current_battery,
        "battery_consumed": battery_consumed,
        "highest_altitude": highest_altitude,
        "total_distance": total_distance,
        "current_waypoint": latest_telemetry["current_waypoint"]
    }


# ============================================================
# FLIGHT AND MOVEMENT ANALYSIS
# ============================================================

def analyze_flight_states(telemetry_history):
    """Calculate duration, speed and battery use for each flight state."""

    state_analysis = {}

    for telemetry in telemetry_history:

        state = telemetry["flight_state"]

        if state not in state_analysis:

            state_analysis[state] = {
                "records": 0,
                "start_time": telemetry["simulation_time"],
                "end_time": telemetry["simulation_time"],
                "starting_battery": telemetry["battery"],
                "current_battery": telemetry["battery"],
                "total_speed": 0
            }

        state_analysis[state]["records"] += 1

        state_analysis[state]["end_time"] = (
            telemetry["simulation_time"]
        )

        state_analysis[state]["current_battery"] = (
            telemetry["battery"]
        )

        state_analysis[state]["total_speed"] += (
            telemetry["speed"]
        )

    for state, data in state_analysis.items():

        data["duration"] = (
            data["end_time"]
            - data["start_time"]
            + 1
        )

        data["average_speed"] = (
            data["total_speed"] / data["records"]
        )

        data["battery_consumed"] = (
            data["starting_battery"]
            - data["current_battery"]
        )

        del data["total_speed"]

    return state_analysis


def analyze_movement(telemetry_history):
    """Analyse distance, speed, altitude and turning events."""

    if not telemetry_history:
        return None

    total_distance = calculate_total_distance(
        telemetry_history
    )

    speeds = [
        telemetry["speed"]
        for telemetry in telemetry_history
    ]

    altitudes = [
        telemetry["altitude"]
        for telemetry in telemetry_history
    ]

    turning_events = 0
    currently_turning = False

    for telemetry in telemetry_history:

        if telemetry["flight_mode"] == "TURNING":

            if not currently_turning:
                turning_events += 1

            currently_turning = True

        else:
            currently_turning = False

    return {
        "total_distance": total_distance,
        "average_speed": sum(speeds) / len(speeds),
        "maximum_speed": max(speeds),
        "average_altitude": sum(altitudes) / len(altitudes),
        "maximum_altitude": max(altitudes),
        "turning_events": turning_events
    }


# ============================================================
# WAYPOINT AND ANOMALY ANALYSIS
# ============================================================

def analyze_waypoints(telemetry_history):
    """Identify waypoint transitions during the mission."""

    if not telemetry_history:
        return None

    waypoint_analysis = {}

    previous_waypoint = telemetry_history[0][
        "current_waypoint"
    ]

    for telemetry in telemetry_history[1:]:

        current_waypoint = telemetry["current_waypoint"]

        if current_waypoint != previous_waypoint:

            waypoint_analysis[previous_waypoint] = {
                "reached_at": telemetry["simulation_time"],
                "position": (
                    telemetry["latitude"],
                    telemetry["longitude"]
                ),
                "battery": telemetry["battery"],
                "distance_to_waypoint": (
                    telemetry["distance_to_waypoint"]
                )
            }

        previous_waypoint = current_waypoint

    return waypoint_analysis


def detect_anomalies(telemetry_history):
    """Identify telemetry values outside defined speed limits."""

    anomalies = []

    minimum_speed = 0
    maximum_speed = 30

    for telemetry in telemetry_history:

        if telemetry["speed"] < minimum_speed:

            anomalies.append({
                "time": telemetry["simulation_time"],
                "type": "SPEED_OUT_OF_RANGE",
                "value": telemetry["speed"]
            })

        elif telemetry["speed"] > maximum_speed:

            anomalies.append({
                "time": telemetry["simulation_time"],
                "type": "SPEED_OUT_OF_RANGE",
                "value": telemetry["speed"]
            })

    return anomalies


# ============================================================
# MISSION EVENT GENERATION
# ============================================================

def generate_events(telemetry_history):
    """Generate mission events from changes in telemetry."""

    events = []

    if not telemetry_history:
        return events

    previous_telemetry = telemetry_history[0]

    for telemetry in telemetry_history[1:]:

        if (
            telemetry["flight_state"]
            != previous_telemetry["flight_state"]
        ):

            events.append({
                "time": telemetry["simulation_time"],
                "type": "FLIGHT_STATE_CHANGED",
                "details": (
                    f"{previous_telemetry['flight_state']} -> "
                    f"{telemetry['flight_state']}"
                ),
                "data": {
                    "previous_state": (
                        previous_telemetry["flight_state"]
                    ),
                    "current_state": telemetry["flight_state"]
                }
            })

        if (
            telemetry["flight_mode"]
            != previous_telemetry["flight_mode"]
        ):

            events.append({
                "time": telemetry["simulation_time"],
                "type": "FLIGHT_MODE_CHANGED",
                "details": (
                    f"{previous_telemetry['flight_mode']} -> "
                    f"{telemetry['flight_mode']}"
                ),
                "data": {
                    "previous_mode": (
                        previous_telemetry["flight_mode"]
                    ),
                    "current_mode": telemetry["flight_mode"]
                }
            })

        if (
            telemetry["current_waypoint"]
            != previous_telemetry["current_waypoint"]
        ):

            events.append({
                "time": telemetry["simulation_time"],
                "type": "WAYPOINT_REACHED",
                "details": (
                    f"Waypoint "
                    f"{previous_telemetry['current_waypoint']}"
                ),
                "data": {
                    "waypoint": (
                        previous_telemetry["current_waypoint"]
                    ),
                    "latitude": telemetry["latitude"],
                    "longitude": telemetry["longitude"],
                    "battery": telemetry["battery"],
                    "distance_to_waypoint": (
                        telemetry["distance_to_waypoint"]
                    )
                }
            })

        previous_telemetry = telemetry

    anomalies = detect_anomalies(telemetry_history)

    for anomaly in anomalies:

        events.append({
            "time": anomaly["time"],
            "type": "ANOMALY_DETECTED",
            "details": (
                f"{anomaly['type']}: {anomaly['value']}"
            ),
            "data": {
                "anomaly_type": anomaly["type"],
                "value": anomaly["value"]
            }
        })

    events.sort(key=lambda event: event["time"])

    return events


# ============================================================
# CONSOLE DISPLAY
# ============================================================

def display_uav_status(status):
    """Display the latest UAV status."""

    if status is None:
        print("No UAV status available.")
        return

    print()
    print("===== UAV STATUS =====")

    print(
        f"Position: "
        f"{status['latitude']}, "
        f"{status['longitude']}"
    )

    print(f"Altitude: {status['altitude']} m")
    print(f"Speed: {status['speed']} m/s")
    print(f"Heading: {status['heading']:.2f}°")
    print(f"Battery: {status['battery']:.1f}%")
    print(f"Flight State: {status['flight_state']}")
    print(f"Flight Mode: {status['flight_mode']}")
    print(f"Current Waypoint: {status['current_waypoint']}")

    print(
        f"Distance to Waypoint: "
        f"{status['distance_to_waypoint']:.2f} m"
    )

    print("======================")


def display_mission_analysis(telemetry):
    """Display the mission's analysis and generated events."""

    if not telemetry:
        print("No telemetry available for analysis.")
        return

    # --------------------------------------------------------
    # Mission summary.
    # --------------------------------------------------------

    mission_summary = get_mission_summary(telemetry)

    print()
    print("===== MISSION SUMMARY =====")

    print(
        f"Telemetry Records: "
        f"{mission_summary['telemetry_records']}"
    )

    print(
        f"Mission Duration: "
        f"{mission_summary['mission_duration']} seconds"
    )

    print(
        f"Starting Battery: "
        f"{mission_summary['starting_battery']:.1f}%"
    )

    print(
        f"Current Battery: "
        f"{mission_summary['current_battery']:.1f}%"
    )

    print(
        f"Battery Consumed: "
        f"{mission_summary['battery_consumed']:.1f}%"
    )

    print(
        f"Highest Altitude: "
        f"{mission_summary['highest_altitude']:.1f} m"
    )

    print(
        f"Total Distance: "
        f"{mission_summary['total_distance']:.1f} m"
    )

    print(
        f"Current Waypoint: "
        f"{mission_summary['current_waypoint']}"
    )

    print("==========================")


    # --------------------------------------------------------
    # Flight state analysis.
    # --------------------------------------------------------

    flight_state_analysis = analyze_flight_states(telemetry)

    print()
    print("===== FLIGHT STATE ANALYSIS =====")

    for state, data in flight_state_analysis.items():

        print()
        print(state)

        print(f"Duration: {data['duration']} seconds")

        print(
            f"Average Speed: "
            f"{data['average_speed']:.2f} m/s"
        )

        print(
            f"Battery Consumed: "
            f"{data['battery_consumed']:.2f}%"
        )

    print("=================================")


    # --------------------------------------------------------
    # Movement analysis.
    # --------------------------------------------------------

    movement_analysis = analyze_movement(telemetry)

    print()
    print("===== MOVEMENT ANALYSIS =====")

    print(
        f"Total Distance: "
        f"{movement_analysis['total_distance']:.1f} m"
    )

    print(
        f"Average Speed: "
        f"{movement_analysis['average_speed']:.2f} m/s"
    )

    print(
        f"Maximum Speed: "
        f"{movement_analysis['maximum_speed']:.2f} m/s"
    )

    print(
        f"Average Altitude: "
        f"{movement_analysis['average_altitude']:.2f} m"
    )

    print(
        f"Maximum Altitude: "
        f"{movement_analysis['maximum_altitude']:.2f} m"
    )

    print(
        f"Turning Events: "
        f"{movement_analysis['turning_events']}"
    )

    print("============================")


    # --------------------------------------------------------
    # Waypoint analysis.
    # --------------------------------------------------------

    waypoint_analysis = analyze_waypoints(telemetry)

    print()
    print("===== WAYPOINT ANALYSIS =====")

    if waypoint_analysis:

        for waypoint, data in waypoint_analysis.items():

            print()
            print(f"Waypoint {waypoint}")

            print(
                f"Reached At: "
                f"{data['reached_at']} seconds"
            )

            print(
                f"Position: "
                f"{data['position'][0]}, "
                f"{data['position'][1]}"
            )

            print(f"Battery: {data['battery']:.1f}%")

            print(
                f"Distance to Waypoint: "
                f"{data['distance_to_waypoint']:.2f} m"
            )

    else:
        print("No waypoint transitions detected.")

    print("=============================")


    # --------------------------------------------------------
    # Anomaly analysis.
    # --------------------------------------------------------

    anomalies = detect_anomalies(telemetry)

    print()
    print("===== ANOMALY ANALYSIS =====")

    if anomalies:

        for anomaly in anomalies:

            print()
            print(f"Time: {anomaly['time']} seconds")
            print(f"Type: {anomaly['type']}")
            print(f"Value: {anomaly['value']}")

    else:
        print("No anomalies detected.")

    print("============================")


    # --------------------------------------------------------
    # Mission events.
    # --------------------------------------------------------

    events = generate_events(telemetry)

    print()
    print("===== MISSION EVENTS =====")

    if events:

        for event in events:

            print()
            print(f"Time: {event['time']} seconds")
            print(f"Type: {event['type']}")
            print(f"Details: {event['details']}")
            print(f"Data: {event['data']}")

    else:
        print("No mission events detected.")

    print("==========================")


# ============================================================
# GROUND STATION EXECUTION
# ============================================================

def main():
    """Run the complete Ground Station telemetry workflow."""

    print("\nORION GROUND STATION")
    print("====================")

    # --------------------------------------------------------
    # Load and validate telemetry.
    # --------------------------------------------------------

    telemetry = load_telemetry(TELEMETRY_FILE)

    if not telemetry:
        print("No valid telemetry records found.")
        return

    print(f"\nLoaded telemetry records: {len(telemetry)}")

    # --------------------------------------------------------
    # Initialise the database.
    # --------------------------------------------------------

    database.create_database(DATABASE_FILE)

    # --------------------------------------------------------
    # Identify the telemetry dataset.
    # --------------------------------------------------------

    mission_key = generate_mission_key(TELEMETRY_FILE)

    mission_summary = get_mission_summary(telemetry)

    mission_id, created = database.create_mission(
        DATABASE_FILE,
        mission_key,
        TELEMETRY_FILE,
        telemetry[0]["simulation_time"],
        telemetry[-1]["simulation_time"],
        len(telemetry)
    )

    print(f"\nMission ID: {mission_id}")

    # --------------------------------------------------------
    # Import mission data only if it is a new mission.
    # --------------------------------------------------------

    if created:

        print("New mission registered.")

        for record in telemetry:

            database.insert_telemetry(
                DATABASE_FILE,
                mission_id,
                record
            )

        events = generate_events(telemetry)

        for event in events:

            database.insert_event(
                DATABASE_FILE,
                mission_id,
                event
            )

        database.update_mission_summary(
            DATABASE_FILE,
            mission_id
        )

        print(
            f"Telemetry stored: {len(telemetry)} records"
        )

        print(
            f"Mission events stored: {len(events)}"
        )

    else:

        print(
            "Existing mission detected. "
            "Database import skipped to prevent duplicates."
        )

    # --------------------------------------------------------
    # Display current UAV status.
    # --------------------------------------------------------

    current_status = get_current_uav_status(telemetry)

    display_uav_status(current_status)

    # --------------------------------------------------------
    # Display mission analysis.
    # --------------------------------------------------------

    display_mission_analysis(telemetry)

    print("\nGround Station processing complete.")


if __name__ == "__main__":
    main()