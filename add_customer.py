import uuid
import os
from datetime import datetime
from db.connection import get_connection, release_connection

class CustomerManagementSystem:
    def __init__(self):
        self.conn = get_connection()
        if not self.conn:
            raise ConnectionError("Could not establish database connection.")

    def add_customer(self, customer_id, table_id, waiter_id, arrival_time, order_items, party_size=2):
        """
        Adds a new customer visit and their associated orders with validation and duplicate prevention.
        
        Args:
            customer_id (str): Unique identifier (e.g., CUST-011)
            table_id (int): ID of the restaurant table
            waiter_id (int): ID of the assigned staff member
            arrival_time (datetime): Timestamp of arrival
            order_items (list): List of dicts with {name, quantity, price}
            party_size (int): Number of people in the party
        """
        if not self.conn:
            return {"status": "error", "message": "Database connection lost."}

        # 1. Validation Checks
        if not customer_id or not table_id or not waiter_id or not arrival_time:
            return {"status": "error", "message": "Missing required fields."}

        cur = self.conn.cursor()
        
        try:
            # 2. Duplicate Prevention: Check if customer ID already exists for the day
            cur.execute("""
                SELECT visit_id FROM customer_visit 
                WHERE temp_customer_id = %s AND DATE(arrived_at) = DATE(%s)
            """, (customer_id, arrival_time))
            
            if cur.fetchone():
                return {"status": "error", "message": f"Customer ID {customer_id} already exists for this date."}

            # 3. Integrity Check: Ensure table and waiter exist
            cur.execute("SELECT table_id FROM restaurant_table WHERE table_id = %s", (table_id,))
            if not cur.fetchone():
                return {"status": "error", "message": f"Table ID {table_id} does not exist."}

            cur.execute("SELECT staff_id FROM staff WHERE staff_id = %s AND role = 'waiter'", (waiter_id,))
            if not cur.fetchone():
                return {"status": "error", "message": f"Waiter ID {waiter_id} does not exist or is not a waiter."}

            # 4. Data Insertion
            visit_id = str(uuid.uuid4())
            
            # Insert Visit
            cur.execute("""
                INSERT INTO customer_visit (visit_id, temp_customer_id, table_id, arrived_at, seated_at, party_size, assigned_waiter_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (visit_id, customer_id, table_id, arrival_time, arrival_time, party_size, waiter_id))

            # Insert Order
            order_id = str(uuid.uuid4())
            total_amount = sum(item['quantity'] * item['price'] for item in order_items)
            
            cur.execute("""
                INSERT INTO orders (order_id, visit_id, order_time, total_amount, order_status, pos_reference_id)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (order_id, visit_id, arrival_time, total_amount, 'served', f"POS-{customer_id}"))

            # Insert Order Items
            for item in order_items:
                cur.execute("""
                    INSERT INTO order_item (order_item_id, order_id, item_name, quantity, unit_price)
                    VALUES (%s, %s, %s, %s, %s)
                """, (str(uuid.uuid4()), order_id, item['name'], item['quantity'], item['price']))

            self.conn.commit()
            return {"status": "success", "message": f"Customer {customer_id} added successfully!"}

        except Exception as e:
            self.conn.rollback()
            return {"status": "error", "message": f"Database operation failed: {str(e)}"}
        finally:
            cur.close()

    def close(self):
        if self.conn:
            release_connection(self.conn)
            self.conn = None

def main():
    print("--- Customer Management System ---")
    
    try:
        cms = CustomerManagementSystem()
        
        # Data from user request
        customer_id = "CUST-011"
        table_id = 3
        waiter_id = 2
        arrival_time = datetime(2026, 5, 12, 14, 0, 0)
        order_items = [
            {"name": "Chicken Karahi", "quantity": 2, "price": 650.0}
        ]
        
        result = cms.add_customer(customer_id, table_id, waiter_id, arrival_time, order_items)
        
        if result["status"] == "success":
            print(f"[SUCCESS] {result['message']}")
        else:
            print(f"[ERROR] {result['message']}")
            
        cms.close()
        
    except Exception as e:
        print(f"[INIT ERROR] {e}")

if __name__ == "__main__":
    main()
