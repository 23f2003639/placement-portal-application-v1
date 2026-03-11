from flask import Flask, render_template, request, redirect, url_for, session, flash
import os
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta

app = Flask(__name__)
basedir = os.path.abspath(os.path.dirname(__file__))

app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///" + os.path.join(basedir, "ppa_mad1.sqlite3")
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = "23f2003639_PPA"
db = SQLAlchemy()
db.init_app(app)
app.app_context().push()

#--------------------------------------------------------DATABASE--------------------------------------------------------#

class Admin(db.Model):
    __tablename__ = "admin"
    admin_id = db.Column(db.Integer, primary_key = True, autoincrement=True)
    admin_name = db.Column(db.String, nullable = False)
    admin_username = db.Column(db.String, nullable = False, unique = True)
    admin_password = db.Column(db.String, nullable = False)
    admin_email = db.Column(db.String, nullable = False, unique = True)

class Company(db.Model):
    __tablename__ = "company"
    company_id = db.Column(db.Integer, primary_key = True, autoincrement=True)
    company_name = db.Column(db.String, nullable = False)
    company_email = db.Column(db.String, nullable = False, unique = True)
    company_password = db.Column(db.String, nullable = False)
    hr_contact = db.Column(db.String)
    website = db.Column(db.String)
    approval_status = db.Column(db.String, default = "PENDING") # PENDING / APPROVED / REJECTED
    is_company_blacklisted = db.Column(db.Boolean, default = False)
    drives = db.relationship("Placement_Drive", back_populates = "company", cascade = "all, delete")

class Student(db.Model):
    __tablename__ = "student"
    student_id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    student_name = db.Column(db.String, nullable = False)
    student_email = db.Column(db.String, nullable = False, unique = True)
    student_password = db.Column(db.String, nullable = False)
    department = db.Column(db.String)
    skills = db.Column(db.String)
    resume = db.Column(db.String)
    is_student_blacklisted = db.Column(db.Boolean, default = False)
    is_student_deactivated = db.Column(db.Boolean, default = False)
    applications = db.relationship("Application", back_populates = "student", cascade = "all, delete")
    placements = db.relationship("Placement", back_populates = "student", cascade = "all, delete")

class Placement_Drive(db.Model):
    __tablename__ = "placement_drive"
    drive_id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.company_id"))
    job_title = db.Column(db.String, nullable = False)
    job_description = db.Column(db.String, nullable = False)
    eligibility_criteria = db.Column(db.String)
    salary_range = db.Column(db.String)
    location = db.Column(db.String)
    interview_mode = db.Column(db.String) # Online / In-person
    application_deadline = db.Column(db.String)
    status = db.Column(db.String, default = "PENDING") # PENDING / APPROVED / REJECTED / COMPLETED
    created_on = db.Column(db.String, default = datetime.now().strftime("%Y-%m-%d"))
    closed_on = db.Column(db.String)
    company = db.relationship("Company", back_populates = "drives")
    applications = db.relationship("Application", back_populates = "drive", cascade = "all, delete")

class Application(db.Model):
    __tablename__ = "application"
    application_id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.student_id"))
    drive_id = db.Column(db.Integer, db.ForeignKey("placement_drive.drive_id"))
    applied_on = db.Column(db.String, default = datetime.now().strftime("%Y-%m-%d"))
    status = db.Column(db.String, default = "Applied") # Applied / Shortlisted / Interview / Selected / Rejected / Placed
    is_notified = db.Column(db.Boolean, default = False)
    student = db.relationship("Student", back_populates = "applications")
    drive = db.relationship("Placement_Drive", back_populates = "applications")
    __table_args__ = (db.UniqueConstraint("student_id", "drive_id", name = "unique_application"),)

class Placement(db.Model):
    __tablename__ = "placement"
    placement_id = db.Column(db.Integer, primary_key = True, autoincrement = True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.student_id"))
    drive_id = db.Column(db.Integer, db.ForeignKey("placement_drive.drive_id"))
    company_name = db.Column(db.String, nullable = False)
    job_title = db.Column(db.String, nullable = False)
    placement_drive = db.Column(db.String)
    salary = db.Column(db.String)
    student = db.relationship("Student", back_populates = "placements")
    drive = db.relationship("Placement_Drive")

with app.app_context():
    db.create_all()

    admin = Admin.query.filter_by(admin_username="admin").first()
    if not admin:
        new_admin = Admin(
            admin_name="Placement Admin",
            admin_username="admin",
            admin_password="admin123",  
            admin_email="admin@123.com"
        )
        db.session.add(new_admin)
        db.session.commit()
        print("Default admin created.")


#------------------------------------------------------------ROUTES------------------------------------------------------------#

@app.route('/')
def home():
    return render_template('home.html')

#---------------------------------------------------------ADMIN_ROUTES---------------------------------------------------------#

@app.route("/admin/login", methods = ["GET", "POST"])
def admin_login():    
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        
        existing_admin = Admin.query.filter_by(admin_username = username).first()

        if not existing_admin or existing_admin.admin_password != password:
            flash("Invalid admin login!!")
            return redirect(url_for("admin_login"))
        
        session["user_id"] = existing_admin.admin_id
        session["role"] = "admin"
        flash("Logged in successfully! Welcome to your Admin dashboard")
        return redirect(url_for("admin_dashboard"))
    
    return render_template("login.html", role = "admin")

@app.route("/admin/dashboard", methods = ["GET", "POST"])
def admin_dashboard():
    if session.get("role") != "admin":
        flash("Not an Admin, login to continue!")
        return redirect(url_for("admin_login"))
    
    query = request.args.get("query", " ").strip()

    search_students = []
    search_companies = []
    if query:
        search_students = Student.query.filter(
            (Student.student_name.ilike(f"%{query}%")) |
            (Student.student_email.ilike(f"%{query}%")) |
            (Student.student_id == int(query) if query.isdigit() else False)
            ).all()

        search_companies = Company.query.filter(
            Company.company_name.ilike(f"%{query}")
        ).all()
    
    all_companies = Company.query.filter(Company.approval_status.not_in(["PENDING","REJECTED"])).all()
    pending_companies = Company.query.filter_by(approval_status = "PENDING").all()
    students = Student.query.all()
    pending_drives = Placement_Drive.query.filter_by(status = "PENDING").all()
    ongoing_drives = Placement_Drive.query.filter_by(status = "APPROVED").all()
    completed_drives = Placement_Drive.query.filter(Placement_Drive.status.in_(["COMPLETED", "CLOSED"])).all()
    all_applications = Application.query.all()
    all_placements = Placement.query.all()
    
    return render_template("admin_dashboard.html", 
                           all_companies = all_companies, 
                           pending_companies = pending_companies, 
                           students = students, 
                           pending_drives = pending_drives,
                           ongoing_drives = ongoing_drives,
                           completed_drives = completed_drives,
                           all_applications = all_applications,
                           all_placements = all_placements,
                           query = query,
                           search_students = search_students,
                           search_companies = search_companies,
                           total_students = Student.query.count(),
                           total_companies = Company.query.filter(Company.approval_status.not_in(["REJECTED"])).count(),
                           total_drives = Placement_Drive.query.filter(Placement_Drive.status.not_in(["REJECTED"])).count(),
                           total_applications = Application.query.count())

@app.route("/admin/company/<action>/<int:company_id>", methods = ['GET', 'POST'])
def admin_company_actions(company_id, action):
    if session.get("role") != "admin":
        flash("Not an Admin, login to continue!")
        return redirect(url_for("admin_login"))
    
    existing_company = Company.query.get(company_id)

    if not existing_company:
        flash("Company not found!")
        return redirect(url_for("admin_dashboard"))
    
    if action == "approve":
        existing_company.approval_status = "APPROVED"
        flash("Company Approved!")
    
    elif action == "reject":
        existing_company.approval_status = "REJECTED"
        flash("Company rejected!")
    
    elif action == "blacklist":
        existing_company.is_company_blacklisted = True
        existing_company.approval_status = "BLACKLISTED"
        flash("Company blacklisted!")
    
    elif action == "delete":
        db.session.delete(existing_company)
        flash("Company Deleted!")
    
    elif action == "edit":
        if request.method == "POST":
            existing_company.company_name = request.form["company_name"]
            existing_company.company_email = request.form["company_email"]
            existing_company.hr_contact = request.form["hr_contact"]
            existing_company.website = request.form["website"]
            db.session.commit()
            flash("Company updated successfully!")
            return redirect(url_for("admin_dashboard"))
        
        return render_template("edit_company.html", company = existing_company)
    
    db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/student/<action>/<int:student_id>", methods = ["GET", "POST"])
def admin_student_actions(student_id, action):
    if session.get("role") != "admin":
        flash("Not an Admin, login to continue!")
        return redirect(url_for("admin_login"))
    
    existing_student = Student.query.get(student_id)

    if not existing_student:
        flash("Student not found!")
        return redirect(url_for("admin_dashboard"))
    
    if action == "blacklist":
        existing_student.is_student_blacklisted = True
        flash("Student Blacklisted!")

    if action == "deactivate":
        existing_student.is_student_deactivated = True
        flash("Student Deactivated!")
    
    elif action == "delete":
        db.session.delete(existing_student)
        flash("Student Deleted!")
    
    elif action == "edit":
        if request.method == "POST":
            existing_student.student_name = request.form["student_name"]
            existing_student.student_email = request.form["student_email"]
            existing_student.department = request.form["department"]
            existing_student.skills = request.form["skills"]
            db.session.commit()
            flash("Student updated successfully!")
            return redirect(url_for("admin_dashboard"))
        
        return render_template("edit_student.html", student = existing_student)
    
    db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/drive/<action>/<int:drive_id>", methods = ["GET", "POST"])
def admin_drive_actions(drive_id, action):
    if session.get("role") != "admin":
        flash("Not an Admin, login to continue!")
        return redirect(url_for("admin_login"))
    
    existing_drive = Placement_Drive.query.get(drive_id)

    if not existing_drive:
        flash("Drive not found!")
        return redirect(url_for("admin_dashboard"))
    
    if action == "approve":
        existing_drive.status = "APPROVED"
        flash("Drive approved!")
    
    if action == "reject":
        existing_drive.status = "REJECTED"
        flash("Drive rejected!")
    
    if action == "complete":
        existing_drive.status = "COMPLETED"
        existing_drive.closed_on = datetime.now().strftime("%Y-%m-%d")
        flash("Drive marked as completed!")
    
    elif action == "view":
        return redirect(url_for("view_drive", drive_id = drive_id))
    
    db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/application/<action>/<int:application_id>", methods = ["GET", "POST"])
def admin_application_action(application_id, action):
    if session.get("role") != "admin":
        flash("Not an Admin, login to continue!")
        return redirect(url_for("admin_login"))
    
    existing_application = Application.query.get(application_id)

    if not existing_application:
        flash("Application not found!")
        return redirect(url_for("admin_dashboard"))
    
    if action == "view":
        return render_template("review_application.html", application = existing_application, role = "admin")
    
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/view_drive/<int:drive_id>", methods = ["GET", "POST"])
def view_details(drive_id):
    if session.get("role") != "admin":
        flash("Not an Admin, login to continue!")
        return redirect(url_for("admin_login"))
    
    existing_drive = Placement_Drive.query.get(drive_id)

    if not existing_drive:
        flash("Drive not found!")
        return redirect(url_for("admin_dashboard"))
    
    return render_template("view_drive.html", drive = existing_drive, already_applied=True, role="admin")

#--------------------------------------------------------STUDENT_ROUTES--------------------------------------------------------#

@app.route("/student/register", methods = ["GET", "POST"])
def student_register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        department = request.form["department"]
        skills = request.form["skills"]
        resume_file = request.files["resume"]

        resume_filename = resume_file.filename
        resume_file.save("static/resume/" + resume_filename)

        existing_student = Student.query.filter_by(student_email = email).first()
        if existing_student:
            flash("Student already exists")
            return redirect(url_for("student_register"))
        
        student = Student(student_name = name, 
                          student_email = email, 
                          student_password = password, 
                          department = department, 
                          skills = skills, 
                          resume = resume_filename)
        db.session.add(student)
        db.session.commit()

        flash("Registered successfully!!")
        return redirect(url_for("student_login"))
    
    return render_template("register.html", role = "student")

@app.route("/student/login", methods = ["GET", "POST"])
def student_login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        
        existing_student = Student.query.filter_by(student_email = email).first()

        if not existing_student or existing_student.student_password != password:
            flash("Invalid student login!!")
            return redirect(url_for("student_login"))
        
        if existing_student.is_student_blacklisted == True :
            flash("Cannot Login!")
            return redirect(url_for("student_login"))
        
        session["student_id"] = existing_student.student_id
        session["role"] = "student"
        flash("Logged in successfully! Welcome to your Student dashboard")
        return redirect(url_for("student_dashboard"))
    
    return render_template("login.html", role = "student")

@app.route("/student/dashboard")
def student_dashboard():
    if session.get("role") != "student":
        flash("Not a Student, login to continue!")
        return redirect(url_for("student_login"))
    
    student_id = session.get("student_id")
    student = Student.query.get(student_id)
    approved_companies = Company.query.filter_by(approval_status = "APPROVED").all()
    approved_drives = Placement_Drive.query.filter_by(status = "APPROVED").all()
    my_applications = Application.query.filter_by(student_id = student_id).all()
    applied_drive_ids = {app.drive_id for app in my_applications}
    return render_template("student_dashboard.html",
                           student = student,
                           approved_companies = approved_companies,
                           approved_drives = approved_drives,
                           my_applications = my_applications,
                           applied_drive_ids = applied_drive_ids)

@app.route("/student/company/<int:company_id>")
def student_view_company(company_id):
    if session.get("role") != "student":
        flash("Not a Student, login to continue!")
        return redirect(url_for("student_login"))
    
    company = Company.query.get(company_id)

    if not company or company.approval_status != "APPROVED":
        flash("Company not found!")
        return redirect(url_for("student_dashboard"))
    
    drives = Placement_Drive.query.filter_by(company_id = company_id, status = "APPROVED").all()

    student_id = session.get("student_id")
    applied_drive_ids = { app.drive_id for app in Application.query.filter_by(student_id = student_id).all()}
    return render_template("student_company.html",
                           company = company,
                           drives = drives,
                           applied_drive_ids = applied_drive_ids)

@app.route("/student/view_drive/<int:drive_id>")
def student_view_drive(drive_id):
    if session.get("role") != "student":
        flash("Not a Student, login to continue!")
        return redirect(url_for("student_login"))
    
    drive = Placement_Drive.query.get(drive_id)

    if not drive or drive.status != "APPROVED":
        flash("Drive not found or not available!")
        return redirect(url_for("student_dashboard"))
    
    student_id = session.get("student_id")
    already_applied = Application.query.filter_by(student_id = student_id, drive_id = drive_id).first()

    return render_template("view_drive.html",
                           drive = drive,
                           already_applied = already_applied)

@app.route("/student/apply/<int:drive_id>")
def student_apply(drive_id):
    if session.get("role") != "student":
        flash("Not a Student, login to continue!")
        return redirect(url_for("student_login"))
    
    student_id = session.get("student_id")
    student = Student.query.get(student_id)

    if student.is_student_blacklisted:
        flash("You are blacklisted and cannot apply for drives!")
        return redirect(url_for("student_dashboard"))
    
    if student.is_student_deactivated:
        flash("You are deactivated and cannot apply for drives!")
        return redirect(url_for("student_dashboard"))
    
    drive = Placement_Drive.query.get(drive_id)

    if not drive or drive.status != "APPROVED":
        flash("Drive not available!")
        return redirect(url_for("student_dashboard"))
    
    already_applied = Application.query.filter_by(
        student_id = student_id,
        drive_id = drive_id
    ).first()

    if already_applied:
        flash("You have already applied for this drive!")
        return redirect(url_for("student_dashboard"))
    
    application = Application(
        student_id = student_id,
        drive_id = drive_id,
        status = "Applied")
    
    db.session.add(application)
    db.session.commit()
    
    flash("applied successfully!")
    return redirect(url_for("student_dashboard"))

@app.route("/student/edit_profile", methods = ["GET", "POST"])
def student_edit_profile():
    if session.get("role") != "student":
        flash("Not a Student, login to continue!")
        return redirect(url_for("student_login"))
    
    student = Student.query.get(session.get("student_id"))

    if request.method == "POST":
        student.student_name = request.form["student_name"]
        student.student_email = request.form["student_email"]
        student.department = request.form["department"]
        student.skills = request.form["skills"]

        resume_file = request.files.get("resume")
        if resume_file and resume_file.filename != "":
            resume_file.save("static/resume/" + resume_file.filename)
            student.resume = resume_file.filename

        db.session.commit()
        flash("Profile updated successfully!")
        return redirect(url_for("student_dashboard"))
    
    return render_template("edit_student_profile.html", student = student)

@app.route("/student/application_history")
def student_application_history():
    if session.get("role") != "student":
        flash("Not a Student, login to continue!")
        return redirect(url_for("student_login"))
    
    student_id = session.get("student_id")
    student = Student.query.get(student_id)
    applications = Application.query.filter_by(student_id = student_id).all()
    placements = Placement.query.filter_by(student_id = student_id).all()

    return render_template("application_history.html",
                           student = student,
                           applications = applications,
                           placements = placements)
#--------------------------------------------------------COMPANY_ROUTES--------------------------------------------------------#

@app.route("/company/register", methods = ["GET", "POST"])
def company_register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        hr_contact = request.form["hr_contact"]
        website = request.form["website"]

        existing_company = Company.query.filter_by(company_email = email).first()
        if existing_company:
            flash("Company already exists")
            return redirect(url_for("company_register"))
        
        company = Company(company_name = name, 
                          company_email = email, 
                          company_password = password, 
                          hr_contact = hr_contact, 
                          website = website, 
                          approval_status = "PENDING")
        db.session.add(company)
        db.session.commit()

        flash("Registered successfully. Wait for admin approval.")
        return redirect(url_for("company_login"))
    
    return render_template("register.html", role = "company")

@app.route("/company/login", methods = ["GET", "POST"])
def company_login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        existing_company = Company.query.filter_by(company_email = email).first()

        if not existing_company or existing_company.company_password != password:
            flash("Invalid credentials!")
            return redirect(url_for("company_login"))
        
        if existing_company.approval_status != "APPROVED":
            flash("Approval not yet granted!")
            return redirect(url_for("company_login"))
        
        session["company_id"] = existing_company.company_id
        session["role"] = "company"
        flash("Logged in successfully! Welcome to your Company dashboard")
        return redirect(url_for("company_dashboard"))
    
    return render_template("login.html", role = "company")

@app.route("/company/dashboard")
def company_dashboard():
    if session.get("role") != "company":
        flash("Not a Company, login to continue!")
        return redirect(url_for("company_login"))
    
    company_id = session.get("company_id")
    company = Company.query.get(company_id)
    pending_drives = Placement_Drive.query.filter_by(company_id = company_id, status = "PENDING").all()
    ongoing_drives = Placement_Drive.query.filter_by(company_id = company_id, status = "APPROVED").all()
    closed_drives = Placement_Drive.query.filter(Placement_Drive.company_id == company_id, Placement_Drive.status.in_(["COMPLETED", "CLOSED"])).all()

    drive_application_counts = {}
    all_drives = pending_drives + ongoing_drives + closed_drives
    for drives in all_drives:
        drive_application_counts[drives.drive_id] = Application.query.filter_by(drive_id = drives.drive_id).count()

    return render_template("company_dashboard.html",
                           company = company,
                           pending_drives = pending_drives,
                           ongoing_drives = ongoing_drives,
                           closed_drives = closed_drives,
                           drive_application_counts = drive_application_counts)

@app.route("/company/drive/<action>/<int:drive_id>", methods = ["GET", "POST"])
def company_drive_actions(drive_id, action):
    if session.get("role") != "company":
        flash("Not a Company, login to continue!")
        return redirect(url_for("company_login"))
    
    existing_drive = Placement_Drive.query.get(drive_id)

    if not existing_drive:
        flash("Drive not found!")
        return redirect(url_for("company_dashboard"))
    
    if existing_drive.company_id != session.get("company_id"):
        flash("Unauthorised user!")
        return redirect(url_for("company_dashboard"))
    
    if action == "delete":
        db.session.delete(existing_drive)
        flash("Drive deleted!")
        db.session.commit()
        return redirect(url_for("company_dashboard"))
    
    elif action == "close":
        existing_drive.status = "CLOSED"
        existing_drive.closed_on = datetime.now().strftime("%Y-%m-%d")
        flash("Drive closed!")
    
    elif action == "edit":
        if request.method == "POST":
            existing_drive.job_title = request.form["job_title"]
            existing_drive.job_description = request.form["job_description"]
            existing_drive.eligiblity_criteria = request.form["eligibility_criteria"]
            existing_drive.salary_range = request.form["salary_range"]
            existing_drive.location = request.form["location"]
            existing_drive.interview_mode = request.form["interview_mode"]
            existing_drive.application_deadline = request.form["application_deadline"]
            existing_drive.status = "PENDING"
            
            db.session.commit()
            flash("Drive updated!")
            return redirect(url_for("company_dashboard"))
        
        return render_template("edit_drive.html", drive = existing_drive)
    
    elif action == "view_applications":
        applications = Application.query.filter_by(drive_id = drive_id).all()
        return render_template("view_applications.html", drive = existing_drive, applications = applications)
    
    db.session.commit()
    return redirect(url_for("company_dashboard"))

@app.route("/company/application/<action>/<int:application_id>", methods = ["GET", "POST"])
def company_application_actions(application_id, action):
    if session.get("role") != "company":
        flash("Not a Company, login to continue!")
        return redirect(url_for("company_login"))
    
    existing_application = Application.query.get(application_id)

    if not existing_application:
        flash("Application not found!")
        return redirect(url_for("company_dashboard"))
    
    if existing_application.drive.company_id != session.get("company_id"):
        flash("Unauthorised user!")
        return redirect(url_for("company_dashboard"))
    
    if action == "review":
        if request.method == "POST":
            new_status = request.form["status"]
            existing_application.status = new_status

            if new_status == "Selected":
                already_placed = Placement.query.filter_by(student_id = existing_application.student_id, drive_id = existing_application.drive_id).first()
                
                if not already_placed:
                    placement = Placement( 
                        student_id = existing_application.student_id,
                        drive_id = existing_application.drive_id,
                        company_name = existing_application.drive.company.company_name,
                        job_title = existing_application.drive.job_title,
                        salary = existing_application.drive.salary_range
                    )
                    db.session.add(placement)
            db.session.commit()
            flash("Application status updated!")
            return redirect(url_for("company_drive_actions",
                                    action = "view_applications",
                                    drive_id = existing_application.drive_id))
        return render_template("review_application.html", application = existing_application)
    return redirect(url_for("company_dashboard"))

@app.route("/company/create_drive", methods = ["GET", "POST"])
def create_drive():
    if session.get("role") != "company":
        flash("Not a Company, login to continue!")
        return redirect(url_for("company_login"))
    
    if request.method == "POST":
        new_drive = Placement_Drive(
            company_id = session.get("company_id"),
            job_title = request.form["job_title"],
            job_description = request.form["job_description"],
            eligibility_criteria = request.form["eligibility_criteria"],
            salary_range = request.form["salary_range"],
            location = request.form["location"],
            interview_mode = request.form["interview_mode"],
            application_deadline = request.form["application_deadline"],
            status = "PENDING"
        )
        db.session.add(new_drive)
        db.session.commit()
        flash("Drive created and waiting for admin approval!")
        return redirect(url_for("company_dashboard"))
    
    return render_template("create_drive.html")

@app.route("/company/edit_profile", methods = ["GET", "POST"])
def company_edit_profile():
    if session.get("role") != "company":
        flash("Not a company, login to continue!")
        return redirect(url_for("company_login"))
    
    existing_company = Company.query.get(session.get("company_id"))

    if not existing_company:
        flash("Company not found!")
        return redirect(url_for("company_dashboard"))
    
    if request.method == "POST":
        existing_company.company_name = request.form["company_name"]
        existing_company.hr_contact = request.form["hr_contact"]
        existing_company.website = request.form["website"]
        db.session.commit()
        flash("Profile updated successfully!")
        return redirect(url_for("company_dashboard"))
    
    return render_template("edit_company_profile.html", company = existing_company)
#--------------------------------------------------------LOGOUT_ROUTE--------------------------------------------------------#

@app.route("/logout")
def logout():
    flash("Logged out successfully", "success")
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    print("Database and tables created successfully!")
    app.run(host = '0.0.0.0', debug = True, port = 8080)




        
        
        

        

        


        




        














    
    


