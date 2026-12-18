
"""
ORION - Mission Service
=======================

Purpose:
    Provides the GUI with mission and telemetry data.

Responsibilities:
    - Locate the ORION SQLite database.
    - Retrieve registered missions.
    - Retrieve individual mission information.
    - Retrieve mission performance statistics.
    - Retrieve the latest UAV telemetry.
    - Handle missing missions and database errors.

The service uses the existing database.py module.
"""

import sys
from pathlib import Path

# ============================================================
# PROJECT PATH CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATABASE_FILE = PROJECT_ROOT / "ground_station_public.db"

# Make the project root available for importing database.py.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# ============================================================
# DATABASE IMPORTS
# ============================================================

from database import (
    get_all_missions,
    get_mission,
    get_mission_performance,
    get_latest_telemetry,
)


# ============================================================
# MISSION SERVICE
# ============================================================

class MissionService:
    """Provides mission data to the ORION GUI."""

    def __init__(self):

        self.database_file = str(DATABASE_FILE)

    # --------------------------------------------------------
    # DATABASE VALIDATION
    # --------------------------------------------------------

    def validate_database(self):
        """Check that the expected database file exists."""

        if not DATABASE_FILE.is_file():

            raise FileNotFoundError(
                f"ORION database not found: {DATABASE_FILE}"
            )

    # --------------------------------------------------------
    # RETRIEVE ALL MISSIONS
    # --------------------------------------------------------

    def get_missions(self):
        """Retrieve all registered missions."""

        self.validate_database()

        return get_all_missions(self.database_file)

    # --------------------------------------------------------
    # RETRIEVE ONE MISSION
    # --------------------------------------------------------

    def get_mission_data(self, mission_id):
        """
        Retrieve the information required to display
        one selected mission in the GUI.
        """

        self.validate_database()

        mission = get_mission(
            self.database_file,
            mission_id
        )

        if mission is None:
            return None

        performance = get_mission_performance(
            self.database_file,
            mission_id
        )

        latest_telemetry = get_latest_telemetry(
            self.database_file,
            mission_id
        )

        return {
            "mission": mission,
            "performance": performance,
            "latest_telemetry": latest_telemetry,
        }