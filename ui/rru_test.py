from utils.email_notifier import send_email, send_failure_email
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import (QDialog, QHeaderView, QFileDialog, QMessageBox,
                             QAbstractItemView)
from core.strategy.test_strategy import RxTest, PowerTest, TxTest
from core.observer.observer import GUIObserver, ConsoleObserver, TestSubject
from core.singleton.config import ConfigSingleton
from core.singleton.logger import LoggerSingleton
from utils.report_generator import ReportGenerator
import csv
import json
import os
from datetime import datetime
import logging
from PyQt5.QtWidgets import QMainWindow, QTextEdit


# ------------------------------
# Communication Config Dialog (Refer to Dialog_communi_config.xml)
# ------------------------------
class CommConfigDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = ConfigSingleton()
        self.setWindowTitle("Communication & Instrument Configuration")
        self.setGeometry(100, 100, 503, 383)
        self.init_ui()
        self.load_config()

    def init_ui(self):
        # Serial Port Config Label
        self.label_rru_comport = QtWidgets.QLabel("Serial Port Configuration", self)
        self.label_rru_comport.setGeometry(QtCore.QRect(20, 20, 150, 12))

        # RRU Serial Port Layout
        self.rru_com_layout = QtWidgets.QHBoxLayout()
        self.checkBox_rru_comport = QtWidgets.QCheckBox("RRU Serial Port", self)
        self.comboBox_comport = QtWidgets.QComboBox(self)
        self.comboBox_comport.addItems([f"com{i}" for i in range(1, 11)])
        self.rru_com_layout.addWidget(self.checkBox_rru_comport)
        self.rru_com_layout.addWidget(self.comboBox_comport)
        self.rru_com_widget = QtWidgets.QWidget(self)
        self.rru_com_widget.setGeometry(QtCore.QRect(20, 40, 450, 31))
        self.rru_com_widget.setLayout(self.rru_com_layout)

        # RF Switch Serial Port Layout
        self.rfswitch_com_layout = QtWidgets.QHBoxLayout()
        self.checkBox_rfswitch_comport = QtWidgets.QCheckBox("RF Switch Unit", self)
        self.comboBox_rfswitch_comport = QtWidgets.QComboBox(self)
        self.comboBox_rfswitch_comport.addItems([f"com{i}" for i in range(1, 11)])
        self.rfswitch_com_layout.addWidget(self.checkBox_rfswitch_comport)
        self.rfswitch_com_layout.addWidget(self.comboBox_rfswitch_comport)
        self.rfswitch_com_widget = QtWidgets.QWidget(self)
        self.rfswitch_com_widget.setGeometry(QtCore.QRect(20, 80, 450, 22))
        self.rfswitch_com_widget.setLayout(self.rfswitch_com_layout)

        # Instrument Config Label
        self.label_instrumentConfig = QtWidgets.QLabel("Instrument Configuration", self)
        self.label_instrumentConfig.setGeometry(QtCore.QRect(20, 110, 150, 12))

        # Instrument Config Table
        self.tableWidget_instrumentConfig = QtWidgets.QTableWidget(self)
        self.tableWidget_instrumentConfig.setGeometry(QtCore.QRect(20, 130, 421, 181))
        self.tableWidget_instrumentConfig.setRowCount(5)
        self.tableWidget_instrumentConfig.setColumnCount(4)
        self.tableWidget_instrumentConfig.setHorizontalHeaderLabels(["Enable", "Instrument Name", "Address", "Status"])
        self.tableWidget_instrumentConfig.horizontalHeader().setStretchLastSection(True)
        self.tableWidget_instrumentConfig.setSelectionBehavior(QAbstractItemView.SelectRows)

        # Update Config Button
        self.pushButton_instru_update = QtWidgets.QPushButton("Save Configuration", self)
        self.pushButton_instru_update.setGeometry(QtCore.QRect(20, 320, 120, 23))
        self.pushButton_instru_update.clicked.connect(self.save_config)

    def load_config(self):
        """Load saved configuration from config.ini"""
        # Load serial port config
        if self.config.get("SERIAL", "rru_com_enabled", fallback="False").lower() == "true":
            self.checkBox_rru_comport.setChecked(True)
            self.comboBox_comport.setCurrentText(self.config.get("SERIAL", "rru_com_port", fallback="com1"))

        if self.config.get("SERIAL", "rfswitch_com_enabled", fallback="False").lower() == "true":
            self.checkBox_rfswitch_comport.setChecked(True)
            self.comboBox_rfswitch_comport.setCurrentText(
                self.config.get("SERIAL", "rfswitch_com_port", fallback="com2"))

        # Load instrument config
        instruments = [
            ("VSG (N5182B)", self.config.get("INSTRUMENTS", "vsg_addr", fallback="GPIB0::18::INSTR")),
            ("VSA (N9020B)", self.config.get("INSTRUMENTS", "vsa_addr", fallback="GPIB0::19::INSTR")),
            ("Power Meter", self.config.get("INSTRUMENTS", "powermeter_addr", fallback="GPIB0::20::INSTR")),
            ("Spectrum Analyzer", self.config.get("INSTRUMENTS", "spec_analyzer_addr", fallback="GPIB0::21::INSTR")),
            ("Network Analyzer", self.config.get("INSTRUMENTS", "net_analyzer_addr", fallback="GPIB0::22::INSTR"))
        ]

        for row, (name, addr) in enumerate(instruments):
            # Enable checkbox
            checkbox = QtWidgets.QCheckBox()
            enable_key = f"{name.replace(' ', '_').lower()}_enabled"
            checkbox.setChecked(self.config.get("INSTRUMENTS", enable_key, fallback="True").lower() == "true")
            self.tableWidget_instrumentConfig.setCellWidget(row, 0, checkbox)

            # Instrument name & address
            self.tableWidget_instrumentConfig.setItem(row, 1, QtWidgets.QTableWidgetItem(name))
            self.tableWidget_instrumentConfig.setItem(row, 2, QtWidgets.QTableWidgetItem(addr))

            # Status (simulated)
            self.tableWidget_instrumentConfig.setItem(row, 3, QtWidgets.QTableWidgetItem("Disconnected"))

    def save_config(self):
        """Save configuration to config.ini"""
        # Save serial port config
        if not self.config.parser.has_section("SERIAL"):
            self.config.parser["SERIAL"] = {}
        self.config.parser["SERIAL"]["rru_com_enabled"] = str(self.checkBox_rru_comport.isChecked())
        self.config.parser["SERIAL"]["rru_com_port"] = self.comboBox_comport.currentText()
        self.config.parser["SERIAL"]["rfswitch_com_enabled"] = str(self.checkBox_rfswitch_comport.isChecked())
        self.config.parser["SERIAL"]["rfswitch_com_port"] = self.comboBox_rfswitch_comport.currentText()

        # Save instrument config
        for row in range(self.tableWidget_instrumentConfig.rowCount()):
            name = self.tableWidget_instrumentConfig.item(row, 1).text()
            addr = self.tableWidget_instrumentConfig.item(row, 2).text()
            enable = self.tableWidget_instrumentConfig.cellWidget(row, 0).isChecked()

            key_prefix = name.replace(' ', '_').lower()
            self.config.parser["INSTRUMENTS"][f"{key_prefix}_enabled"] = str(enable)
            if "VSG" in name:
                self.config.parser["INSTRUMENTS"]["vsg_addr"] = addr
            elif "VSA" in name:
                self.config.parser["INSTRUMENTS"]["vsa_addr"] = addr
            else:
                self.config.parser["INSTRUMENTS"][f"{key_prefix}_addr"] = addr

        # Write to config file
        with open("config.ini", "w") as f:
            self.config.parser.write(f)

        QMessageBox.information(self, "Success", "Configuration saved successfully!")
        self.close()


# ------------------------------
# Main Window (Refer to MainWindow.xml)
# ------------------------------
class Ui_MainWindow:
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("MainWindow")
        MainWindow.setGeometry(100, 100, 1105, 810)
        MainWindow.setMinimumSize(QtCore.QSize(1000, 700))

        # Central Widget & Grid Layout
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        self.gridLayout = QtWidgets.QGridLayout(self.centralwidget)

        # Main Group Box
        self.groupBox = QtWidgets.QGroupBox("RF Test System (RRU)", self.centralwidget)
        self.gridLayout.addWidget(self.groupBox, 0, 0, 1, 1)
        self.inner_grid = QtWidgets.QGridLayout(self.groupBox)

        # ------------------------------
        # Left Panel: RRU Info + Test Configuration (25% width)
        # ------------------------------
        self.left_widget = QtWidgets.QWidget()
        self.inner_grid.addWidget(self.left_widget, 0, 0, 1, 1)
        self.left_layout = QtWidgets.QVBoxLayout(self.left_widget)
        self.left_layout.setContentsMargins(20, 20, 20, 20)

        # 1. RRU Information Group
        self.rru_info_group = QtWidgets.QGroupBox("RRU Information")
        self.rru_info_layout = QtWidgets.QFormLayout(self.rru_info_group)
        self.rru_info_layout.setSpacing(15)

        # Serial No
        self.label_serialNo = QtWidgets.QLabel("Serial No:")
        self.spinBox_serialNo = QtWidgets.QSpinBox()
        self.spinBox_serialNo.setRange(10000, 99999)
        self.rru_info_layout.addRow(self.label_serialNo, self.spinBox_serialNo)

        # Product Type
        self.label_productType = QtWidgets.QLabel("Product Type:")
        self.comboBox_productType = QtWidgets.QComboBox()
        self.comboBox_productType.addItems([
            "blade20_35", "blade20_26", "blade40_3518",
            "blade40_2618", "blade40_3500", "blade40_2600"
        ])
        self.rru_info_layout.addRow(self.label_productType, self.comboBox_productType)

        # Fronthaul Type
        self.label_frontH = QtWidgets.QLabel("Fronthaul Type:")
        self.comboBox_frontHType = QtWidgets.QComboBox()
        self.comboBox_frontHType.addItems(["CPRI10G", "CPRI12G", "ECPRI10G"])
        self.rru_info_layout.addRow(self.label_frontH, self.comboBox_frontHType)

        # Order No
        self.label_orderNo = QtWidgets.QLabel("Order No:")
        self.spinBox_orderNo = QtWidgets.QSpinBox()
        self.spinBox_orderNo.setRange(1000, 9999)
        self.rru_info_layout.addRow(self.label_orderNo, self.spinBox_orderNo)

        # Comment
        self.label_comment = QtWidgets.QLabel("Comment:")
        self.plainTextEdit = QtWidgets.QPlainTextEdit()
        self.plainTextEdit.setMaximumHeight(60)
        self.rru_info_layout.addRow(self.label_comment, self.plainTextEdit)

        self.left_layout.addWidget(self.rru_info_group)

        # 2. Test Case List
        self.label_testcaselist = QtWidgets.QLabel("Test Case List")
        self.left_layout.addWidget(self.label_testcaselist)

        self.tableWidget_testcaseList = QtWidgets.QTableWidget()
        self.tableWidget_testcaseList.setRowCount(0)
        self.tableWidget_testcaseList.setColumnCount(4)
        self.tableWidget_testcaseList.setHorizontalHeaderLabels(["Test Item", "Enable", "Parameters", "Test Link"])
        self.tableWidget_testcaseList.horizontalHeader().setStretchLastSection(True)
        self.tableWidget_testcaseList.setMaximumHeight(171)
        self.left_layout.addWidget(self.tableWidget_testcaseList)

        # Import Test Sequence Button
        self.pushButton_addtestcases = QtWidgets.QPushButton("Import Test Sequence")
        self.left_layout.addWidget(self.pushButton_addtestcases)

        # 3. Test Configuration Group
        self.test_config_group = QtWidgets.QGroupBox("Test Configuration")
        self.test_config_layout = QtWidgets.QVBoxLayout(self.test_config_group)

        # Test Case Selection
        self.testcase_layout = QtWidgets.QHBoxLayout()
        self.label_testcase = QtWidgets.QLabel("Select Test Case:")
        self.comboBox_testcase = QtWidgets.QComboBox()
        self.comboBox_testcase.addItems([
            "RX Test", "Power Test", "TX Test (EVM/ACLR/CCDF)"
        ])
        self.testcase_layout.addWidget(self.label_testcase)
        self.testcase_layout.addWidget(self.comboBox_testcase)
        self.test_config_layout.addLayout(self.testcase_layout)

        # Test Case Config Text Edit
        self.label_testcaseConfig = QtWidgets.QLabel("Test Case Configuration:")
        self.test_config_layout.addWidget(self.label_testcaseConfig)
        self.textEdit_testConfig = QtWidgets.QTextEdit()
        self.textEdit_testConfig.setMaximumHeight(80)
        self.test_config_layout.addWidget(self.textEdit_testConfig)

        # Test Mode (Single/Continuous)
        self.testmode_layout = QtWidgets.QHBoxLayout()
        self.label_testmode = QtWidgets.QLabel("Test Mode:")
        self.radioButton_singleTest = QtWidgets.QRadioButton("Single Test")
        self.radioButton_continuousTest = QtWidgets.QRadioButton("Continuous Test")
        self.radioButton_singleTest.setChecked(True)
        self.testmode_layout.addWidget(self.label_testmode)
        self.testmode_layout.addWidget(self.radioButton_singleTest)
        self.testmode_layout.addWidget(self.radioButton_continuousTest)
        self.test_config_layout.addLayout(self.testmode_layout)

        # INIT Options
        self.init_layout = QtWidgets.QHBoxLayout()
        self.checkBox_rru_init = QtWidgets.QCheckBox("RRU INIT")
        self.checkBox_du_init = QtWidgets.QCheckBox("DU INIT")
        self.checkBox_rru_init.setChecked(True)
        self.init_layout.addWidget(self.checkBox_rru_init)
        self.init_layout.addWidget(self.checkBox_du_init)
        self.test_config_layout.addLayout(self.init_layout)

        # Mock Test Switch
        self.mock_layout = QtWidgets.QHBoxLayout()
        self.checkBox_mock = QtWidgets.QCheckBox("Enable Mock Test (No Instrument)")
        self.checkBox_mock.setChecked(self.config.get("SYSTEM", "mock_mode", fallback="False").lower() == "true")
        self.mock_layout.addWidget(self.checkBox_mock)
        self.test_config_layout.addLayout(self.mock_layout)

        self.left_layout.addWidget(self.test_config_group)

        # Run Test Button
        self.pushButton_testlistRun = QtWidgets.QPushButton("Run Test Sequence")
        self.pushButton_testlistRun.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold;")
        self.left_layout.addWidget(self.pushButton_testlistRun)

        # ------------------------------
        # Right Panel: Test Result + Log (75% width)
        # ------------------------------
        self.right_widget = QtWidgets.QWidget()
        self.inner_grid.addWidget(self.right_widget, 0, 1, 1, 1)
        self.right_layout = QtWidgets.QVBoxLayout(self.right_widget)
        self.right_layout.setContentsMargins(20, 20, 20, 20)

        # 1. Test Result Table
        self.label_testResult = QtWidgets.QLabel("Test Result")
        self.label_testResult.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.right_layout.addWidget(self.label_testResult)

        self.tableView_testResult = QtWidgets.QTableWidget()
        self.tableView_testResult.setRowCount(0)
        self.tableView_testResult.setColumnCount(8)
        self.tableView_testResult.setHorizontalHeaderLabels([
            "Test Type", "Status", "Retries", "Freq (MHz)",
            "Power (dBm)", "EVM (%)", "ACLR (dBc)", "EVM Image Path"
        ])
        self.tableView_testResult.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tableView_testResult.setMaximumHeight(311)
        self.right_layout.addWidget(self.tableView_testResult)

        # Export Buttons
        self.export_layout = QtWidgets.QHBoxLayout()
        self.export_csv_btn = QtWidgets.QPushButton("Export to CSV")
        self.view_report_btn = QtWidgets.QPushButton("View Latest Report")
        self.clear_result_btn = QtWidgets.QPushButton("Clear Results")
        self.export_layout.addWidget(self.export_csv_btn)
        self.export_layout.addWidget(self.view_report_btn)
        self.export_layout.addWidget(self.clear_result_btn)
        self.right_layout.addLayout(self.export_layout)

        # 2. Test Log
        self.label_testLog = QtWidgets.QLabel("Test Log")
        self.label_testLog.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.right_layout.addWidget(self.label_testLog)

        self.textEdit_testLog = QtWidgets.QTextEdit()
        self.textEdit_testLog.setReadOnly(True)
        self.textEdit_testLog.setStyleSheet("background-color: #f5f5f5; font-family: Consolas, monospace;")
        self.right_layout.addWidget(self.textEdit_testLog)

        # ------------------------------
        # Menu Bar
        # ------------------------------
        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QtWidgets.QMenuBar(MainWindow)
        self.menubar.setGeometry(QtCore.QRect(0, 0, 1105, 21))
        MainWindow.setMenuBar(self.menubar)

        # System Menu
        self.menu_system = QtWidgets.QMenu(self.menubar)
        self.menu_system.setTitle("System")
        self.actionTest_Start = QtWidgets.QAction(MainWindow)
        self.actionTest_Start.setText("Test Start")
        self.actionTest_Stop = QtWidgets.QAction(MainWindow)
        self.actionTest_Stop.setText("Test Stop")
        self.menu_system.addAction(self.actionTest_Start)
        self.menu_system.addAction(self.actionTest_Stop)

        # Config Menu
        self.menu_config = QtWidgets.QMenu(self.menubar)
        self.menu_config.setTitle("Configuration")
        self.menucommunicate_config = QtWidgets.QMenu(self.menu_config)
        self.menucommunicate_config.setTitle("Communication Config")
        self.actioncalibaration_Table_config = QtWidgets.QAction(MainWindow)
        self.actioncalibaration_Table_config.setText("Calibration Table Config")
        self.actiondataTable_debug_tool = QtWidgets.QAction(MainWindow)
        self.actiondataTable_debug_tool.setText("DataTable Debug Tool")
        self.actiondataBase_config = QtWidgets.QAction(MainWindow)
        self.actiondataBase_config.setText("Database Config")
        self.actionsystem_config = QtWidgets.QAction(MainWindow)
        self.actionsystem_config.setText("System Config")
        self.menu_config.addMenu(self.menucommunicate_config)
        self.menu_config.addAction(self.actioncalibaration_Table_config)
        self.menu_config.addAction(self.actiondataTable_debug_tool)
        self.menu_config.addAction(self.actiondataBase_config)
        self.menu_config.addAction(self.actionsystem_config)

        # Help Menu
        self.menu_help = QtWidgets.QMenu(self.menubar)
        self.menu_help.setTitle("Help")
        self.actionhelp_doc = QtWidgets.QAction(MainWindow)
        self.actionhelp_doc.setText("Help Document")
        self.actionversion = QtWidgets.QAction(MainWindow)
        self.actionversion.setText("Version")
        self.menu_help.addAction(self.actionhelp_doc)
        self.menu_help.addAction(self.actionversion)

        self.menubar.addAction(self.menu_system.menuAction())
        self.menubar.addAction(self.menu_config.menuAction())
        self.menubar.addAction(self.menu_help.menuAction())

        # Status Bar
        self.statusbar = QtWidgets.QStatusBar(MainWindow)
        MainWindow.setStatusBar(self.statusbar)
        self.statusbar.showMessage("System Ready | Mock Mode: OFF")

        # ------------------------------
        # Connect Menu Actions
        # ------------------------------


        # ------------------------------
        # Log Redirection
        # ------------------------------
        # self.redirect_logs_to_ui()

    def open_comm_config_dialog(self):
        """Open communication & instrument config dialog"""
        dialog = CommConfigDialog(self)
        dialog.exec_()

    # def redirect_logs_to_ui(self):
    #     """Redirect logger output to UI log text edit"""
    #     logger = LoggerSingleton().get_logger()
    #     for handler in logger.handlers:
    #         if isinstance(handler, logging.StreamHandler):
    #             handler.emit = self.custom_log_emit

    def custom_log_emit(self, record):
        """Custom log emit function to display in UI"""
        msg = self.format(record)
        self.textEdit_testLog.append(msg)
        self.textEdit_testLog.moveCursor(QtGui.QTextCursor.End)

    def format(self, record):
        """Format log message"""
        return f"{datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S')} - {record.levelname} - {record.getMessage()}"


# ------------------------------
# Main Window Logic
# ------------------------------
class RRUTestWindow(QtWidgets.QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.config = ConfigSingleton()
        self.logger = LoggerSingleton().get_logger()
        self.report_generator = ReportGenerator()
        self.test_results = []
        self.is_test_running = False

        # Initialize UI first
        self.setupUi(self)
        self.setWindowTitle("RRU RF Test System")

        # Fix: Use proper log handler instead of monkey-patching
        self.init_logging()

        # Rest of your initialization...
        self.test_strategies = {
            "RX Test": RxTest(),
            "Power Test": PowerTest(),
            "TX Test (EVM/ACLR/CCDF)": TxTest()
        }

        self.subject = TestSubject()
        self.subject.attach(ConsoleObserver())
        self.subject.attach(GUIObserver(self.textEdit_testLog))

        self.bind_events()

    def init_logging(self):
        """Initialize proper logging handlers"""
        logger = self.logger

        # Remove existing handlers to prevent duplication
        if logger.handlers:
            logger.handlers = []

        # Add UI log handler
        ui_handler = UILogHandler(self.textEdit_testLog)
        logger.addHandler(ui_handler)

        # Keep console output
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        ))
        logger.addHandler(console_handler)

    def bind_events(self):
        """Bind UI events to functions"""
        self.comboBox_testcase.currentTextChanged.connect(self.show_test_params)
        self.pushButton_addtestcases.clicked.connect(self.add_testcase_to_list)
        self.pushButton_testlistRun.clicked.connect(self.run_test_sequence)
        self.export_csv_btn.clicked.connect(self.export_to_csv)
        self.view_report_btn.clicked.connect(self.view_latest_report)
        self.clear_result_btn.clicked.connect(self.clear_results)
        self.checkBox_mock.stateChanged.connect(self.toggle_mock_mode)
        self.actionTest_Start.triggered.connect(self.run_test_sequence)
        self.actionTest_Stop.triggered.connect(self.stop_test_sequence)

    def toggle_mock_mode(self):
        """Toggle Mock test mode"""
        mock_enabled = self.checkBox_mock.isChecked()
        if not self.config.parser.has_section("SYSTEM"):
            self.config.parser["SYSTEM"] = {}
        self.config.parser["SYSTEM"]["mock_mode"] = str(mock_enabled)
        self.statusbar.showMessage(f"System Ready | Mock Mode: {'ON' if mock_enabled else 'OFF'}")
        self.logger.info(f"Mock test mode {'enabled' if mock_enabled else 'disabled'}")

    def show_test_params(self):
        """Show test parameters based on selected test case"""
        test_name = self.comboBox_testcase.currentText()
        if test_name == "RX Test":
            params = self.config.get_section("RX_PARAMS")
        elif test_name == "Power Test":
            params = self.config.get_section("POWER_PARAMS")
        elif test_name == "TX Test (EVM/ACLR/CCDF)":
            params = self.config.get_section("TX_PARAMS")
        else:
            params = {}

        # Add Mock mode flag
        if self.checkBox_mock.isChecked():
            params["mock_mode"] = "True"

        self.textEdit_testConfig.setText(json.dumps(params, indent=2))

    def add_testcase_to_list(self):
        """Add selected test case to test list"""
        test_name = self.comboBox_testcase.currentText()
        params = self.get_test_params(test_name)

        row = self.tableWidget_testcaseList.rowCount()
        self.tableWidget_testcaseList.insertRow(row)

        # Test Item
        self.tableWidget_testcaseList.setItem(row, 0, QtWidgets.QTableWidgetItem(test_name))

        # Enable Checkbox
        checkbox = QtWidgets.QCheckBox()
        checkbox.setChecked(True)
        self.tableWidget_testcaseList.setCellWidget(row, 1, checkbox)

        # Parameters
        self.tableWidget_testcaseList.setItem(row, 2, QtWidgets.QTableWidgetItem(str(params)))

        # Test Link (default)
        self.tableWidget_testcaseList.setItem(row, 3, QtWidgets.QTableWidgetItem("Default Link"))

    def get_test_params(self, test_name):
        """Get test parameters based on test case"""
        if test_name == "RX Test":
            params = self.config.get_section("RX_PARAMS")
        elif test_name == "Power Test":
            params = self.config.get_section("POWER_PARAMS")
        elif test_name == "TX Test (EVM/ACLR/CCDF)":
            params = self.config.get_section("TX_PARAMS")
        else:
            params = {}

        if self.checkBox_mock.isChecked():
            params["mock_mode"] = "True"
        return params

    def run_test_sequence(self):
        """Run selected test cases"""
        if self.is_test_running:
            QMessageBox.warning(self, "Warning", "Test is already running!")
            return

        self.is_test_running = True
        self.statusbar.showMessage("Test Running...")
        self.tableView_testResult.setRowCount(0)
        self.test_results.clear()

        # Get RRU info for log
        rru_info = {
            "serial_no": self.spinBox_serialNo.value(),
            "product_type": self.comboBox_productType.currentText(),
            "fronthaul_type": self.comboBox_frontHType.currentText(),
            "order_no": self.spinBox_orderNo.value(),
            "comment": self.plainTextEdit.toPlainText()
        }
        self.logger.info(f"RRU Test Info: {rru_info}")

        # Run continuous test if enabled
        continuous = self.radioButton_continuousTest.isChecked()
        test_count = 1 if not continuous else 5  # Continuous: run 5 times (configurable)

        for cycle in range(test_count):
            if continuous:
                self.logger.info(f"Continuous Test Cycle {cycle + 1}/{test_count}")

            for row in range(self.tableWidget_testcaseList.rowCount()):
                checkbox = self.tableWidget_testcaseList.cellWidget(row, 1)
                if checkbox and checkbox.isChecked():
                    test_name = self.tableWidget_testcaseList.item(row, 0).text()
                    strategy = self.test_strategies.get(test_name)
                    if strategy:
                        params = eval(self.tableWidget_testcaseList.item(row, 2).text())
                        result = strategy.run(params)
                        result.update(rru_info)  # Add RRU info to result
                        self.test_results.append(result)
                        self.subject.notify(result)
                        self.add_result_to_table(result, cycle + 1 if continuous else None)

                        # Send email notification
                        if result["status"] == "FAIL":
                            send_failure_email(self.config, result)
                        else:
                            send_email(
                                smtp_server=self.config.get("EMAIL", "smtp_server"),
                                smtp_port=self.config.get("EMAIL", "smtp_port"),
                                sender=self.config.get("EMAIL", "sender"),
                                password=self.config.get("EMAIL", "password"),
                                receiver=self.config.get("EMAIL", "receiver"),
                                subject=f"SUCCESS: {result['test_type']} Test Passed",
                                body=f"RRU Info: {rru_info}\nTest Result: {result}\nRetries Used: {result['retries_used']}"
                            )

        self.is_test_running = False
        self.statusbar.showMessage(f"Test Completed | Total Results: {len(self.test_results)}")
        self.logger.info(f"Test Sequence Completed. Total Tests: {len(self.test_results)}")

    def stop_test_sequence(self):
        """Stop running test sequence"""
        if not self.is_test_running:
            QMessageBox.warning(self, "Warning", "No test is running!")
            return

        self.is_test_running = False
        self.statusbar.showMessage("Test Stopped Manually")
        self.logger.warning("Test sequence stopped by user")

    def add_result_to_table(self, result, cycle=None):
        """Add test result to result table"""
        row = self.tableView_testResult.rowCount()
        self.tableView_testResult.insertRow(row)

        # Cycle (for continuous test)
        cycle_text = str(cycle) if cycle else "-"
        self.tableView_testResult.setItem(row, 0, QtWidgets.QTableWidgetItem(f"{result['test_type']} {cycle_text}"))

        # Status (color-coded)
        status_item = QtWidgets.QTableWidgetItem(result["status"])
        if result["status"] == "PASS":
            status_item.setForeground(QtGui.QColor("green"))
        else:
            status_item.setForeground(QtGui.QColor("red"))
        self.tableView_testResult.setItem(row, 1, status_item)

        # Retries
        self.tableView_testResult.setItem(row, 2, QtWidgets.QTableWidgetItem(str(result.get("retries_used", 0))))

        # Freq (MHz)
        freq_mhz = int(result["freq"]) // 1_000_000
        self.tableView_testResult.setItem(row, 3, QtWidgets.QTableWidgetItem(str(freq_mhz)))

        # Power (dBm)
        self.tableView_testResult.setItem(row, 4, QtWidgets.QTableWidgetItem(
            str(result.get("power", result.get("max_power", "N/A")))))

        # EVM
        self.tableView_testResult.setItem(row, 5, QtWidgets.QTableWidgetItem(str(result.get("evm", "N/A"))))

        # ACLR
        aclr_text = f"{result.get('aclr_plus1', 'N/A')}/{result.get('aclr_minus1', 'N/A')}" if "aclr_plus1" in result else "N/A"
        self.tableView_testResult.setItem(row, 6, QtWidgets.QTableWidgetItem(aclr_text))

        # EVM Image Path
        self.tableView_testResult.setItem(row, 7, QtWidgets.QTableWidgetItem(result.get("evm_image_path", "N/A")))

    def export_to_csv(self):
        """Export test results to CSV file"""
        if not self.test_results:
            QMessageBox.warning(self, "Warning", "No test results to export!")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Save CSV File",
                                                   f"rru_test_results_{datetime.now().strftime('%Y%m%d')}.csv",
                                                   "CSV Files (*.csv)")
        if not file_path:
            return

        # CSV Fieldnames (include RRU info and test data)
        fieldnames = [
            "timestamp", "serial_no", "product_type", "fronthaul_type", "order_no",
            "test_type", "status", "retries_used", "freq_mhz", "power_dbm",
            "evm", "aclr_plus1", "aclr_minus1", "ccdf", "evm_image_path", "comment"
        ]

        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for result in self.test_results:
                writer.writerow({
                    "timestamp": datetime.now().isoformat(),
                    "serial_no": result.get("serial_no", ""),
                    "product_type": result.get("product_type", ""),
                    "fronthaul_type": result.get("fronthaul_type", ""),
                    "order_no": result.get("order_no", ""),
                    "test_type": result.get("test_type", ""),
                    "status": result.get("status", ""),
                    "retries_used": result.get("retries_used", 0),
                    "freq_mhz": int(result.get("freq", 0)) // 1_000_000,
                    "power_dbm": result.get("power", result.get("max_power", "")),
                    "evm": result.get("evm", ""),
                    "aclr_plus1": result.get("aclr_plus1", ""),
                    "aclr_minus1": result.get("aclr_minus1", ""),
                    "ccdf": result.get("ccdf", ""),
                    "evm_image_path": result.get("evm_image_path", ""),
                    "comment": result.get("comment", "")
                })

        QMessageBox.information(self, "Success", f"Results exported to:\n{file_path}")
        self.logger.info(f"Test results exported to CSV: {file_path}")

    def view_latest_report(self):
        """View latest DevOps JSON report"""
        report_dir = self.report_generator.report_dir
        if not os.path.exists(report_dir):
            QMessageBox.warning(self, "Warning", "No reports found!")
            return

        report_files = sorted([f for f in os.listdir(report_dir) if f.endswith('.json')], reverse=True)
        if not report_files:
            QMessageBox.warning(self, "Warning", "No reports found!")
            return

        latest_report = os.path.join(report_dir, report_files[0])
        with open(latest_report, 'r', encoding='utf-8') as f:
            report_data = json.load(f)

        # Show in log text edit
        self.textEdit_testLog.clear()
        self.textEdit_testLog.setText(json.dumps(report_data, indent=2))
        self.logger.info(f"Opened latest report: {latest_report}")

    def clear_results(self):
        """Clear test results and table"""
        self.tableView_testResult.setRowCount(0)
        self.test_results.clear()
        self.logger.info("Test results cleared by user")


# ------------------------------
# Fix Log Formatter Inheritance
# ------------------------------
Ui_MainWindow.format = logging.Formatter.format

# ------------------------------
# Import Required Classes
# ------------------------------
class UILogHandler(logging.Handler):
    def __init__(self, log_widget):
        super().__init__()
        self.log_widget = log_widget
        # Use a proper formatter instead of overriding format()
        self.setFormatter(logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        ))

    def emit(self, record):
        """Override emit method to send logs to UI"""
        try:
            msg = self.format(record)
            self.log_widget.append(msg)
            self.log_widget.moveCursor(QtGui.QTextCursor.End)
        except Exception:
            self.handleError(record)

from core.observer.observer import TestSubject

# ------------------------------
# Run Main Window
# ------------------------------

if __name__ == "__main__":
    import sys

    app = QtWidgets.QApplication(sys.argv)
    window = RRUTestWindow()
    window.show()
    sys.exit(app.exec_())
