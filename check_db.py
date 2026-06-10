import sqlite3
conn=sqlite3.connect('database.db')
curr=conn.cursor()
curr.execute('SELECT * FROM users')
print(curr.fetchall())
curr.close()