from werkzeug.security import generate_password_hash
from database import get_direct_db, init_db
from datetime import datetime, timedelta


def reset_tables(conn):
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = OFF;")
    tables = ['reviews', 'bookings', 'clients', 'cars', 'car_classes', 'users']
    for table in tables:
        cursor.execute(f"DROP TABLE IF EXISTS {table};")
    cursor.execute("PRAGMA foreign_keys = ON;")
    conn.commit()


def seed_database():
    conn = get_direct_db()
    reset_tables(conn)
    init_db()
    cursor = conn.cursor()

    users_data = [
        ('admin', generate_password_hash('admin123'), 'Ліненко Артем', 'admin'),
        ('manager', generate_password_hash('manager123'), 'Микола ЧЕРНИШ', 'manager')
    ]
    cursor.executemany(
        "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
        users_data
    )

    classes_data = [
        ('Позашляховик', 'suv', 'Кросовери та позашляховики для міста і бездоріжжя'),
        ('Пікап', 'pickup', 'Надійні повнопривідні пікапи для роботи та виїздів'),
        ('Мінівен', 'minivan', 'Просторі мінівени для команди та подорожей'),
        ('Комерційний', 'commercial', 'Фургони та комерційний транспорт для бізнесу'),
        ('Преміум', 'premium', 'Представницькі позашляховики преміум-класу'),
        ('Середній', 'medium', 'Надійні седани для щоденних ділових поїздок'),
    ]
    cursor.executemany(
        "INSERT INTO car_classes (name, slug, description) VALUES (?, ?, ?)",
        classes_data
    )

    # 1=Позашляховик, 2=Пікап, 3=Мінівен, 4=Комерційний, 5=Преміум, 6=Середній
    cars_data = [
        (1, 'Volkswagen', 'Tiguan 2026', 2026, 'AE 1001 KA', 'Автомат', 'Бензин', 5, 8000,
         1500.0, 1000.0, 'available', '/static/images/cars/vw_tiguan.jpg',
         'Volkswagen Tiguan 2026 або подібний позашляховик. Повний привід, клімат-контроль, КАСКО.'),
        (1, 'Suzuki', 'Vitara', 2024, 'AE 1002 KA', 'Автомат', 'Бензин', 5, 19500,
         800.0, 600.0, 'available', '/static/images/cars/suzuki_vitara.jpg',
         'Suzuki Vitara або подібний компактний позашляховик для міста.'),
        (1, 'Ford', 'Kuga', 2024, 'AE 1003 KA', 'Автомат', 'Гібрид', 5, 15200,
         1400.0, 900.0, 'available', '/static/images/cars/ford_kuga.jpg',
         'Ford Kuga або подібний гібридний кросовер.'),
        (1, 'Hyundai', 'Tucson', 2024, 'AE 1004 KA', 'Автомат', 'Бензин', 5, 22400,
         1200.0, 800.0, 'available', '/static/images/cars/hyundai_tucson.jpg',
         'Hyundai Tucson або подібний міський кросовер.'),
        (1, 'Volkswagen', 'T-Roc', 2024, 'AE 1005 KA', 'Автомат', 'Бензин', 5, 18900,
         1200.0, 800.0, 'available', '/static/images/cars/vw_troc.jpg',
         'Volkswagen T-Roc або подібний компактний кросовер.'),
        (1, 'Renault', 'Duster', 2023, 'AE 1006 KA', 'Механіка', 'Дизель', 5, 31000,
         900.0, 600.0, 'available', '/static/images/cars/renault_duster.jpg',
         'Renault Duster або подібний практичний позашляховик.'),
        (1, 'Skoda', 'Kodiaq', 2024, 'AE 1007 KA', 'Автомат', 'Дизель', 7, 14000,
         1700.0, 1200.0, 'available', '/static/images/cars/skoda_kodiaq.jpg',
         'Skoda Kodiaq або подібний просторий позашляховик.'),
        (2, 'Ford', 'Ranger', 2024, 'AE 2001 KA', 'Автомат', 'Дизель', 5, 16500,
         1700.0, 1200.0, 'available', '/static/images/cars/ford_ranger.jpg',
         'Ford Ranger або подібний повнопривідний пікап.'),
        (2, 'Peugeot', 'Landtrek', 2024, 'AE 2002 KA', 'Механіка', 'Дизель', 5, 21000,
         1700.0, 1200.0, 'available', '/static/images/cars/peugeot_landtrek.jpg',
         'Peugeot Landtrek або подібний рамний пікап.'),
        (3, 'Peugeot', 'Rifter', 2024, 'AE 3001 KA', 'Автомат', 'Дизель', 7, 18000,
         1300.0, 900.0, 'available', '/static/images/cars/peugeot_rifter.jpg',
         'Peugeot Rifter або подібний практичний мінівен.'),
        (3, 'Hyundai', 'Staria', 2024, 'AE 3002 KA', 'Автомат', 'Дизель', 9, 12500,
         1700.0, 1200.0, 'available', '/static/images/cars/hyundai_staria.jpg',
         'Hyundai Staria або подібний пасажирський мінівен.'),
        (3, 'Fiat', 'Scudo Ulysse', 2024, 'AE 3003 KA', 'Автомат', 'Дизель', 8, 17400,
         1700.0, 1200.0, 'available', '/static/images/cars/fiat_scudo_ulysse.jpg',
         'Fiat Scudo Ulysse або подібний комфортний мінівен.'),
        (4, 'Peugeot', 'Expert', 2024, 'AE 4001 KA', 'Механіка', 'Дизель', 3, 24000,
         1700.0, 1200.0, 'available', '/static/images/cars/peugeot_expert.jpg',
         'Peugeot Expert або подібний комерційний фургон.'),
        (4, 'Volkswagen', 'Crafter', 2024, 'AE 4002 KA', 'Механіка', 'Дизель', 3, 29000,
         3000.0, 1800.0, 'available', '/static/images/cars/vw_crafter.jpg',
         'Volkswagen Crafter або подібний великий фургон.'),
        (4, 'Toyota', 'Proace City 2026', 2026, 'AE 4003 KA', 'Автомат', 'Дизель', 2, 5000,
         1500.0, 1000.0, 'available', '/static/images/cars/toyota_proace_city.jpg',
         'Toyota Proace City 2026 або подібний компактний фургон.'),
        (4, 'Renault', 'Trafic', 2024, 'AE 4004 KA', 'Механіка', 'Дизель', 3, 26500,
         1700.0, 1200.0, 'available', '/static/images/cars/renault_trafic.jpg',
         'Renault Trafic або подібний комерційний фургон.'),
        (1, 'Volkswagen', 'Tayron', 2025, 'AE 1008 KA', 'Автомат', 'Бензин', 7, 9000,
         1700.0, 1200.0, 'available', '/static/images/cars/vw_tayron.jpg',
         'Volkswagen Tayron або подібний сучасний позашляховик.'),
        (5, 'Toyota', 'Land Cruiser Prado', 2024, 'AE 5001 KA', 'Автомат', 'Дизель', 5, 11000,
         2500.0, 1800.0, 'available', '/static/images/cars/toyota_prado.jpg',
         'Toyota Land Cruiser Prado або подібний преміум-позашляховик.'),
        (6, 'Toyota', 'Corolla', 2024, 'AE 6001 KA', 'Автомат', 'Гібрид', 5, 19000,
         800.0, 600.0, 'available', '/static/images/cars/toyota_corolla.jpg',
         'Toyota Corolla або подібний седан середнього класу.'),
        (4, 'Nissan', 'NV1500', 2023, 'AE 4005 KA', 'Автомат', 'Бензин', 2, 33000,
         1700.0, 1200.0, 'available', '/static/images/cars/nissan_nv1500.jpg',
         'Nissan NV1500 або подібний комерційний фургон.'),
        (4, 'Nissan', 'NV2500', 2023, 'AE 4006 KA', 'Автомат', 'Бензин', 2, 28000,
         1800.0, 1200.0, 'available', '/static/images/cars/nissan_nv2500.jpg',
         'Nissan NV2500 або подібний високий фургон.'),
        (5, 'Volkswagen', 'Touareg', 2024, 'AE 5002 KA', 'Автомат', 'Дизель', 5, 10500,
         3500.0, 2500.0, 'available', '/static/images/cars/vw_touareg.jpg',
         'Volkswagen Touareg або подібний преміум-позашляховик.'),
    ]
    cursor.executemany(
        """INSERT INTO cars
           (class_id, brand, model, year, license_plate, transmission, fuel_type, seats, mileage, daily_rate, deposit_amount, status, image_url, description)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        cars_data
    )

    clients_data = [
        ('Коваленко Олексій Сергійович', '+38 (067) 123-45-67', 'kovalenko@gmail.com', 'BXC 458120', 'м. Дніпро, просп. Дмитра Яворницького, 45'),
        ('Мельник Діана Андріївна', '+38 (095) 234-56-78', 'melnyk.d@ukr.net', 'BXA 993412', 'м. Дніпро, вул. Січеславська Набережна, 18'),
    ]
    cursor.executemany(
        "INSERT INTO clients (full_name, phone, email, driver_license, address) VALUES (?, ?, ?, ?, ?)",
        clients_data
    )

    today = datetime.now().date()
    bookings_data = [
        (
            'AR-2026-001', 1, 1, 1,
            (today - timedelta(days=2)).strftime('%Y-%m-%d'),
            (today + timedelta(days=3)).strftime('%Y-%m-%d'),
            None, 5, 1500.0, 7500.0, 1000.0,
            'м. Дніпро, центральний офіс', 'active', 'Оренда для бізнесу.'
        ),
    ]
    cursor.executemany(
        """INSERT INTO bookings
           (booking_number, car_id, client_id, user_id, start_date, expected_return_date,
            actual_return_date, days_count, daily_rate, total_price, deposit_paid, pickup_location, status, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        bookings_data
    )

    conn.commit()
    conn.close()
    print("[OK] Car rental database initialized and seeded with 22 vehicles.")


if __name__ == '__main__':
    seed_database()
