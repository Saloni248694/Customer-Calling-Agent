
from app.graph.storage import get_available_appointments

print("Checking PostgreSQL appointments...")

try:
    appointments = get_available_appointments()

    if not appointments:
        print("No appointments found.")
    else:
        print(f"Found {len(appointments)} appointments.")

        for appointment in appointments:
            print("-" * 40)
            for key, value in appointment.items():
                print(f"{key}: {value}")

except Exception as error:
    print("Database error:", error)
