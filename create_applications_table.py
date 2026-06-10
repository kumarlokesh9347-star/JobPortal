import sqlite3
conn=sqlite3.connect('database.db')
cur=conn.cursor()
cur.execute("""
            CREATE TABLE IF NOT EXISTS applications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER,
            student_id INTEGER,
            status TEXT DEFAULT 'Applied',
            resume_filename TEXT
            )""")
conn.commit()
conn.close()
print("Applications table created")
