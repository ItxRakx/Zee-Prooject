from db.connection import DatabaseManager, release_connection

def test_connection_pool():
    print("Testing stable database connection pool...")
    
    # Test getting multiple connections
    conn1 = DatabaseManager.get_connection()
    conn2 = DatabaseManager.get_connection()
    
    if conn1 and conn2:
        print("Successfully retrieved two concurrent connections from the pool.")
        
        try:
            cur1 = conn1.cursor()
            cur1.execute("SELECT version();")
            print(f"Conn 1 version: {cur1.fetchone()[0]}")
            
            cur2 = conn2.cursor()
            cur2.execute("SELECT current_database();")
            print(f"Conn 2 database: {cur2.fetchone()[0]}")
            
            cur1.close()
            cur2.close()
            
            print("Queries executed successfully on pooled connections.")
            
        except Exception as e:
            print(f"Error during pooled connection test: {e}")
        finally:
            # Release connections back to the pool
            release_connection(conn1)
            release_connection(conn2)
            print("Connections released back to the pool.")
            
            # Close pool
            DatabaseManager.close_all_connections()
            print("Connection pool closed.")
    else:
        print("Failed to initialize connection pool or retrieve connections.")

if __name__ == "__main__":
    test_connection_pool()
