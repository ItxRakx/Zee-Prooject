import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import uuid
import random
from datetime import datetime, timedelta
from db.connection import get_connection

# -----------------------------------------
# HELPERS
# -----------------------------------------
def uid():
    return str(uuid.uuid4())

def rand_time(start_hour=10, end_hour=22):
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    hour = random.randint(start_hour, end_hour)
    minute = random.randint(0, 59)
    return today + timedelta(hours=hour, minutes=minute)

# -----------------------------------------
# SEED FUNCTIONS
# -----------------------------------------

def seed_restaurant_tables(cur):
    print("Seeding restaurant_table...")
    tables = [
        (1, 4, 5.0, 3.0),
        (2, 2, 10.0, 3.0),
        (3, 6, 15.0, 5.0),
        (4, 4, 5.0, 10.0),
        (5, 8, 12.0, 10.0),
    ]
    table_ids = []
    for (number, seats, cx, cy) in tables:
        cur.execute("""
            INSERT INTO restaurant_table (table_number, seats, centroid_x, centroid_y, polygon)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING table_id
        """, (number, seats, cx, cy, '{}'))
        table_ids.append(cur.fetchone()[0])
    print(f"  [OK] {len(table_ids)} tables inserted")
    return table_ids


def seed_seats(cur, table_ids):
    print("Seeding seats...")
    seat_ids = []
    for table_id in table_ids:
        cur.execute("SELECT seats FROM restaurant_table WHERE table_id = %s", (table_id,))
        num_seats = cur.fetchone()[0]
        for s in range(1, num_seats + 1):
            cur.execute("""
                INSERT INTO seat (table_id, seat_number, pos_x, pos_y)
                VALUES (%s, %s, %s, %s)
                RETURNING seat_id
            """, (table_id, s, round(random.uniform(1, 20), 1), round(random.uniform(1, 20), 1)))
            seat_ids.append((table_id, cur.fetchone()[0]))
    print(f"  [OK] {len(seat_ids)} seats inserted")
    return seat_ids


def seed_cameras(cur):
    print("Seeding cameras...")
    cameras = [
        ("CAM-001", "Main Entrance Zone",   "192.168.1.101"),
        ("CAM-002", "Center Dining Area",   "192.168.1.102"),
        ("CAM-003", "Back/Private Section", "192.168.1.103"),
    ]
    camera_ids = []
    for (cid, desc, ip) in cameras:
        cur.execute("""
            INSERT INTO camera (camera_id, location_desc, ip_address, is_active)
            VALUES (%s, %s, %s, TRUE)
        """, (cid, desc, ip))
        camera_ids.append(cid)
    print(f"  [OK] {len(camera_ids)} cameras inserted")
    return camera_ids


def seed_table_camera_map(cur, table_ids, camera_ids):
    print("Seeding table_camera_map...")
    count = 0
    for i, table_id in enumerate(table_ids):
        camera_id = camera_ids[i % len(camera_ids)]
        cur.execute("""
            INSERT INTO table_camera_map (table_id, camera_id)
            VALUES (%s, %s)
        """, (table_id, camera_id))
        count += 1
    print(f"  [OK] {count} mappings inserted")


def seed_staff(cur):
    print("Seeding staff...")
    staff_list = [
        ("EXT-001", "Ali Hassan",     "waiter",   "+92-300-1111111"),
        ("EXT-002", "Bilal Ahmed",    "waiter",   "+92-300-2222222"),
        ("EXT-003", "Usman Khan",     "waiter",   "+92-300-3333333"),
        ("EXT-004", "Hamza Raza",     "waiter",   "+92-300-4444444"),
        ("EXT-005", "Sara Malik",     "manager",  "+92-300-5555555"),
        ("EXT-006", "Zara Noor",      "kitchen",  "+92-300-6666666"),
        ("EXT-007", "Kamran Sheikh",  "kitchen",  "+92-300-7777777"),
        ("EXT-008", "Hina Butt",      "host",     "+92-300-8888888"),
    ]
    staff_ids = []
    for (ext_id, name, role, phone) in staff_list:
        cur.execute("""
            INSERT INTO staff (external_id, name, role, phone, is_active)
            VALUES (%s, %s, %s, %s, TRUE)
            RETURNING staff_id
        """, (ext_id, name, role, phone))
        staff_ids.append(cur.fetchone()[0])
    print(f"  [OK] {len(staff_ids)} staff inserted")
    return staff_ids


def seed_customer_visits(cur, table_ids, staff_ids):
    print("Seeding customer_visits...")
    waiter_ids = staff_ids[:4]  # first 4 are waiters
    visit_ids = []
    for i in range(10):
        table_id   = random.choice(table_ids)
        waiter_id  = random.choice(waiter_ids)
        arrived    = rand_time(10, 20)
        seated     = arrived + timedelta(minutes=random.randint(2, 10))
        left       = seated  + timedelta(minutes=random.randint(30, 90))
        party_size = random.randint(1, 6)
        temp_id    = f"CUST-{i+1:03d}"

        cur.execute("""
            INSERT INTO customer_visit
                (visit_id, temp_customer_id, table_id, arrived_at, seated_at,
                 left_at, party_size, assigned_waiter_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (uid(), temp_id, table_id, arrived, seated, left, party_size, waiter_id))

        # Get the visit_id we just inserted
        cur.execute("SELECT visit_id FROM customer_visit WHERE temp_customer_id = %s", (temp_id,))
        visit_ids.append((cur.fetchone()[0], table_id, seated))

    print(f"  [OK] 10 customer visits inserted")
    return visit_ids


def seed_seat_assignments(cur, visit_ids, seat_ids):
    print("Seeding customer_seat_assignments...")
    count = 0
    for (visit_id, table_id, seated_at) in visit_ids:
        table_seats = [sid for (tid, sid) in seat_ids if tid == table_id]
        chosen_seats = random.sample(table_seats, min(2, len(table_seats)))
        for seat_id in chosen_seats:
            first_seen = seated_at
            last_seen  = seated_at + timedelta(minutes=random.randint(20, 80))
            cur.execute("""
                INSERT INTO customer_seat_assignment
                    (assignment_id, visit_id, seat_id, vision_track_id, first_seen, last_seen)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (uid(), visit_id, seat_id, random.randint(100, 999), first_seen, last_seen))
            count += 1
    print(f"  [OK] {count} seat assignments inserted")


def seed_orders(cur, visit_ids, seat_ids):
    print("Seeding orders + order_items + kitchen_orders...")
    menu = [
        ("Chicken Karahi",   650.0),
        ("Mutton Biryani",   550.0),
        ("Beef Burger",      350.0),
        ("Masala Fries",     180.0),
        ("Mango Shake",      150.0),
        ("Garlic Bread",     120.0),
        ("Pasta Alfredo",    420.0),
        ("Seekh Kebab",      480.0),
    ]
    statuses = ["placed", "preparing", "ready", "served", "cancelled"]
    order_ids = []

    for (visit_id, table_id, seated_at) in visit_ids:
        order_time   = seated_at + timedelta(minutes=random.randint(5, 15))
        num_items    = random.randint(1, 4)
        chosen_items = random.sample(menu, num_items)
        total        = sum(price * random.randint(1, 3) for (_, price) in chosen_items)
        status       = random.choice(statuses)
        pos_ref      = f"POS-{random.randint(10000, 99999)}"
        order_id     = uid()

        table_seats  = [sid for (tid, sid) in seat_ids if tid == table_id]
        seat_id      = random.choice(table_seats) if table_seats else None

        cur.execute("""
            INSERT INTO orders
                (order_id, visit_id, seat_id, order_time, total_amount,
                 order_status, pos_reference_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (order_id, visit_id, seat_id, order_time, round(total, 2), status, pos_ref))
        order_ids.append((order_id, order_time, status))

        # Order items
        for (item_name, unit_price) in chosen_items:
            qty = random.randint(1, 3)
            cur.execute("""
                INSERT INTO order_item (order_item_id, order_id, item_name, quantity, unit_price)
                VALUES (%s, %s, %s, %s, %s)
            """, (uid(), order_id, item_name, qty, unit_price))

        # Kitchen order
        k_status    = "completed" if status == "served" else "in_progress"
        started_at  = order_time + timedelta(minutes=2)
        completed_at = started_at + timedelta(minutes=random.randint(10, 25)) if k_status == "completed" else None
        cur.execute("""
            INSERT INTO kitchen_order
                (kitchen_order_id, order_id, status, started_at, completed_at)
            VALUES (%s, %s, %s, %s, %s)
        """, (uid(), order_id, k_status, started_at, completed_at))

    print(f"  [OK] {len(order_ids)} orders + items + kitchen orders inserted")


def seed_waiter_interactions(cur, visit_ids, staff_ids):
    print("Seeding waiter_interactions...")
    waiter_ids   = staff_ids[:4]
    types        = ["greeting", "order_taking", "food_delivery", "check_in", "bill_request"]
    count        = 0
    for (visit_id, table_id, seated_at) in visit_ids:
        for _ in range(random.randint(2, 4)):
            start = seated_at + timedelta(minutes=random.randint(0, 50))
            end   = start + timedelta(minutes=random.randint(1, 5))
            cur.execute("""
                INSERT INTO waiter_interaction
                    (interaction_id, visit_id, staff_id, start_time,
                     end_time, interaction_type, distance)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (uid(), visit_id, random.choice(waiter_ids),
                  start, end, random.choice(types), round(random.uniform(0.5, 3.0), 2)))
            count += 1
    print(f"  [OK] {count} waiter interactions inserted")


def seed_table_status_events(cur, table_ids):
    print("Seeding table_status_events...")
    statuses = ["empty", "occupied", "reserved", "dirty"]
    count    = 0
    for table_id in table_ids:
        for _ in range(3):
            cur.execute("""
                INSERT INTO table_status_event
                    (event_id, table_id, status, timestamp, confidence)
                VALUES (%s, %s, %s, %s, %s)
            """, (uid(), table_id, random.choice(statuses),
                  rand_time(9, 22), round(random.uniform(0.75, 0.99), 2)))
            count += 1
    print(f"  [OK] {count} table status events inserted")


def seed_cv_events(cur, camera_ids):
    print("Seeding cv_events...")
    event_types = ["person_detected", "table_occupied", "table_cleared", "motion_detected"]
    count       = 0
    for camera_id in camera_ids:
        for _ in range(5):
            cur.execute("""
                INSERT INTO cv_event
                    (event_id, camera_id, event_type, timestamp, raw_payload)
                VALUES (%s, %s, %s, %s, %s)
            """, (uid(), camera_id, random.choice(event_types),
                  rand_time(9, 22), '{"confidence": 0.95, "objects": ["person"]}'))
            count += 1
    print(f"  [OK] {count} CV events inserted")


def seed_notifications(cur, visit_ids):
    print("Seeding notification_logs...")
    notif_types = ["long_wait", "order_ready", "waiter_needed", "table_cleared"]
    messages    = {
        "long_wait":      "Customer waiting for more than 15 minutes",
        "order_ready":    "Order is ready to be served",
        "waiter_needed":  "Customer is signaling for waiter",
        "table_cleared":  "Table has been cleared and is ready",
    }
    count = 0
    for (visit_id, table_id, seated_at) in visit_ids:
        ntype = random.choice(notif_types)
        cur.execute("""
            INSERT INTO notification_log
                (notification_id, visit_id, type, message, sent_at)
            VALUES (%s, %s, %s, %s, %s)
        """, (uid(), visit_id, ntype, messages[ntype],
              seated_at + timedelta(minutes=random.randint(5, 30))))
        count += 1
    print(f"  [OK] {count} notifications inserted")


# ─────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────
def main():
    print("\nStarting seed process...\n")
    conn = get_connection()
    if conn is None:
        print("Error: Could not establish database connection. Exiting.")
        return
    cur  = conn.cursor()

    try:
        # Clear existing data before seeding to avoid UniqueViolation
        print("Cleaning up existing data...")
        cur.execute("""
            TRUNCATE notification_log, cv_event, table_status_event, 
                     waiter_interaction, kitchen_order, order_item, orders, 
                     customer_seat_assignment, customer_visit, staff, 
                     table_camera_map, camera, seat, restaurant_table CASCADE;
        """)

        table_ids  = seed_restaurant_tables(cur)
        seat_ids   = seed_seats(cur, table_ids)
        camera_ids = seed_cameras(cur)
        seed_table_camera_map(cur, table_ids, camera_ids)
        staff_ids  = seed_staff(cur)
        visit_ids  = seed_customer_visits(cur, table_ids, staff_ids)
        seed_seat_assignments(cur, visit_ids, seat_ids)
        seed_orders(cur, visit_ids, seat_ids)
        seed_waiter_interactions(cur, visit_ids, staff_ids)
        seed_table_status_events(cur, table_ids)
        seed_cv_events(cur, camera_ids)
        seed_notifications(cur, visit_ids)

        conn.commit()
        print("\nAll data seeded successfully!\n")

    except Exception as e:
        conn.rollback()
        print(f"\nError: {e}\n")
        raise

    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    main()
