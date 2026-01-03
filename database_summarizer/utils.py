# utils.py
import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
from faker import Faker
import json
from typing import List, Dict, Any

def create_sample_database(db_path: str = 'sample_data.db'):
    """创建示例SQLite数据库用于测试"""
    print("创建示例数据库...")
    
    # 删除已存在的数据库
    import os
    if os.path.exists(db_path):
        os.remove(db_path)
    
    # 连接到SQLite数据库
    conn = sqlite3.connect(db_path)
    
    # 创建示例表
    create_tables_sql = """
    -- 用户表
    CREATE TABLE users (
        user_id INTEGER PRIMARY KEY,
        username VARCHAR(50) NOT NULL UNIQUE,
        email VARCHAR(100) NOT NULL,
        age INTEGER,
        city VARCHAR(50),
        signup_date DATE NOT NULL,
        is_active BOOLEAN DEFAULT 1,
        credit_score DECIMAL(5,2)
    );
    
    -- 订单表
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        user_id INTEGER,
        order_date DATETIME NOT NULL,
        total_amount DECIMAL(10,2) NOT NULL,
        status VARCHAR(20) CHECK(status IN ('pending', 'shipped', 'delivered', 'cancelled')),
        payment_method VARCHAR(30),
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    );
    
    -- 产品表
    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY,
        product_name VARCHAR(100) NOT NULL,
        category VARCHAR(50) NOT NULL,
        price DECIMAL(10,2) NOT NULL,
        stock_quantity INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- 订单详情表
    CREATE TABLE order_items (
        item_id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price DECIMAL(10,2) NOT NULL,
        discount DECIMAL(5,2) DEFAULT 0.00,
        FOREIGN KEY (order_id) REFERENCES orders(order_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    );
    
    -- 日志表
    CREATE TABLE activity_logs (
        log_id INTEGER PRIMARY KEY,
        user_id INTEGER,
        activity_type VARCHAR(50),
        activity_data TEXT,
        ip_address VARCHAR(45),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
    
    # 执行创建表语句
    conn.executescript(create_tables_sql)
    
    # 生成测试数据
    fake = Faker()
    
    # 生成用户数据
    print("生成用户数据...")
    users_data = []
    cities = ['北京', '上海', '广州', '深圳', '杭州', '成都', '武汉', '南京', '西安', '重庆']
    
    for i in range(1, 101):
        users_data.append((
            i,
            fake.user_name(),
            fake.email(),
            random.randint(18, 70),
            random.choice(cities),
            fake.date_between(start_date='-2y', end_date='today'),
            random.choice([0, 1]),
            round(random.uniform(300, 850), 2)
        ))
    
    # 插入用户数据
    conn.executemany("""
        INSERT INTO users (user_id, username, email, age, city, signup_date, is_active, credit_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, users_data)
    
    # 生成产品数据
    print("生成产品数据...")
    products_data = []
    categories = ['电子产品', '家用电器', '服装鞋帽', '食品饮料', '图书音像', '美妆个护', '运动户外', '家居生活']
    
    for i in range(1, 51):
        products_data.append((
            i,
            fake.catch_phrase(),
            random.choice(categories),
            round(random.uniform(10, 5000), 2),
            random.randint(0, 1000)
        ))
    
    # 插入产品数据
    conn.executemany("""
        INSERT INTO products (product_id, product_name, category, price, stock_quantity)
        VALUES (?, ?, ?, ?, ?)
    """, products_data)
    
    # 生成订单数据
    print("生成订单数据...")
    orders_data = []
    statuses = ['pending', 'shipped', 'delivered', 'cancelled']
    payment_methods = ['credit_card', 'alipay', 'wechat_pay', 'paypal', 'cash']
    
    for i in range(1, 501):
        orders_data.append((
            i,
            random.randint(1, 100),  # user_id
            fake.date_time_between(start_date='-1y', end_date='now'),
            round(random.uniform(50, 10000), 2),
            random.choice(statuses),
            random.choice(payment_methods)
        ))
    
    # 插入订单数据
    conn.executemany("""
        INSERT INTO orders (order_id, user_id, order_date, total_amount, status, payment_method)
        VALUES (?, ?, ?, ?, ?, ?)
    """, orders_data)
    
    # 生成订单详情数据
    print("生成订单详情数据...")
    order_items_data = []
    item_id = 1
    
    for order_id in range(1, 501):
        num_items = random.randint(1, 5)
        for _ in range(num_items):
            order_items_data.append((
                item_id,
                order_id,
                random.randint(1, 50),  # product_id
                random.randint(1, 10),  # quantity
                round(random.uniform(10, 2000), 2),  # unit_price
                round(random.uniform(0, 30), 2)  # discount
            ))
            item_id += 1
    
    # 插入订单详情数据
    conn.executemany("""
        INSERT INTO order_items (item_id, order_id, product_id, quantity, unit_price, discount)
        VALUES (?, ?, ?, ?, ?, ?)
    """, order_items_data)
    
    # 生成日志数据
    print("生成活动日志数据...")
    logs_data = []
    activity_types = ['login', 'logout', 'view_product', 'add_to_cart', 'purchase', 'search', 'view_profile']
    
    for i in range(1, 1001):
        # 添加一些空值以测试缺失值处理
        user_id = random.randint(1, 100) if random.random() > 0.1 else None
        activity_data = json.dumps({'page': random.randint(1, 100)}) if random.random() > 0.2 else None
        
        logs_data.append((
            i,
            user_id,
            random.choice(activity_types),
            activity_data,
            fake.ipv4() if random.random() > 0.3 else None,
            fake.date_time_between(start_date='-30d', end_date='now')
        ))
    
    # 插入日志数据
    conn.executemany("""
        INSERT INTO activity_logs (log_id, user_id, activity_type, activity_data, ip_address, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, logs_data)
    
    # 创建一些索引
    print("创建索引...")
    conn.executescript("""
        CREATE INDEX idx_users_city ON users(city);
        CREATE INDEX idx_users_signup_date ON users(signup_date);
        CREATE INDEX idx_orders_user_id ON orders(user_id);
        CREATE INDEX idx_orders_order_date ON orders(order_date);
        CREATE INDEX idx_order_items_order_id ON order_items(order_id);
        CREATE INDEX idx_order_items_product_id ON order_items(product_id);
        CREATE INDEX idx_products_category ON products(category);
        CREATE INDEX idx_activity_logs_user_id ON activity_logs(user_id);
        CREATE INDEX idx_activity_logs_created_at ON activity_logs(created_at);
    """)
    
    # 提交事务
    conn.commit()
    conn.close()
    
    print(f"示例数据库已创建: {db_path}")
    print("包含以下数据:")
    print("  - users: 100 行")
    print("  - products: 50 行")
    print("  - orders: 500 行")
    print("  - order_items: ~2000 行")
    print("  - activity_logs: 1000 行")
    
    return db_path