from db import get_db_connection
from werkzeug.security import generate_password_hash
from getpass import getpass

name = input("Enter admin name: ")
email = input("Enter admin email: ")
password = getpass("Enter admin password: ")

password_hash = generate_password_hash(password)

db = get_db_connection()
cursor = db.cursor()

cursor.execute(
    "INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
    (name, email, password_hash, "admin")
)

db.commit()

print("Admin account created successfully!")

cursor.close()
db.close()
