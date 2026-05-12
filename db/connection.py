import os
import psycopg2
from psycopg2 import pool
from dotenv import load_dotenv

load_dotenv()

class DatabaseManager:
    _pool = None

    @classmethod
    def get_pool(cls):
        if cls._pool is None:
            try:
                cls._pool = pool.SimpleConnectionPool(
                    1, 10, # min and max connections
                    host=os.getenv("DB_HOST"),
                    port=os.getenv("DB_PORT"),
                    dbname=os.getenv("DB_NAME"),
                    user=os.getenv("DB_USER"),
                    password=os.getenv("DB_PASSWORD")
                )
                print("Database connection pool created successfully.")
            except Exception as e:
                print(f"Error creating connection pool: {e}")
                return None
        return cls._pool

    @classmethod
    def get_connection(cls):
        pool = cls.get_pool()
        if pool:
            return pool.getconn()
        return None

    @classmethod
    def release_connection(cls, conn):
        if cls._pool and conn:
            cls._pool.putconn(conn)

    @classmethod
    def close_all_connections(cls):
        if cls._pool:
            cls._pool.closeall()

def get_connection():
    """Wrapper for backward compatibility"""
    return DatabaseManager.get_connection()

def release_connection(conn):
    """Utility to release connection back to pool"""
    DatabaseManager.release_connection(conn)

def close_all_connections():
    """Utility to close all connections in the pool"""
    DatabaseManager.close_all_connections()
