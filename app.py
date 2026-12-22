import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, abort
)
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db, close_db, DATABASE_PATH

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'autorent_secret_key_2026_dpfc')
app.teardown_appcontext(close_db)


# Auth helpers
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Будь ласка, авторизуйтесь у системі для доступу до панелі управління.', 'warning')
            return redirect(url_for('login', next=request.url))
        if session.get('role') not in ('admin', 'manager'):
            flash('Цей розділ доступний лише адміністраторам.', 'warning')
            return redirect(url_for('reviews'))
        return f(*args, **kwargs)
    return decorated_function


def ensure_reviews_table():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            car_id INTEGER,
            rating INTEGER NOT NULL CHECK(rating >= 1 AND rating <= 5),
            comment TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (car_id) REFERENCES cars(id) ON DELETE SET NULL
        )
    """)
    conn.commit()
    conn.close()


ensure_reviews_table()


@app.context_processor
def inject_global_vars():
    db = get_db()
    classes = db.execute("SELECT * FROM car_classes ORDER BY id").fetchall()
    pending_count = 0
    active_count = 0
    current_user = None
    if 'user_id' in session:
        current_user = db.execute(
            "SELECT id, username, full_name, role FROM users WHERE id = ?",
            (session['user_id'],)
        ).fetchone()
        pending_count = db.execute("SELECT COUNT(*) FROM bookings WHERE status = 'pending'").fetchone()[0]
        active_count = db.execute("SELECT COUNT(*) FROM bookings WHERE status = 'active'").fetchone()[0]
    return dict(
        all_classes=classes,
        current_user=current_user,
        pending_bookings_count=pending_count,
        active_bookings_count=active_count,
        current_year=datetime.now().year
    )


# Public routes
@app.route('/')
def index():
    db = get_db()
    all_cars = db.execute("""
        SELECT c.*, cc.name AS class_name, cc.slug AS class_slug
        FROM cars c
        JOIN car_classes cc ON c.class_id = cc.id
        WHERE c.status != 'written_off'
        ORDER BY c.id ASC
    """).fetchall()

    stats = {
        'cars': len(all_cars),
        'available': db.execute("SELECT COUNT(*) FROM cars WHERE status = 'available'").fetchone()[0],
        'bookings': db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        'clients': db.execute("SELECT COUNT(*) FROM clients").fetchone()[0],
    }

    return render_template('index.html', all_cars=all_cars, stats=stats)


@app.route('/catalog')
def catalog():
    db = get_db()
    class_slug = request.args.get('category', '').strip()
    transmission = request.args.get('transmission', '').strip()
    fuel_type = request.args.get('fuel_type', '').strip()
    status_filter = request.args.get('status', '').strip()
    search_query = request.args.get('q', '').strip()
    sort_by = request.args.get('sort', 'newest').strip()

    query = """
        SELECT c.*, cc.name AS class_name, cc.slug AS class_slug
        FROM cars c
        JOIN car_classes cc ON c.class_id = cc.id
        WHERE c.status != 'written_off'
    """
    params = []

    if class_slug:
        query += " AND cc.slug = ?"
        params.append(class_slug)

    if transmission:
        query += " AND c.transmission = ?"
        params.append(transmission)

    if fuel_type:
        query += " AND c.fuel_type = ?"
        params.append(fuel_type)

    if status_filter in ('available', 'rented', 'maintenance'):
        query += " AND c.status = ?"
        params.append(status_filter)

    if search_query:
        query += " AND (c.brand LIKE ? OR c.model LIKE ? OR c.license_plate LIKE ? OR c.description LIKE ?)"
        like_q = f"%{search_query}%"
        params.extend([like_q, like_q, like_q, like_q])

    if sort_by == 'price_asc':
        query += " ORDER BY c.daily_rate ASC"
    elif sort_by == 'price_desc':
        query += " ORDER BY c.daily_rate DESC"
    elif sort_by == 'year_desc':
        query += " ORDER BY c.year DESC, c.id DESC"
    else:
        query += " ORDER BY CASE WHEN c.status = 'available' THEN 0 ELSE 1 END, c.id DESC"

    cars = db.execute(query, params).fetchall()

    return render_template(
        'catalog.html',
        cars=cars,
        current_category=class_slug,
        current_transmission=transmission,
        current_fuel=fuel_type,
        current_status=status_filter,
        search_query=search_query,
        current_sort=sort_by
    )


@app.route('/car/<int:car_id>')
def car_detail(car_id):
    db = get_db()
    car = db.execute("""
        SELECT c.*, cc.name AS class_name, cc.slug AS class_slug
        FROM cars c
        JOIN car_classes cc ON c.class_id = cc.id
        WHERE c.id = ?
    """, (car_id,)).fetchone()

    if car is None:
        abort(404)

    recent_bookings = []
    if 'user_id' in session:
        recent_bookings = db.execute("""
            SELECT b.*, cl.full_name AS client_name, cl.phone AS client_phone
            FROM bookings b
            JOIN clients cl ON b.client_id = cl.id
            WHERE b.car_id = ?
            ORDER BY b.created_at DESC
            LIMIT 10
        """, (car_id,)).fetchall()

    return render_template('car_detail.html', car=car, recent_bookings=recent_bookings)


@app.route('/book', methods=['GET', 'POST'])
def book_car():
    db = get_db()
    preselected_car_id = request.args.get('car_id', type=int)

    available_cars = db.execute("""
        SELECT c.*, cc.name AS class_name
        FROM cars c
        JOIN car_classes cc ON c.class_id = cc.id
        WHERE c.status = 'available'
        ORDER BY c.daily_rate ASC
    """).fetchall()

    if request.method == 'POST':
        car_id = request.form.get('car_id', type=int)
        start_date_str = request.form.get('start_date', '').strip()
        end_date_str = request.form.get('expected_return_date', '').strip()
        pickup_location = request.form.get('pickup_location', 'м. Дніпро, центральний офіс').strip()
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        driver_license = request.form.get('driver_license', '').strip()
        notes = request.form.get('notes', '').strip()

        if not all([car_id, start_date_str, end_date_str, full_name, phone, driver_license]):
            flash('Заповніть усі обов\'язкові поля для онлайн-бронювання.', 'danger')
            return redirect(url_for('book_car', car_id=car_id or preselected_car_id))

        car = db.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
        if not car or car['status'] != 'available':
            flash('Обраний автомобіль наразі недоступний для бронювання.', 'danger')
            return redirect(url_for('catalog'))

        try:
            d1 = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            d2 = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Некоректний формат дат оренди.', 'danger')
            return redirect(url_for('book_car', car_id=car_id))

        if d2 < d1:
            flash('Дата повернення не може бути раніше дати отримання авто.', 'danger')
            return redirect(url_for('book_car', car_id=car_id))

        days_count = max(1, (d2 - d1).days)
        total_price = round(days_count * car['daily_rate'], 2)

        # Find or create client by driver_license
        existing_client = db.execute(
            "SELECT id FROM clients WHERE driver_license = ?",
            (driver_license,)
        ).fetchone()

        if existing_client:
            client_id = existing_client['id']
            db.execute(
                "UPDATE clients SET full_name = ?, phone = ?, email = COALESCE(NULLIF(?, ''), email) WHERE id = ?",
                (full_name, phone, email, client_id)
            )
        else:
            cur = db.execute(
                "INSERT INTO clients (full_name, phone, email, driver_license) VALUES (?, ?, ?, ?)",
                (full_name, phone, email, driver_license)
            )
            client_id = cur.lastrowid

        last_id_row = db.execute("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM bookings").fetchone()
        booking_number = f"AR-{datetime.now().year}-{last_id_row['next_id']:03d}"

        db.execute("""
            INSERT INTO bookings
            (booking_number, car_id, client_id, start_date, expected_return_date,
             days_count, daily_rate, total_price, deposit_paid, pickup_location, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        """, (
            booking_number, car_id, client_id, start_date_str, end_date_str,
            days_count, car['daily_rate'], total_price, car['deposit_amount'], pickup_location, notes
        ))
        db.commit()

        flash(f'Онлайн-заявку {booking_number} успішно створено! Вартість: {total_price:.2f} грн ({days_count} діб). Очікуйте дзвінка менеджера.', 'success')
        return redirect(url_for('catalog'))

    today_str = datetime.now().strftime('%Y-%m-%d')
    return render_template(
        'book.html',
        available_cars=available_cars,
        preselected_car_id=preselected_car_id,
        today=today_str
    )


# Authentication
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('bookings_list'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Введіть логін та пароль.', 'danger')
            return render_template('login.html')

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f'Вітаємо, {user["full_name"]}!', 'success')
            next_url = request.args.get('next')
            if next_url:
                return redirect(next_url)
            if user['role'] in ('admin', 'manager'):
                return redirect(url_for('bookings_list'))
            return redirect(url_for('reviews'))
        else:
            flash('Невірний логін або пароль.', 'danger')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        full_name = request.form.get('full_name', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not username or not full_name or not password:
            flash('Усі поля є обов\'язковими для заповнення.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Пароль повинен містити щонайменше 6 символів.', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Паролі не співпадають.', 'danger')
            return render_template('register.html')

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if existing:
            flash('Користувач із таким логіном вже існує.', 'danger')
            return render_template('register.html')

        pw_hash = generate_password_hash(password)
        db.execute(
            "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, 'user')",
            (username, pw_hash, full_name)
        )
        db.commit()

        flash('Акаунт успішно створено! Увійдіть, щоб залишати відгуки.', 'success')
        return redirect(url_for('login', next=request.args.get('next') or url_for('reviews')))

    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Ви вийшли із системи.', 'info')
    return redirect(url_for('index'))


# Bookings management
@app.route('/bookings')
@login_required
def bookings_list():
    db = get_db()
    status_filter = request.args.get('status', '').strip()
    search_q = request.args.get('q', '').strip()

    query = """
        SELECT b.*,
               c.brand || ' ' || c.model AS car_name, c.license_plate,
               cl.full_name AS client_name, cl.phone AS client_phone,
               u.full_name AS manager_name
        FROM bookings b
        JOIN cars c ON b.car_id = c.id
        JOIN clients cl ON b.client_id = cl.id
        LEFT JOIN users u ON b.user_id = u.id
        WHERE 1=1
    """
    params = []

    if status_filter in ('pending', 'active', 'returned', 'cancelled'):
        query += " AND b.status = ?"
        params.append(status_filter)

    if search_q:
        query += " AND (b.booking_number LIKE ? OR cl.full_name LIKE ? OR cl.phone LIKE ? OR c.brand LIKE ? OR c.model LIKE ? OR c.license_plate LIKE ?)"
        like_q = f"%{search_q}%"
        params.extend([like_q] * 6)

    query += " ORDER BY CASE b.status WHEN 'pending' THEN 0 WHEN 'active' THEN 1 ELSE 2 END, b.created_at DESC"
    bookings = db.execute(query, params).fetchall()
    today_str = datetime.now().strftime('%Y-%m-%d')

    return render_template(
        'bookings_list.html',
        bookings=bookings,
        current_status=status_filter,
        search=search_q,
        today=today_str
    )


@app.route('/bookings/new', methods=['GET', 'POST'])
@login_required
def booking_new():
    db = get_db()
    preselected_car_id = request.args.get('car_id', type=int)

    available_cars = db.execute("""
        SELECT c.*, cc.name AS class_name
        FROM cars c
        JOIN car_classes cc ON c.class_id = cc.id
        WHERE c.status = 'available'
        ORDER BY c.brand ASC
    """).fetchall()

    clients = db.execute("SELECT * FROM clients ORDER BY full_name ASC").fetchall()

    if request.method == 'POST':
        client_type = request.form.get('client_type', 'existing')
        car_id = request.form.get('car_id', type=int)
        start_date_str = request.form.get('start_date', '').strip()
        end_date_str = request.form.get('expected_return_date', '').strip()
        pickup_location = request.form.get('pickup_location', 'м. Дніпро, центральний офіс').strip()
        notes = request.form.get('notes', '').strip()

        if not car_id or not start_date_str or not end_date_str:
            flash('Оберіть автомобіль та вкажіть дати оренди.', 'danger')
            return redirect(url_for('booking_new'))

        try:
            d1 = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            d2 = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Некоректний формат дат.', 'danger')
            return redirect(url_for('booking_new'))

        if d2 < d1:
            flash('Дата повернення не може бути раніше дати видачі.', 'danger')
            return redirect(url_for('booking_new'))

        days_count = max(1, (d2 - d1).days)

        car = db.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
        if not car or car['status'] != 'available':
            flash('Обраний автомобіль недоступний для видачі.', 'danger')
            return redirect(url_for('booking_new'))

        if client_type == 'new':
            c_name = request.form.get('new_client_name', '').strip()
            c_phone = request.form.get('new_client_phone', '').strip()
            c_license = request.form.get('new_client_license', '').strip()
            c_email = request.form.get('new_client_email', '').strip()
            c_addr = request.form.get('new_client_address', '').strip()

            if not c_name or not c_phone or not c_license:
                flash('Для нового клієнта вкажіть ПІБ, телефон та посвідчення водія.', 'danger')
                return redirect(url_for('booking_new'))

            try:
                cur = db.execute(
                    "INSERT INTO clients (full_name, phone, email, driver_license, address) VALUES (?, ?, ?, ?, ?)",
                    (c_name, c_phone, c_email, c_license, c_addr)
                )
                client_id = cur.lastrowid
            except sqlite3.IntegrityError:
                flash('Клієнт із таким номером посвідчення водія вже існує.', 'danger')
                return redirect(url_for('booking_new'))
        else:
            client_id = request.form.get('existing_client_id', type=int)
            if not client_id:
                flash('Оберіть клієнта зі списку або зареєструйте нового.', 'danger')
                return redirect(url_for('booking_new'))

        total_price = round(days_count * car['daily_rate'], 2)
        last_id_row = db.execute("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM bookings").fetchone()
        booking_number = f"AR-{datetime.now().year}-{last_id_row['next_id']:03d}"

        db.execute("""
            INSERT INTO bookings
            (booking_number, car_id, client_id, user_id, start_date, expected_return_date,
             days_count, daily_rate, total_price, deposit_paid, pickup_location, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?)
        """, (
            booking_number, car_id, client_id, session['user_id'],
            start_date_str, end_date_str, days_count,
            car['daily_rate'], total_price, car['deposit_amount'], pickup_location, notes
        ))

        db.execute("UPDATE cars SET status = 'rented' WHERE id = ?", (car_id,))
        db.commit()

        flash(f'Договір оренди {booking_number} успішно оформлено ({days_count} діб, {total_price:.2f} грн).', 'success')
        return redirect(url_for('bookings_list'))

    today_str = datetime.now().strftime('%Y-%m-%d')
    return render_template(
        'booking_new.html',
        available_cars=available_cars,
        clients=clients,
        preselected_car_id=preselected_car_id,
        today=today_str
    )


@app.route('/bookings/<int:booking_id>/activate', methods=['POST'])
@login_required
def booking_activate(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if not booking or booking['status'] != 'pending':
        flash('Заявку не знайдено або вона вже оброблена.', 'danger')
        return redirect(url_for('bookings_list'))

    car = db.execute("SELECT * FROM cars WHERE id = ?", (booking['car_id'],)).fetchone()
    if not car or car['status'] != 'available':
        flash('Автомобіль наразі зайнятий іншою орендою.', 'danger')
        return redirect(url_for('bookings_list'))

    db.execute(
        "UPDATE bookings SET status = 'active', user_id = ? WHERE id = ?",
        (session['user_id'], booking_id)
    )
    db.execute("UPDATE cars SET status = 'rented' WHERE id = ?", (booking['car_id'],))
    db.commit()

    flash(f'Онлайн-бронювання {booking["booking_number"]} підтверджено, авто видано клієнту.', 'success')
    return redirect(url_for('bookings_list'))


@app.route('/bookings/<int:booking_id>/return', methods=['POST'])
@login_required
def booking_return(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if not booking or booking['status'] != 'active':
        flash('Договір не знайдено або він уже закритий.', 'danger')
        return redirect(url_for('bookings_list'))

    actual_date = datetime.now().strftime('%Y-%m-%d')
    return_notes = request.form.get('return_notes', '').strip()
    new_notes = f"{booking['notes'] or ''} | Повернення ({actual_date}): {return_notes}".strip(' |')

    db.execute("""
        UPDATE bookings
        SET status = 'returned', actual_return_date = ?, notes = ?
        WHERE id = ?
    """, (actual_date, new_notes, booking_id))

    db.execute("UPDATE cars SET status = 'available' WHERE id = ?", (booking['car_id'],))
    db.commit()

    flash(f'Автомобіль за договором {booking["booking_number"]} успішно прийнято. Заставу повернуто.', 'success')
    return redirect(url_for('bookings_list'))


@app.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
@login_required
def booking_cancel(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,)).fetchone()
    if not booking:
        flash('Бронювання не знайдено.', 'danger')
        return redirect(url_for('bookings_list'))

    reason = request.form.get('cancel_reason', '').strip() or 'Скасовано менеджером'
    new_notes = f"{booking['notes'] or ''} | Скасовано: {reason}".strip(' |')

    if booking['status'] == 'active':
        db.execute("UPDATE cars SET status = 'available' WHERE id = ?", (booking['car_id'],))

    db.execute(
        "UPDATE bookings SET status = 'cancelled', notes = ? WHERE id = ?",
        (new_notes, booking_id)
    )
    db.commit()

    flash(f'Бронювання {booking["booking_number"]} скасовано.', 'warning')
    return redirect(url_for('bookings_list'))


# Fleet management (CRUD)
@app.route('/fleet')
@login_required
def fleet_manage():
    db = get_db()
    class_id = request.args.get('class_id', type=int)
    status_filter = request.args.get('status', '').strip()
    search_q = request.args.get('q', '').strip()

    query = """
        SELECT c.*, cc.name AS class_name
        FROM cars c
        JOIN car_classes cc ON c.class_id = cc.id
        WHERE 1=1
    """
    params = []

    if class_id:
        query += " AND c.class_id = ?"
        params.append(class_id)
    if status_filter:
        query += " AND c.status = ?"
        params.append(status_filter)
    if search_q:
        query += " AND (c.brand LIKE ? OR c.model LIKE ? OR c.license_plate LIKE ?)"
        like_q = f"%{search_q}%"
        params.extend([like_q, like_q, like_q])

    query += " ORDER BY c.id DESC"
    cars = db.execute(query, params).fetchall()

    return render_template(
        'fleet_manage.html',
        cars=cars,
        current_class=class_id,
        current_status=status_filter,
        search=search_q
    )


@app.route('/fleet/add', methods=['GET', 'POST'])
@login_required
def car_add():
    db = get_db()
    if request.method == 'POST':
        class_id = request.form.get('class_id', type=int)
        brand = request.form.get('brand', '').strip()
        model = request.form.get('model', '').strip()
        year = request.form.get('year', type=int) or 2023
        license_plate = request.form.get('license_plate', '').strip().upper()
        transmission = request.form.get('transmission', 'Автомат').strip()
        fuel_type = request.form.get('fuel_type', 'Бензин').strip()
        seats = request.form.get('seats', type=int) or 5
        mileage = request.form.get('mileage', type=int) or 0
        daily_rate = request.form.get('daily_rate', type=float)
        deposit_amount = request.form.get('deposit_amount', type=float) or 5000.0
        image_url = request.form.get('image_url', '').strip()
        description = request.form.get('description', '').strip()

        if not brand or not model or not class_id or not license_plate or not daily_rate or daily_rate <= 0:
            flash('Заповніть марку, модель, клас, держномер та коректний добовий тариф.', 'danger')
            return render_template('car_form.html', car=None)

        if not image_url:
            image_url = 'https://images.unsplash.com/photo-1549317661-bd32c8ce0db2?auto=format&fit=crop&w=900&q=80'

        try:
            db.execute("""
                INSERT INTO cars
                (class_id, brand, model, year, license_plate, transmission, fuel_type,
                 seats, mileage, daily_rate, deposit_amount, status, image_url, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'available', ?, ?)
            """, (
                class_id, brand, model, year, license_plate, transmission, fuel_type,
                seats, mileage, daily_rate, deposit_amount, image_url, description
            ))
            db.commit()
            flash(f'Автомобіль «{brand} {model} ({license_plate})» додано до автопарку.', 'success')
            return redirect(url_for('fleet_manage'))
        except sqlite3.IntegrityError:
            flash('Автомобіль із таким державним номером вже існує в базі.', 'danger')

    return render_template('car_form.html', car=None)


@app.route('/fleet/edit/<int:car_id>', methods=['GET', 'POST'])
@login_required
def car_edit(car_id):
    db = get_db()
    car = db.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
    if not car:
        abort(404)

    if request.method == 'POST':
        class_id = request.form.get('class_id', type=int)
        brand = request.form.get('brand', '').strip()
        model = request.form.get('model', '').strip()
        year = request.form.get('year', type=int) or 2023
        license_plate = request.form.get('license_plate', '').strip().upper()
        transmission = request.form.get('transmission', 'Автомат').strip()
        fuel_type = request.form.get('fuel_type', 'Бензин').strip()
        seats = request.form.get('seats', type=int) or 5
        mileage = request.form.get('mileage', type=int) or 0
        daily_rate = request.form.get('daily_rate', type=float)
        deposit_amount = request.form.get('deposit_amount', type=float) or 5000.0
        status = request.form.get('status', car['status'])
        image_url = request.form.get('image_url', '').strip() or car['image_url']
        description = request.form.get('description', '').strip()

        if not brand or not model or not class_id or not license_plate or not daily_rate or daily_rate <= 0:
            flash('Перевірте коректність заповнення обов\'язкових полів.', 'danger')
            return render_template('car_form.html', car=car)

        try:
            db.execute("""
                UPDATE cars
                SET class_id = ?, brand = ?, model = ?, year = ?, license_plate = ?,
                    transmission = ?, fuel_type = ?, seats = ?, mileage = ?,
                    daily_rate = ?, deposit_amount = ?, status = ?, image_url = ?, description = ?
                WHERE id = ?
            """, (
                class_id, brand, model, year, license_plate, transmission, fuel_type,
                seats, mileage, daily_rate, deposit_amount, status, image_url, description, car_id
            ))
            db.commit()
            flash(f'Дані автомобіля «{brand} {model}» оновлено.', 'success')
            return redirect(url_for('fleet_manage'))
        except sqlite3.IntegrityError:
            flash('Такий державний номер вже закріплений за іншим авто.', 'danger')

    return render_template('car_form.html', car=car)


@app.route('/fleet/delete/<int:car_id>', methods=['POST'])
@login_required
def car_delete(car_id):
    db = get_db()
    car = db.execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
    if not car:
        flash('Автомобіль не знайдено.', 'danger')
        return redirect(url_for('fleet_manage'))

    if car['status'] == 'rented':
        flash('Неможливо видалити або списати авто, яке зараз перебуває в оренді.', 'danger')
        return redirect(url_for('fleet_manage'))

    has_bookings = db.execute("SELECT COUNT(*) FROM bookings WHERE car_id = ?", (car_id,)).fetchone()[0]
    if has_bookings > 0:
        db.execute("UPDATE cars SET status = 'written_off' WHERE id = ?", (car_id,))
        flash(f'Авто «{car["brand"]} {car["model"]}» виведено з експлуатації (збережено історію договорів).', 'warning')
    else:
        db.execute("DELETE FROM cars WHERE id = ?", (car_id,))
        flash(f'Автомобіль «{car["brand"]} {car["model"]}» видалено з автопарку.', 'warning')

    db.commit()
    return redirect(url_for('fleet_manage'))


# Clients (CRUD)
@app.route('/clients')
@login_required
def clients_list():
    db = get_db()
    search_q = request.args.get('q', '').strip()

    query = """
        SELECT cl.*, COUNT(b.id) AS total_bookings
        FROM clients cl
        LEFT JOIN bookings b ON cl.id = b.client_id
    """
    params = []
    if search_q:
        query += " WHERE cl.full_name LIKE ? OR cl.phone LIKE ? OR cl.driver_license LIKE ?"
        like_q = f"%{search_q}%"
        params.extend([like_q, like_q, like_q])

    query += " GROUP BY cl.id ORDER BY cl.id DESC"
    clients = db.execute(query, params).fetchall()

    return render_template('clients_list.html', clients=clients, search=search_q)


@app.route('/clients/add', methods=['GET', 'POST'])
@login_required
def client_add():
    db = get_db()
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        driver_license = request.form.get('driver_license', '').strip()
        address = request.form.get('address', '').strip()

        if not full_name or not phone or not driver_license:
            flash('ПІБ, телефон та номер посвідчення водія є обов\'язковими.', 'danger')
            return render_template('client_form.html', client=None)

        try:
            db.execute(
                "INSERT INTO clients (full_name, phone, email, driver_license, address) VALUES (?, ?, ?, ?, ?)",
                (full_name, phone, email, driver_license, address)
            )
            db.commit()
            flash(f'Клієнта «{full_name}» успішно зареєстровано.', 'success')
            return redirect(url_for('clients_list'))
        except sqlite3.IntegrityError:
            flash('Клієнт із таким номером посвідчення водія вже існує.', 'danger')

    return render_template('client_form.html', client=None)


@app.route('/clients/edit/<int:client_id>', methods=['GET', 'POST'])
@login_required
def client_edit(client_id):
    db = get_db()
    client = db.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
    if not client:
        abort(404)

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        driver_license = request.form.get('driver_license', '').strip()
        address = request.form.get('address', '').strip()

        if not full_name or not phone or not driver_license:
            flash('ПІБ, телефон та номер посвідчення водія є обов\'язковими.', 'danger')
            return render_template('client_form.html', client=client)

        try:
            db.execute(
                "UPDATE clients SET full_name = ?, phone = ?, email = ?, driver_license = ?, address = ? WHERE id = ?",
                (full_name, phone, email, driver_license, address, client_id)
            )
            db.commit()
            flash(f'Дані клієнта «{full_name}» оновлено.', 'success')
            return redirect(url_for('clients_list'))
        except sqlite3.IntegrityError:
            flash('Номер посвідчення водія вже закріплений за іншим клієнтом.', 'danger')

    return render_template('client_form.html', client=client)


@app.route('/reviews', methods=['GET', 'POST'])
def reviews():
    db = get_db()
    if request.method == 'POST':
        if 'user_id' not in session:
            flash('Щоб залишити відгук, потрібно увійти або зареєструватися.', 'warning')
            return redirect(url_for('login', next=url_for('reviews')))

        rating = request.form.get('rating', 5, type=int)
        rating = max(1, min(rating, 5))
        car_id = request.form.get('car_id', type=int) or None
        comment = request.form.get('comment', '').strip()

        if len(comment) < 5:
            flash('Напишіть детальніший відгук (мінімум 5 символів).', 'danger')
        else:
            db.execute(
                "INSERT INTO reviews (user_id, car_id, rating, comment) VALUES (?, ?, ?, ?)",
                (session['user_id'], car_id, rating, comment)
            )
            db.commit()
            flash('Дякуємо! Ваш відгук опубліковано.', 'success')
            return redirect(url_for('reviews'))

    all_reviews = db.execute("""
        SELECT rv.*, u.full_name AS author_name,
               c.brand || ' ' || c.model AS car_name
        FROM reviews rv
        JOIN users u ON rv.user_id = u.id
        LEFT JOIN cars c ON rv.car_id = c.id
        ORDER BY rv.id DESC
    """).fetchall()
    avg_rating = db.execute("SELECT COALESCE(AVG(rating), 0) FROM reviews").fetchone()[0]
    cars_list = db.execute(
        "SELECT id, brand, model, year FROM cars WHERE status != 'written_off' ORDER BY brand, model"
    ).fetchall()
    return render_template('reviews.html', reviews=all_reviews, avg_rating=avg_rating, cars_list=cars_list)


# Error handlers
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500


if __name__ == '__main__':
    if not os.path.exists(DATABASE_PATH):
        from database import init_db
        init_db()
    app.run(debug=True, host='127.0.0.1', port=5000)
