#importing libraries
from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash  #password security
from werkzeug.utils import secure_filename #for same name file
import sqlite3 #database
import os  #file handing
from datetime import datetime
from functools import wraps #for decorator

app = Flask(__name__)
#for session security like login
app.secret_key = 'placement_portal_secret_key_2026'
#for resume sorting that is upload by students
app.config['UPLOAD_FOLDER'] = 'uploads'
#max file size
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB
#file type
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

#database

#connect database
def get_db():
    conn = sqlite3.connect('placement.db')
    conn.row_factory = sqlite3.Row
    return conn

#to create table
def init_db():
    conn = get_db()
    c = conn.cursor()
#admin table
    c.execute('''CREATE TABLE IF NOT EXISTS admin (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        email TEXT
    )''')
#company table
    c.execute('''CREATE TABLE IF NOT EXISTS company (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        company_name TEXT NOT NULL,
        hr_contact TEXT,
        website TEXT,
        industry TEXT,
        description TEXT,
        approval_status TEXT DEFAULT 'Pending',
        is_blacklisted INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
#student table
    c.execute('''CREATE TABLE IF NOT EXISTS student (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        full_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT,
        course TEXT,
        branch TEXT,
        cgpa REAL,
        graduation_year INTEGER,
        resume_filename TEXT,
        is_blacklisted INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
#placement drive table
    c.execute('''CREATE TABLE IF NOT EXISTS placement_drive (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER NOT NULL,
        job_title TEXT NOT NULL,
        job_description TEXT,
        eligibility_criteria TEXT,
        package TEXT,
        location TEXT,
        application_deadline TEXT,
        status TEXT DEFAULT 'Pending',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (company_id) REFERENCES company(id)
    )''')
#application table
    c.execute('''CREATE TABLE IF NOT EXISTS application (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        drive_id INTEGER NOT NULL,
        applied_at TEXT DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'Applied',
        UNIQUE(student_id, drive_id),
        FOREIGN KEY (student_id) REFERENCES student(id),
        FOREIGN KEY (drive_id) REFERENCES placement_drive(id)
    )''')

    #seed admin
    existing = c.execute('SELECT id FROM admin WHERE username = ?', ('admin',)).fetchone()
    if not existing:
        c.execute('INSERT INTO admin (username, password, email) VALUES (?, ?, ?)',
                  ('admin', generate_password_hash('admin1234'), 'admin@placement.edu'))

    conn.commit()
    conn.close()
    
    
# login check decorator acc to role    

def login_required(role):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs): #check role and user login
            if 'user_id' not in session or session.get('role') != role:
                flash('Please log in to continue.', 'warning')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return wrapper
    return decorator

# auth routes

#home page
@app.route('/')
def index():
    return render_template('index.html')

#login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':  #get data
        username = request.form['username'].strip()
        password = request.form['password']
        role = request.form['role']

        conn = get_db()
        user = None
        
        #fetch user role
        if role == 'admin':
            user = conn.execute('SELECT * FROM admin WHERE username = ?', (username,)).fetchone()
        elif role == 'company':
            user = conn.execute('SELECT * FROM company WHERE username = ?', (username,)).fetchone()
            if user:
                if user['is_blacklisted']:
                    conn.close()
                    flash('Your account has been blacklisted.', 'danger')
                    return render_template('login.html')
                if user['approval_status'] != 'Approved':
                    conn.close()
                    flash('Your account is pending admin approval.', 'warning')
                    return render_template('login.html')
        elif role == 'student':
            user = conn.execute('SELECT * FROM student WHERE username = ?', (username,)).fetchone()
            if user and user['is_blacklisted']:
                conn.close()
                flash('Your account has been blacklisted.', 'danger')
                return render_template('login.html')
        conn.close()
        #chwck pasword
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['role'] = role
            session['username'] = user['username']
            if role == 'company':
                session['display_name'] = user['company_name']
            elif role == 'student':
                session['display_name'] = user['full_name']
            else:
                session['display_name'] = 'Admin'
            return redirect(url_for(f'{role}_dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'danger')

    return render_template('login.html')
#logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

#  student registration 

@app.route('/register/student', methods=['GET', 'POST'])
def register_student():
    if request.method == 'POST':
        data = request.form
        conn = get_db()
        try: #application jyega in db
            conn.execute('''INSERT INTO student
                (username, password, full_name, email, phone, course, branch, cgpa, graduation_year)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (data['username'], generate_password_hash(data['password']),
                 data['full_name'], data['email'], data['phone'],
                 data['course'], data['branch'],
                 float(data['cgpa']) if data['cgpa'] else None,
                 int(data['graduation_year']) if data['graduation_year'] else None))
            conn.commit()
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username or email already exists.', 'danger')
        finally:
            conn.close()
    return render_template('register_student.html')

# company registration 

@app.route('/register/company', methods=['GET', 'POST'])
def register_company():
    if request.method == 'POST':
        data = request.form
        conn = get_db()
        try:
            conn.execute('''INSERT INTO company
                (username, password, company_name, hr_contact, website, industry, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)''',
                (data['username'], generate_password_hash(data['password']),
                 data['company_name'], data['hr_contact'],
                 data['website'], data['industry'], data['description']))
            conn.commit()
            flash('Registration submitted! Await admin approval before logging in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists.', 'danger')
        finally:
            conn.close()
    return render_template('register_company.html')

# admin dashboard routes

@app.route('/admin/dashboard')
@login_required('admin')
def admin_dashboard():
    conn = get_db()
    #collect stats for dash-
    stats = {
        'total_students': conn.execute('SELECT COUNT(*) FROM student').fetchone()[0],
        'total_companies': conn.execute('SELECT COUNT(*) FROM company WHERE approval_status="Approved"').fetchone()[0],
        'total_applications': conn.execute('SELECT COUNT(*) FROM application').fetchone()[0],
        'total_drives': conn.execute('SELECT COUNT(*) FROM placement_drive WHERE status="Approved"').fetchone()[0],
        'pending_companies': conn.execute('SELECT COUNT(*) FROM company WHERE approval_status="Pending"').fetchone()[0],
        'pending_drives': conn.execute('SELECT COUNT(*) FROM placement_drive WHERE status="Pending"').fetchone()[0],
    }
    #latest 5 application
    recent_apps = conn.execute('''
        SELECT a.*, s.full_name, pd.job_title, c.company_name
        FROM application a
        JOIN student s ON a.student_id = s.id
        JOIN placement_drive pd ON a.drive_id = pd.id
        JOIN company c ON pd.company_id = c.id
        ORDER BY a.applied_at DESC LIMIT 5
    ''').fetchall()
    conn.close()
    return render_template('admin_dashboard.html', stats=stats, recent_apps=recent_apps)

#admin will see company
@app.route('/admin/companies')
@login_required('admin')
def admin_companies():
    q = request.args.get('q', '')
    conn = get_db()
    if q:
        companies = conn.execute(
            "SELECT * FROM company WHERE company_name LIKE ? OR username LIKE ?",
            (f'%{q}%', f'%{q}%')).fetchall()
    else:
        companies = conn.execute('SELECT * FROM company ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('admin_companies.html', companies=companies, q=q)

#admin approve and reject com.
@app.route('/admin/company/<int:cid>/action', methods=['POST'])
@login_required('admin')
def admin_company_action(cid):
    action = request.form['action']
    conn = get_db()
    if action == 'approve':
        conn.execute("UPDATE company SET approval_status='Approved' WHERE id=?", (cid,))
        flash('Company approved.', 'success')
    elif action == 'reject':
        conn.execute("UPDATE company SET approval_status='Rejected' WHERE id=?", (cid,))
        flash('Company rejected.', 'warning')
    elif action == 'blacklist':
        conn.execute("UPDATE company SET is_blacklisted=1 WHERE id=?", (cid,))
        flash('Company blacklisted.', 'danger')
    elif action == 'unblacklist':
        conn.execute("UPDATE company SET is_blacklisted=0 WHERE id=?", (cid,))
        flash('Company unblacklisted.', 'success')
    elif action == 'delete':
        conn.execute("DELETE FROM company WHERE id=?", (cid,))
        flash('Company deleted.', 'danger')
    conn.commit()
    conn.close()
    return redirect(url_for('admin_companies'))

#admin can see all student
@app.route('/admin/students')
@login_required('admin')
def admin_students():
    q = request.args.get('q', '')
    conn = get_db()
    if q:
        students = conn.execute(
            "SELECT * FROM student WHERE full_name LIKE ? OR username LIKE ? OR email LIKE ?",
            (f'%{q}%', f'%{q}%', f'%{q}%')).fetchall()
    else:
        students = conn.execute('SELECT * FROM student ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('admin_students.html', students=students, q=q)

#admin reject or approve stu.
@app.route('/admin/student/<int:sid>/action', methods=['POST'])
@login_required('admin')
def admin_student_action(sid):
    action = request.form['action']
    conn = get_db()
    if action == 'blacklist':
        conn.execute("UPDATE student SET is_blacklisted=1 WHERE id=?", (sid,))
        flash('Student blacklisted.', 'danger')
    elif action == 'unblacklist':
        conn.execute("UPDATE student SET is_blacklisted=0 WHERE id=?", (sid,))
        flash('Student unblacklisted.', 'success')
    elif action == 'delete':
        conn.execute("DELETE FROM student WHERE id=?", (sid,))
        flash('Student deleted.', 'danger')
    conn.commit()
    conn.close()
    return redirect(url_for('admin_students'))

#admin can see drive that is posted by companies
@app.route('/admin/drives')
@login_required('admin')
def admin_drives():
    conn = get_db()
    drives = conn.execute('''
        SELECT pd.*, c.company_name,
            (SELECT COUNT(*) FROM application WHERE drive_id = pd.id) as app_count
        FROM placement_drive pd
        JOIN company c ON pd.company_id = c.id
        ORDER BY pd.created_at DESC
    ''').fetchall()
    conn.close()
    return render_template('admin_drives.html', drives=drives)

#admin reject or approve drive
@app.route('/admin/drive/<int:did>/action', methods=['POST'])
@login_required('admin')
def admin_drive_action(did):
    action = request.form['action']
    conn = get_db()
    if action == 'approve':
        conn.execute("UPDATE placement_drive SET status='Approved' WHERE id=?", (did,))
        flash('Drive approved.', 'success')
    elif action == 'reject':
        conn.execute("UPDATE placement_drive SET status='Rejected' WHERE id=?", (did,))
        flash('Drive rejected.', 'warning')
    conn.commit()
    conn.close()
    return redirect(url_for('admin_drives'))

#admin can see which and who applicate for drive
@app.route('/admin/drive/<int:did>/applications')
@login_required('admin')
def admin_drive_applications(did):
    conn = get_db()
    drive = conn.execute('SELECT pd.*, c.company_name FROM placement_drive pd JOIN company c ON pd.company_id=c.id WHERE pd.id=?', (did,)).fetchone()
    apps = conn.execute('''
        SELECT a.*, s.full_name, s.email, s.cgpa, s.course, s.branch, s.resume_filename
        FROM application a JOIN student s ON a.student_id = s.id
        WHERE a.drive_id = ?
        ORDER BY a.applied_at DESC
    ''', (did,)).fetchall()
    conn.close()
    return render_template('admin_drive_applications.html', drive=drive, apps=apps)

# company dashboard routes

@app.route('/company/dashboard')
@login_required('company')
def company_dashboard():
    conn = get_db()
    company = conn.execute('SELECT * FROM company WHERE id=?', (session['user_id'],)).fetchone()
    drives = conn.execute('''
        SELECT pd.*, (SELECT COUNT(*) FROM application WHERE drive_id=pd.id) as app_count
        FROM placement_drive pd WHERE pd.company_id=?
        ORDER BY pd.created_at DESC
    ''', (session['user_id'],)).fetchall()
    total_apps = sum(d['app_count'] for d in drives)
    conn.close()
    return render_template('company_dashboard.html', company=company, drives=drives, total_apps=total_apps)

#company create new drive
@app.route('/company/drive/new', methods=['GET', 'POST'])
@login_required('company')
def company_new_drive():
    if request.method == 'POST':
        data = request.form
        conn = get_db()
        conn.execute('''INSERT INTO placement_drive
            (company_id, job_title, job_description, eligibility_criteria, package, location, application_deadline)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (session['user_id'], data['job_title'], data['job_description'],
             data['eligibility_criteria'], data['package'],
             data['location'], data['application_deadline']))
        conn.commit()
        conn.close()
        flash('Drive submitted for admin approval.', 'success')
        return redirect(url_for('company_dashboard'))
    return render_template('company_new_drive.html')

#comapny can edit drive if reject or want to change anythong
@app.route('/company/drive/<int:did>/edit', methods=['GET', 'POST'])
@login_required('company')
def company_edit_drive(did):
    conn = get_db()
    drive = conn.execute('SELECT * FROM placement_drive WHERE id=? AND company_id=?',
                         (did, session['user_id'])).fetchone()
    if not drive:
        conn.close()
        flash('Drive not found.', 'danger')
        return redirect(url_for('company_dashboard'))
    if request.method == 'POST':
        data = request.form
        conn.execute('''UPDATE placement_drive SET job_title=?, job_description=?,
            eligibility_criteria=?, package=?, location=?, application_deadline=?, status='Pending'
            WHERE id=? AND company_id=?''',
            (data['job_title'], data['job_description'], data['eligibility_criteria'],
             data['package'], data['location'], data['application_deadline'],
             did, session['user_id']))
        conn.commit()
        conn.close()
        flash('Drive updated and resubmitted for approval.', 'success')
        return redirect(url_for('company_dashboard'))
    conn.close()
    return render_template('company_edit_drive.html', drive=drive)

#when comapny want to close the drive
@app.route('/company/drive/<int:did>/close', methods=['POST'])
@login_required('company')
def company_close_drive(did):
    conn = get_db()
    conn.execute("UPDATE placement_drive SET status='Closed' WHERE id=? AND company_id=?",
                 (did, session['user_id']))
    conn.commit()
    conn.close()
    flash('Drive closed.', 'warning')
    return redirect(url_for('company_dashboard'))

#delete drive
@app.route('/company/drive/<int:did>/delete', methods=['POST'])
@login_required('company')
def company_delete_drive(did):
    conn = get_db()
    conn.execute("DELETE FROM placement_drive WHERE id=? AND company_id=?", (did, session['user_id']))
    conn.commit()
    conn.close()
    flash('Drive deleted.', 'danger')
    return redirect(url_for('company_dashboard'))

#view appli. of students
@app.route('/company/drive/<int:did>/applications')
@login_required('company')
def company_drive_applications(did):
    conn = get_db()
    drive = conn.execute('SELECT * FROM placement_drive WHERE id=? AND company_id=?',
                         (did, session['user_id'])).fetchone()
    if not drive:
        conn.close()
        flash('Not found.', 'danger')
        return redirect(url_for('company_dashboard'))
    apps = conn.execute('''
        SELECT a.*, s.full_name, s.email, s.cgpa, s.course, s.branch, s.phone, s.resume_filename
        FROM application a JOIN student s ON a.student_id = s.id
        WHERE a.drive_id = ? ORDER BY a.applied_at DESC
    ''', (did,)).fetchall()
    conn.close()
    return render_template('company_applications.html', drive=drive, apps=apps)
#update application status
@app.route('/company/application/<int:aid>/status', methods=['POST'])
@login_required('company')
def company_update_status(aid):
    status = request.form['status']
    conn = get_db()
    # Verify this app belongs to a drive owned by this company
    app_row = conn.execute('''
        SELECT a.id FROM application a
        JOIN placement_drive pd ON a.drive_id = pd.id
        WHERE a.id=? AND pd.company_id=?
    ''', (aid, session['user_id'])).fetchone()
    if app_row:
        conn.execute("UPDATE application SET status=? WHERE id=?", (status, aid))
        conn.commit()
        flash(f'Status updated to {status}.', 'success')
    conn.close()
    return redirect(request.referrer or url_for('company_dashboard'))

#company profile page
@app.route('/company/profile', methods=['GET', 'POST'])
@login_required('company')
def company_profile():
    conn = get_db()
    company = conn.execute('SELECT * FROM company WHERE id=?', (session['user_id'],)).fetchone()
    if request.method == 'POST':
        data = request.form
        conn.execute('''UPDATE company SET hr_contact=?, website=?, industry=?, description=?
            WHERE id=?''', (data['hr_contact'], data['website'], data['industry'],
                            data['description'], session['user_id']))
        conn.commit()
        session['display_name'] = data.get('company_name', company['company_name'])
        flash('Profile updated.', 'success')
        return redirect(url_for('company_profile'))
    conn.close()
    return render_template('company_profile.html', company=company)

# student dashboard route

@app.route('/student/dashboard')
@login_required('student')
def student_dashboard():
    conn = get_db()
    student = conn.execute('SELECT * FROM student WHERE id=?', (session['user_id'],)).fetchone()
    #all approved drive
    drives = conn.execute(''' 
        SELECT pd.*, c.company_name,
            (SELECT id FROM application WHERE student_id=? AND drive_id=pd.id) as applied,
            (SELECT status FROM application WHERE student_id=? AND drive_id=pd.id) as app_status
        FROM placement_drive pd
        JOIN company c ON pd.company_id = c.id
        WHERE pd.status = 'Approved'
        ORDER BY pd.created_at DESC
    ''', (session['user_id'], session['user_id'])).fetchall()
    #all jobs stu. applied
    my_apps = conn.execute('''
        SELECT a.*, pd.job_title, c.company_name, pd.package, pd.location
        FROM application a
        JOIN placement_drive pd ON a.drive_id = pd.id
        JOIN company c ON pd.company_id = c.id
        WHERE a.student_id = ?
        ORDER BY a.applied_at DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('student_dashboard.html', student=student, drives=drives, my_apps=my_apps)

#apply for job
@app.route('/student/apply/<int:did>', methods=['POST'])
@login_required('student')
def student_apply(did):
    conn = get_db()
    try:
        conn.execute('INSERT INTO application (student_id, drive_id) VALUES (?, ?)',
                     (session['user_id'], did))
        conn.commit()
        flash('Applied successfully!', 'success')
    except sqlite3.IntegrityError:
        flash('You have already applied for this drive.', 'warning')
    finally:
        conn.close()
    return redirect(url_for('student_dashboard'))

#profile and resume
@app.route('/student/profile', methods=['GET', 'POST'])
@login_required('student')
def student_profile():
    conn = get_db()
    student = conn.execute('SELECT * FROM student WHERE id=?', (session['user_id'],)).fetchone()
    if request.method == 'POST':
        data = request.form
        resume_filename = student['resume_filename']
        if 'resume' in request.files:
            file = request.files['resume']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(f"resume_{session['user_id']}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                resume_filename = filename
        conn.execute('''UPDATE student SET full_name=?, email=?, phone=?, course=?,
            branch=?, cgpa=?, graduation_year=?, resume_filename=? WHERE id=?''',
            (data['full_name'], data['email'], data['phone'], data['course'],
             data['branch'], float(data['cgpa']) if data['cgpa'] else None,
             int(data['graduation_year']) if data['graduation_year'] else None,
             resume_filename, session['user_id']))
        conn.commit()
        session['display_name'] = data['full_name']
        flash('Profile updated.', 'success')
        return redirect(url_for('student_profile'))
    conn.close()
    return render_template('student_profile.html', student=student)
#file upload 
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# run 

if __name__ == '__main__':
    os.makedirs('uploads', exist_ok=True)
    init_db()
    app.run(debug=True)
