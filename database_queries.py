import database

performance = database.get_mission_performance(
    "ground_station.db"
)

print("==== Mission Performance ====")

if performance is None:
    print("No performance data available.")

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