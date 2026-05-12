from db.connection import get_connection

def create_tables():
    conn = get_connection()
    if not conn:
        print("Failed to connect to database for schema creation.")
        return
    
    cur = conn.cursor()
    
    try:
        print("Dropping existing tables if they exist...")
        cur.execute("""
            DROP TABLE IF EXISTS notification_log CASCADE;
            DROP TABLE IF EXISTS cv_event CASCADE;
            DROP TABLE IF EXISTS table_status_event CASCADE;
            DROP TABLE IF EXISTS waiter_interaction CASCADE;
            DROP TABLE IF EXISTS kitchen_order CASCADE;
            DROP TABLE IF EXISTS order_item CASCADE;
            DROP TABLE IF EXISTS orders CASCADE;
            DROP TABLE IF EXISTS customer_seat_assignment CASCADE;
            DROP TABLE IF EXISTS customer_visit CASCADE;
            DROP TABLE IF EXISTS staff_shift CASCADE;
            DROP TABLE IF EXISTS staff CASCADE;
            DROP TABLE IF EXISTS table_camera_map CASCADE;
            DROP TABLE IF EXISTS camera CASCADE;
            DROP TABLE IF EXISTS seat CASCADE;
            DROP TABLE IF EXISTS restaurant_table CASCADE;
            DROP TABLE IF EXISTS shift CASCADE;
        """)

        print("Creating tables...")
        
        # 1. restaurant_table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS restaurant_table (
                table_id SERIAL PRIMARY KEY,
                table_number INTEGER NOT NULL,
                seats INTEGER NOT NULL,
                centroid_x FLOAT,
                centroid_y FLOAT,
                polygon TEXT
            );
        """)

        # 1.5 shift
        cur.execute("""
            CREATE TABLE IF NOT EXISTS shift ( 
                shift_id   SERIAL PRIMARY KEY, 
                shift_name VARCHAR(50) NOT NULL, 
                start_time TIME NOT NULL, 
                end_time   TIME NOT NULL 
            );
        """)

        # 2. seat
        cur.execute("""
            CREATE TABLE IF NOT EXISTS seat (
                seat_id SERIAL PRIMARY KEY,
                table_id INTEGER REFERENCES restaurant_table(table_id),
                seat_number INTEGER NOT NULL,
                pos_x FLOAT,
                pos_y FLOAT
            );
        """)

        # 3. camera
        cur.execute("""
            CREATE TABLE IF NOT EXISTS camera (
                camera_id TEXT PRIMARY KEY,
                location_desc TEXT,
                ip_address TEXT,
                is_active BOOLEAN DEFAULT TRUE
            );
        """)

        # 4. table_camera_map
        cur.execute("""
            CREATE TABLE IF NOT EXISTS table_camera_map (
                table_id INTEGER REFERENCES restaurant_table(table_id),
                camera_id TEXT REFERENCES camera(camera_id),
                PRIMARY KEY (table_id, camera_id)
            );
        """)

        # 5. staff
        cur.execute("""
            CREATE TABLE IF NOT EXISTS staff (
                staff_id SERIAL PRIMARY KEY,
                external_id TEXT,
                name TEXT NOT NULL,
                role TEXT,
                phone TEXT,
                is_active BOOLEAN DEFAULT TRUE
            );
        """)

        # 5.5 staff_shift
        cur.execute("""
            CREATE TABLE IF NOT EXISTS staff_shift ( 
                id         SERIAL PRIMARY KEY, 
                staff_id   INTEGER NOT NULL, 
                shift_id   INTEGER NOT NULL, 
                shift_date DATE NOT NULL, 
                CONSTRAINT fk_ss_staff 
                    FOREIGN KEY (staff_id) REFERENCES staff(staff_id) ON DELETE CASCADE, 
                CONSTRAINT fk_ss_shift 
                    FOREIGN KEY (shift_id) REFERENCES shift(shift_id) ON DELETE CASCADE 
            );
        """)

        # 6. customer_visit
        cur.execute("""
            CREATE TABLE IF NOT EXISTS customer_visit (
                visit_id UUID PRIMARY KEY,
                temp_customer_id TEXT,
                table_id INTEGER REFERENCES restaurant_table(table_id),
                arrived_at TIMESTAMP,
                seated_at TIMESTAMP,
                left_at TIMESTAMP,
                party_size INTEGER,
                assigned_waiter_id INTEGER REFERENCES staff(staff_id),
                shift_id INTEGER REFERENCES shift(shift_id)
            );
        """)

        # 7. customer_seat_assignment
        cur.execute("""
            CREATE TABLE IF NOT EXISTS customer_seat_assignment (
                assignment_id UUID PRIMARY KEY,
                visit_id UUID REFERENCES customer_visit(visit_id),
                seat_id INTEGER REFERENCES seat(seat_id),
                vision_track_id INTEGER,
                first_seen TIMESTAMP,
                last_seen TIMESTAMP
            );
        """)

        # 8. orders
        cur.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id UUID PRIMARY KEY,
                visit_id UUID REFERENCES customer_visit(visit_id),
                seat_id INTEGER REFERENCES seat(seat_id),
                order_time TIMESTAMP,
                total_amount DECIMAL(10, 2),
                order_status TEXT,
                pos_reference_id TEXT
            );
        """)

        # 9. order_item
        cur.execute("""
            CREATE TABLE IF NOT EXISTS order_item (
                order_item_id UUID PRIMARY KEY,
                order_id UUID REFERENCES orders(order_id),
                item_name TEXT,
                quantity INTEGER,
                unit_price DECIMAL(10, 2)
            );
        """)

        # 10. kitchen_order
        cur.execute("""
            CREATE TABLE IF NOT EXISTS kitchen_order (
                kitchen_order_id UUID PRIMARY KEY,
                order_id UUID REFERENCES orders(order_id),
                status TEXT,
                started_at TIMESTAMP,
                completed_at TIMESTAMP
            );
        """)

        # 11. waiter_interaction
        cur.execute("""
            CREATE TABLE IF NOT EXISTS waiter_interaction (
                interaction_id UUID PRIMARY KEY,
                visit_id UUID REFERENCES customer_visit(visit_id),
                staff_id INTEGER REFERENCES staff(staff_id),
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                interaction_type TEXT,
                distance FLOAT
            );
        """)

        # 12. table_status_event
        cur.execute("""
            CREATE TABLE IF NOT EXISTS table_status_event (
                event_id UUID PRIMARY KEY,
                table_id INTEGER REFERENCES restaurant_table(table_id),
                status TEXT,
                timestamp TIMESTAMP,
                confidence FLOAT
            );
        """)

        # 13. cv_event
        cur.execute("""
            CREATE TABLE IF NOT EXISTS cv_event (
                event_id UUID PRIMARY KEY,
                camera_id TEXT REFERENCES camera(camera_id),
                event_type TEXT,
                timestamp TIMESTAMP,
                raw_payload TEXT
            );
        """)

        # 14. notification_log
        cur.execute("""
            CREATE TABLE IF NOT EXISTS notification_log (
                notification_id UUID PRIMARY KEY,
                visit_id UUID REFERENCES customer_visit(visit_id),
                type TEXT,
                message TEXT,
                sent_at TIMESTAMP
            );
        """)

        conn.commit()
        print("All tables created successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"Error creating tables: {e}")
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    create_tables()
