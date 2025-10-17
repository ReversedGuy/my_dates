import sys
import sqlite3
from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QFont, QColor, QPainter

class EventItemWidget(QWidget):
    def __init__(self, event_data, delete_callback, edit_callback):
        super().__init__()
        self.event_data = event_data
        
        layout = QHBoxLayout()
        layout.setContentsMargins(10, 5, 5, 5)
        layout.setSpacing(8)
        
        # Color coding for event types
        color = "#ff6ba8" if event_data['type'] == "Birthday" else "#4dffb8" if event_data['type'] == "Event" else "#ffd166"
        label = QLabel(f"[{event_data['type']}] {event_data['title']}")
        label.setStyleSheet(f"color: {color}; font-size: 14px;")
        layout.addWidget(label)
        
        layout.addStretch()
        
        # Delete button
        delete_btn = QPushButton("🗑️")
        delete_btn.setFixedSize(30, 25)
        delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #ff4d8d;
                color: #ffffff;
                border: none;
                border-radius: 3px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #ff6ba8;
            }
        """)
        delete_btn.clicked.connect(lambda: delete_callback(event_data['id']))
        layout.addWidget(delete_btn)
        
        self.setLayout(layout)

class EventIndicator(QWidget):
    def __init__(self, events):
        super().__init__()
        self.events = events
        self.setFixedSize(60, 15)
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        x = 0
        for event_type in self.events:
            if event_type == "Birthday":
                painter.setBrush(QColor("#ff6ba8"))
            elif event_type == "Event":
                painter.setBrush(QColor("#4dffb8"))
            else:  # Reminder
                painter.setBrush(QColor("#ffd166"))
            
            painter.drawEllipse(x, 3, 6, 6)
            x += 10

class EventDialog(QDialog):
    def __init__(self, parent=None, selected_date=None, event_data=None):
        super().__init__(parent)
        self.selected_date, self.event_data = selected_date, event_data
        
        self.setWindowTitle("Edit Event" if event_data else "Add Event")
        self.setFixedSize(350, 200)
        self.setStyleSheet("""
            QDialog{background:#1a011c;color:#fff;border:2px solid #ff4d8d;border-radius:10px}
            QLabel{color:#fff;font-size:14px;padding:5px}
            QLineEdit,QComboBox{background:#2d052f;color:#fff;border:1px solid #ff4d8d;border-radius:5px;padding:8px}
            QPushButton{background:#ff4d8d;color:#fff;border:none;border-radius:5px;padding:10px;font-weight:bold}
            QPushButton:hover{background:#ff6ba8}
        """)
        
        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"Date: {selected_date.toString('MMMM d, yyyy')}"))
        
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Type:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Birthday", "Event", "Reminder"])
        type_layout.addWidget(self.type_combo)
        layout.addLayout(type_layout)
        
        layout.addWidget(QLabel("Title:"))
        self.title_input = QLineEdit()
        layout.addWidget(self.title_input)
        
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_event)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)
        
        if event_data:
            self.type_combo.setCurrentText(event_data['type'])
            self.title_input.setText(event_data['title'])
        
        self.setLayout(layout)
    
    def save_event(self):
        if not self.title_input.text().strip():
            QMessageBox.warning(self, "Error", "Please enter a title")
            return
        
        event_data = {
            'date': self.selected_date.toString('yyyy-MM-dd'),
            'type': self.type_combo.currentText(),
            'title': self.title_input.text().strip()
        }
        self.parent().save_event_to_db(event_data, self.event_data['id'] if self.event_data else None)
        self.accept()

class CalendarApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_date = self.selected_date = QDate.currentDate()
        
        self.conn = sqlite3.connect('calendar_events.db')
        self.cursor = self.conn.cursor()
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                type TEXT NOT NULL,
                title TEXT NOT NULL
            )
        ''')
        self.conn.commit()
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Modern Calendar")
        self.setFixedSize(850, 700)
        self.setStyleSheet("""
            QMainWindow,QWidget{background:#1a011c;color:#fff}
            QPushButton{background:#2d052f;color:#fff;border:none;border-radius:5px;padding:8px}
            QPushButton:hover{background:#3a063c}
            QLabel{color:#fff;font-size:14px}
            QListWidget{background:#2d052f;color:#fff;border:1px solid #ff4d8d;border-radius:5px;font-size:12px}
        """)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # Header
        header_layout = QHBoxLayout()
        for text, slot in [("◀", self.previous_month), ("▶", self.next_month)]:
            btn = QPushButton(text)
            btn.setFixedSize(40, 40)
            btn.clicked.connect(slot)
            header_layout.addWidget(btn)
        
        self.month_year_btn = QPushButton()
        self.month_year_btn.setStyleSheet("background:#ff4d8d;font-size:18px;font-weight:bold;border-radius:8px")
        self.month_year_btn.clicked.connect(self.show_date_picker)
        header_layout.addWidget(self.month_year_btn)
        
        header_layout.addStretch()
        
        today_btn = QPushButton("Today")
        today_btn.clicked.connect(self.go_to_today)
        header_layout.addWidget(today_btn)
        main_layout.addLayout(header_layout)
        
        # Body
        body_layout = QHBoxLayout()
        
        # Calendar
        calendar_widget = QWidget()
        calendar_layout = QVBoxLayout(calendar_widget)
        
        week_layout = QGridLayout()
        week_layout.setSpacing(12)
        for i, day in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]):
            label = QLabel(day)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("color:#ff4d8d;font-weight:bold;padding:10px")
            week_layout.addWidget(label, 0, i)
        calendar_layout.addLayout(week_layout)
        
        self.days_grid = QGridLayout()
        self.days_grid.setSpacing(15)
        calendar_layout.addLayout(self.days_grid)
        body_layout.addWidget(calendar_widget, 2)
        
        # Events
        events_widget = QWidget()
        events_widget.setFixedWidth(250)
        events_layout = QVBoxLayout(events_widget)
        
        events_title = QLabel("Events")
        events_title.setStyleSheet("color:#ff4d8d;font-size:18px;font-weight:bold")
        events_title.setAlignment(Qt.AlignCenter)
        events_layout.addWidget(events_title)
        
        self.events_list = QListWidget()
        events_layout.addWidget(self.events_list)
        
        add_event_btn = QPushButton("Add Event")
        add_event_btn.setStyleSheet("background:#ff4d8d;font-weight:bold")
        add_event_btn.clicked.connect(self.add_event)
        events_layout.addWidget(add_event_btn)
        
        body_layout.addWidget(events_widget)
        main_layout.addLayout(body_layout)
        self.update_calendar()
    
    def get_events_for_date(self, date):
        date_str = date.toString('yyyy-MM-dd')
        self.cursor.execute("SELECT type FROM events WHERE date = ?", (date_str,))
        return [row[0] for row in self.cursor.fetchall()]
    
    def update_calendar(self):
        self.month_year_btn.setText(self.current_date.toString("MMMM yyyy"))
        
        for i in reversed(range(self.days_grid.count())):
            self.days_grid.itemAt(i).widget().deleteLater()
        
        first_day = QDate(self.current_date.year(), self.current_date.month(), 1)
        start_col, row, col = first_day.dayOfWeek() - 1, 0, first_day.dayOfWeek() - 1
        today = QDate.currentDate()
        
        for day in range(1, self.current_date.daysInMonth() + 1):
            date_obj = QDate(self.current_date.year(), self.current_date.month(), day)
            events = self.get_events_for_date(date_obj)
            
            # Create container for date button and indicator
            container = QWidget()
            container_layout = QVBoxLayout(container)
            container_layout.setContentsMargins(0, 0, 0, 0)
            container_layout.setSpacing(0)
            
            # Date button (fixed size, stays in place)
            btn = QPushButton(str(day))
            btn.setFixedSize(65, 65)
            btn.clicked.connect(lambda checked, d=day: self.day_clicked(d))
            
            if date_obj == today:
                btn.setStyleSheet("background:#ff4d8d;border-radius:8px;font-weight:bold")
            elif date_obj == self.selected_date:
                btn.setStyleSheet("background:#ff6ba8;border-radius:8px")
            else:
                btn.setStyleSheet("background:#2d052f;border-radius:8px")
            
            container_layout.addWidget(btn)
            
            # Add event indicators in the gap below the button
            if events:
                indicator = EventIndicator(events)
                container_layout.addWidget(indicator)
                container_layout.setAlignment(indicator, Qt.AlignCenter)
            else:
                # Add empty space to maintain consistent height
                spacer = QWidget()
                spacer.setFixedHeight(15)
                container_layout.addWidget(spacer)
            
            self.days_grid.addWidget(container, row, col)
            col += 1
            if col > 6:
                col, row = 0, row + 1
        
        self.update_events_list()
    
    def day_clicked(self, day):
        self.selected_date = QDate(self.current_date.year(), self.current_date.month(), day)
        self.update_calendar()
    
    def previous_month(self):
        self.current_date = self.current_date.addMonths(-1)
        self.update_calendar()
    
    def next_month(self):
        self.current_date = self.current_date.addMonths(1)
        self.update_calendar()
    
    def go_to_today(self):
        self.current_date = self.selected_date = QDate.currentDate()
        self.update_calendar()
    
    def show_date_picker(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Select Date")
        dialog.setFixedSize(300, 150)
        dialog.setStyleSheet("background:#1a011c;color:#fff;border:2px solid #ff4d8d;border-radius:10px")
        
        layout = QVBoxLayout()
        for label_text, widget in [("Month:", QComboBox()), ("Year:", QSpinBox())]:
            h_layout = QHBoxLayout()
            h_layout.addWidget(QLabel(label_text))
            if isinstance(widget, QComboBox):
                widget.addItems(["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"])
                widget.setCurrentIndex(self.current_date.month() - 1)
            else:
                widget.setRange(1900, 2100)
                widget.setValue(self.current_date.year())
            h_layout.addWidget(widget)
            layout.addLayout(h_layout)
        
        button_layout = QHBoxLayout()
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(lambda: self.set_date(dialog.findChild(QSpinBox).value(), dialog.findChild(QComboBox).currentIndex() + 1, dialog))
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(dialog.reject)
        button_layout.addWidget(ok_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        dialog.exec()
    
    def set_date(self, year, month, dialog):
        self.current_date = self.selected_date = QDate(year, month, 1)
        self.update_calendar()
        dialog.accept()
    
    def add_event(self):
        EventDialog(self, self.selected_date).exec()
    
    def delete_event(self, event_id):
        if QMessageBox.question(self, "Delete Event", "Are you sure you want to delete this event?") == QMessageBox.Yes:
            self.cursor.execute("DELETE FROM events WHERE id = ?", (event_id,))
            self.conn.commit()
            self.update_calendar()
    
    def get_event_by_id(self, event_id):
        self.cursor.execute("SELECT * FROM events WHERE id = ?", (event_id,))
        if row := self.cursor.fetchone():
            return {'id': row[0], 'date': row[1], 'type': row[2], 'title': row[3]}
        return None
    
    def save_event_to_db(self, event_data, event_id=None):
        if event_id:
            self.cursor.execute('UPDATE events SET type=?, title=? WHERE id=?', (event_data['type'], event_data['title'], event_id))
        else:
            self.cursor.execute('INSERT INTO events (date, type, title) VALUES (?, ?, ?)', (event_data['date'], event_data['type'], event_data['title']))
        self.conn.commit()
        self.update_events_list()
    
    def update_events_list(self):
        self.events_list.clear()
        date_str = self.selected_date.toString('yyyy-MM-dd')
        self.cursor.execute("SELECT * FROM events WHERE date = ? ORDER BY type, title", (date_str,))
        
        for event in self.cursor.fetchall():
            event_data = {'id': event[0], 'date': event[1], 'type': event[2], 'title': event[3]}
            item_widget = EventItemWidget(event_data, self.delete_event, None)
            item = QListWidgetItem()
            item.setSizeHint(item_widget.sizeHint())
            self.events_list.addItem(item)
            self.events_list.setItemWidget(item, item_widget)
    
    def closeEvent(self, event):
        self.conn.close()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    window = CalendarApp()
    window.show()
    sys.exit(app.exec())
