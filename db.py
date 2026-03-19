"""db.py — MySQL connection helper using mysql-connector-python"""
import mysql.connector
from mysql.connector import pooling
from flask import g, current_app


_pool = None


def init_app(app):
    global _pool
    _pool = pooling.MySQLConnectionPool(
        pool_name="cms_pool",
        pool_size=10,
        host=app.config["MYSQL_HOST"],
        user=app.config["MYSQL_USER"],
        password=app.config["MYSQL_PASSWORD"],
        database=app.config["MYSQL_DB"],
        charset=app.config["MYSQL_CHARSET"],
        autocommit=False,
    )
    app.teardown_appcontext(close_db)


def get_db():
    if "db" not in g:
        g.db = _pool.get_connection()
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql: str, params=(), one=False, commit=False):
    """Run a query and return dict rows."""
    conn   = get_db()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(sql, params)
    if commit:
        conn.commit()
        result = cursor.lastrowid
    elif one:
        result = cursor.fetchone()
    else:
        result = cursor.fetchall()
    cursor.close()
    return result
