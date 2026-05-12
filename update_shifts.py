from db.connection import get_connection

def update_schema_with_shifts():
    conn = get_connection()
    if not conn:
        print("Failed to connect to the database.")
        return

    cur = conn.cursor()
    
    try:
        print("Creating shift and staff_shift tables...")
        
        # 1. Create shift table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS shift ( 
                shift_id   SERIAL PRIMARY KEY, 
                shift_name VARCHAR(50) NOT NULL, 
                start_time TIME NOT NULL, 
                end_time   TIME NOT NULL 
            );
        """)

        # 2. Create staff_shift table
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

        # 3. Alter customer_visit table
        print("Adding shift_id to customer_visit...")
        cur.execute("""
            ALTER TABLE customer_visit 
            ADD COLUMN IF NOT EXISTS shift_id INTEGER REFERENCES shift(shift_id);
        """)

        # 4. Insert shifts
        print("Inserting shifts...")
        cur.execute("""
            INSERT INTO shift (shift_name, start_time, end_time) VALUES 
                ('morning', '08:00', '16:00'), 
                ('evening', '16:00', '00:00')
            ON CONFLICT DO NOTHING;
        """)

        # 5. Assign staff to shifts
        print("Assigning staff to shifts...")
        cur.execute("""
            INSERT INTO staff_shift (staff_id, shift_id, shift_date) VALUES 
                (1, 1, CURRENT_DATE), 
                (2, 1, CURRENT_DATE), 
                (3, 2, CURRENT_DATE), 
                (4, 2, CURRENT_DATE)
            ON CONFLICT DO NOTHING;
        """)

        conn.commit()
        print("All shift-related SQL changes applied successfully!")

    except Exception as e:
        conn.rollback()
        print(f"Error applying shift SQL: {e}")
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    update_schema_with_shifts()
