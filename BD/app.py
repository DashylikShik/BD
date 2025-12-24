from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import sqlite3
import os
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your_secret_key_here_change_this_in_production'
app.config['DATABASE'] = 'petshop.db'

def get_db_connection():
    conn = sqlite3.connect('petshop.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Инициализация базы данных с таблицами и тестовыми данными"""
    conn = get_db_connection()
    
    try:
        # Создание таблицы пользователей
        conn.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                is_admin BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Создание таблицы категорий
        conn.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                image TEXT,
                parent_id INTEGER DEFAULT NULL,
                FOREIGN KEY (parent_id) REFERENCES categories (id)
            )
        ''')
        
        # Создание таблицы товаров
        conn.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                price REAL NOT NULL,
                category_id INTEGER NOT NULL,
                image TEXT,
                stock INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories (id)
            )
        ''')
        
        # Создание таблицы заказов
        conn.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                customer_address TEXT NOT NULL,
                total_amount REAL NOT NULL,
                status TEXT DEFAULT 'новый',
                payment_status TEXT DEFAULT 'не оплачен',
                payment_date TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Создание таблицы элементов заказа
        conn.execute('''
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders (id)
            )
        ''')
        
        # Создание таблицы логов администратора
        conn.execute('''
            CREATE TABLE IF NOT EXISTS admin_actions_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER,
                action_type TEXT,
                target_type TEXT,
                target_id INTEGER,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (admin_id) REFERENCES users (id)
            )
        ''')
        
        # Проверяем, есть ли уже данные
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        if user_count == 0:
            # Добавление администратора по умолчанию
            admin_password = generate_password_hash('admin123')
            conn.execute(
                'INSERT INTO users (username, email, password_hash, is_admin) VALUES (?, ?, ?, ?)',
                ('admin', 'admin@ray-lapok.ru', admin_password, True)
            )
            
            # Добавление основных категорий (животные)
            main_categories = [
                ('Собаки', 'Все для ваших собак', '/static/images/categories/dogs_main.jpg', None),
                ('Кошки', 'Все для ваших кошек', '/static/images/categories/cats_main.jpg', None),
                ('Птицы', 'Все для ваших птиц', '/static/images/categories/birds_main.jpg', None),
                ('Грызуны', 'Все для грызунов', '/static/images/categories/rodents_main.jpg', None)
            ]
            
            for category in main_categories:
                cursor.execute('INSERT INTO categories (name, description, image, parent_id) VALUES (?, ?, ?, ?)', category)
            
            # Получаем ID основных категорий
            dogs_id = 1
            cats_id = 2
            birds_id = 3
            rodents_id = 4
            
            # Добавление подкатегорий для собак
            dog_categories = [
                ('Корм для собак', 'Питательные корма для собак', '/static/images/categories/dogs_main.jpg', dogs_id),
                ('Лакомства для собак', 'Вкусные лакомства', '/static/images/categories/dogs_main.jpg', dogs_id),
                ('Игрушки для собак', 'Развивающие игрушки', '/static/images/categories/dogs_main.jpg', dogs_id),
                ('Аксессуары для собак', 'Ошейники, поводки, миски', '/static/images/categories/dogs_main.jpg', dogs_id),
                ('Уход и гигиена', 'Шампуни, расчески, средства ухода', '/static/images/categories/dogs_main.jpg', dogs_id)
            ]
            
            # Добавление подкатегорий для кошек
            cat_categories = [
                ('Корм для кошек', 'Сбалансированные корма для кошек', '/static/images/categories/cats_main.jpg', cats_id),
                ('Лакомства для кошек', 'Вкусные лакомства', '/static/images/categories/cats_main.jpg', cats_id),
                ('Игрушки для кошек', 'Интересные игрушки', '/static/images/categories/cats_main.jpg', cats_id),
                ('Аксессуары для кошек', 'Когтеточки, лежанки, переноски', '/static/images/categories/cats_main.jpg', cats_id),
                ('Наполнители и туалеты', 'Наполнители и лотки', '/static/images/categories/cats_main.jpg', cats_id),
                ('Уход и гигиена', 'Шампуни, когтерезы, средства ухода', '/static/images/categories/cats_main.jpg', cats_id)
            ]
            
            # Добавление подкатегорий для птиц
            bird_categories = [
                ('Корм для птиц', 'Специальные корма для птиц', '/static/images/categories/birds_main.jpg', birds_id),
                ('Лакомства для птиц', 'Минеральные блоки и лакомства', '/static/images/categories/birds_main.jpg', birds_id),
                ('Клетки и аксессуары', 'Клетки, поилки, жердочки', '/static/images/categories/birds_main.jpg', birds_id),
                ('Игрушки для птиц', 'Развивающие игрушки', '/static/images/categories/birds_main.jpg', birds_id)
            ]
            
            # Добавление подкатегорий для грызунов
            rodent_categories = [
                ('Корм для грызунов', 'Сбалансированное питание', '/static/images/categories/rodents_main.jpg', rodents_id),
                ('Лакомства для грызунов', 'Вкусные лакомства', '/static/images/categories/rodents_main.jpg', rodents_id),
                ('Клетки и аксессуары', 'Клетки, беговые колеса, домики', '/static/images/categories/rodents_main.jpg', rodents_id),
                ('Наполнители', 'Древесные гранулы и опилки', '/static/images/categories/rodents_main.jpg', rodents_id)
            ]
            
            # Добавляем все подкатегории
            all_subcategories = dog_categories + cat_categories + bird_categories + rodent_categories
            cursor.executemany('INSERT INTO categories (name, description, image, parent_id) VALUES (?, ?, ?, ?)', all_subcategories)
            
            # Добавление товаров
            products = [
                # СОБАКИ - Корм (ID категории: 5)
                ('Royal Canin для щенков', 'Сбалансированный корм для щенков всех пород', 25.99, 5, '/static/images/products/dogs/royal_canin_puppy.jpg', 50),
                ('Pedigree для взрослых собак', 'Полнорационный корм для взрослых собак', 18.99, 5, '/static/images/products/dogs/pedigree_adult.jpg', 60),
                ('Pro Plan для собак', 'Премиум корм для активных собак', 32.99, 5, '/static/images/products/dogs/pro_plan_dog.jpg', 40),
                ('Hills Science Diet', 'Лечебный корм для собак с чувствительным пищеварением', 45.99, 5, '/static/images/products/dogs/hills_dog.jpg', 25),
                
                # СОБАКИ - Лакомства (ID категории: 6)
                ('Лакомства для собак Dentastix', 'Очищающие лакомства для зубов', 12.99, 6, '/static/images/products/dogs/dentastix.jpg', 80),
                ('Кости из бычьей кожи', 'Натуральные жевательные кости', 8.99, 6, '/static/images/products/dogs/rawhide_bones.jpg', 45),
                ('Лакомства с говядиной', 'Вкусные лакомства с мясом', 6.99, 6, '/static/images/products/dogs/beef_treats.jpg', 70),
                
                # СОБАКИ - Игрушки (ID категории: 7)
                ('Мяч для собак', 'Прочный резиновый мяч', 8.99, 7, '/static/images/products/dogs/dog_ball.jpg', 100),
                ('Плетеная кость', 'Игрушка-кость для жевания', 15.99, 7, '/static/images/products/dogs/braided_bone.jpg', 50),
                ('Фрисби для собак', 'Летающий диск для активных игр', 12.99, 7, '/static/images/products/dogs/frisbee_dog.jpg', 30),
                
                # СОБАКИ - Аксессуары (ID категории: 8)
                ('Ошейник для собак', 'Кожаный ошейник с гравировкой', 15.99, 8, '/static/images/products/dogs/dog_collar.jpg', 40),
                ('Поводок для собак', 'Прочный поводок 2 метра', 12.99, 8, '/static/images/products/dogs/dog_leash.jpg', 35),
                ('Миска двойная', 'Двойная миска для еды и воды', 18.99, 8, '/static/images/products/dogs/double_bowl.jpg', 25),
                
                # СОБАКИ - Уход (ID категории: 9)
                ('Шампунь для собак', 'Гипоаллергенный шампунь', 14.99, 9, '/static/images/products/dogs/dog_shampoo.jpg', 30),
                ('Расческа для собак', 'Профессиональная расческа', 9.99, 9, '/static/images/products/dogs/dog_comb.jpg', 25),
                
                # КОШКИ - Корм (ID категории: 10)
                ('Purina Pro Plan для кошек', 'Премиум корм для взрослых кошек', 19.99, 10, '/static/images/products/cats/purina_cat.jpg', 30),
                ('Whiskas для котят', 'Специальный корм для маленьких котят', 14.99, 10, '/static/images/products/cats/whiskas_kitten.jpg', 35),
                ('Royal Canin для персов', 'Специальный корм для персидских кошек', 27.99, 10, '/static/images/products/cats/royal_canin_persian.jpg', 20),
                
                # КОШКИ - Лакомства (ID категории: 11)
                ('Лакомства для кошек Dreamies', 'Вкусные лакомства для кошек', 8.99, 11, '/static/images/products/cats/dreamies.jpg', 100),
                ('Лакомства с тунцом', 'Натуральные лакомства с рыбой', 6.99, 11, '/static/images/products/cats/tuna_treats.jpg', 80),
                
                # КОШКИ - Игрушки (ID категории: 12)
                ('Интерактивная удочка', 'Удочка с перьями для игр с кошкой', 7.99, 12, '/static/images/products/cats/cat_rod.jpg', 80),
                ('Мягкая мышка', 'Игрушка-мышка с кошачьей мятой', 4.99, 12, '/static/images/products/cats/cat_mouse.jpg', 120),
                ('Лазерная указка', 'Лазер для активных игр с кошкой', 12.99, 12, '/static/images/products/cats/laser_pointer.jpg', 45),
                
                # КОШКИ - Аксессуары (ID категории: 13)
                ('Когтеточка для кошек', 'Многоуровневая когтеточка', 45.99, 13, '/static/images/products/cats/cat_scratcher.jpg', 20),
                ('Лежанка для кошек', 'Мягкая лежанка с бортиками', 32.99, 13, '/static/images/products/cats/cat_bed.jpg', 25),
                ('Домик для кошек', 'Игровой домик с когтеточкой', 89.99, 13, '/static/images/products/cats/cat_house.jpg', 10),
                
                # КОШКИ - Наполнители (ID категории: 14)
                ('Наполнитель комкующийся', 'Древесный комкующийся наполнитель 10л', 14.99, 14, '/static/images/products/cats/clumping_litter.jpg', 40),
                ('Наполнитель силикагелевый', 'Впитывающий силикагелевый наполнитель', 22.99, 14, '/static/images/products/cats/silica_litter.jpg', 25),
                ('Лоток для кошек закрытый', 'Закрытый туалет с дверцей', 45.99, 14, '/static/images/products/cats/closed_litter_box.jpg', 15),
                
                # КОШКИ - Уход (ID категории: 15)
                ('Шампунь для кошек', 'Нежный шампунь для кошек', 12.99, 15, '/static/images/products/cats/cat_shampoo.jpg', 35),
                ('Когтерез для кошек', 'Безопасный когтерез', 8.99, 15, '/static/images/products/cats/cat_clipper.jpg', 20),
                
                # ПТИЦЫ - Корм (ID категории: 16)
                ('Versele-Laga для попугаев', 'Питательная смесь для попугаев', 12.99, 16, '/static/images/products/birds/versele_laga_bird.jpg', 25),
                ('Padovan для канареек', 'Специальный корм для канареек и щеглов', 9.99, 16, '/static/images/products/birds/padovan_canary.jpg', 30),
                ('Корм для волнистых попугаев', 'Сбалансированное питание', 7.99, 16, '/static/images/products/birds/budgie_food.jpg', 45),
                
                # ПТИЦЫ - Лакомства (ID категории: 17)
                ('Минеральный блок для птиц', 'Витаминный минеральный блок', 5.99, 17, '/static/images/products/birds/mineral_block.jpg', 60),
                ('Лакомства с медом', 'Натуральные лакомства с медом', 4.99, 17, '/static/images/products/birds/honey_treats.jpg', 45),
                
                # ПТИЦЫ - Клетки (ID категории: 18)
                ('Клетка для птиц большая', 'Просторная клетка для попугаев', 120.99, 18, '/static/images/products/birds/bird_cage.jpg', 8),
                ('Клетка для канареек', 'Компактная клетка для маленьких птиц', 89.99, 18, '/static/images/products/birds/canary_cage.jpg', 12),
                ('Поилка для птиц', 'Автоматическая поилка 200мл', 8.99, 18, '/static/images/products/birds/bird_drinker.jpg', 25),
                
                # ПТИЦЫ - Игрушки (ID категории: 19)
                ('Зеркало для птиц', 'Безопасное зеркало для птиц', 6.99, 19, '/static/images/products/birds/bird_mirror.jpg', 30),
                ('Качели для попугаев', 'Деревянные качели для птиц', 8.99, 19, '/static/images/products/birds/bird_swing.jpg', 25),
                
                # ГРЫЗУНЫ - Корм (ID категории: 20)
                ('Little One для хомяков', 'Сбалансированный корм для хомяков', 6.99, 20, '/static/images/products/rodents/little_one_hamster.jpg', 40),
                ('Versele-Laga для морских свинок', 'Корм с витамином C', 11.99, 20, '/static/images/products/rodents/versele_laga_guinea.jpg', 25),
                ('Fiory для кроликов', 'Питание для декоративных кроликов', 10.99, 20, '/static/images/products/rodents/fiory_rabbit.jpg', 30),
                
                # ГРЫЗУНЫ - Лакомства (ID категории: 21)
                ('Лакомства для грызунов', 'Сухофрукты и орехи для грызунов', 4.99, 21, '/static/images/products/rodents/rodent_treats.jpg', 70),
                ('Минеральный камень', 'Минеральный камень для грызунов', 3.99, 21, '/static/images/products/rodents/mineral_stone.jpg', 50),
                
                # ГРЫЗУНЫ - Клетки (ID категории: 22)
                ('Клетка для грызунов', 'Многоуровневая клетка для хомяков', 75.99, 22, '/static/images/products/rodents/rodent_cage.jpg', 12),
                ('Клетка для кроликов', 'Просторная клетка для кроликов', 145.99, 22, '/static/images/products/rodents/rabbit_cage.jpg', 6),
                ('Беговое колесо', 'Бесшумное колесо для хомяков', 15.99, 22, '/static/images/products/rodents/running_wheel.jpg', 20),
                
                # ГРЫЗУНЫ - Наполнители (ID категории: 23)
                ('Наполнитель для грызунов', 'Древесные гранулы для грызунов', 8.99, 23, '/static/images/products/rodents/rodent_litter.jpg', 50),
                ('Опилки для грызунов', 'Натуральные опилки для подстилки', 5.99, 23, '/static/images/products/rodents/wood_shavings.jpg', 40),
            ]
            
            cursor.executemany('INSERT INTO products (name, description, price, category_id, image, stock) VALUES (?, ?, ?, ?, ?, ?)', products)
        
        conn.commit()
        print("База данных успешно инициализирована!")
        
    except Exception as e:
        print(f"Ошибка при инициализации БД: {e}")
        conn.rollback()
    finally:
        conn.close()

# Функции для работы с пользователями
def register_user(username, email, password):
    conn = get_db_connection()
    password_hash = generate_password_hash(password)
    try:
        # Явно указываем is_admin = FALSE для новых пользователей
        conn.execute(
            'INSERT INTO users (username, email, password_hash, is_admin) VALUES (?, ?, ?, ?)',
            (username, email, password_hash, False)  # Все новые пользователи - НЕ админы
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False

def get_user_by_username(username):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return user

# Декоратор для проверки аутентификации
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Декоратор для проверки прав администратора
def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Пожалуйста, войдите в систему', 'error')
            return redirect(url_for('login'))
        
        user = get_user_by_id(session['user_id'])
        if not user or not user['is_admin']:
            flash('Доступ запрещен. Требуются права администратора', 'error')
            return redirect(url_for('index'))
        
        return f(*args, **kwargs)
    return decorated_function

# Маршруты аутентификации
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not all([username, email, password, confirm_password]):
            flash('Пожалуйста, заполните все поля', 'error')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Пароли не совпадают', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Пароль должен содержать не менее 6 символов', 'error')
            return render_template('register.html')
        
        if register_user(username, email, password):
            flash('Регистрация прошла успешно! Теперь вы можете войти.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Пользователь с таким именем или email уже существует', 'error')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = get_user_by_username(username)
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            
            flash(f'Добро пожаловать, {user["username"]}!', 'success')
            
            # Перенаправляем администратора в админ-панель
            if user['is_admin']:
                return redirect(url_for('admin'))
            else:
                return redirect(url_for('index'))
        else:
            flash('Неверное имя пользователя или пароль', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы', 'success')
    return redirect(url_for('index'))

@app.route('/fix_users')
def fix_users():
    """Функция для исправления статуса пользователей (только для разработки)"""
    conn = get_db_connection()
    # Устанавливаем is_admin = FALSE для всех пользователей, кроме первого админа
    conn.execute('UPDATE users SET is_admin = FALSE WHERE id > 1')
    conn.commit()
    
    # Проверяем текущих пользователей
    users = conn.execute('SELECT id, username, email, is_admin FROM users').fetchall()
    conn.close()
    
    result = "Пользователи исправлены:<br>"
    for user in users:
        result += f"ID: {user['id']}, Имя: {user['username']}, Админ: {user['is_admin']}<br>"
    
    return result

# Функции для работы с товарами
def add_product_to_db(name, description, price, category_id, image, stock):
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO products (name, description, price, category_id, image, stock)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (name, description, price, category_id, image, stock))
    conn.commit()
    conn.close()

def update_product_in_db(product_id, name, description, price, category_id, image, stock):
    conn = get_db_connection()
    conn.execute('''
        UPDATE products 
        SET name = ?, description = ?, price = ?, category_id = ?, image = ?, stock = ?
        WHERE id = ?
    ''', (name, description, price, category_id, image, stock, product_id))
    conn.commit()
    conn.close()

def delete_product_from_db(product_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM products WHERE id = ?', (product_id,))
    conn.commit()
    conn.close()

def get_all_products():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products').fetchall()
    conn.close()
    return products

def get_product_by_id(product_id):
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    return product

# Функции для работы с заказами
def log_admin_action(action_type, target_type, target_id, details=""):
    """Логирование действий администратора"""
    if 'user_id' not in session:
        return
    
    conn = get_db_connection()
    try:
        conn.execute('''
            INSERT INTO admin_actions_log (admin_id, action_type, target_type, target_id, details)
            VALUES (?, ?, ?, ?, ?)
        ''', (session['user_id'], action_type, target_type, target_id, details))
        conn.commit()
    except Exception as e:
        print(f"Error logging admin action: {e}")
    finally:
        conn.close()

def get_unpaid_orders_older_than_days(days=3):
    """Получение неоплаченных заказов старше указанного количества дней"""
    conn = get_db_connection()
    
    try:
        # Рассчитываем дату
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')
        
        orders = conn.execute('''
            SELECT * FROM orders 
            WHERE payment_status = 'не оплачен' 
            AND DATE(created_at) < DATE(?)
            AND status NOT IN ('отменен', 'доставлен')
            ORDER BY created_at ASC
        ''', (cutoff_date,)).fetchall()
        
    except Exception as e:
        print(f"Error getting unpaid orders: {e}")
        orders = []
    finally:
        conn.close()
    
    return orders

# Обновленные маршруты администратора
@app.route('/admin')
@admin_required
def admin():
    conn = get_db_connection()
    products = conn.execute('SELECT p.*, c.name as category_name FROM products p JOIN categories c ON p.category_id = c.id').fetchall()
    categories = conn.execute('SELECT * FROM categories').fetchall()
    orders = conn.execute('SELECT * FROM orders ORDER BY created_at DESC').fetchall()
    users = conn.execute('SELECT * FROM users').fetchall()
    conn.close()
    return render_template('admin.html', products=products, categories=categories, orders=orders, users=users)

@app.route('/add_product', methods=['GET', 'POST'])
@admin_required
def add_product():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        category_id = int(request.form.get('category_id'))
        image = request.form.get('image')
        stock = int(request.form.get('stock', 0))
        
        add_product_to_db(name, description, price, category_id, image, stock)
        flash('Товар успешно добавлен!', 'success')
        return redirect(url_for('admin'))
    
    conn = get_db_connection()
    categories = conn.execute('SELECT * FROM categories WHERE parent_id IS NOT NULL').fetchall()
    conn.close()
    return render_template('add_product.html', categories=categories)

@app.route('/edit_product/<int:product_id>', methods=['GET', 'POST'])
@admin_required
def edit_product(product_id):
    conn = get_db_connection()
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        category_id = int(request.form.get('category_id'))
        image = request.form.get('image')
        stock = int(request.form.get('stock', 0))
        
        update_product_in_db(product_id, name, description, price, category_id, image, stock)
        flash('Товар успешно обновлен!', 'success')
        return redirect(url_for('admin'))
    
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    categories = conn.execute('SELECT * FROM categories WHERE parent_id IS NOT NULL').fetchall()
    conn.close()
    
    if product is None:
        flash('Товар не найден', 'error')
        return redirect(url_for('admin'))
    
    return render_template('edit_product.html', product=product, categories=categories)

@app.route('/delete_product/<int:product_id>')
@admin_required
def delete_product(product_id):
    delete_product_from_db(product_id)
    flash('Товар успешно удален!', 'success')
    return redirect(url_for('admin'))

# маршруты для управления заказами
@app.route('/admin/update_order_status/<int:order_id>', methods=['POST'])
@admin_required
def update_order_status(order_id):
    new_status = request.form.get('status')
    new_payment_status = request.form.get('payment_status')
    
    conn = get_db_connection()
    
    # Формируем запрос обновления
    update_fields = []
    params = []
    
    if new_status:
        update_fields.append("status = ?")
        params.append(new_status)
    
    if new_payment_status:
        update_fields.append("payment_status = ?")
        params.append(new_payment_status)
        
        if new_payment_status == 'оплачен':
            update_fields.append("payment_date = CURRENT_TIMESTAMP")
    
    if not update_fields:
        flash('Не указаны изменения', 'error')
        return redirect(url_for('admin'))
    
    params.append(order_id)
    query = f"UPDATE orders SET {', '.join(update_fields)} WHERE id = ?"
    
    conn.execute(query, params)
    conn.commit()
    
    # Логируем действие
    log_admin_action('update', 'order', order_id, 
                    f"Изменен статус на '{new_status}', оплата: '{new_payment_status}'")
    
    conn.close()
    flash('Статус заказа успешно обновлен', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/delete_order/<int:order_id>')
@admin_required
def delete_order(order_id):
    conn = get_db_connection()
    
    # Сначала получаем информацию о заказе для логов
    order = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
    
    if order:
        # Удаляем элементы заказа
        conn.execute('DELETE FROM order_items WHERE order_id = ?', (order_id,))
        
        # Удаляем сам заказ
        conn.execute('DELETE FROM orders WHERE id = ?', (order_id,))
        
        # Логируем действие
        log_admin_action('delete', 'order', order_id, 
                        f"Удален заказ №{order_id} на сумму {order['total_amount']} руб.")
        
        conn.commit()
        flash('Заказ успешно удален', 'success')
    else:
        flash('Заказ не найден', 'error')
    
    conn.close()
    return redirect(url_for('admin'))

@app.route('/admin/cleanup_unpaid_orders')
@admin_required
def cleanup_unpaid_orders():
    """Удаление неоплаченных заказов старше 3 дней"""
    unpaid_orders = get_unpaid_orders_older_than_days(3)
    
    if not unpaid_orders:
        flash('Нет неоплаченных заказов старше 3 дней', 'info')
        return redirect(url_for('admin'))
    
    conn = get_db_connection()
    deleted_count = 0
    
    for order in unpaid_orders:
        try:
            # Удаляем элементы заказа
            conn.execute('DELETE FROM order_items WHERE order_id = ?', (order['id'],))
            
            # Удаляем сам заказ
            conn.execute('DELETE FROM orders WHERE id = ?', (order['id'],))
            
            # Логируем действие
            log_admin_action('auto_delete', 'order', order['id'], 
                            f"Автоудаление: не оплачен более 3 дней. Сумма: {order['total_amount']} руб.")
            
            deleted_count += 1
        except Exception as e:
            print(f"Error deleting order {order['id']}: {e}")
    
    conn.commit()
    conn.close()
    
    flash(f'Удалено {deleted_count} неоплаченных заказов старше 3 дней', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/order_details/<int:order_id>')
@admin_required
def admin_order_details(order_id):
    """Детальная информация о заказе для администратора"""
    conn = get_db_connection()
    
    order = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
    
    if not order:
        flash('Заказ не найден', 'error')
        return redirect(url_for('admin'))
    
    # Получаем элементы заказа
    order_items = conn.execute('''
        SELECT oi.*, p.image as product_image 
        FROM order_items oi 
        LEFT JOIN products p ON oi.product_id = p.id 
        WHERE oi.order_id = ?
    ''', (order_id,)).fetchall()
    
    conn.close()
    
    return render_template('admin_order_details.html', order=order, order_items=order_items)

# Существующие функции
def add_order_to_db(name, email, phone, address, cart):
    conn = get_db_connection()
    total = sum(item['price'] * item['quantity'] for item in cart.values())
    
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO orders (customer_name, customer_email, customer_phone, customer_address, total_amount)
        VALUES (?, ?, ?, ?, ?)
    ''', (name, email, phone, address, total))
    
    order_id = cursor.lastrowid
    
    for item in cart.values():
        cursor.execute('''
            INSERT INTO order_items (order_id, product_id, product_name, quantity, price)
            VALUES (?, ?, ?, ?, ?)
        ''', (order_id, item['id'], item['name'], item['quantity'], item['price']))
    
    conn.commit()
    conn.close()
    return order_id

def get_order_by_id(order_id):
    conn = get_db_connection()
    order = conn.execute('SELECT * FROM orders WHERE id = ?', (order_id,)).fetchone()
    if order:
        # Получаем элементы заказа
        items = conn.execute('SELECT * FROM order_items WHERE order_id = ?', (order_id,)).fetchall()
        # Преобразуем Row в словарь и добавляем элементы
        order_dict = dict(order)
        order_dict['items'] = [dict(item) for item in items]
    else:
        order_dict = None
    conn.close()
    return order_dict

def get_main_categories():
    conn = get_db_connection()
    categories = conn.execute('SELECT * FROM categories WHERE parent_id IS NULL').fetchall()
    conn.close()
    return categories

def get_subcategories(parent_id):
    conn = get_db_connection()
    subcategories = conn.execute('SELECT * FROM categories WHERE parent_id = ?', (parent_id,)).fetchall()
    conn.close()
    return subcategories

def get_category_with_parent(category_id):
    conn = get_db_connection()
    category = conn.execute('''
        SELECT c.*, p.name as parent_name, p.id as parent_id
        FROM categories c 
        LEFT JOIN categories p ON c.parent_id = p.id 
        WHERE c.id = ?
    ''', (category_id,)).fetchone()
    conn.close()
    return category

@app.context_processor
def utility_processor():
    def get_main_categories_processor():
        return get_main_categories()
    
    def get_subcategories_processor(parent_id):
        return get_subcategories(parent_id)
    
    def is_user_logged_in():
        return 'user_id' in session
    
    def is_user_admin():
        return session.get('is_admin', False)
    
    def get_current_user():
        if 'user_id' in session:
            return get_user_by_id(session['user_id'])
        return None
    
    return dict(
        get_main_categories=get_main_categories_processor,
        get_subcategories=get_subcategories_processor,
        is_user_logged_in=is_user_logged_in,
        is_user_admin=is_user_admin,
        get_current_user=get_current_user
    )

# Существующие маршруты
@app.route('/')
def index():
    conn = get_db_connection()
    products = conn.execute('''
        SELECT p.*, c.name as category_name 
        FROM products p 
        JOIN categories c ON p.category_id = c.id 
        ORDER BY p.created_at DESC 
        LIMIT 8
    ''').fetchall()
    
    main_categories = get_main_categories()
    conn.close()
    
    return render_template('index.html', products=products, main_categories=main_categories)

@app.route('/category/<int:category_id>')
def category(category_id):
    conn = get_db_connection()
    
    # Получаем информацию о категории
    category_info = get_category_with_parent(category_id)
    
    if category_info is None:
        flash('Категория не найдена')
        return redirect(url_for('index'))
    
    # Проверяем, является ли категория основной
    if category_info['parent_id'] is None:
        # Это основная категория - показываем подкатегории
        subcategories = get_subcategories(category_id)
        products = []
    else:
        # Это подкатегория - показываем товары
        subcategories = []
        products = conn.execute('''
            SELECT * FROM products 
            WHERE category_id = ? 
            ORDER BY name
        ''', (category_id,)).fetchall()
    
    conn.close()
    
    return render_template('category.html', 
                         category=category_info, 
                         subcategories=subcategories, 
                         products=products)

@app.route('/product/<int:product_id>')
def product(product_id):
    conn = get_db_connection()
    product = conn.execute('''
        SELECT p.*, c.name as category_name 
        FROM products p 
        JOIN categories c ON p.category_id = c.id 
        WHERE p.id = ?
    ''', (product_id,)).fetchone()
    conn.close()
    
    if product is None:
        flash('Товар не найден')
        return redirect(url_for('index'))
    
    return render_template('product.html', product=product)

@app.route('/search')
def search():
    query_raw = request.args.get('q', '').strip()
    query = query_raw.lower()
    conn = get_db_connection()
    products = []

    if query:
        words = query.split()
        base_sql = '''
            SELECT DISTINCT p.*, c.name AS category_name
            FROM products p
            JOIN categories c ON p.category_id = c.id
        '''
        params = []

        # Если запрос вроде "корм для кошек"
        if "для кошек" in query or "кошек" in query or "кошки" in query:
            products = conn.execute(base_sql + '''
                WHERE LOWER(p.name) LIKE '%кош%' 
                   OR LOWER(p.description) LIKE '%кош%' 
                   OR LOWER(c.name) LIKE '%кош%'
            ''').fetchall()

        elif "для собак" in query or "собак" in query or "собаки" in query:
            products = conn.execute(base_sql + '''
                WHERE LOWER(p.name) LIKE '%собак%' 
                   OR LOWER(p.description) LIKE '%собак%' 
                   OR LOWER(c.name) LIKE '%собак%'
            ''').fetchall()

        elif "для птиц" in query or "птиц" in query or "птицы" in query:
            products = conn.execute(base_sql + '''
                WHERE LOWER(p.name) LIKE '%птиц%' 
                   OR LOWER(p.description) LIKE '%птиц%' 
                   OR LOWER(c.name) LIKE '%птиц%'
            ''').fetchall()

        elif "для грызунов" in query or "грызун" in query:
            products = conn.execute(base_sql + '''
                WHERE LOWER(p.name) LIKE '%грызун%' 
                   OR LOWER(p.description) LIKE '%грызун%' 
                   OR LOWER(c.name) LIKE '%грызун%'
            ''').fetchall()

        else:
            # Общий поиск — если нет указания животного
            phrase = f"%{query}%"
            products = conn.execute(base_sql + '''
                WHERE LOWER(p.name) LIKE ?
                   OR LOWER(p.description) LIKE ?
                   OR LOWER(c.name) LIKE ?
            ''', (phrase, phrase, phrase)).fetchall()

        # Фильтрация по ключевым словам ("корм", "игрушка" и т.п.)
        key_filters = ["корм", "игруш", "лаком", "аксессуар", "наполн", "уход", "гигиен"]
        for k in key_filters:
            if k in query:
                products = [p for p in products if k in p['name'].lower() 
                            or k in p['description'].lower() 
                            or k in p['category_name'].lower()]
                break  # как только нашли категорию фильтра — останавливаем

    conn.close()
    return render_template('search.html', products=products, query=query_raw)

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity', 1))
    
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    
    if product:
        cart = session.get('cart', {})
        if product_id in cart:
            cart[product_id]['quantity'] += quantity
        else:
            cart[product_id] = {
                'id': product['id'],
                'name': product['name'],
                'price': float(product['price']),
                'quantity': quantity,
                'image': product['image']
            }
        session['cart'] = cart
        flash(f'{product["name"]} добавлен в корзину!', 'success')
    
    return redirect(request.referrer or url_for('index'))

@app.route('/cart')
def cart():
    cart = session.get('cart', {})
    total = sum(item['price'] * item['quantity'] for item in cart.values())
    return render_template('cart.html', cart=cart, total=total)

@app.route('/update_cart', methods=['POST'])
def update_cart():
    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity', 0))
    
    cart = session.get('cart', {})
    
    if quantity <= 0:
        if product_id in cart:
            del cart[product_id]
    else:
        if product_id in cart:
            cart[product_id]['quantity'] = quantity
    
    session['cart'] = cart
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    cart = session.get('cart', {})
    if not cart:
        flash('Корзина пуста', 'error')
        return redirect(url_for('cart'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        
        if not all([name, email, phone, address]):
            flash('Пожалуйста, заполните все поля', 'error')
            return render_template('checkout.html', cart=cart, total=sum(item['price'] * item['quantity'] for item in cart.values()))
        
        order_id = add_order_to_db(name, email, phone, address, cart)
        
        # Очищаем корзину после оформления заказа
        session.pop('cart', None)
        
        flash(f'Заказ №{order_id} успешно оформлен!', 'success')
        return redirect(url_for('order_tracking', order_id=order_id))
    
    total = sum(item['price'] * item['quantity'] for item in cart.values())
    return render_template('checkout.html', cart=cart, total=total)

@app.route('/order_tracking/<int:order_id>')
def order_tracking(order_id):
    order = get_order_by_id(order_id)
    if order:
        return render_template('order_tracking.html', order=order)
    else:
        flash('Заказ не найден', 'error')
        return redirect(url_for('tracking_search'))

@app.route('/tracking_search', methods=['GET', 'POST'])
def tracking_search():
    if request.method == 'POST':
        order_id = request.form.get('order_id')
        return redirect(url_for('order_tracking', order_id=order_id))
    
    return render_template('tracking_search.html')

# Маршрут для принудительной инициализации БД
@app.route('/init_db')
def init_db_route():
    init_db()
    return "База данных инициализирована! <a href='/'>На главную</a>"

if __name__ == '__main__':
    # Инициализируем БД при запуске
    init_db()
    app.run(debug=True)