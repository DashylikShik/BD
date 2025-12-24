import sqlite3
from datetime import datetime, timedelta

def migrate_orders_table():
    conn = sqlite3.connect('petshop.db')
    cursor = conn.cursor()
    
    try:
        # Проверяем существующие колонки в orders
        cursor.execute("PRAGMA table_info(orders)")
        columns = [column[1] for column in cursor.fetchall()]
        print("Текущие колонки orders:", columns)
        
        # Добавляем колонки, если их нет
        if 'payment_status' not in columns:
            cursor.execute("ALTER TABLE orders ADD COLUMN payment_status VARCHAR(50) DEFAULT 'не оплачен'")
            print("Добавлена колонка payment_status")
            
        if 'payment_date' not in columns:
            cursor.execute("ALTER TABLE orders ADD COLUMN payment_date TIMESTAMP")
            print("Добавлена колонка payment_date")
        
        # Создаем таблицу для логирования действий администратора
        cursor.execute('''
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
        print("Создана таблица admin_actions_log")
        
        conn.commit()
        print("Миграция успешно выполнена!")
        
    except Exception as e:
        print(f"Ошибка: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    migrate_orders_table()