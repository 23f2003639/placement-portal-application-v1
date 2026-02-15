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
    status = db.Column(db.String, default = "PENDING") # PENDING / APPROVED / REJECTED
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

@app.route("/admin/dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        flash("Not an Admin, login to continue!")
        return redirect(url_for("admin_login"))
    
    pending_companies = Company.query.filter_by(approval_status = "PENDING").all()
    approved_companies = Company.query.filter_by(approval_status = "APPROVED").all()
    students = Student.query.all()
    return render_template("admin_dashboard.html",pending_companies = pending_companies, approved_companies = approved_companies, students = students)

@app.route("/admin/approve/<int:company_id>")
def approve_company(company_id):
    if session.get("role") != "admin":
        flash("Not an Admin, login to continue!")
        return redirect(url_for("admin_login"))
    
    existing_company = Company.query.get(company_id)
    if existing_company: 
        existing_company.approval_status = "APPROVED"
        db.session.commit()

    return redirect(url_for("admin_dashboard"))

#--------------------------------------------------------STUDENT_ROUTES--------------------------------------------------------#

@app.route("/student/register", methods = ["GET", "POST"])
def student_register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        existing_student = Student.query.filter_by(student_email = email).first()
        if existing_student:
            flash("Student already exists")
            return redirect(url_for("student_register"))
        
        student = Student(student_name = name, student_email = email, student_password = password)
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
        
        session["user_id"] = existing_student.student_id
        session["role"] = "student"
        flash("Logged in successfully! Welcome to your Student dashboard")
        return redirect(url_for("student_dashboard"))
    
    return render_template("login.html", role = "student")

@app.route("/student/dashboard")
def student_dashboard():
    if session.get("role") != "student":
        flash("Not a Student, login to continue!")
        return redirect(url_for("student_login"))
    return render_template("student_dashboard.html")

#--------------------------------------------------------COMPANY_ROUTES--------------------------------------------------------#

@app.route("/company/register", methods = ["GET", "POST"])
def company_register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        existing_company = Company.query.filter_by(company_email = email).first()
        if existing_company:
            flash("Company already exists")
            return redirect(url_for("company_register"))
        
        company = Company(company_name = name, company_email = email, company_password = password, approval_status = "PENDING")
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
        
        session["user_id"] = existing_company.company_id
        session["role"] = "company"
        flash("Logged in successfully! Welcome to your Company dashboard")
        return redirect(url_for("company_dashboard"))
    
    return render_template("login.html", role = "company")

@app.route("/company/dashboard")
def company_dashboard():
    if session.get("role") != "company":
        flash("Not a Company, login to continue!")
        return redirect(url_for("company_login"))
    return render_template("company_dashboard.html")

#--------------------------------------------------------LOGOUT_ROUTE--------------------------------------------------------#

@app.route("/logout")
def logout():
    flash("Logged out successfully", "success")
    session.clear()
    return redirect(url_for("home"))


if __name__ == "__main__":
    print("Database and tables created successfully!")
    app.run(host = '0.0.0.0', debug = True, port = 8080)




        
        
        

        

        


        




        














    
    


