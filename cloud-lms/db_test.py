import mysql.connector
import os

db = mysql.connector.connect(
    host=os.environ["DB_HOST"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    database=os.environ["DB_NAME"],
    port=3306
)

print("Successfully connected to Amazon RDS!")

cursor = db.cursor()

cursor.execute("SHOW TABLES")

print("Tables in cloud_lms database:")

for table in cursor.fetchall():
    print(table[0])

cursor.close()
db.close()
