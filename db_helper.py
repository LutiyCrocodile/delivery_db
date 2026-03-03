import pymysql.cursors
from dotenv import load_dotenv
import pymysql as pms
import os

load_dotenv()

class DB_Helper:
    def __init__(self):
        self.DB_HOST = os.environ.get("HOST")
        self.DB_USER = os.environ.get("USER")
        self.DB_PASSWORD = os.environ.get("PASSWORD")
        self.DB_NAME = os.environ.get("NAME")
        self.connection = None

    def connect(self):
        """Устанавливает соединение с БД и возвращает его."""
        self.connection = pms.connect(
            host=self.DB_HOST,
            user=self.DB_USER,
            password=self.DB_PASSWORD,
            database=self.DB_NAME,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True
        )
        return self.connection

    def query(self, query, params=None):
        """Выполняет SELECT-запрос и возвращает результат."""
        try:
            conn = self.connect()
            with conn.cursor() as curs:
                curs.execute(query, params)
                res = curs.fetchall()
                return res
        except Exception as e:
            print(f"Ошибка запроса: {e}")
            return None
        finally:
            if self.connection:
                self.connection.close()

    def execute(self, query, params=None):
        """Выполняет INSERT/UPDATE/DELETE запрос (возвращает True/False)."""
        try:
            conn = self.connect()
            with conn.cursor() as curs:
                curs.execute(query, params)
                conn.commit()
                return True
        except Exception as e:
            print(f"Ошибка выполнения: {e}")
            return False
        finally:
            if self.connection:
                self.connection.close()

    # ----- Специализированные методы -----
    def get_categories(self):
        """Возвращает список всех категорий."""
        return self.query("SELECT id, name FROM category")

    def get_cities(self):
        """Возвращает список всех городов."""
        return self.query("SELECT id, name FROM city")

    def get_products(self):
        """Возвращает все товары со склада (включая BLOB изображения)."""
        return self.query("SELECT id, name, price, category_id, image FROM product")

    def add_product(self, name, price, category_id, image_data):
        """Добавляет новый товар."""
        sql = "INSERT INTO product (name, price, category_id, image) VALUES (%s, %s, %s, %s)"
        return self.execute(sql, (name, price, category_id, image_data))

    def delete_product(self, product_id):
        """Удаляет товар по id."""
        sql = "DELETE FROM product WHERE id = %s"
        return self.execute(sql, (product_id,))

    def add_calculation(self, category_id, from_city_id, to_city_id, weight, volume, distance,
                        insurance_rate, departure_date, departure_time,
                        delivery_cost, insurance_cost, optional_cost, total_cost):
        """Сохраняет результат расчёта доставки."""
        sql = """INSERT INTO calculation 
                 (category_id, from_city_id, to_city_id, weight, volume, distance, 
                  insurance_rate, departure_date, departure_time,
                  delivery_cost, insurance_cost, optional_cost, total_cost)
                 VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""
        return self.execute(sql, (category_id, from_city_id, to_city_id, weight, volume, distance,
                                   insurance_rate, departure_date, departure_time,
                                   delivery_cost, insurance_cost, optional_cost, total_cost))