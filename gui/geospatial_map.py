"""Folium map generation for recorded ORION mission telemetry."""

import folium


def create_mission_map(telemetry_records):
    """Return an HTML map showing the valid recorded mission track.

    Expected telemetry row order:
    id, simulation_time, latitude, longitude, altitude, speed, battery,
    heading, target_heading, heading_difference, flight_state, flight_mode,
    current_waypoint, distance_to_waypoint.
    """
    positions = []

    for record in telemetry_records:
        latitude = record[2]
        longitude = record[3]

        if latitude is None or longitude is None:
            continue

        try:
            latitude = float(latitude)
            longitude = float(longitude)
            simulation_time = float(record[1])
            altitude = float(record[4])
            heading = float(record[7])
        except (TypeError, ValueError, IndexError):
            continue

        if not -90 <= latitude <= 90:
            continue
        if not -180 <= longitude <= 180:
            continue

        positions.append({
            "time": simulation_time,
            "latitude": latitude,
            "longitude": longitude,
            "altitude": altitude,
            "heading": heading,
        })

    if not positions:
        mission_map = folium.Map(
            location=[50.1850, -5.4210],
            zoom_start=13,
            tiles="OpenStreetMap",
        )
        folium.Marker(
            [50.1850, -5.4210],
            popup="No valid mission coordinates",
        ).add_to(mission_map)
        return mission_map.get_root().render()

    centre_latitude = sum(p["latitude"] for p in positions) / len(positions)
    centre_longitude = sum(p["longitude"] for p in positions) / len(positions)

    mission_map = folium.Map(
        location=[centre_latitude, centre_longitude],
        zoom_start=14,
        tiles="OpenStreetMap",
        control_scale=True,
    )

    flight_track = [
        [p["latitude"], p["longitude"]]
        for p in positions
    ]

    folium.PolyLine(
        locations=flight_track,
        color="#42A5F5",
        weight=4,
        opacity=0.9,
        tooltip="Recorded UAV flight path",
    ).add_to(mission_map)

    start = positions[0]
    folium.Marker(
        [start["latitude"], start["longitude"]],
        popup=(
            f"MISSION START<br>"
            f"Time: T+{start['time']:.1f}s<br>"
            f"Altitude: {start['altitude']:.1f}m"
        ),
        tooltip="Mission start",
        icon=folium.Icon(color="green", icon="play"),
    ).add_to(mission_map)

    end = positions[-1]
    folium.Marker(
        [end["latitude"], end["longitude"]],
        popup=(
            f"LATEST RECORDED POSITION<br>"
            f"Time: T+{end['time']:.1f}s<br>"
            f"Altitude: {end['altitude']:.1f}m<br>"
            f"Heading: {end['heading']:.1f}°"
        ),
        tooltip="Latest recorded position",
        icon=folium.Icon(color="red", icon="info-sign"),
    ).add_to(mission_map)

    mission_map.fit_bounds(flight_track)
    return mission_map.get_root().render()
