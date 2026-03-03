import sys
from wsgiref.util import application_uri

from PyQt6.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QPushButton, QScrollArea, QFrame,
                             QLineEdit, QComboBox, QDateEdit, QTimeEdit, QSpinBox,
                             QDoubleSpinBox, QDialog, QDialogButtonBox, QFileDialog,
                             QMessageBox, QFormLayout)
from PyQt6.QtCore import Qt, QDate, QTime, QByteArray, QBuffer, QIODevice
from PyQt6.QtGui import QPixmap
from db_helper import DB_Helper
from io import BytesIO
from qt_material import list_themes, apply_stylesheet

class AddProductDialog(QDialog):
    def __init__(self, categories, parent=None):
        super().__init__(parent)
        print(list_themes())
        self.categories = categories
        self.setWindowTitle("Добавить товар")
        self.setModal(True)
        self.image_data = None

        layout = QFormLayout(self)

        self.name_edit = QLineEdit()
        layout.addRow("Название:", self.name_edit)

        self.price_edit = QDoubleSpinBox()
        self.price_edit.setRange(0, 1e9)
        self.price_edit.setDecimals(2)
        layout.addRow("Цена:", self.price_edit)

        self.category_combo = QComboBox()
        for cat in categories:
            self.category_combo.addItem(cat['name'], cat['id'])
        layout.addRow("Категория:", self.category_combo)

        self.image_btn = QPushButton("Выбрать изображение")
        self.image_btn.clicked.connect(self.select_image)
        layout.addRow("Изображение:", self.image_btn)

        self.image_label = QLabel("(не выбрано)")
        layout.addRow(self.image_label)

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addRow(self.buttons)

    def select_image(self):
        file_path, i = QFileDialog.getOpenFileName(self, "Выберите изображение", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if file_path:
            pixmap = QPixmap(file_path)
            if not pixmap.isNull():
                byte_array = QByteArray()
                buffer = QBuffer(byte_array)
                pixmap.save(buffer, "PNG")
                self.image_data = byte_array.data()
                self.image_label.setText(f"Выбрано: {file_path.split('/')[-1]}")
            else:
                QMessageBox.warning(self, "Ошибка", "Не удалось загрузить изображение")

    def get_data(self):
        return {
            'name': self.name_edit.text(),
            'price': self.price_edit.value(),
            'category_id': self.category_combo.currentData(),
            'image': self.image_data
        }


class WarehouseTab(QWidget):
    def __init__(self, db_helper):
        super().__init__()
        self.db = db_helper
        self.init_ui()
        self.load_products()

    def init_ui(self):
        layout = QVBoxLayout(self)
        self.add_btn = QPushButton("Добавить товар")
        self.add_btn.clicked.connect(self.add_product)
        layout.addWidget(self.add_btn)

        # Scroll area для товаров
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_area.setWidget(self.scroll_content)
        layout.addWidget(self.scroll_area)

    def load_products(self):
        while self.scroll_layout.count():
            child = self.scroll_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        products = self.db.get_products()
        if not products:
            label = QLabel("Склад пуст")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.scroll_layout.addWidget(label)
            return

        for prod in products:
            self.add_product_widget(prod)

    def add_product_widget(self, prod):
        frame = QFrame()
        frame.setFrameShape(QFrame.Shape.Box)
        frame.setLineWidth(1)
        layout = QHBoxLayout(frame)

        image_label = QLabel()
        if prod['image']:
            pixmap = QPixmap()
            pixmap.loadFromData(prod['image'])
            pixmap = pixmap.scaled(80, 80, Qt.AspectRatioMode.KeepAspectRatio)
            image_label.setPixmap(pixmap)
        else:
            image_label.setText("Нет фото")
            image_label.setFixedSize(80, 80)
            image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            image_label.setStyleSheet("border: 1px solid gray;")
        layout.addWidget(image_label)

        info_layout = QVBoxLayout()
        name_label = QLabel(f"<b>{prod['name']}</b>")
        price_label = QLabel(f"Цена: {prod['price']} руб.")
        cat_name = self.get_category_name(prod['category_id'])
        cat_label = QLabel(f"Категория: {cat_name}")
        info_layout.addWidget(name_label)
        info_layout.addWidget(price_label)
        info_layout.addWidget(cat_label)
        layout.addLayout(info_layout)

        layout.addStretch()

        delete_btn = QPushButton("Удалить")
        delete_btn.clicked.connect(lambda checked, pid=prod['id']: self.delete_product(pid))
        layout.addWidget(delete_btn)

        self.scroll_layout.addWidget(frame)

    def get_category_name(self, cat_id):
        categories = self.db.get_categories()
        for cat in categories:
            if cat['id'] == cat_id:
                return cat['name']
        return "Не указана"

    def add_product(self):
        categories = self.db.get_categories()
        if not categories:
            QMessageBox.warning(self, "Ошибка", "Нет доступных категорий")
            return
        dialog = AddProductDialog(categories, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            if not data['name']:
                QMessageBox.warning(self, "Ошибка", "Введите название товара")
                return
            success = self.db.add_product(data['name'], data['price'], data['category_id'], data['image'])
            if success:
                QMessageBox.information(self, "Успех", "Товар добавлен")
                self.load_products()
            else:
                QMessageBox.critical(self, "Ошибка", "Не удалось добавить товар")

    def delete_product(self, product_id):
        reply = QMessageBox.question(self, "Подтверждение", "Удалить товар?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            if self.db.delete_product(product_id):
                self.load_products()
            else:
                QMessageBox.critical(self, "Ошибка", "Не удалось удалить товар")


class CalculationTab(QWidget):
    def __init__(self, db_helper):
        super().__init__()
        self.db = db_helper
        self.init_ui()
        self.load_combos()

    def init_ui(self):
        layout = QVBoxLayout(self)

        form_layout = QFormLayout()

        self.category_combo = QComboBox()
        form_layout.addRow("Тип груза:", self.category_combo)

        self.from_city_combo = QComboBox()
        form_layout.addRow("Откуда:", self.from_city_combo)

        self.to_city_combo = QComboBox()
        form_layout.addRow("Куда:", self.to_city_combo)

        self.weight_edit = QDoubleSpinBox()
        self.weight_edit.setRange(0.01, 1e6)
        self.weight_edit.setSuffix(" кг")
        form_layout.addRow("Вес груза:", self.weight_edit)

        self.volume_edit = QDoubleSpinBox()
        self.volume_edit.setRange(0.01, 1e6)
        self.volume_edit.setSuffix(" м³")
        form_layout.addRow("Объем груза:", self.volume_edit)

        self.distance_edit = QSpinBox()
        self.distance_edit.setRange(1, 10000)
        self.distance_edit.setSuffix(" км")
        form_layout.addRow("Расстояние доставки:", self.distance_edit)

        self.insurance_rate_edit = QDoubleSpinBox()
        self.insurance_rate_edit.setRange(0, 1e6)
        self.insurance_rate_edit.setSuffix(" руб/кг")
        form_layout.addRow("Страховка (руб/кг):", self.insurance_rate_edit)

        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        form_layout.addRow("Дата отправления:", self.date_edit)

        self.time_edit = QTimeEdit()
        self.time_edit.setTime(QTime.currentTime())
        form_layout.addRow("Время отправления:", self.time_edit)

        layout.addLayout(form_layout)

        self.calc_btn = QPushButton("Рассчитать")
        self.calc_btn.clicked.connect(self.calculate)
        layout.addWidget(self.calc_btn)

        result_group = QFrame()
        result_group.setFrameShape(QFrame.Shape.Box)
        result_layout = QVBoxLayout(result_group)

        self.delivery_result = QLabel("Доставка: -- руб.")
        self.insurance_result = QLabel("Страховая: -- руб.")
        self.optional_result = QLabel("Необязательно: -- руб.")
        self.total_result = QLabel("ИТОГО: -- руб.")

        result_layout.addWidget(self.delivery_result)
        result_layout.addWidget(self.insurance_result)
        result_layout.addWidget(self.optional_result)
        result_layout.addWidget(self.total_result)

        layout.addWidget(result_group)

        self.save_btn = QPushButton("Сохранить расчёт")
        self.save_btn.clicked.connect(self.save_calculation)
        self.save_btn.setEnabled(False)
        layout.addWidget(self.save_btn)

        layout.addStretch()

        self.last_delivery = 0
        self.last_insurance = 0
        self.last_optional = 3000
        self.last_total = 0

    def load_combos(self):
        categories = self.db.get_categories()
        for cat in categories:
            self.category_combo.addItem(cat['name'], cat['id'])

        cities = self.db.get_cities()
        for city in cities:
            self.from_city_combo.addItem(city['name'], city['id'])
            self.to_city_combo.addItem(city['name'], city['id'])

    def calculate(self):
        distance = self.distance_edit.value()
        weight = self.weight_edit.value()
        rate = self.insurance_rate_edit.value()

        delivery_cost = distance * 50
        insurance_cost = rate * weight
        optional_cost = 3000
        total = delivery_cost + insurance_cost + optional_cost

        self.delivery_result.setText(f"Доставка (50 руб/км): {delivery_cost:,.2f} руб.")
        self.insurance_result.setText(f"Страховая ({rate} руб/кг): {insurance_cost:,.2f} руб.")
        self.optional_result.setText(f"Необязательно: {optional_cost:,.2f} руб.")
        self.total_result.setText(f"ИТОГО: {total:,.2f} руб.")

        self.last_delivery = delivery_cost
        self.last_insurance = insurance_cost
        self.last_optional = optional_cost
        self.last_total = total
        self.save_btn.setEnabled(True)

    def save_calculation(self):
        try:
            category_id = self.category_combo.currentData()
            from_city_id = self.from_city_combo.currentData()
            to_city_id = self.to_city_combo.currentData()
            weight = self.weight_edit.value()
            volume = self.volume_edit.value()
            distance = self.distance_edit.value()
            insurance_rate = self.insurance_rate_edit.value()
            date = self.date_edit.date().toString("yyyy-MM-dd")
            time = self.time_edit.time().toString("hh:mm:ss")

            success = self.db.add_calculation(
                category_id, from_city_id, to_city_id,
                weight, volume, distance, insurance_rate,
                date, time,
                self.last_delivery, self.last_insurance, self.last_optional, self.last_total
            )
            if success:
                QMessageBox.information(self, "Успех", "Расчёт сохранён в базе данных")
                self.save_btn.setEnabled(False)
            else:
                QMessageBox.critical(self, "Ошибка", "Не удалось сохранить расчёт")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка сохранения: {e}")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = DB_Helper()
        self.setWindowTitle("Склад и расчёт доставки")
        self.setGeometry(100, 100, 800, 600)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        self.warehouse_tab = WarehouseTab(self.db)
        self.tabs.addTab(self.warehouse_tab, "Склад")

        self.calc_tab = CalculationTab(self.db)
        self.tabs.addTab(self.calc_tab, "Расчёт доставки")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    apply_stylesheet(app, "light_lightgreen_500.xml")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())