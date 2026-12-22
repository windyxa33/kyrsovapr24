import unittest
from app import app
from database import get_direct_db
from seed_data import seed_database


class AutoRentTestCase(unittest.TestCase):

    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()
        seed_database()

    def test_01_index_page(self):
        res = self.client.get('/')
        self.assertEqual(res.status_code, 200)
        self.assertIn('AutoRent'.encode('utf-8'), res.data)
        self.assertIn('Онлайн-оренда автомобілів'.encode('utf-8'), res.data)

    def test_02_catalog_and_filtering(self):
        res = self.client.get('/catalog?category=business')
        self.assertEqual(res.status_code, 200)
        self.assertIn('BMW 520d'.encode('utf-8'), res.data)

        res_search = self.client.get('/catalog?q=Tesla')
        self.assertEqual(res_search.status_code, 200)
        self.assertIn('Model 3'.encode('utf-8'), res_search.data)

    def test_03_car_detail(self):
        res = self.client.get('/car/1')
        self.assertEqual(res.status_code, 200)
        self.assertIn('Renault Logan'.encode('utf-8'), res.data)

    def test_04_public_online_booking(self):
        res = self.client.post('/book', data={
            'car_id': 1,
            'start_date': '2026-12-20',
            'expected_return_date': '2026-12-23',
            'pickup_location': 'м. Дніпро, центральний офіс (просп. Яворницького, 60)',
            'full_name': 'Тестовий Водій Олександр',
            'phone': '+38 (067) 999-88-77',
            'driver_license': 'BXT 998877',
            'email': 'driver@test.ua',
            'notes': 'Онлайн-заявка з тесту'
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        self.assertIn('успішно створено'.encode('utf-8'), res.data)

        conn = get_direct_db()
        booking = conn.execute(
            "SELECT status, days_count, total_price FROM bookings WHERE notes = 'Онлайн-заявка з тесту'"
        ).fetchone()
        self.assertIsNotNone(booking)
        self.assertEqual(booking['status'], 'pending')
        self.assertEqual(booking['days_count'], 3)
        conn.close()

    def test_05_auth_and_protected_routes(self):
        res = self.client.get('/bookings', follow_redirects=True)
        self.assertIn('авторизуйтесь у системі'.encode('utf-8'), res.data)

        login_res = self.client.post('/login', data={
            'username': 'admin',
            'password': 'admin123'
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)
        self.assertIn('Журнал заявок та договорів оренди'.encode('utf-8'), login_res.data)

    def test_06_activate_and_return_booking_crud(self):
        self.client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        # Booking #3 is pending for car_id=5
        res_act = self.client.post('/bookings/3/activate', follow_redirects=True)
        self.assertEqual(res_act.status_code, 200)
        self.assertIn('підтверджено'.encode('utf-8'), res_act.data)

        conn = get_direct_db()
        car = conn.execute("SELECT status FROM cars WHERE id = 5").fetchone()
        self.assertEqual(car['status'], 'rented')
        conn.close()

        # Return booking #3
        res_ret = self.client.post('/bookings/3/return', data={
            'return_notes': 'Повернено в ідеальному стані'
        }, follow_redirects=True)
        self.assertEqual(res_ret.status_code, 200)
        self.assertIn('успішно прийнято'.encode('utf-8'), res_ret.data)

        conn = get_direct_db()
        car = conn.execute("SELECT status FROM cars WHERE id = 5").fetchone()
        self.assertEqual(car['status'], 'available')
        conn.close()

    def test_07_fleet_crud_and_modal_delete(self):
        self.client.post('/login', data={'username': 'admin', 'password': 'admin123'})

        res_add = self.client.post('/fleet/add', data={
            'class_id': 2,
            'brand': 'Skoda',
            'model': 'Octavia A8',
            'year': 2024,
            'license_plate': 'AE 1122 OO',
            'transmission': 'Автомат',
            'fuel_type': 'Бензин',
            'seats': 5,
            'mileage': 12000,
            'daily_rate': 1650.0,
            'deposit_amount': 6000.0,
            'description': 'Новий ліфтбек'
        }, follow_redirects=True)
        self.assertEqual(res_add.status_code, 200)
        self.assertIn('Skoda Octavia A8'.encode('utf-8'), res_add.data)

        conn = get_direct_db()
        new_car = conn.execute("SELECT id FROM cars WHERE license_plate = 'AE 1122 OO'").fetchone()
        self.assertIsNotNone(new_car)
        car_id = new_car['id']
        conn.close()

        res_del = self.client.post(f'/fleet/delete/{car_id}', follow_redirects=True)
        self.assertEqual(res_del.status_code, 200)
        self.assertIn('видалено з автопарку'.encode('utf-8'), res_del.data)

    def test_08_404_error_page(self):
        res = self.client.get('/unknown-route-xyz')
        self.assertEqual(res.status_code, 404)
        self.assertIn('Сторінку не знайдено'.encode('utf-8'), res.data)


if __name__ == '__main__':
    unittest.main()
