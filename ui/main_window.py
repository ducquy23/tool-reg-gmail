"""
Main window UI for the registration simulator.
"""
import sys
import json
from typing import Dict, List
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QLineEdit, QPushButton, QComboBox, QCheckBox,
                             QTextEdit, QGroupBox, QFormLayout, QMessageBox, QProgressBar,
                             QTabWidget, QSpinBox, QFileDialog, QTableWidget, QTableWidgetItem,
                             QHeaderView, QListWidget, QListWidgetItem, QSplitter, QRadioButton,
                             QButtonGroup, QApplication)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QTextCharFormat, QColor
from core.worker_manager import WorkerManager
from utils.data_generator import DataGenerator
import random
import string


class LogTextEdit(QTextEdit):
    """Custom text edit for colored logging."""
    
    def __init__(self, parent=None, sync_callback=None):
        super().__init__(parent)
        self.sync_callback = sync_callback
    
    def log_header(self):
        """Add header."""
        format = QTextCharFormat()
        format.setForeground(QColor(0, 0, 200))
        format.setFontWeight(QFont.Bold)
        self.setCurrentCharFormat(format)
        self.append("*** HỆ THỐNG TẠO GMAIL HÀNG LOẠT ***")
        format.setForeground(QColor(0, 0, 0))
        format.setFontWeight(QFont.Normal)
        self.setCurrentCharFormat(format)
        self.append("")
        self._sync_to_viewer()
    
    def log_preparing(self, count: int):
        """Log preparing message."""
        self.append(f"Đang chuẩn bị tạo {count} tài khoản...")
        self.append("")
        self._sync_to_viewer()
    
    def log_registering(self, index: int, total: int, email: str):
        """Log registering message."""
        self.append(f"[{index}/{total}] Đang đăng ký: {email}...")
        self._sync_to_viewer()
    
    def log_success(self, password: str = ""):
        """Log success message."""
        format = QTextCharFormat()
        format.setForeground(QColor(0, 150, 0))
        format.setFontWeight(QFont.Bold)
        self.setCurrentCharFormat(format)
        if password:
            self.append(f"-> THÀNH CÔNG | Pass: {password}")
        else:
            self.append("-> THÀNH CÔNG")
        format.setForeground(QColor(0, 0, 0))
        format.setFontWeight(QFont.Normal)
        self.setCurrentCharFormat(format)
        self.append("")
        self._sync_to_viewer()
    
    def log_failed(self, reason: str = ""):
        """Log failed message."""
        format = QTextCharFormat()
        format.setForeground(QColor(200, 0, 0))
        format.setFontWeight(QFont.Bold)
        self.setCurrentCharFormat(format)
        if reason:
            self.append(f"-> THẤT BẠI ({reason})")
        else:
            self.append("-> THẤT BẠI (Lỗi Proxy/Verify)")
        format.setForeground(QColor(0, 0, 0))
        format.setFontWeight(QFont.Normal)
        self.setCurrentCharFormat(format)
        self.append("")
        self._sync_to_viewer()
    
    def append(self, text: str):
        """Override append to sync to viewer."""
        super().append(text)
        self._sync_to_viewer()
    
    def _sync_to_viewer(self):
        """Sync content to log viewer."""
        if self.sync_callback:
            try:
                QTimer.singleShot(0, self.sync_callback)
            except Exception as e:
                print(f"Error in _sync_to_viewer: {e}")


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        self.worker_manager = WorkerManager(max_workers=10)
        self.is_running = False
        self.results = []  # Store registration results
        self.live_proxies = []  # Store live proxies after checking
        self.proxy_file = "proxies.txt"  # File to save/load proxies
        self.session_file = "session.json"  # File to save session
        self.init_ui()
        self.setup_timer()
        self.load_proxies_from_file()
        self.load_session_from_file()  # Load previous session
    
    def init_ui(self):
        """Initialize the UI."""
        self.setWindowTitle("Tool Reg Gmail")
        self.setGeometry(100, 100, 1000, 750)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Create tabs
        self.tabs = QTabWidget()
        self.tab_batch = self.create_batch_tab()
        self.tab_check = self.create_check_tab()
        self.tab_proxy = self.create_proxy_tab()
        self.tab_log = self.create_log_tab()
        
        self.tabs.addTab(self.tab_batch, "Tạo Hàng Loạt")
        self.tabs.addTab(self.tab_check, "Kiểm Tra Đơn")
        self.tabs.addTab(self.tab_proxy, "Cấu Hình Proxy")
        self.tabs.addTab(self.tab_log, "Nhật Ký")
        
        # Setup log sync callback after all tabs are created
        if hasattr(self, 'log_output') and hasattr(self, 'log_viewer'):
            self.log_output.sync_callback = self.sync_log_to_viewer
            print("Log sync callback set up")
        
        self.tabs.currentChanged.connect(self.on_tab_changed)
        
        main_layout.addWidget(self.tabs)
        
        # Apply styles
        self.apply_styles()
    
    def create_batch_tab(self):
        """Create the batch creation tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Top section - Settings
        top_layout = QHBoxLayout()
        
        # Left - Creation Settings
        left_panel = self.create_creation_settings()
        top_layout.addWidget(left_panel, 1)
        
        # Right - Advanced Options
        right_panel = self.create_advanced_options()
        top_layout.addWidget(right_panel, 1)
        
        layout.addLayout(top_layout)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("Bắt Đầu Tạo")
        self.start_button.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 10px; font-size: 12px;")
        self.start_button.clicked.connect(self.on_start_batch_clicked)
        button_layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton("Dừng")
        self.stop_button.setStyleSheet("background-color: #f44336; color: white; font-weight: bold; padding: 10px; font-size: 12px;")
        self.stop_button.clicked.connect(self.on_stop_clicked)
        self.stop_button.setEnabled(False)
        button_layout.addWidget(self.stop_button)
        
        self.export_button = QPushButton("Xuất Kết Quả")
        self.export_button.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold; padding: 10px; font-size: 12px;")
        self.export_button.clicked.connect(self.on_export_clicked)
        button_layout.addWidget(self.export_button)
        
        button_layout.addStretch()
        
        self.clear_button = QPushButton("Xóa Danh Sách")
        self.clear_button.setStyleSheet("background-color: #FF9800; color: white; font-weight: bold; padding: 10px; font-size: 12px;")
        self.clear_button.clicked.connect(self.on_clear_list_clicked)
        button_layout.addWidget(self.clear_button)
        
        layout.addLayout(button_layout)
        
        # Progress
        progress_group = QGroupBox("Tiến Độ")
        progress_layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("QProgressBar::chunk { background-color: #4CAF50; }")
        progress_layout.addWidget(self.progress_bar)
        
        progress_group.setLayout(progress_layout)
        layout.addWidget(progress_group)
        
        # Statistics & Log
        log_group = QGroupBox("Thống Kê & Log")
        log_layout = QVBoxLayout()
        
        # Create log output with sync callback to log viewer
        # Note: sync_callback will be set after log_viewer is created
        self.log_output = LogTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setFont(QFont("Consolas", 9))
        log_layout.addWidget(self.log_output)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group, 1)
        
        return tab
    
    def create_creation_settings(self):
        """Create creation settings panel."""
        panel = QGroupBox("Cài Đặt Tạo")
        layout = QFormLayout()
        
        # Số Lượng
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setMinimum(1)
        self.quantity_spin.setMaximum(1000)
        self.quantity_spin.setValue(10)
        layout.addRow("Số Lượng:", self.quantity_spin)
        
        # Độ Dài Tên
        self.name_length_spin = QSpinBox()
        self.name_length_spin.setMinimum(3)
        self.name_length_spin.setMaximum(50)
        self.name_length_spin.setValue(8)
        layout.addRow("Độ Dài Tên:", self.name_length_spin)
        
        # Kiểu Mẫu
        self.pattern_type_combo = QComboBox()
        self.pattern_type_combo.addItems(["letters_numbers", "letters_only", "numbers_only", "mixed"])
        self.pattern_type_combo.setCurrentText("letters_numbers")
        layout.addRow("Kiểu Mẫu:", self.pattern_type_combo)
        
        # Tiền Tố
        self.prefix_input = QLineEdit()
        self.prefix_input.setPlaceholderText("Nhập tiền tố (tùy chọn)")
        layout.addRow("Tiền Tố:", self.prefix_input)
        
        # Hậu Tố
        self.suffix_input = QLineEdit()
        self.suffix_input.setPlaceholderText("Nhập hậu tố (tùy chọn)")
        layout.addRow("Hậu Tố:", self.suffix_input)
        
        # Ký Tự Phân Cách
        self.separator_input = QLineEdit()
        self.separator_input.setText(".")
        self.separator_input.setMaxLength(1)
        layout.addRow("Ký Tự Phân Cách:", self.separator_input)
        
        # Loại Tên
        self.name_type_combo = QComboBox()
        self.name_type_combo.addItems(["random", "sequential", "custom"])
        self.name_type_combo.setCurrentText("random")
        layout.addRow("Loại Tên:", self.name_type_combo)
        
        # Domain
        self.domain_combo = QComboBox()
        self.domain_combo.addItems(["gmail.com", "example.com", "testmail.com"])
        self.domain_combo.setCurrentText("gmail.com")
        layout.addRow("Domain:", self.domain_combo)
        
        # Pattern Tùy Chỉnh
        self.custom_pattern_input = QLineEdit()
        self.custom_pattern_input.setPlaceholderText("Nhập pattern tùy chỉnh (nếu có)")
        layout.addRow("Pattern Tùy Chỉnh:", self.custom_pattern_input)
        
        panel.setLayout(layout)
        return panel
    
    def create_advanced_options(self):
        """Create advanced options panel."""
        panel = QGroupBox("Tùy Chọn Nâng Cao")
        layout = QVBoxLayout()
        
        # Dùng Chung 1 Mật Khẩu
        password_common_layout = QHBoxLayout()
        self.use_common_password_check = QCheckBox("Dùng Chung 1 Mật Khẩu")
        self.use_common_password_check.setChecked(True)
        self.use_common_password_check.stateChanged.connect(self.on_common_password_changed)
        password_common_layout.addWidget(self.use_common_password_check)
        
        self.common_password_input = QLineEdit()
        self.common_password_input.setPlaceholderText("Nhập mật khẩu chung")
        self.common_password_input.setEchoMode(QLineEdit.Password)
        password_common_layout.addWidget(self.common_password_input)
        layout.addLayout(password_common_layout)
        
        # Tự Động Tạo Mật Khẩu
        password_auto_layout = QHBoxLayout()
        self.auto_generate_password_check = QCheckBox("Tự Động Tạo Mật Khẩu")
        self.auto_generate_password_check.setChecked(False)
        self.auto_generate_password_check.stateChanged.connect(self.on_auto_password_changed)
        password_auto_layout.addWidget(self.auto_generate_password_check)
        
        self.password_length_spin = QSpinBox()
        self.password_length_spin.setMinimum(8)
        self.password_length_spin.setMaximum(50)
        self.password_length_spin.setValue(12)
        self.password_length_spin.setEnabled(False)
        password_auto_layout.addWidget(QLabel("Độ Dài Mật Khẩu:"))
        password_auto_layout.addWidget(self.password_length_spin)
        password_auto_layout.addStretch()
        layout.addLayout(password_auto_layout)
        
        # Thêm Email Khôi Phục
        recovery_layout = QHBoxLayout()
        self.add_recovery_email_check = QCheckBox("Thêm Email Khôi Phục")
        self.add_recovery_email_check.setChecked(False)
        recovery_layout.addWidget(self.add_recovery_email_check)
        
        self.recovery_email_input = QLineEdit()
        self.recovery_email_input.setPlaceholderText("Nhập email khôi phục")
        self.recovery_email_input.setEnabled(False)
        self.add_recovery_email_check.stateChanged.connect(
            lambda state: self.recovery_email_input.setEnabled(state == Qt.Checked)
        )
        recovery_layout.addWidget(self.recovery_email_input)
        layout.addLayout(recovery_layout)
        
        layout.addStretch()
        panel.setLayout(layout)
        return panel
    
    def create_check_tab(self):
        """Create the check order tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Search and filter section
        search_group = QGroupBox("Tìm Kiếm & Lọc")
        search_layout = QHBoxLayout()
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tìm kiếm theo email, username...")
        self.search_input.textChanged.connect(self.on_search_changed)
        search_layout.addWidget(QLabel("Tìm kiếm:"))
        search_layout.addWidget(self.search_input)
        
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["Tất cả", "Thành công", "Thất bại"])
        self.filter_combo.currentTextChanged.connect(self.on_filter_changed)
        search_layout.addWidget(QLabel("Lọc:"))
        search_layout.addWidget(self.filter_combo)
        
        self.refresh_button = QPushButton("Làm mới")
        self.refresh_button.clicked.connect(self.on_refresh_check)
        search_layout.addWidget(self.refresh_button)
        
        search_group.setLayout(search_layout)
        layout.addWidget(search_group)
        
        # Statistics
        stats_group = QGroupBox("Thống Kê")
        stats_layout = QHBoxLayout()
        
        self.total_label = QLabel("Tổng: 0")
        self.success_label = QLabel("Thành công: 0")
        self.failed_label = QLabel("Thất bại: 0")
        self.total_label.setFont(QFont("Arial", 10, QFont.Bold))
        self.success_label.setFont(QFont("Arial", 10, QFont.Bold))
        self.failed_label.setFont(QFont("Arial", 10, QFont.Bold))
        self.success_label.setStyleSheet("color: green;")
        self.failed_label.setStyleSheet("color: red;")
        
        stats_layout.addWidget(self.total_label)
        stats_layout.addWidget(self.success_label)
        stats_layout.addWidget(self.failed_label)
        stats_layout.addStretch()
        
        self.export_excel_button = QPushButton("Xuất Excel")
        self.export_excel_button.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;")
        self.export_excel_button.clicked.connect(self.on_export_excel)
        stats_layout.addWidget(self.export_excel_button)
        
        self.export_check_button = QPushButton("Xuất TXT/JSON")
        self.export_check_button.setStyleSheet("background-color: #2196F3; color: white; font-weight: bold; padding: 8px;")
        self.export_check_button.clicked.connect(self.on_export_check_list)
        stats_layout.addWidget(self.export_check_button)
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        # Accounts table
        table_group = QGroupBox("Danh Sách Tài Khoản")
        table_layout = QVBoxLayout()
        
        self.accounts_table = QTableWidget()
        self.accounts_table.setColumnCount(5)
        self.accounts_table.setHorizontalHeaderLabels(["STT", "Email", "Mật khẩu", "Trạng thái", "Lỗi"])
        self.accounts_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.accounts_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.accounts_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.accounts_table.setAlternatingRowColors(True)
        table_layout.addWidget(self.accounts_table)
        
        table_group.setLayout(table_layout)
        layout.addWidget(table_group, 1)
        
        # Load initial data
        self.load_accounts_to_table()
        
        return tab
    
    def create_proxy_tab(self):
        """Create the proxy configuration tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Proxy type selection
        proxy_type_group = QGroupBox("Cài Đặt Check Proxy")
        proxy_type_layout = QHBoxLayout()
        
        self.proxy_type_group = QButtonGroup()
        self.http_radio = QRadioButton("HTTP/HTTPS")
        self.http_radio.setChecked(True)
        self.socks5_radio = QRadioButton("SOCKS5")
        self.proxy_type_group.addButton(self.http_radio, 0)
        self.proxy_type_group.addButton(self.socks5_radio, 1)
        
        proxy_type_layout.addWidget(self.http_radio)
        proxy_type_layout.addWidget(self.socks5_radio)
        proxy_type_layout.addStretch()
        
        proxy_type_group.setLayout(proxy_type_layout)
        layout.addWidget(proxy_type_group)
        
        # Proxy list text area
        list_group = QGroupBox("Danh Sách Proxy (IP;Port;User;Pass)")
        list_layout = QVBoxLayout()
        
        self.proxy_text_area = QTextEdit()
        self.proxy_text_area.setPlaceholderText("Nhập danh sách proxy, mỗi dòng một proxy.\nFormat: IP;Port;User;Pass\nVí dụ: 103.38.244.227;30227;userntn38245222;KLX22CLKQX")
        self.proxy_text_area.setFont(QFont("Consolas", 9))
        list_layout.addWidget(self.proxy_text_area, 1)
        
        list_group.setLayout(list_layout)
        layout.addWidget(list_group, 1)
        
        # Status label
        self.proxy_status_label = QLabel("Sẵn sàng (Tự động lưu khi đóng tool)")
        self.proxy_status_label.setStyleSheet("color: green; font-weight: bold; padding: 5px;")
        layout.addWidget(self.proxy_status_label)
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        self.check_live_button = QPushButton("CHECK LIVE")
        self.check_live_button.setStyleSheet("background-color: #FFC107; color: black; font-weight: bold; padding: 10px; font-size: 12px;")
        self.check_live_button.clicked.connect(self.on_check_live_proxies)
        button_layout.addWidget(self.check_live_button)
        
        self.filter_export_live_button = QPushButton("LỌC VÀ XUẤT LIVE")
        self.filter_export_live_button.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 10px; font-size: 12px;")
        self.filter_export_live_button.clicked.connect(self.on_filter_export_live)
        button_layout.addWidget(self.filter_export_live_button)
        
        self.clear_blank_button = QPushButton("X XÓA TRẮNG")
        self.clear_blank_button.setStyleSheet("background-color: #f44336; color: white; font-weight: bold; padding: 10px; font-size: 12px;")
        self.clear_blank_button.clicked.connect(self.on_clear_blank_proxies)
        button_layout.addWidget(self.clear_blank_button)
        
        layout.addLayout(button_layout)
        
        # Use proxy checkbox
        self.use_proxy_batch_check = QCheckBox("Sử dụng Proxy khi tạo hàng loạt")
        self.use_proxy_batch_check.setChecked(False)
        layout.addWidget(self.use_proxy_batch_check)
        
        # Load saved proxies when text area is ready
        QTimer.singleShot(100, self.load_proxies_from_file)
        
        return tab
    
    def create_log_tab(self):
        """Create the log viewing tab."""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Log controls
        controls_group = QGroupBox("Điều Khiển")
        controls_layout = QHBoxLayout()
        
        self.clear_log_button = QPushButton("Xóa Log")
        self.clear_log_button.setStyleSheet("background-color: #f44336; color: white; font-weight: bold; padding: 8px;")
        self.clear_log_button.clicked.connect(self.on_clear_log_viewer)
        controls_layout.addWidget(self.clear_log_button)
        
        self.export_log_button = QPushButton("Xuất Log")
        self.export_log_button.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;")
        self.export_log_button.clicked.connect(self.on_export_log)
        controls_layout.addWidget(self.export_log_button)
        
        self.auto_scroll_check = QCheckBox("Tự động cuộn")
        self.auto_scroll_check.setChecked(True)
        controls_layout.addWidget(self.auto_scroll_check)
        
        controls_layout.addStretch()
        
        self.log_count_label = QLabel("Số dòng: 0")
        self.log_count_label.setFont(QFont("Arial", 10, QFont.Bold))
        controls_layout.addWidget(self.log_count_label)
        
        controls_group.setLayout(controls_layout)
        layout.addWidget(controls_group)
        
        # Log display
        log_group = QGroupBox("Nhật Ký")
        log_layout = QVBoxLayout()
        
        self.log_viewer = QTextEdit()
        self.log_viewer.setReadOnly(True)
        self.log_viewer.setFont(QFont("Consolas", 9))
        self.log_viewer.setStyleSheet("background-color: #1e1e1e; color: #d4d4d4;")
        log_layout.addWidget(self.log_viewer, 1)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group, 1)
        
        return tab
    
    def on_clear_log_viewer(self):
        """Clear the log viewer."""
        if hasattr(self, 'log_viewer'):
            reply = QMessageBox.question(
                self, "Xác nhận",
                "Xóa tất cả log?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.log_viewer.clear()
                self.log_count_label.setText("Số dòng: 0")
                QMessageBox.information(self, "Thông báo", "Đã xóa log")
    
    def on_export_log(self):
        """Export log to file."""
        if not hasattr(self, 'log_viewer'):
            return
        
        log_text = self.log_viewer.toPlainText()
        if not log_text.strip():
            QMessageBox.warning(self, "Cảnh báo", "Không có log để xuất!")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Xuất Log", "", "Text Files (*.txt);;All Files (*.*)"
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(log_text)
                
                QMessageBox.information(self, "Thành công", f"Đã xuất log ra: {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xuất file: {str(e)}")
    
    def sync_log_to_viewer(self):
        """Sync log content to log viewer tab."""
        if not hasattr(self, 'log_viewer'):
            print("sync_log_to_viewer: log_viewer not found")
            return
        
        try:
            # Get plain text from log_output and sync to log_viewer
            if hasattr(self, 'log_output'):
                # Copy content from log_output to log_viewer
                log_content = self.log_output.toPlainText()
                print(f"sync_log_to_viewer: log_content length = {len(log_content)}")
                self.log_viewer.setPlainText(log_content)
                
                # Auto scroll if enabled
                if hasattr(self, 'auto_scroll_check') and self.auto_scroll_check.isChecked():
                    scrollbar = self.log_viewer.verticalScrollBar()
                    scrollbar.setValue(scrollbar.maximum())
                
                # Update line count
                if hasattr(self, 'log_count_label'):
                    line_count = log_content.count('\n') + 1 if log_content else 0
                    self.log_count_label.setText(f"Số dòng: {line_count}")
        except Exception as e:
            print(f"Error syncing log: {e}")
            import traceback
            traceback.print_exc()
    
    def on_common_password_changed(self, state):
        """Handle common password checkbox change."""
        self.common_password_input.setEnabled(state == Qt.Checked)
        if state == Qt.Checked:
            self.auto_generate_password_check.setChecked(False)
    
    def on_auto_password_changed(self, state):
        """Handle auto password checkbox change."""
        self.password_length_spin.setEnabled(state == Qt.Checked)
        if state == Qt.Checked:
            self.use_common_password_check.setChecked(False)
            self.common_password_input.setEnabled(False)
        else:
            self.use_common_password_check.setChecked(True)
            self.common_password_input.setEnabled(True)
    
    def generate_username(self, index: int) -> str:
        """Generate username based on settings."""
        length = self.name_length_spin.value()
        prefix = self.prefix_input.text().strip()
        suffix = self.suffix_input.text().strip()
        separator = self.separator_input.text() or "."
        pattern_type = self.pattern_type_combo.currentText()
        name_type = self.name_type_combo.currentText()
        custom_pattern = self.custom_pattern_input.text().strip()
        
        if custom_pattern:
            # Use custom pattern
            username = custom_pattern.replace("{index}", str(index))
        elif name_type == "sequential":
            username = f"{index:0{length}d}"
        else:
            # Random generation
            if pattern_type == "letters_numbers":
                chars = string.ascii_lowercase + string.digits
            elif pattern_type == "letters_only":
                chars = string.ascii_lowercase
            elif pattern_type == "numbers_only":
                chars = string.digits
            else:  # mixed
                chars = string.ascii_letters + string.digits
            
            username = ''.join(random.choices(chars, k=length))
        
        # Add prefix and suffix
        if prefix:
            username = prefix + separator + username
        if suffix:
            username = username + separator + suffix
        
        return username
    
    def generate_password(self) -> str:
        """Generate password based on settings."""
        if self.use_common_password_check.isChecked():
            return self.common_password_input.text().strip() or "DefaultPass123"
        elif self.auto_generate_password_check.isChecked():
            length = self.password_length_spin.value()
            chars = string.ascii_letters + string.digits + "!@#$%^&*"
            return ''.join(random.choices(chars, k=length))
        else:
            return DataGenerator.generate_password()
    
    def on_start_batch_clicked(self):
        """Handle start batch creation."""
        if self.is_running:
            QMessageBox.warning(self, "Cảnh báo", "Đang tạo tài khoản!")
            return
        
        quantity = self.quantity_spin.value()
        if quantity <= 0:
            QMessageBox.warning(self, "Lỗi", "Số lượng phải lớn hơn 0!")
            return
        
        # Check password settings
        if self.use_common_password_check.isChecked():
            password = self.common_password_input.text().strip()
            if not password:
                QMessageBox.warning(self, "Lỗi Validation", "Vui lòng nhập mật khẩu chung!")
                return
            if len(password) < 8:
                QMessageBox.warning(self, "Lỗi Validation", "Mật khẩu phải có ít nhất 8 ký tự!")
                return
        
        # Start batch creation
        self.is_running = True
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        # Don't reset results here - keep existing results and append new ones
        # self.results = []  # Commented out to preserve existing results
        self.expected_total = quantity
        
        # Don't save empty session when starting - wait until results are added
        # self.save_session_to_file()  # Commented out to avoid overwriting with empty results
        
        # Clear and setup log
        self.log_output.clear()
        self.log_output.log_header()
        self.log_output.log_preparing(quantity)
        
        # Generate accounts
        domain = self.domain_combo.currentText()
        use_proxy = self.use_proxy_batch_check.isChecked() if hasattr(self, 'use_proxy_batch_check') else False
        
        for i in range(1, quantity + 1):
            username = self.generate_username(i)
            email = f"{username}@{domain}"
            password = self.generate_password()
            
            # Create registration data
            data = {
                "first_name": DataGenerator.generate_first_name(),
                "last_name": DataGenerator.generate_last_name(),
                "username": username,
                "password": password,
                "recovery_email": self.recovery_email_input.text().strip() if self.add_recovery_email_check.isChecked() else DataGenerator.generate_email(),
                "country": DataGenerator.generate_country(),
                "gender": DataGenerator.generate_gender()
            }
            
            # Start task - use closure to capture loop variables correctly
            def make_callback(idx, em, pwd, tot):
                def callback(tid, res):
                    try:
                        print(f"Callback received for task {tid}, index {idx}")
                        self.on_batch_task_complete(tid, res, idx, tot, em, pwd)
                    except Exception as e:
                        print(f"Error in callback: {e}")
                        import traceback
                        traceback.print_exc()
                return callback
            
            try:
                task_id = self.worker_manager.start_task(
                    data=data,
                    use_proxy=use_proxy,
                    callback=make_callback(i, email, password, quantity)
                )
                print(f"Started task {task_id} for index {i}")
            except Exception as e:
                print(f"Error starting task {i}: {e}")
                import traceback
                traceback.print_exc()
                # Still add to results as failed
                self.results.append({
                    "index": i,
                    "email": email,
                    "password": "",
                    "status": "failed",
                    "error": f"Lỗi khởi tạo task: {str(e)}"
                })
    
    def on_batch_task_complete(self, task_id: int, result: Dict, index: int, total: int, email: str, password: str):
        """Handle batch task completion."""
        print(f"on_batch_task_complete called: task_id={task_id}, index={index}, success={result.get('success')}")
        # Use QTimer.singleShot to safely update UI from worker thread
        # Create a proper closure to capture variables
        def update_ui():
            try:
                self._update_ui_after_task(result, index, total, email, password)
            except Exception as e:
                print(f"Error in update_ui: {e}")
                import traceback
                traceback.print_exc()
        QTimer.singleShot(0, update_ui)
    
    def _update_ui_after_task(self, result: Dict, index: int, total: int, email: str, password: str):
        """Update UI after task completion (called from main thread)."""
        try:
            print(f"[_update_ui_after_task] Starting for index {index}, email: {email}, success: {result.get('success')}")
            
            # Log registering - MUST be called first
            if hasattr(self, 'log_output'):
                print(f"[_update_ui_after_task] Logging registering for {email}")
                self.log_output.log_registering(index, total, email)
                # Force sync immediately
                if hasattr(self, 'sync_log_to_viewer'):
                    self.sync_log_to_viewer()
            else:
                print(f"[_update_ui_after_task] WARNING: log_output not found!")
            
            if result.get("success"):
                print(f"[_update_ui_after_task] Task succeeded for {email}")
                if hasattr(self, 'log_output'):
                    self.log_output.log_success(password)
                    # Force sync immediately
                    if hasattr(self, 'sync_log_to_viewer'):
                        self.sync_log_to_viewer()
                
                # Add to results
                result_item = {
                    "index": index,
                    "email": email,
                    "password": password,
                    "status": "success"
                }
                self.results.append(result_item)
                print(f"[_update_ui_after_task] Added success result for {email}, total results now: {len(self.results)}")
                # Save session after each successful result
                QTimer.singleShot(100, self.save_session_to_file)
            else:
                reason = result.get("message", "Lỗi Proxy/Verify")
                print(f"[_update_ui_after_task] Task failed for {email}: {reason}")
                
                # Show validation error in message box if it's a validation error
                if "phải có" in reason or "bắt buộc" in reason or "không hợp lệ" in reason or "Validation" in reason:
                    QMessageBox.warning(
                        self, 
                        "Lỗi Validation", 
                        f"Tài khoản {email}:\n{reason}"
                    )
                
                if hasattr(self, 'log_output'):
                    self.log_output.log_failed(reason)
                    # Force sync immediately
                    if hasattr(self, 'sync_log_to_viewer'):
                        self.sync_log_to_viewer()
                
                # Add to results
                result_item = {
                    "index": index,
                    "email": email,
                    "password": "",
                    "status": "failed",
                    "error": reason
                }
                self.results.append(result_item)
                print(f"[_update_ui_after_task] Added failed result for {email}, total results now: {len(self.results)}")
                # Save session after each failed result too
                QTimer.singleShot(100, self.save_session_to_file)
            
            # Update progress
            completed = len([r for r in self.results if r.get("status") == "success"])
            progress = int((len(self.results) / total) * 100) if total > 0 else 0
            if hasattr(self, 'progress_bar'):
                self.progress_bar.setValue(progress)
                print(f"[_update_ui_after_task] Progress updated: {progress}%")
            
            # Force sync log to viewer immediately
            if hasattr(self, 'sync_log_to_viewer'):
                QTimer.singleShot(0, self.sync_log_to_viewer)
            
            # Update accounts table immediately (call directly, not via timer)
            if hasattr(self, 'load_accounts_to_table'):
                print(f"[_update_ui_after_task] Loading accounts to table, results count: {len(self.results)}")
                self.load_accounts_to_table()
            else:
                print(f"[_update_ui_after_task] WARNING: load_accounts_to_table not found!")
            
            print(f"[_update_ui_after_task] Completed for index {index}, Progress: {len(self.results)}/{total} results, {completed} successful")
            
            # Check if all done - use a timer to check periodically
            # Use a proper closure to avoid lambda issues
            def check_done():
                self._check_all_tasks_done(total, completed)
            QTimer.singleShot(200, check_done)
        except Exception as e:
            print(f"[_update_ui_after_task] ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    def _check_all_tasks_done(self, total: int, completed: int):
        """Check if all tasks are done."""
        try:
            if not self.is_running:
                return  # Already stopped
            
            stats = self.worker_manager.get_stats()
            current_results = len(self.results)
            
            # Debug info
            print(f"Checking: results={current_results}, total={total}, running={stats['running']}, is_running={self.is_running}")
            
            # If we have all results OR no running tasks (even if we don't have all results - some might have failed silently)
            if current_results >= total:
                # We have all results
                print(f"All results received: {current_results}/{total}")
                self._finish_batch(total)
                return
            elif stats["running"] == 0:
                # No tasks running but we don't have all results - might be some failed
                print(f"No running tasks, but only {current_results}/{total} results")
                if current_results > 0:
                    self._finish_batch(total)
                else:
                    # No results at all - something went wrong, finish anyway
                    self.log_output.append(f"\nCảnh báo: Không có kết quả nào! Có thể có lỗi.")
                    self._finish_batch(total)
                return
            elif (current_results >= total) or (stats["running"] == 0 and current_results > 0):
                self.is_running = False
                self.start_button.setEnabled(True)
                self.stop_button.setEnabled(False)
                final_completed = len([r for r in self.results if r.get("status") == "success"])
                self.log_output.append(f"\nHoàn thành! Thành công: {final_completed}/{total}")
                
                # Save session when done
                self.save_session_to_file()
                
                # Refresh check tab and switch to it
                if hasattr(self, 'accounts_table'):
                    QTimer.singleShot(0, self.load_accounts_to_table)
                    # Switch to check tab after 500ms
                    QTimer.singleShot(500, lambda: self.tabs.setCurrentIndex(1))
            elif stats["running"] > 0:
                # Still running, check again later
                def check_again():
                    self._check_all_tasks_done(total, completed)
                QTimer.singleShot(300, check_again)
            else:
                # Fallback: finish anyway
                print(f"Fallback: finishing batch - results={current_results}, running={stats['running']}")
                self._finish_batch(total)
        except Exception as e:
            print(f"Error checking tasks done: {e}")
            import traceback
            traceback.print_exc()
            # Fallback: finish anyway
            self._finish_batch(total)
    
    def _finish_batch(self, total: int):
        """Finish batch creation."""
        if not self.is_running:
            return  # Already finished
        
        self.is_running = False
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        
        final_completed = len([r for r in self.results if r.get("status") == "success"])
        final_failed = len([r for r in self.results if r.get("status") == "failed"])
        
        self.log_output.append(f"\nHoàn thành! Thành công: {final_completed} | Thất bại: {final_failed} | Tổng: {len(self.results)}/{total}")
        
        # Save session when done
        self.save_session_to_file()
        
        # Refresh check tab and switch to it
        if hasattr(self, 'accounts_table'):
            QTimer.singleShot(0, self.load_accounts_to_table)
            # Switch to check tab after 500ms
            QTimer.singleShot(500, lambda: self.tabs.setCurrentIndex(1))
    
    def on_stop_clicked(self):
        """Handle stop button click."""
        self.worker_manager.stop_all()
        self.is_running = False
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.log_output.append("\n[DỪNG] Đã dừng tạo tài khoản")
    
    def on_export_clicked(self):
        """Handle export results."""
        if not self.results:
            QMessageBox.warning(self, "Cảnh báo", "Không có kết quả để xuất!")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Xuất kết quả", "", "Text Files (*.txt);;JSON Files (*.json);;All Files (*.*)"
        )
        
        if filename:
            try:
                if filename.endswith('.json'):
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(self.results, f, ensure_ascii=False, indent=2)
                else:
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write("*** KẾT QUẢ TẠO TÀI KHOẢN ***\n\n")
                        for result in self.results:
                            if result["status"] == "success":
                                f.write(f"{result['email']} | {result['password']}\n")
                            else:
                                f.write(f"{result['email']} | THẤT BẠI: {result.get('error', '')}\n")
                
                QMessageBox.information(self, "Thành công", f"Đã xuất kết quả ra: {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xuất file: {str(e)}")
    
    def on_clear_list_clicked(self):
        """Handle clear list button."""
        if self.is_running:
            reply = QMessageBox.question(
                self, "Xác nhận", "Đang tạo tài khoản. Dừng và xóa?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.on_stop_clicked()
            else:
                return
        
        self.results = []
        self.log_output.clear()
        self.progress_bar.setValue(0)
        self.log_output.log_header()
        QMessageBox.information(self, "Thông báo", "Đã xóa danh sách")
    
    def setup_timer(self):
        """Setup timer for updating progress."""
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_progress)
        self.timer.start(500)
    
    def update_progress(self):
        """Update progress display."""
        # Progress is updated in on_batch_task_complete
        pass
    
    def on_tab_changed(self, index):
        """Handle tab change."""
        if index == 1:  # Check tab
            if hasattr(self, 'accounts_table'):
                self.load_accounts_to_table()
        elif index == 3:  # Log tab (Nhật Ký)
            # Sync log when switching to log tab
            if hasattr(self, 'sync_log_to_viewer'):
                QTimer.singleShot(0, self.sync_log_to_viewer)
    
    def load_accounts_to_table(self):
        """Load accounts into the table."""
        if not hasattr(self, 'accounts_table'):
            return
        
        self.accounts_table.setRowCount(0)
        
        filtered_results = self.filter_accounts()
        
        for idx, result in enumerate(filtered_results, 1):
            row = self.accounts_table.rowCount()
            self.accounts_table.insertRow(row)
            
            # STT
            self.accounts_table.setItem(row, 0, QTableWidgetItem(str(result.get("index", idx))))
            
            # Email
            email_item = QTableWidgetItem(result.get("email", ""))
            self.accounts_table.setItem(row, 1, email_item)
            
            # Password
            password = result.get("password", "")
            password_item = QTableWidgetItem(password if password else "N/A")
            self.accounts_table.setItem(row, 2, password_item)
            
            # Status
            status = result.get("status", "unknown")
            status_item = QTableWidgetItem("Thành công" if status == "success" else "Thất bại")
            if status == "success":
                status_item.setForeground(QColor(0, 150, 0))
            else:
                status_item.setForeground(QColor(200, 0, 0))
            self.accounts_table.setItem(row, 3, status_item)
            
            # Error
            error = result.get("error", "")
            error_item = QTableWidgetItem(error if error else "")
            self.accounts_table.setItem(row, 4, error_item)
        
        self.update_check_statistics()
    
    def filter_accounts(self):
        """Filter accounts based on search and filter criteria."""
        results = self.results.copy()
        
        # Apply search filter
        if hasattr(self, 'search_input'):
            search_text = self.search_input.text().strip().lower()
            if search_text:
                results = [r for r in results if search_text in r.get("email", "").lower()]
        
        # Apply status filter
        if hasattr(self, 'filter_combo'):
            filter_text = self.filter_combo.currentText()
            if filter_text == "Thành công":
                results = [r for r in results if r.get("status") == "success"]
            elif filter_text == "Thất bại":
                results = [r for r in results if r.get("status") == "failed"]
        
        return results
    
    def on_search_changed(self):
        """Handle search text change."""
        self.load_accounts_to_table()
    
    def on_filter_changed(self):
        """Handle filter change."""
        self.load_accounts_to_table()
    
    def on_refresh_check(self):
        """Refresh the check tab."""
        self.load_accounts_to_table()
        QMessageBox.information(self, "Thông báo", "Đã làm mới danh sách")
    
    def update_check_statistics(self):
        """Update statistics in check tab."""
        if not hasattr(self, 'total_label'):
            return
        
        total = len(self.results)
        success = len([r for r in self.results if r.get("status") == "success"])
        failed = len([r for r in self.results if r.get("status") == "failed"])
        
        self.total_label.setText(f"Tổng: {total}")
        self.success_label.setText(f"Thành công: {success}")
        self.failed_label.setText(f"Thất bại: {failed}")
    
    def on_export_excel(self):
        """Export results to Excel file."""
        if not self.results:
            QMessageBox.warning(self, "Cảnh báo", "Không có dữ liệu để xuất!")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Xuất Excel", "", "Excel Files (*.xlsx);;All Files (*.*)"
        )
        
        if filename:
            try:
                from openpyxl import Workbook
                from openpyxl.styles import Font, PatternFill, Alignment
                
                wb = Workbook()
                ws = wb.active
                ws.title = "Kết Quả Đăng Ký"
                
                # Header
                headers = ["STT", "Email", "Mật khẩu", "Trạng thái", "Lỗi"]
                header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                header_font = Font(bold=True, color="FFFFFF")
                
                for col, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col, value=header)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                
                # Data
                for idx, result in enumerate(self.results, 2):
                    ws.cell(row=idx, column=1, value=result.get("index", idx - 1))
                    ws.cell(row=idx, column=2, value=result.get("email", ""))
                    ws.cell(row=idx, column=3, value=result.get("password", ""))
                    
                    status = "Thành công" if result.get("status") == "success" else "Thất bại"
                    status_cell = ws.cell(row=idx, column=4, value=status)
                    
                    if result.get("status") == "success":
                        status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                    else:
                        status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                    
                    ws.cell(row=idx, column=5, value=result.get("error", ""))
                
                # Auto adjust column widths
                for col in range(1, 6):
                    ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = 20
                
                # Save
                if not filename.endswith('.xlsx'):
                    filename += '.xlsx'
                wb.save(filename)
                
                QMessageBox.information(self, "Thành công", f"Đã xuất {len(self.results)} kết quả ra file Excel:\n{filename}")
            except ImportError:
                QMessageBox.critical(self, "Lỗi", "Thiếu thư viện openpyxl!\nVui lòng cài đặt: pip install openpyxl")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xuất file Excel: {str(e)}")
    
    def on_export_check_list(self):
        """Export check list to file."""
        if not self.results:
            QMessageBox.warning(self, "Cảnh báo", "Không có dữ liệu để xuất!")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Xuất danh sách", "", "Text Files (*.txt);;JSON Files (*.json);;CSV Files (*.csv);;All Files (*.*)"
        )
        
        if filename:
            try:
                if filename.endswith('.json'):
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(self.results, f, ensure_ascii=False, indent=2)
                elif filename.endswith('.csv'):
                    import csv
                    with open(filename, 'w', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f)
                        writer.writerow(["STT", "Email", "Mật khẩu", "Trạng thái", "Lỗi"])
                        for result in self.results:
                            writer.writerow([
                                result.get("index", ""),
                                result.get("email", ""),
                                result.get("password", ""),
                                "Thành công" if result.get("status") == "success" else "Thất bại",
                                result.get("error", "")
                            ])
                else:
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write("*** DANH SÁCH TÀI KHOẢN ***\n\n")
                        for result in self.results:
                            if result["status"] == "success":
                                f.write(f"{result['email']} | {result['password']}\n")
                            else:
                                f.write(f"{result['email']} | THẤT BẠI: {result.get('error', '')}\n")
                
                QMessageBox.information(self, "Thành công", f"Đã xuất danh sách ra: {filename}")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xuất file: {str(e)}")
    
    def save_session_to_file(self):
        """Save session to file."""
        try:
            session_data = {
                "results": self.results
            }
            with open(self.session_file, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Error saving session: {e}")
    
    def load_session_from_file(self):
        """Load session from file."""
        try:
            import os
            if os.path.exists(self.session_file):
                with open(self.session_file, 'r', encoding='utf-8') as f:
                    session_data = json.load(f)
                if "results" in session_data:
                    self.results = session_data["results"]
                    # Refresh check tab if it exists
                    if hasattr(self, 'accounts_table'):
                        QTimer.singleShot(100, self.load_accounts_to_table)
        except Exception as e:
            print(f"Error loading session: {e}")
    
    def on_add_proxy(self):
        """Add a proxy to the list."""
        proxy_text = self.proxy_input.text().strip()
        if not proxy_text:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng nhập proxy!")
            return
        
        # Validate proxy format (basic)
        if ":" not in proxy_text:
            QMessageBox.warning(self, "Lỗi", "Định dạng proxy không hợp lệ! (Ví dụ: host:port)")
            return
        
        # Add to worker manager
        self.worker_manager.add_proxy(proxy_text)
        
        # Update UI
        self.update_proxy_list()
        self.proxy_input.clear()
        QMessageBox.information(self, "Thành công", f"Đã thêm proxy: {proxy_text}")
    
    def on_test_proxy(self):
        """Test the proxy."""
        proxy_text = self.proxy_input.text().strip()
        if not proxy_text:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng nhập proxy để test!")
            return
        
        # Test proxy
        from core.proxy_handler import ProxyHandler
        test_handler = ProxyHandler()
        test_handler.add_proxy(proxy_text)
        result = test_handler.test_proxy(proxy_text)
        
        if result["success"]:
            QMessageBox.information(
                self, "Kết quả Test",
                f"Proxy hoạt động tốt!\nLatency: {result['latency']:.0f}ms"
            )
        else:
            QMessageBox.warning(
                self, "Kết quả Test",
                f"Proxy không hoạt động!\nLỗi: {result['error']}"
            )
    
    def on_remove_proxy(self):
        """Remove selected proxies."""
        selected_items = self.proxy_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng chọn proxy để xóa!")
            return
        
        reply = QMessageBox.question(
            self, "Xác nhận",
            f"Xóa {len(selected_items)} proxy đã chọn?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            for item in selected_items:
                proxy_text = item.text().split(" (Lỗi)")[0]  # Remove error suffix if present
                # Remove from worker manager
                if proxy_text in self.worker_manager.proxy_handler.proxy_list:
                    self.worker_manager.proxy_handler.proxy_list.remove(proxy_text)
                if proxy_text in self.worker_manager.proxy_handler.failed_proxies:
                    self.worker_manager.proxy_handler.failed_proxies.remove(proxy_text)
            
            self.update_proxy_list()
            QMessageBox.information(self, "Thành công", f"Đã xóa {len(selected_items)} proxy")
    
    def on_clear_all_proxies(self):
        """Clear all proxies."""
        if not self.worker_manager.proxy_handler.proxy_list:
            QMessageBox.information(self, "Thông báo", "Danh sách proxy đã trống!")
            return
        
        reply = QMessageBox.question(
            self, "Xác nhận",
            "Xóa tất cả proxy?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.worker_manager.proxy_handler.proxy_list.clear()
            self.worker_manager.proxy_handler.failed_proxies.clear()
            self.update_proxy_list()
            QMessageBox.information(self, "Thành công", "Đã xóa tất cả proxy")
    
    def on_import_proxies(self):
        """Import proxies from file."""
        filename, _ = QFileDialog.getOpenFileName(
            self, "Import Proxy", "", "Text Files (*.txt);;All Files (*.*)"
        )
        
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                imported = 0
                for line in lines:
                    proxy = line.strip()
                    if proxy and ":" in proxy:
                        self.worker_manager.add_proxy(proxy)
                        imported += 1
                
                self.update_proxy_list()
                QMessageBox.information(self, "Thành công", f"Đã import {imported} proxy từ file")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể import file: {str(e)}")
    
    def on_export_proxies(self):
        """Export proxies to file."""
        if not self.worker_manager.proxy_handler.proxy_list:
            QMessageBox.warning(self, "Cảnh báo", "Không có proxy để xuất!")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Export Proxy", "", "Text Files (*.txt);;All Files (*.*)"
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    for proxy in self.worker_manager.proxy_handler.proxy_list:
                        f.write(f"{proxy}\n")
                
                QMessageBox.information(self, "Thành công", f"Đã xuất {len(self.worker_manager.proxy_handler.proxy_list)} proxy ra file")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xuất file: {str(e)}")
    
    def parse_proxy_from_text(self, proxy_text: str) -> Dict:
        """Parse proxy from format IP;Port;User;Pass or IP:Port:User:Pass."""
        proxy_text = proxy_text.strip()
        if not proxy_text:
            return None
        
        # Try format IP;Port;User;Pass
        if ";" in proxy_text:
            parts = proxy_text.split(";")
            if len(parts) >= 2:
                ip = parts[0].strip()
                port = parts[1].strip()
                user = parts[2].strip() if len(parts) > 2 else ""
                password = parts[3].strip() if len(parts) > 3 else ""
                
                if user and password:
                    return {
                        "ip": ip,
                        "port": port,
                        "user": user,
                        "password": password,
                        "format": f"{user}:{password}@{ip}:{port}",
                        "original": proxy_text
                    }
                else:
                    return {
                        "ip": ip,
                        "port": port,
                        "user": "",
                        "password": "",
                        "format": f"{ip}:{port}",
                        "original": proxy_text
                    }
        
        # Try format IP:Port:User:Pass
        if ":" in proxy_text:
            parts = proxy_text.split(":")
            if len(parts) >= 2:
                ip = parts[0].strip()
                port = parts[1].strip()
                user = parts[2].strip() if len(parts) > 2 else ""
                password = parts[3].strip() if len(parts) > 3 else ""
                
                if user and password:
                    return {
                        "ip": ip,
                        "port": port,
                        "user": user,
                        "password": password,
                        "format": f"{user}:{password}@{ip}:{port}",
                        "original": proxy_text
                    }
                else:
                    return {
                        "ip": ip,
                        "port": port,
                        "user": "",
                        "password": "",
                        "format": f"{ip}:{port}",
                        "original": proxy_text
                    }
        
        return None
    
    def load_proxies_from_text(self):
        """Load proxies from text area to worker manager."""
        if not hasattr(self, 'proxy_text_area'):
            return
        
        text = self.proxy_text_area.toPlainText()
        lines = text.strip().split('\n')
        
        self.worker_manager.proxy_handler.proxy_list.clear()
        self.worker_manager.proxy_handler.failed_proxies.clear()
        
        for line in lines:
            proxy_data = self.parse_proxy_from_text(line)
            if proxy_data:
                self.worker_manager.add_proxy(proxy_data["format"])
    
    def load_proxies_to_text(self):
        """Load proxies from worker manager to text area."""
        if not hasattr(self, 'proxy_text_area'):
            return
        
        lines = []
        for proxy in self.worker_manager.proxy_handler.proxy_list:
            # Try to parse back to IP;Port;User;Pass format
            if "@" in proxy:
                # Format: user:pass@ip:port
                auth, host = proxy.split("@", 1)
                user, password = auth.split(":", 1)
                ip, port = host.split(":", 1)
                lines.append(f"{ip};{port};{user};{password}")
            else:
                # Format: ip:port
                ip, port = proxy.split(":", 1)
                lines.append(f"{ip};{port};;")
        
        self.proxy_text_area.setPlainText("\n".join(lines))
    
    def on_check_live_proxies(self):
        """Check live proxies."""
        if not hasattr(self, 'proxy_text_area'):
            return
        
        # Load proxies from text area
        self.load_proxies_from_text()
        
        if not self.worker_manager.proxy_handler.proxy_list:
            QMessageBox.warning(self, "Cảnh báo", "Không có proxy để check!")
            return
        
        self.proxy_status_label.setText("Đang check proxy...")
        self.check_live_button.setEnabled(False)
        
        # Check proxies in background
        QTimer.singleShot(0, self._check_proxies_worker)
    
    def _check_proxies_worker(self):
        """Worker to check proxies."""
        live_proxies = []
        dead_proxies = []
        
        proxy_type = "HTTP" if self.http_radio.isChecked() else "SOCKS5"
        
        total = len(self.worker_manager.proxy_handler.proxy_list)
        for idx, proxy in enumerate(self.worker_manager.proxy_handler.proxy_list):
            result = self.worker_manager.proxy_handler.test_proxy(proxy)
            
            if result.get("success", False):
                live_proxies.append(proxy)
            else:
                dead_proxies.append(proxy)
            
            # Update status
            self.proxy_status_label.setText(
                f"Đang check: {idx + 1}/{total} | Live: {len(live_proxies)} | Dead: {len(dead_proxies)}"
            )
            QApplication.processEvents()
        
        # Update worker manager with live proxies only
        self.worker_manager.proxy_handler.proxy_list = live_proxies
        self.worker_manager.proxy_handler.failed_proxies = set(dead_proxies)
        self.live_proxies = live_proxies
        
        # Update text area
        self.load_proxies_to_text()
        
        self.proxy_status_label.setText(
            f"Sẵn sàng | Live: {len(live_proxies)}/{total} | Dead: {len(dead_proxies)}"
        )
        self.check_live_button.setEnabled(True)
        
        QMessageBox.information(
            self, "Hoàn thành",
            f"Check proxy hoàn thành!\nLive: {len(live_proxies)}\nDead: {len(dead_proxies)}"
        )
    
    def on_filter_export_live(self):
        """Filter and export live proxies."""
        if not self.live_proxies:
            QMessageBox.warning(self, "Cảnh báo", "Chưa có proxy live! Vui lòng check proxy trước.")
            return
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Xuất Proxy Live", "", "Text Files (*.txt);;All Files (*.*)"
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    for proxy in self.live_proxies:
                        proxy_data = self.parse_proxy_from_text(proxy)
                        if proxy_data:
                            f.write(f"{proxy_data['ip']};{proxy_data['port']};{proxy_data.get('user', '')};{proxy_data.get('password', '')}\n")
                
                QMessageBox.information(self, "Thành công", f"Đã xuất {len(self.live_proxies)} proxy live ra file")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xuất file: {str(e)}")
    
    def on_clear_blank_proxies(self):
        """Clear blank/empty lines from proxy text area."""
        if not hasattr(self, 'proxy_text_area'):
            return
        
        text = self.proxy_text_area.toPlainText()
        lines = text.split('\n')
        
        # Filter out blank lines
        non_blank_lines = [line.strip() for line in lines if line.strip()]
        
        self.proxy_text_area.setPlainText("\n".join(non_blank_lines))
        self.load_proxies_from_text()
        
        QMessageBox.information(self, "Thành công", f"Đã xóa {len(lines) - len(non_blank_lines)} dòng trống")
    
    def save_proxies_to_file(self):
        """Save proxies to file."""
        try:
            if hasattr(self, 'proxy_text_area'):
                text = self.proxy_text_area.toPlainText()
                with open(self.proxy_file, 'w', encoding='utf-8') as f:
                    f.write(text)
        except Exception as e:
            print(f"Error saving proxies: {e}")
    
    def load_proxies_from_file(self):
        """Load proxies from file."""
        try:
            import os
            if os.path.exists(self.proxy_file):
                with open(self.proxy_file, 'r', encoding='utf-8') as f:
                    text = f.read()
                if hasattr(self, 'proxy_text_area'):
                    self.proxy_text_area.setPlainText(text)
                    self.load_proxies_from_text()
        except Exception as e:
            print(f"Error loading proxies: {e}")
    
    def update_proxy_list(self):
        """Update the proxy list widget (legacy - for old UI)."""
        if not hasattr(self, 'proxy_list'):
            return
        
        self.proxy_list.clear()
        
        for proxy in self.worker_manager.proxy_handler.proxy_list:
            item = QListWidgetItem(proxy)
            if proxy in self.worker_manager.proxy_handler.failed_proxies:
                item.setForeground(QColor(200, 0, 0))
                item.setText(f"{proxy} (Lỗi)")
            self.proxy_list.addItem(item)
        
        count = len(self.worker_manager.proxy_handler.proxy_list)
        if hasattr(self, 'proxy_count_label'):
            self.proxy_count_label.setText(f"Tổng: {count} proxy")
    
    def apply_styles(self):
        """Apply custom styles."""
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QLineEdit, QComboBox, QSpinBox {
                padding: 5px;
                border: 1px solid #cccccc;
                border-radius: 3px;
            }
            QPushButton {
                min-height: 35px;
                border-radius: 4px;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QTabWidget::pane {
                border: 1px solid #cccccc;
            }
            QTabBar::tab {
                padding: 8px 20px;
                background-color: #f0f0f0;
            }
            QTabBar::tab:selected {
                background-color: #4CAF50;
                color: white;
            }
        """)
    
    def closeEvent(self, event):
        """Handle window close."""
        if self.is_running:
            reply = QMessageBox.question(
                self, "Xác nhận thoát",
                "Đang tạo tài khoản. Dừng và thoát?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                self.worker_manager.stop_all()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
