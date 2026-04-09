# Placement Portal Application
## MAD I Project — Jan 2026

A Flask-based web application for campus placement management with three roles:
Admin, Company, and Student.



## Tech Stack
- **Backend:** Flask (Python)
- **Frontend:** Jinja2, HTML, CSS, Bootstrap 5
- **Database:** SQLite (auto-created on first run)



## Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the application
```bash
python app.py
```

### 3. Open in browser
```
http://127.0.0.1:5000
```

---

## Default Admin Credentials
- **Username:** `admin`
- **Password:** `admin1234`

*(Admin is pre-seeded in the database on first run)*

---

## Features

### Admin
- Dashboard with stats (students, companies, drives, applications)
- Approve / Reject / Blacklist companies
- Approve / Reject placement drives
- View, search, and manage all students and companies
- View all applications per drive

### Company
- Register and await admin approval
- Create / Edit / Close / Delete placement drives
- View applicants per drive
- Shortlist / Select / Reject applicants

### Student
- Self-register and login
- Browse approved placement drives
- Apply to drives (duplicate applications prevented)
- Track application status in real-time
- Edit profile and upload resume (PDF/DOC)

---

## Project Structure
```
placement_portal/
├── app.py                  # Main Flask application
├── requirements.txt
├── placement.db            # SQLite database (auto-created)
├── uploads/                # Uploaded resumes
└── templates/
    ├── base.html
    ├── index.html
    ├── login.html
    ├── register_student.html
    ├── register_company.html
    ├── admin_dashboard.html
    ├── admin_companies.html
    ├── admin_students.html
    ├── admin_drives.html
    ├── admin_drive_applications.html
    ├── company_dashboard.html
    ├── company_new_drive.html
    ├── company_edit_drive.html
    ├── company_applications.html
    ├── company_profile.html
    ├── student_dashboard.html
    └── student_profile.html
```
