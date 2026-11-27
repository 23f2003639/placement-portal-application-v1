# Placement Portal Application

A multi-role placement management web application with separate dashboards for **Admin**, **Company** and **Student**. It manages company approvals, placement drives, job applications, shortlisting and placement history.

## Features

**Admin**
- Approve or reject company registrations and placement drives
- Blacklist or deactivate students and companies
- Search students and companies; view all drives and applications

**Company**
- Register, manage profile (after admin approval)
- Create, edit and close placement drives
- Review applicants and move them through the pipeline: Applied → Shortlisted → Interview → Selected → Placed / Rejected

**Student**
- Register with resume upload, edit profile
- Browse approved companies and drives, apply once per drive
- Track application status and view placement history

## Tech Stack
Python, Flask, Flask-SQLAlchemy, SQLite, Jinja2, Bootstrap

## Database Design
Six tables: `Admin`, `Company`, `Student`, `Placement_Drive`, `Application`, `Placement`.

```
Company 1---* Placement_Drive 1---* Application *---1 Student
                      |
                      +---* Placement *---1 Student
```

## Getting Started
```bash
git clone https://github.com/23f2003639/placement-portal-application-v1.git
cd placement-portal-application-v1
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                     # http://localhost:5000
```
The database and a default admin account are created automatically on first run.

| Role | Login |
|---|---|
| Admin | username `admin` / password `admin123` (development only) |
| Company / Student | Register from the home page (companies need admin approval) |

## Project Structure
```
├── app.py              # Models, routes and application logic
├── requirements.txt
├── static/resume/      # Uploaded student resumes
└── templates/          # Jinja2 templates for each dashboard
```
<div align="center">

[![Sridevi S](https://img.shields.io/badge/Sridevi%20S-111111?style=for-the-badge&logo=github&logoColor=white)](https://github.com/23f2003639)

</div>
