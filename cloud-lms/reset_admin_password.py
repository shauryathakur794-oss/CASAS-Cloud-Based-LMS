from db import get_db_connection
from werkzeug.security import generate_password_hash
from getpass import getpass

email = input("Enter Admin email: ")
new_password = getpass("Enter new Admin password: ")

password_hash = generate_password_hash(new_password)

db = get_db_connection()
cursor = db.cursor()

cursor.execute(
    "UPDATE users SET password_hash = %s WHERE email = %s AND role = 'admin'",
    (password_hash, email)
)

db.commit()

if cursor.rowcount > 0:
    print("Admin password updated successfully!")
else:
    print("Admin account not found!")

cursor.close()
db.close()
