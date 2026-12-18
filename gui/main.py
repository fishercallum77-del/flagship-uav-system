"""
ORION - Ground Station GUI
Main application entry point.

Milestone: GUI Development
Version: 0.3.0

Displays stored mission data from the existing SQLite database.
This version does not connect to a live aircraft.
"""

import sys
import pyqtgraph as pg

from PySide6.QtCore import Qt, QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QMainWindow, QPushButton,
    QTabWidget, QVBoxLayout, QWidget,
)

# This import supports launching the file directly:
# .\.venv\Scripts\python.exe gui\main.py
from mission_service import MissionService
from database import (
    get_all_events,
    get_telemetry,
    get_telemetry_history,
)
from geospatial_map import create_mission_map


APP_NAME = "ORION"
APP_VERSION = "0.3.0"

BACKGROUND = "#10151D"
PANEL = "#19212C"
PANEL_LIGHT = "#202B38"
BORDER = "#303C4A"
TEXT = "#E6EDF3"
MUTED = "#8996A5"
ACCENT = "#42A5F5"
GREEN = "#36C991"


class DashboardCard(QFrame):
    """Reusable panel for displaying dashboard information."""

    def __init__(self, title, value, description):
        super().__init__()
        self.setObjectName("dashboardCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        title_label = QLabel(title)
        title_label.setObjectName("cardTitle")

        self.value_label = QLabel(value)
        self.value_label.setObjectName("cardValue")

        self.description_label = QLabel(description)
        self.description_label.setObjectName("cardDescription")

        layout.addWidget(title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.description_label)
        layout.addStretch()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(f"{APP_NAME} Ground Station")
        self.resize(1280, 800)
        self.setMinimumSize(480, 360)

        self.mission_service = MissionService()

        self.build_interface()
        self.apply_stylesheet()
        self.load_missions()

    def build_interface(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.sidebar = self.create_sidebar()
        main_layout.addWidget(self.sidebar)

        content_area = QWidget()
        content_layout = QVBoxLayout(content_area)
        self.content_layout = content_layout
        content_layout.setContentsMargins(20, 16, 20, 16)
        content_layout.setSpacing(12)

        content_layout.addWidget(self.create_header())
        content_layout.addWidget(self.create_mission_overview())
        content_layout.addWidget(self.create_main_dashboard(), 1)
        main_layout.addWidget(content_area, 1)

        self.apply_responsive_layout()

    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(20, 24, 20, 24)
        layout.setSpacing(12)

        logo = QLabel("ORION")
        logo.setObjectName("logo")
        subtitle = QLabel("UNMANNED SYSTEMS")
        subtitle.setObjectName("sidebarSubtitle")

        layout.addWidget(logo)
        layout.addWidget(subtitle)
        layout.addSpacing(35)

        for index, item in enumerate([
            "Mission Overview", "UAV Status", "Live Map",
            "Telemetry", "Mission Timeline", "Mission History",
        ]):
            button = QPushButton(item)
            button.setObjectName(
                "activeNavigation" if index == 0 else "navigationButton"
            )
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setEnabled(index == 0)
            layout.addWidget(button)

        layout.addStretch()

        system_label = QLabel("DATABASE STATUS")
        system_label.setObjectName("sidebarSubtitle")
        self.database_status_label = QLabel("CHECKING...")
        self.database_status_label.setObjectName("sidebarFooter")
        version_label = QLabel(f"Version {APP_VERSION}")
        version_label.setObjectName("sidebarFooter")

        layout.addWidget(system_label)
        layout.addWidget(self.database_status_label)
        layout.addWidget(version_label)
        return sidebar

    def create_header(self):
        header = QFrame()
        layout = QHBoxLayout(header)
        layout.setContentsMargins(0, 0, 0, 0)

        title_area = QVBoxLayout()
        title = QLabel("Ground Station")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Unmanned aerial vehicle mission management and monitoring"
        )
        subtitle.setObjectName("pageSubtitle")

        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        self.system_status_label = QLabel("â— SYSTEM INITIALISED")
        self.system_status_label.setObjectName("systemStatus")

        layout.addLayout(title_area)
        layout.addStretch()
        layout.addWidget(self.system_status_label)
        return header

    def create_mission_overview(self):
        section = QWidget()
        layout = QHBoxLayout(section)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        heading = QLabel("MISSION OVERVIEW")
        heading.setObjectName("sectionTitle")

        self.mission_selector = QComboBox()
        self.mission_selector.setMinimumWidth(160)
        self.mission_selector.setObjectName("missionSelector")
        self.mission_selector.currentIndexChanged.connect(
            self.on_mission_selected
        )

        layout.addWidget(heading)
        layout.addStretch()
        layout.addWidget(QLabel("SELECT MISSION"))
        layout.addWidget(self.mission_selector)

        return section

    def create_summary_panel(self):
        panel = self.create_panel("MISSION SUMMARY")
        cards_layout = QGridLayout()
        cards_layout.setContentsMargins(0, 0, 0, 0)
        cards_layout.setHorizontalSpacing(10)
        cards_layout.setVerticalSpacing(10)

        self.mission_card = DashboardCard(
            "SELECTED MISSION", "None", "No mission selected"
        )
        self.telemetry_card = DashboardCard(
            "TELEMETRY RECORDS", "â€”", "Awaiting database connection"
        )
        self.duration_card = DashboardCard(
            "MISSION DURATION", "â€”", "No mission loaded"
        )
        self.events_card = DashboardCard(
            "MISSION EVENTS", "â€”", "No events loaded"
        )

        cards = (
            self.mission_card, self.telemetry_card,
            self.duration_card, self.events_card,
        )
        for index, card in enumerate(cards):
            cards_layout.addWidget(card, index // 2, index % 2)

        panel.layout().addLayout(cards_layout, 1)
        return panel

    def create_main_dashboard(self):
        self.dashboard_tabs = QTabWidget()
        self.dashboard_tabs.setObjectName("dashboardTabs")
        self.dashboard_tabs.setDocumentMode(True)

        status_page = QWidget()
        status_layout = QVBoxLayout(status_page)
        status_layout.setContentsMargins(0, 8, 0, 0)
        status_layout.setSpacing(10)
        status_layout.addWidget(self.create_summary_panel(), 1)
        status_layout.addWidget(self.create_uav_panel(), 2)

        self.dashboard_tabs.addTab(status_page, "STATUS")
        self.dashboard_tabs.addTab(self.create_map_panel(), "MAP")
        self.dashboard_tabs.addTab(
            self.create_telemetry_panel(), "TELEMETRY"
        )
        self.dashboard_tabs.addTab(
            self.create_timeline_panel(), "TIMELINE"
        )
        return self.dashboard_tabs

    def create_map_panel(self):
        panel = self.create_panel("GEOSPATIAL DISPLAY")

        self.map_view = QWebEngineView()
        self.map_view.setMinimumHeight(300)
        self.map_view.setHtml("""
            <!DOCTYPE html>
            <html>
                <body style="
                    margin: 0;
                    background-color: #10151D;
                    color: #E6EDF3;
                    font-family: Segoe UI, sans-serif;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    height: 100vh;
                    text-align: center;
                ">
                    <div>
                        <h3>ORION GEOSPATIAL DISPLAY</h3>
                        <p>Waiting for mission data...</p>
                    </div>
                </body>
            </html>
        """)

        panel.layout().addWidget(self.map_view, 1)
        return panel

    def create_uav_panel(self):
        panel = self.create_panel("UAV STATUS")
        panel.layout().setSpacing(9)

        self.uav_state_label = QLabel("NO MISSION SELECTED")
        self.uav_state_label.setObjectName("warningStatus")
        panel.layout().addWidget(self.uav_state_label)

        self.status_values = {}
        for name in (
            "POSITION", "ALTITUDE", "SPEED", "HEADING",
            "BATTERY", "FLIGHT STATE", "FLIGHT MODE",
        ):
            row = QHBoxLayout()
            name_label = QLabel(name)
            name_label.setObjectName("statusName")

            value_label = QLabel("â€”")
            value_label.setObjectName("statusValue")
            value_label.setMinimumHeight(24)
            value_label.setAlignment(
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight
            )
            value_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )

            row.addWidget(name_label)
            row.addStretch()
            row.addWidget(value_label)
            panel.layout().addLayout(row)
            self.status_values[name] = value_label

        return panel

    def create_telemetry_panel(self):
        panel = self.create_panel("TELEMETRY ANALYSIS")
        panel.layout().setSpacing(8)

        plots_layout = QGridLayout()
        plots_layout.setContentsMargins(0, 0, 0, 0)
        plots_layout.setHorizontalSpacing(8)
        plots_layout.setVerticalSpacing(8)
        self.telemetry_plot_layout = plots_layout

        self.altitude_plot = pg.PlotWidget()
        self.speed_plot = pg.PlotWidget()
        self.battery_plot = pg.PlotWidget()

        plot_definitions = [
            (self.altitude_plot, "ALTITUDE", "m"),
            (self.speed_plot, "AIRSPEED", "m/s"),
            (self.battery_plot, "BATTERY", "%"),
        ]

        for index, (plot, title, unit) in enumerate(plot_definitions):
            plot.setBackground(PANEL)
            plot.setTitle(title, color=TEXT, size="9pt")
            plot.setLabel("left", unit)
            plot.showGrid(x=True, y=True, alpha=0.2)
            plot.setMinimumSize(150, 125)

            plot_item = plot.getPlotItem()
            left_axis = plot_item.getAxis("left")
            bottom_axis = plot_item.getAxis("bottom")

            left_axis.setTextPen(TEXT)
            bottom_axis.setTextPen(TEXT)
            left_axis.setPen("#8996A5")
            bottom_axis.setPen("#8996A5")
            left_axis.setWidth(44)
            left_axis.setStyle(tickLength=4)
            bottom_axis.setStyle(tickLength=4)

            axis_font = pg.QtGui.QFont()
            axis_font.setPointSize(7)
            left_axis.setTickFont(axis_font)
            bottom_axis.setTickFont(axis_font)

            plot.setLabel("bottom", "Mission time", units="s")

            plot_item.getViewBox().setBorder(
                pg.mkPen("#8996A5", width=1)
            )

            plots_layout.addWidget(plot, 0, index)

        panel.layout().addLayout(plots_layout, 1)
        return panel

    def create_timeline_panel(self):
        panel = self.create_panel("MISSION TIMELINE")
        self.timeline_list = QListWidget()
        self.timeline_list.setObjectName("timelineList")
        panel.layout().addWidget(self.timeline_list, 1)
        return panel

    def apply_responsive_layout(self):
        """Adapt the dashboard to landscape and portrait ATAK displays."""
        compact = self.width() < 1000 or self.height() < 600
        self.sidebar.setVisible(not compact)
        minimum_plot_width = 110 if self.width() < 700 else 150

        if compact:
            self.content_layout.setContentsMargins(10, 8, 10, 8)
            self.content_layout.setSpacing(8)
            self.telemetry_plot_layout.setColumnStretch(0, 1)
            self.telemetry_plot_layout.setColumnStretch(1, 1)
            self.telemetry_plot_layout.setColumnStretch(2, 1)
        else:
            self.content_layout.setContentsMargins(24, 18, 24, 18)
            self.content_layout.setSpacing(12)

        # Portrait screens stack the plots; landscape screens show all three
        # side by side so their time axes remain visible together.
        if self.width() >= self.height():
            for row in range(1, 3):
                self.telemetry_plot_layout.setRowStretch(row, 0)
            for column in range(3):
                self.telemetry_plot_layout.setColumnStretch(column, 1)
            self.telemetry_plot_layout.setHorizontalSpacing(8)

            for index, plot in enumerate(
                (self.altitude_plot, self.speed_plot, self.battery_plot)
            ):
                plot.setMinimumSize(minimum_plot_width, 125)
                self.telemetry_plot_layout.addWidget(plot, 0, index)
                self.telemetry_plot_layout.setColumnStretch(index, 1)

            self.telemetry_plot_layout.setRowStretch(0, 1)
        else:
            for column in range(1, 3):
                self.telemetry_plot_layout.setColumnStretch(column, 0)
            for row in range(3):
                self.telemetry_plot_layout.setRowStretch(row, 1)

            self.telemetry_plot_layout.setHorizontalSpacing(0)
            self.telemetry_plot_layout.setVerticalSpacing(4)

            for index, plot in enumerate(
                (self.altitude_plot, self.speed_plot, self.battery_plot)
            ):
                plot.setMinimumSize(minimum_plot_width, 100)
                self.telemetry_plot_layout.addWidget(plot, index, 0)
                self.telemetry_plot_layout.setRowStretch(index, 1)

            self.telemetry_plot_layout.setColumnStretch(0, 1)

        if self.width() >= self.height():
            for plot in (
                self.altitude_plot, self.speed_plot, self.battery_plot
            ):
                plot.setMinimumSize(minimum_plot_width, 125)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "telemetry_plot_layout"):
            self.apply_responsive_layout()

    def create_panel(self, title):
        panel = QFrame()
        panel.setObjectName("dashboardPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(14)

        heading = QLabel(title)
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)
        return panel

    # --------------------------------------------------------
    # DATABASE / MISSION INTEGRATION
    # --------------------------------------------------------

    def load_missions(self):
        try:
            missions = self.mission_service.get_missions()

            self.mission_selector.blockSignals(True)
            self.mission_selector.clear()

            for mission in missions:
                mission_id = mission[0]
                display_name = f"Mission {mission_id} â€” {mission[2]}"
                self.mission_selector.addItem(display_name, mission_id)

            self.mission_selector.blockSignals(False)

            self.database_status_label.setText(
                f"CONNECTED â€” {len(missions)} MISSION(S)"
            )

            if missions:
                self.mission_selector.setCurrentIndex(0)
                self.on_mission_selected(0)
            else:
                self.show_no_mission(
                    "No missions are registered in the database."
                )

        except Exception as error:
            self.mission_selector.blockSignals(False)
            self.database_status_label.setText("CONNECTION ERROR")
            self.system_status_label.setText("â— DATABASE ERROR")
            self.show_no_mission(str(error))

    def on_mission_selected(self, index):
        if index < 0:
            return

        mission_id = self.mission_selector.itemData(index)
        if mission_id is None:
            return

        try:
            data = self.mission_service.get_mission_data(mission_id)
            if data is None:
                self.show_no_mission("Selected mission could not be found.")
                return

            events = get_all_events(
                self.mission_service.database_file, mission_id
            )
            history = get_telemetry_history(
                self.mission_service.database_file, mission_id
            )
            track = get_telemetry(
                self.mission_service.database_file, mission_id
            )
            self.update_dashboard(data, events, history, track)

        except Exception as error:
            self.system_status_label.setText("â— MISSION LOAD ERROR")
            self.show_no_mission(str(error))

    def update_telemetry_graphs(self, history):
        self.altitude_plot.clear()
        self.speed_plot.clear()
        self.battery_plot.clear()

        if not history:
            return

        times = [row[0] for row in history]
        altitudes = [row[1] for row in history]
        speeds = [row[2] for row in history]
        batteries = [row[3] for row in history]

        self.altitude_plot.plot(
            times, altitudes, pen=pg.mkPen(ACCENT, width=2)
        )
        self.speed_plot.plot(
            times, speeds, pen=pg.mkPen(GREEN, width=2)
        )
        self.battery_plot.plot(
            times, batteries, pen=pg.mkPen("#E6B450", width=2)
        )

    def update_dashboard(self, data, events, history, track):
        mission = data["mission"]
        performance = data["performance"]
        telemetry = data["latest_telemetry"]

        if performance is None or telemetry is None:
            self.show_no_mission("This mission has no telemetry data.")
            return

        mission_id = mission[0]
        source_file = mission[2]

        self.mission_card.value_label.setText(f"#{mission_id}")
        self.mission_card.description_label.setText(source_file)

        self.telemetry_card.value_label.setText(
            f"{performance['telemetry_records']:,}"
        )
        self.telemetry_card.description_label.setText(
            "Stored telemetry records"
        )

        self.duration_card.value_label.setText(
            f"{performance['mission_duration']:.0f} s"
        )
        self.duration_card.description_label.setText(
            "Recorded mission duration"
        )

        self.events_card.value_label.setText(
            str(performance["total_events"])
        )
        self.events_card.description_label.setText("Recorded mission events")

        (
            simulation_time, latitude, longitude, altitude, speed,
            battery, heading, flight_state, flight_mode,
        ) = telemetry

        self.status_values["POSITION"].setText(
            f"{latitude:.5f}, {longitude:.5f}"
        )
        self.status_values["ALTITUDE"].setText(f"{altitude:.1f} m")
        self.status_values["SPEED"].setText(f"{speed:.1f} m/s")
        self.status_values["HEADING"].setText(f"{heading:.1f}Â°")
        self.status_values["BATTERY"].setText(f"{battery:.1f}%")
        self.status_values["FLIGHT STATE"].setText(str(flight_state))
        self.status_values["FLIGHT MODE"].setText(str(flight_mode))

        self.uav_state_label.setText(f"â— {flight_state} â€” {flight_mode}")
        self.uav_state_label.setObjectName("activeStatus")
        self.uav_state_label.style().unpolish(self.uav_state_label)
        self.uav_state_label.style().polish(self.uav_state_label)

        map_html = create_mission_map(track)
        self.map_view.setHtml(map_html, QUrl("https://localhost/"))

        self.update_telemetry_graphs(history)

        self.timeline_list.clear()
        if events:
            for event_time, event_type, details, event_data in events:
                self.timeline_list.addItem(
                    QListWidgetItem(
                        f"T+{event_time:g}s  |  {event_type}\n{details}"
                    )
                )
        else:
            self.timeline_list.addItem("No events recorded.")

        self.system_status_label.setText("â— MISSION DATA LOADED")

    def show_no_mission(self, message):
        self.mission_card.value_label.setText("â€”")
        self.mission_card.description_label.setText(message)
        self.telemetry_card.value_label.setText("â€”")
        self.duration_card.value_label.setText("â€”")
        self.events_card.value_label.setText("â€”")

        for label in self.status_values.values():
            label.setText("â€”")

        self.uav_state_label.setText("NO MISSION DATA")
        safe_message = (
            str(message)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        self.map_view.setHtml(f"""
            <!DOCTYPE html>
            <html>
                <body style="
                    margin: 0;
                    background-color: #10151D;
                    color: #E6EDF3;
                    font-family: Segoe UI, sans-serif;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    height: 100vh;
                    text-align: center;
                ">
                    <div>
                        <h3>ORION GEOSPATIAL DISPLAY</h3>
                        <p>{safe_message}</p>
                    </div>
                </body>
            </html>
        """)
        self.update_telemetry_graphs([])
        self.timeline_list.clear()

    def apply_stylesheet(self):
        self.setStyleSheet(f"""
            QMainWindow {{ background-color: {BACKGROUND}; }}
            QWidget {{
                color: {TEXT};
                font-family: Segoe UI;
                font-size: 10pt;
            }}
            #sidebar {{
                background-color: {PANEL};
                border-right: 1px solid {BORDER};
            }}
            #logo {{
                color: {ACCENT};
                font-size: 25pt;
                font-weight: bold;
                letter-spacing: 3px;
            }}
            #sidebarSubtitle {{
                color: {MUTED};
                font-size: 8pt;
                font-weight: bold;
            }}
            #sidebarFooter {{ color: {MUTED}; font-size: 8pt; }}
            QPushButton {{
                text-align: left;
                padding: 12px;
                border: none;
                border-radius: 5px;
                color: {MUTED};
                background-color: transparent;
            }}
            QPushButton:disabled {{
                color: {ACCENT};
                background-color: #243D55;
                font-weight: bold;
            }}
            QPushButton:hover:!disabled {{
                background-color: {PANEL_LIGHT};
                color: {TEXT};
            }}
            #pageTitle {{ font-size: 22pt; font-weight: bold; }}
            #pageSubtitle {{ color: {MUTED}; }}
            #systemStatus {{
                color: {GREEN};
                font-size: 9pt;
                font-weight: bold;
            }}
            #sectionTitle {{
                color: {MUTED};
                font-size: 9pt;
                font-weight: bold;
                letter-spacing: 1px;
            }}
            #dashboardCard, #dashboardPanel {{
                background-color: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 8px;
            }}
            #cardTitle {{
                color: {MUTED};
                font-size: 8pt;
                font-weight: bold;
            }}
            #cardValue {{ font-size: 19pt; font-weight: bold; }}
            #cardDescription {{ color: {MUTED}; font-size: 8pt; }}
            #placeholderText {{ color: {MUTED}; }}
            #warningStatus {{
                color: #E8B45A;
                font-weight: bold;
                font-size: 9pt;
            }}
            #activeStatus {{
                color: {GREEN};
                font-weight: bold;
                font-size: 9pt;
            }}
            QTabWidget::pane {{
                border: 1px solid {BORDER};
                border-radius: 6px;
                background-color: {PANEL};
            }}
            QTabBar::tab {{
                color: {MUTED};
                background-color: {PANEL};
                border: 1px solid {BORDER};
                padding: 7px 12px;
                font-size: 8pt;
                font-weight: bold;
            }}
            QTabBar::tab:selected {{
                color: {ACCENT};
                background-color: {PANEL_LIGHT};
            }}
            #statusName {{
                color: {MUTED};
                font-size: 8pt;
                font-weight: bold;
            }}
            #statusValue {{ font-weight: bold; }}
            QComboBox {{
                background-color: {PANEL_LIGHT};
                border: 1px solid {BORDER};
                border-radius: 5px;
                padding: 7px 10px;
                min-height: 22px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {PANEL};
                selection-background-color: #243D55;
                border: 1px solid {BORDER};
            }}
            QListWidget {{
                background-color: transparent;
                border: none;
                outline: none;
            }}
            QListWidget::item {{
                padding: 8px;
                border-bottom: 1px solid {BORDER};
            }}
            QListWidget::item:selected {{ background-color: {PANEL_LIGHT}; }}
        """)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()