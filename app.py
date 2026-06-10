from flask import Flask,render_template,request,redirect,session,flash,send_from_directory
from werkzeug.security import generate_password_hash,check_password_hash
from werkzeug.utils import secure_filename
import sqlite3
import os
conn=sqlite3.connect('database.db')

conn.execute("""
             CREATE TABLE IF NOT EXISTS users(
             id INTEGER PRIMARY KEY AUTOINCREMENT,
             name TEXT NOT NULL,
             email TEXT UNIQUE NOT NULL,
             password TEXT NOT NULL,
             role TEXT NOT NULL
             );
             """)
conn.execute("""
             CREATE TABLE IF NOT EXISTS applications(
             id INTEGER PRIMARY KEY AUTOINCREMENT,
             job_id INTEGER,
             student_id INTEGER,
             status TEXT DEFAULT 'Applied',
             resume_filename TEXT
             );
             """)
columns=[column[1] for column in conn.execute("PRAGMA table_info(applications)").fetchall()]
if 'resume_filename' not in columns:
    conn.execute("ALTER TABLE applications ADD COLUMN resume_filename TEXT")
conn.commit()
conn.close()
app=Flask(__name__)
app.secret_key="mysecretkey"
app.config['UPLOAD_FOLDER']="uploads"
os.makedirs(app.config['UPLOAD_FOLDER'],exist_ok=True)
@app.route('/')
def home():
    return render_template('home.html')
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form['name']
        email=request.form['email']
        password=generate_password_hash(request.form['password'],method='pbkdf2:sha256:600000')
        role=request.form['role']
        conn=sqlite3.connect('database.db')
        curr=conn.cursor()
        try:
            curr.execute(" INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                         (name,email,password,role))
            conn.commit()
            flash("Registration successful. Please login.")
            return redirect('/login')
        except sqlite3.IntegrityError:
            flash("Email already registered.")
        finally:
            conn.close()
    return render_template('register.html')
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=="POST":
        email=request.form['email']
        password=request.form['password']
        conn=sqlite3.connect('database.db')
        cur=conn.cursor()
        cur.execute(
            " SELECT * FROM users WHERE email=?",(email,)
        )
        user=cur.fetchone()
        password_matched=False
        if user:
            stored_password=user[3]
            if stored_password.startswith('pbkdf2:'):
                password_matched=check_password_hash(stored_password,password)
            else:
                password_matched=stored_password==password
        if user and password_matched:
            if user[3]==password:
                cur.execute("UPDATE users SET password=? WHERE id=?",
                            (generate_password_hash(password,method='pbkdf2:sha256:600000'),user[0]))
                conn.commit()
            conn.close()
            session['user_id']=user[0]
            session['name']=user[1]
            session['role']=user[4]
            if user[4]=='student':
                return redirect('/student')
            else:
                return redirect('/recruiter')
        conn.close()
        flash("Invalid login.")
    return render_template('login.html')
@app.route('/student')
def student_dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    return render_template("student_dashboard.html",name=session['name'])
@app.route('/recruiter')
def recruiter_dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    return render_template("recruiter_dashboard.html",name=session['name'])
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')
@app.route('/post_job',methods=['GET','POST'])
def post_job():
    if 'user_id' not in session:
        return redirect('/login')
    if session['role']!='recruiter':
        return "Access Denied"
    if request.method=="POST":
        title=request.form['title']
        company=request.form['company']
        location=request.form['location']
        salary=request.form['salary']
        description=request.form['description']

        conn=sqlite3.connect('database.db')
        cur=conn.cursor()
        cur.execute("""
                    INSERT INTO jobs
                    (title,
                    company,
                    location,
                    salary,
                    description,
                    posted_by) VALUES(?,?,?,?,?,?)
                    """,(title,company,location,salary,description,session['user_id']))
        conn.commit()
        conn.close()
        flash("Job posted successfully.")
        return redirect('/recruiter')
    return render_template("post_job.html")
@app.route('/view_jobs')
def view_jobs():
    if 'user_id' not in session:
        return redirect('/login')
    search=request.args.get('search','')
    conn=sqlite3.connect('database.db')
    cur=conn.cursor()
    if search:
        cur.execute("""
                    SELECT * FROM jobs
                    WHERE title LIKE ? OR company LIKE ? OR location LIKE ? OR description LIKE ?
                    """,(f"%{search}%",f"%{search}%",f"%{search}%",f"%{search}%"))
    else:
        cur.execute("SELECT * FROM jobs")
    jobs=cur.fetchall()
    conn.close()
    return render_template("view_jobs.html",jobs=jobs,search=search)
@app.route('/apply/<int:job_id>',methods=['POST'])
def apply(job_id):
    if 'user_id' not in session:
        return redirect('/login')
    conn=sqlite3.connect('database.db')
    cur=conn.cursor()
    cur.execute("SELECT * FROM applications WHERE job_id=? AND student_id=?",
                (job_id,session['user_id']))
    application=cur.fetchone()
    if application:
        conn.close()
        flash("You already applied for this job.")
        return redirect('/view_jobs')
    resume=request.files.get('resume')
    resume_filename=None
    if resume and resume.filename:
        filename=secure_filename(resume.filename)
        resume_filename=str(session['user_id'])+"_"+filename
        resume.save(os.path.join(app.config['UPLOAD_FOLDER'],resume_filename))
    cur.execute("""INSERT INTO applications(
                job_id,student_id,resume_filename) VALUES(?,?,?)""",(
                    job_id,
                    session['user_id'],
                    resume_filename
                ))
    conn.commit()
    conn.close()
    flash("Applied successfully.")
    return redirect('/my_applications')
@app.route('/my_applications')
def my_applications():
    if 'user_id' not in session:
        return redirect('/login')
    conn=sqlite3.connect('database.db')
    cur=conn.cursor()
    cur.execute("""
                SELECT jobs.title,
                jobs.company,
                applications.status
                FROM applications JOIN jobs ON applications.job_id=jobs.id
                WHERE applications.student_id=?""",(session['user_id'],)

                )
    data=cur.fetchall()
    conn.close()
    return render_template('my_applications.html',data=data)
@app.route('/view_applicants')
def view_applicants():
    if 'user_id' not in session:
        return redirect('/login')
    if session['role']!='recruiter':
        flash("Access denied.")
        return redirect('/student')
    conn=sqlite3.connect('database.db')
    cur=conn.cursor()
    cur.execute("""
        SELECT applications.id,
                users.name,
                jobs.title,
                applications.status,
                applications.resume_filename
            FROM applications JOIN users ON applications.student_id=users.id
                JOIN jobs
            ON applications.job_id=jobs.id""")
    data=cur.fetchall()
    conn.close()
    return render_template("view_applicants.html",data=data)
@app.route('/update_status/<int:application_id>',methods=['POST'])
def update_status(application_id):
    if 'user_id' not in session:
        return redirect('/login')
    if session['role']!='recruiter':
        flash("Access denied.")
        return redirect('/student')
    status=request.form['status']
    conn=sqlite3.connect('database.db')
    cur=conn.cursor()
    cur.execute("UPDATE applications SET status=? WHERE id=?",(status,application_id))
    conn.commit()
    conn.close()
    flash("Application status updated.")
    return redirect('/view_applicants')
@app.route('/download_resume/<filename>')
def download_resume(filename):
    if 'user_id' not in session:
        return redirect('/login')
    if session['role']!='recruiter':
        flash("Access denied.")
        return redirect('/student')
    return send_from_directory(app.config['UPLOAD_FOLDER'],filename,as_attachment=True)


if __name__=="__main__":
    app.run(debug=True)
