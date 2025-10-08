import os
import json
import sqlite3
import pandas as pd
import csv
from datetime import date, datetime
from flask import Flask, render_template, request, redirect, url_for, flash, Response, jsonify
from flask import request
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, login_user, logout_user,
    login_required, UserMixin, current_user
)
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session
import io

# ---------------- APP CONFIG ----------------
app = Flask(__name__)
app.secret_key = "supersecretkey"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///training_matrix.db'
app.config['UPLOAD_FOLDER'] = 'static/uploads'

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ---------------- DATABASE MODELS ----------------
class User(UserMixin, db.Model):
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    role = db.Column(db.String(20))  # employee, manager, trainee
    password = db.Column(db.String(100))  # plaintext for demo

    def get_id(self):
        return str(self.user_id)


class Skill(db.Model):
    skill_id = db.Column(db.Integer, primary_key=True)
    skill_name = db.Column(db.String(100))
    trainings = db.relationship('TrainingCalendar', backref='skill', lazy=True)


class UserSkill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    skill_id = db.Column(db.Integer, db.ForeignKey('skill.skill_id'))
    current_comp = db.Column(db.Integer)
    required_comp = db.Column(db.Integer)
    gap = db.Column(db.Integer)


class TrainingCalendar(db.Model):
    __tablename__ = "training_calendar"
    training_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    date = db.Column(db.Date, nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey("skill.skill_id"), nullable=False)
    participants = db.Column(db.Text)  # Store JSON string


class Assessment(db.Model):
    assessment_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    skill_id = db.Column(db.Integer, db.ForeignKey('skill.skill_id'))
    file_path = db.Column(db.String(200))
    score = db.Column(db.Integer)


with app.app_context():
    db.create_all()

# ---------------- COMPETENCY UPDATE FUNCTION ----------------
def process_completed_training(training, skill_name):
    """Update competencies for participants when a completed training is uploaded"""
    try:
        participants = json.loads(training.participants) if training.participants else []
    except Exception:
        participants = [p.strip() for p in training.participants.split(",") if p.strip()]

    updated_count = 0
    for participant in participants:
        user = None
        try:
            user_id = int(participant.strip())
            user = User.query.get(user_id)
        except ValueError:
            user = User.query.filter(User.name.ilike(participant.strip())).first()

        if user:
            skill = Skill.query.filter(Skill.skill_name.ilike(skill_name)).first()
            if skill:
                record = UserSkill.query.filter_by(user_id=user.user_id, skill_id=skill.skill_id).first()
                if record:
                    new_level = min(record.current_comp + 1, record.required_comp)
                    record.current_comp = new_level
                    record.gap = max(0, record.required_comp - new_level)
                    updated_count += 1
                else:
                    new_record = UserSkill(
                        user_id=user.user_id,
                        skill_id=skill.skill_id,
                        current_comp=1,
                        required_comp=4,
                        gap=3
                    )
                    db.session.add(new_record)
                    updated_count += 1

    db.session.commit()
    return updated_count

# ---------------- LOGIN MANAGER ----------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- ROUTES ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        name = request.form['name']
        password = request.form['password']
        user = User.query.filter_by(name=name, password=password).first()
        if user:
            login_user(user)
            return redirect(url_for('home'))
        flash("Invalid Credentials", "danger")
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


@app.route('/')
@login_required
def home():
    return render_template('home.html', user=current_user)

# ------------------ Employee Gap Analysis ------------------
@app.route("/employee_gap/<emp_id>")
@login_required
def employee_gap(emp_id):
    if current_user.role != 'manager' and current_user.user_id != int(emp_id):
        flash("You don't have permission to view this employee's data", "danger")
        return redirect(url_for('home'))

    user_skills = UserSkill.query.filter_by(user_id=emp_id).all()
    data = []
    user = User.query.get(emp_id)

    print(f"🔍 DEBUG: Checking employee {emp_id} - {user.name if user else 'Unknown'}")

    for us in user_skills:
        skill = Skill.query.get(us.skill_id)
        training_status = "Not Scheduled"

        # Get all trainings for this skill
        trainings = TrainingCalendar.query.filter_by(skill_id=skill.skill_id).all()
        
        print(f"🔍 DEBUG: Skill '{skill.skill_name}' has {len(trainings)} trainings")

        # Check each training to see if this employee is a participant
        for training in trainings:
            try:
                # Parse participants
                if training.participants:
                    try:
                        participants = json.loads(training.participants)
                    except:
                        participants = [p.strip() for p in training.participants.split(",") if p.strip()]
                else:
                    participants = []
                
                print(f"🔍 DEBUG: Training '{training.title}' has participants: {participants}")

                # Check if employee is in participants
                is_participant = False
                for participant in participants:
                    try:
                        # Try to match by user ID
                        participant_id = int(participant)
                        if participant_id == user.user_id:
                            is_participant = True
                            print(f"✅ DEBUG: Found user {user.user_id} in training by ID")
                            break
                    except ValueError:
                        # Try to match by name
                        if user.name.lower().strip() == str(participant).lower().strip():
                            is_participant = True
                            print(f"✅ DEBUG: Found user {user.name} in training by name")
                            break

                if is_participant:
                    # Determine status based on date
                    if training.date < datetime.now().date():
                        training_status = "Completed"
                        print(f"✅ DEBUG: Training '{training.title}' is COMPLETED (date: {training.date})")
                    else:
                        training_status = "Scheduled" 
                        print(f"✅ DEBUG: Training '{training.title}' is SCHEDULED (date: {training.date})")
                    break  # Found a relevant training, no need to check others

            except Exception as e:
                print(f"❌ DEBUG: Error processing training: {e}")
                import traceback
                traceback.print_exc()
                continue

        print(f"🔍 DEBUG: Final training status for {skill.skill_name}: {training_status}")
        
        data.append({
            "emp_id": user.user_id,
            "name": user.name,
            "category": user.role,
            "skill": skill.skill_name,
            "current_comp": us.current_comp,
            "required_comp": us.required_comp,
            "gap": us.gap,
            "training_status": training_status
        })

    return render_template("employee_gap.html", rows=data, emp_name=user.name if user else "Unknown")
# ------------------ CSV Upload (User Skills) ------------------
@app.route('/upload_csv', methods=['GET', 'POST'])
@login_required
def upload_csv():
    if request.method == 'POST':
        file = request.files['file']
        if not file:
            flash("No file uploaded", "danger")
            return redirect(request.url)

        if file.filename.endswith(".csv"):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)

        df.columns = [c.strip().lower() for c in df.columns]
        required_cols = ['emp id', 'name', 'category', 'skill', 'current', 'required']
        if not all(col in df.columns for col in required_cols):
            flash("CSV/Excel missing required columns", "danger")
            return redirect(request.url)

        for _, row in df.iterrows():
            user = User.query.filter_by(user_id=row['emp id']).first()
            if not user:
                user = User(user_id=row['emp id'], name=row['name'],
                            role=row['category'], password="pass")
                db.session.add(user)
                db.session.commit()

            skill = Skill.query.filter_by(skill_name=row['skill']).first()
            if not skill:
                skill = Skill(skill_name=row['skill'])
                db.session.add(skill)
                db.session.commit()

            gap = int(row['required']) - int(row['current'])
            uskill = UserSkill.query.filter_by(user_id=user.user_id,
                                               skill_id=skill.skill_id).first()
            if not uskill:
                uskill = UserSkill(user_id=user.user_id, skill_id=skill.skill_id,
                                   current_comp=row['current'],
                                   required_comp=row['required'], gap=gap)
                db.session.add(uskill)
            else:
                uskill.current_comp = row['current']
                uskill.required_comp = row['required']
                uskill.gap = gap

        db.session.commit()
        flash("✅ Data uploaded successfully!", "success")
        return redirect(url_for('skill_gap'))

    return render_template('upload_csv.html')

# ------------------ Training Calendar Upload ------------------
@app.route("/upload_training", methods=["GET", "POST"])
@login_required
def upload_training():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or file.filename == '':
            flash("❌ Please select a file", "danger")
            return redirect(request.url)

        try:
            # Read and decode the file
            file_content = file.read().decode('utf-8')
            csv_reader = csv.DictReader(file_content.splitlines())
            
            print(f"🔍 DEBUG: CSV fieldnames: {csv_reader.fieldnames}")
            
            success_count = 0
            error_count = 0
            updated_count = 0
            competency_updated_total = 0

            for row_num, row in enumerate(csv_reader, 1):
                try:
                    print(f"🔍 DEBUG: Processing row {row_num}: {dict(row)}")
                    
                    # FLEXIBLE COLUMN MAPPING - Handle different column name variations
                    title = (row.get('title') or row.get('Title') or '').strip()
                    skill_name = (row.get('skill_name') or row.get('Skill Name') or row.get('Skill') or '').strip()
                    description = (row.get('description') or row.get('Description') or '').strip()
                    date_str = (row.get('date') or row.get('Date') or '').strip()
                    participants_raw = (row.get('participants') or row.get('Participants') or '').strip()
                    status = (row.get('status') or row.get('Status') or '').strip()

                    # Validate required fields
                    if not all([title, skill_name, date_str]):
                        print(f"❌ Row {row_num} skipped: Missing required fields. Title: '{title}', Skill: '{skill_name}', Date: '{date_str}'")
                        error_count += 1
                        continue

                    # Parse date - handle different formats including "25-05-21"
                    training_date = None
                    try:
                        # Try your short format first: "25-05-21" (day-month-year)
                        if len(date_str) == 8 and date_str[2] == '-' and date_str[5] == '-':
                            day, month, year_short = date_str.split('-')
                            year_full = f"20{year_short}"  # Convert 21 to 2021
                            training_date = datetime.strptime(f"{day}-{month}-{year_full}", "%d-%m-%Y").date()
                            print(f"🔍 DEBUG: Converted short date {date_str} to {training_date}")
                        else:
                            # Try other common formats
                            try:
                                training_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                            except ValueError:
                                training_date = datetime.strptime(date_str, "%d-%m-%Y").date()
                    except ValueError as e:
                        print(f"❌ Row {row_num} skipped: Invalid date format '{date_str}' - {e}")
                        error_count += 1
                        continue

                    print(f"🔍 DEBUG: Parsed - Title: '{title}', Skill: '{skill_name}', Date: {training_date}")

                    # Process participants
                    participants_list = []
                    if participants_raw:
                        try:
                            participants_list = json.loads(participants_raw)
                            if not isinstance(participants_list, list):
                                participants_list = [str(participants_raw)]
                        except Exception:
                            participants_list = [p.strip() for p in participants_raw.split(",") if p.strip()]
                    
                    participants_json = json.dumps(participants_list)
                    print(f"🔍 DEBUG: Participants: {participants_list}")

                    # Find or create skill
                    skill = Skill.query.filter_by(skill_name=skill_name).first()
                    if not skill:
                        skill = Skill(skill_name=skill_name)
                        db.session.add(skill)
                        db.session.flush()
                        print(f"✅ Created new skill: {skill_name}")

                    # Check for existing training
                    existing_training = TrainingCalendar.query.filter_by(
                        title=title,
                        skill_id=skill.skill_id,
                        date=training_date
                    ).first()

                    training = None
                    if existing_training:
                        # Update existing training
                        existing_training.description = description
                        existing_training.participants = participants_json
                        training = existing_training
                        updated_count += 1
                        print(f"📝 Updated existing training: {title}")
                    else:
                        # Create new training
                        training = TrainingCalendar(
                            title=title,
                            description=description,
                            date=training_date,
                            skill_id=skill.skill_id,
                            participants=participants_json
                        )
                        db.session.add(training)
                        success_count += 1
                        print(f"✅ Added new training: {title}")

                    # Check if training is completed and update competencies
                    is_completed = False
                    if status.lower() == "completed" or training_date < datetime.now().date():
                        is_completed = True
                        print(f"🔍 DEBUG: Training marked as completed: {title}")

                    # Process competency updates for ALL completed trainings
                    if is_completed and training:
                        print(f"🎯 Processing competency update for completed training: {title}")
                        competency_updated = process_completed_training(training, skill_name)
                        if competency_updated > 0:
                            competency_updated_total += competency_updated
                            print(f"✅ Updated competencies for {competency_updated} participants")

                except Exception as e:
                    print(f"❌ Error in row {row_num}: {e}")
                    import traceback
                    traceback.print_exc()
                    error_count += 1
                    continue

            # Commit all changes
            db.session.commit()
            print("💾 Database commit successful")

            # Show results
            if success_count > 0:
                flash(f"✅ Successfully added {success_count} new training(s)", "success")
            if updated_count > 0:
                flash(f"📝 Updated {updated_count} existing training(s)", "info")
            if competency_updated_total > 0:
                flash(f"🎯 Auto-updated competencies for {competency_updated_total} participants in completed trainings", "success")
            if error_count > 0:
                flash(f"⚠️ {error_count} row(s) had errors and were skipped", "warning")

            print(f"📊 Upload Summary: {success_count} new, {updated_count} updated, {competency_updated_total} competency updates, {error_count} errors")
            return redirect(url_for("training_calendar"))

        except Exception as e:
            db.session.rollback()
            print(f"❌ Upload error: {e}")
            import traceback
            traceback.print_exc()
            flash(f"❌ Failed to process file: {e}", "danger")
            return redirect(request.url)

    return render_template("upload_training.html")
# ------------------ Skill Gap Table ------------------
@app.route('/skill_gap')
@login_required
def skill_gap():
    selected_name = request.args.get("name", "")
    selected_category = request.args.get("category", "")
    selected_skill = request.args.get("skill", "")
    selected_status = request.args.get("training_status", "")

    if current_user.role == 'manager':
        user_skills = UserSkill.query.all()
    else:
        user_skills = UserSkill.query.filter_by(user_id=current_user.user_id).all()

    data = []
    for us in user_skills:
        skill = Skill.query.get(us.skill_id)
        user = User.query.get(us.user_id)

        trainings = TrainingCalendar.query.filter_by(skill_id=skill.skill_id).all()
        training_status = "Not Scheduled"
        for t in trainings:
            try:
                participants = json.loads(t.participants) if t.participants else []
            except:
                participants = []
            user_found = False
            for p in participants:
                try:
                    if int(p) == user.user_id:
                        user_found = True
                        break
                except ValueError:
                    if p.strip().lower() == user.name.lower():
                        user_found = True
                        break
            if user_found:
                training_status = "Completed" if t.date < datetime.now().date() else "Scheduled"
                break

        data.append({
            "emp_id": user.user_id,
            "name": user.name,
            "category": user.role,
            "skill": skill.skill_name,
            "current_comp": us.current_comp,
            "required_comp": us.required_comp,
            "gap": us.gap,
            "training_status": training_status
        })

    # --- Apply filters ---
    if selected_name:
        data = [d for d in data if d['name'] == selected_name]
    if selected_category:
        data = [d for d in data if d['category'] == selected_category]
    if selected_skill:
        data = [d for d in data if d['skill'] == selected_skill]
    if selected_status:
        data = [d for d in data if d['training_status'] == selected_status]

    # --- Prepare filter options dynamically ---
    names = sorted(set(user.name for user in User.query.all() if user.name))
    categories = sorted(set(user.role for user in User.query.all() if user.role))
    skills = sorted(set(skill.skill_name for skill in Skill.query.all() if skill.skill_name))
    training_status_options = ["Not Scheduled", "Scheduled", "Completed"]

    return render_template(
        'skill_gap_chart.html',
        rows=data,
        names=names,
        categories=categories,
        skills=skills,
        training_status_options=training_status_options,
        selected_name=selected_name,
        selected_category=selected_category,
        selected_skill=selected_skill,
        selected_status=selected_status
    )

# ------------------ Training Calendar ------------------
@app.route('/training_calendar')
@login_required
def training_calendar() :
    trainings = TrainingCalendar.query.order_by(TrainingCalendar.date.asc()).all()
    training_data = []

    for t in trainings:
        try:
            participants_list = json.loads(t.participants) if t.participants else []
        except:
            participants_list = []

        skill = Skill.query.get(t.skill_id)
        
        # Determine status
        if not participants_list:
            status = "Not Scheduled"
        elif t.date < datetime.now().date():
            status = "Completed"
        else:
            status = "Scheduled"

        training_data.append({
            "training_id": t.training_id,
            "title": t.title,
            "description": t.description,
            "date": t.date,
            "skill": skill.skill_name if skill else None,
            "participants": participants_list,
            "status": status
        })

    return render_template('training_calendar.html', trainings=training_data, current_date=date.today())
#------------------ debug_safety_training------------------
@app.route("/debug_safety_training")
def debug_safety_training():
    """Debug route to check Safety training specifically"""
    # Find Safety skill
    safety_skill = Skill.query.filter(Skill.skill_name.ilike('safety')).first()
    if not safety_skill:
        return "❌ Safety skill not found"
    
    # Find Safety trainings
    safety_trainings = TrainingCalendar.query.filter_by(skill_id=safety_skill.skill_id).all()
    
    result = []
    for training in safety_trainings:
        try:
            participants = json.loads(training.participants) if training.participants else []
        except:
            participants = [p.strip() for p in training.participants.split(",") if p.strip()]
        
        result.append({
            "training_id": training.training_id,
            "title": training.title,
            "date": training.date,
            "is_past": training.date < datetime.now().date(),
            "participants": participants,
            "participant_count": len(participants)
        })
    
    # Check employee 246
    employee_246 = User.query.get(246)
    if employee_246:
        result.append({
            "employee_246": {
                "user_id": employee_246.user_id,
                "name": employee_246.name,
                "exists": True
            }
        })
    else:
        result.append({
            "employee_246": {
                "exists": False
            }
        })
    
    return jsonify(result)
# ---------------------- Debug_employee training ------------------
@app.route("/debug_employee_trainings/<emp_id>")
def debug_employee_trainings(emp_id):
    """Debug route to check all trainings for a specific employee"""
    user = User.query.get(emp_id)
    if not user:
        return jsonify({"error": "Employee not found"})
    
    result = {
        "employee": {
            "user_id": user.user_id,
            "name": user.name
        },
        "trainings": []
    }
    
    # Get all trainings from calendar
    all_trainings = TrainingCalendar.query.all()
    
    for training in all_trainings:
        skill = Skill.query.get(training.skill_id)
        
        # Parse participants
        try:
            participants = json.loads(training.participants) if training.participants else []
        except:
            participants = [p.strip() for p in training.participants.split(",") if p.strip()]
        
        # Check if employee is in participants
        is_participant = False
        participant_type = "not_found"
        
        for participant in participants:
            try:
                participant_id = int(participant)
                if participant_id == user.user_id:
                    is_participant = True
                    participant_type = "id_match"
                    break
            except ValueError:
                if user.name.lower().strip() == str(participant).lower().strip():
                    is_participant = True
                    participant_type = "name_match"
                    break
        
        status = "Not Participant"
        if is_participant:
            if training.date < datetime.now().date():
                status = "Completed"
            else:
                status = "Scheduled"
        
        result["trainings"].append({
            "training_id": training.training_id,
            "title": training.title,
            "skill": skill.skill_name if skill else "Unknown",
            "date": str(training.date),
            "is_past": training.date < datetime.now().date(),
            "participants": participants,
            "is_participant": is_participant,
            "participant_type": participant_type,
            "status": status
        })
    
    return jsonify(result)
#-------------------- Force Update  ---------------------
@app.route("/force_safety_completed")
def force_safety_completed():
    """Force Safety training to show as completed for employee 246"""
    # Get Safety skill
    safety_skill = Skill.query.filter(Skill.skill_name.ilike('safety')).first()
    if not safety_skill:
        return "❌ Safety skill not found"
    
    # Get employee 246
    employee_246 = User.query.get(246)
    if not employee_246:
        return "❌ Employee 246 not found"
    
    # Get Safety trainings
    safety_trainings = TrainingCalendar.query.filter_by(skill_id=safety_skill.skill_id).all()
    
    for training in safety_trainings:
        print(f"🔧 Processing training: {training.title}")
        print(f"🔧 Date: {training.date}, Is Past: {training.date < datetime.now().date()}")
        
        # Force update competency
        updated_count = process_completed_training(training, "Safety")
        print(f"🔧 Updated {updated_count} participants")
    
    flash("✅ Force updated Safety training competencies", "success")
    return redirect(url_for('employee_gap', emp_id=246))

# ------------------ Assessment Upload ------------------
@app.route('/upload_assessment', methods=['GET', 'POST'])
@login_required
def upload_assessment():
    if request.method == 'POST':
        user_id = request.form['user_id']
        skill_id = request.form['skill_id']
        file = request.files['file']

        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])

        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)

        assessment = Assessment(user_id=user_id, skill_id=skill_id, file_path=filepath)
        db.session.add(assessment)
        db.session.commit()

        flash("✅ Assessment Uploaded Successfully", "success")
        return redirect(url_for('home'))

    users = User.query.all()
    skills = Skill.query.all()
    return render_template('upload_assessment.html', users=users, skills=skills)

# ------------------Check Database -----------------
@app.route("/check_database")
def check_database():
    with app.app_context():
        skills = Skill.query.all()
        trainings = TrainingCalendar.query.all()
        
        print(f"Skills in DB: {len(skills)}")
        for skill in skills:
            print(f"  - {skill.skill_name} (ID: {skill.skill_id})")
            
        print(f"Trainings in DB: {len(trainings)}")
        for training in trainings:
            print(f"  - {training.title} on {training.date}")
# ------------------ Check Skills ------------------
@app.route("/check_skills")
def check_skills():
    """Check all skills in the database"""
    skills = Skill.query.all()
    result = "<h1>All Skills in Database</h1>"
    for skill in skills:
        result += f"<p>Skill ID: {skill.skill_id}, Name: '{skill.skill_name}'</p>"
    return result
# -------------------- Check Files ------------------
@app.route("/check_files")
def check_files_route():  # Renamed to avoid conflict
    import os
    import pandas as pd
    
    result = "<h1>File Check</h1>"
    result += f"<p>Current directory: {os.getcwd()}</p>"
    result += "<h2>All files in directory:</h2><ul>"
    
    for file in os.listdir('.'):
        result += f"<li>{file}</li>"
    result += "</ul>"
    
    result += "<h2>CSV files:</h2><ul>"
    csv_files = [f for f in os.listdir('.') if f.endswith('.csv')]
    for csv_file in csv_files:
        file_size = os.path.getsize(csv_file)
        result += f"<li>{csv_file} ({file_size} bytes)</li>"
        
        try:
            df = pd.read_csv(csv_file)
            result += f"<ul><li>Columns: {df.columns.tolist()}</li>"
            result += f"<li>Rows: {len(df)}</li></ul>"
        except Exception as e:
            result += f"<ul><li>Error reading: {e}</li></ul>"
    
    return result
# ------------------check by User_Id------------------
@app.route("/check_user/<int:user_id>")
def get_user(user_id):
    with app.app_context():
        session = Session(db.engine)
        return session.get(User, int(user_id))
# ------------------ PDF Download ------------------
@app.route("/download_skill_gap_pdf")
@login_required
def download_skill_gap_pdf():
    if current_user.role == 'manager':
        user_skills = UserSkill.query.all()
    else:
        user_skills = UserSkill.query.filter_by(user_id=current_user.user_id).all()

    data = []
    for us in user_skills:
        skill = Skill.query.get(us.skill_id)
        user = User.query.get(us.user_id)
        data.append({
            "emp_id": user.user_id,
            "name": user.name,
            "category": user.role,
            "skill": skill.skill_name,
            "current_comp": us.current_comp,
            "required_comp": us.required_comp,
            "gap": us.gap
        })

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    p.setFont("Helvetica-Bold", 14)
    p.drawString(200, 750, "Skill Gap Report")
    p.setFont("Helvetica", 10)
    y = 700
    for row in data:
        text = f"{row['emp_id']} | {row['name']} | {row['skill']} | Current: {row['current_comp']} | Required: {row['required_comp']} | Gap: {row['gap']}"
        p.drawString(50, y, text)
        y -= 15
        if y < 50:
            p.showPage()
            p.setFont("Helvetica", 10)
            y = 750

    p.save()
    buffer.seek(0)

    return Response(buffer, mimetype="application/pdf",
                    headers={"Content-Disposition": "attachment;filename=skill_gap_report.pdf"})

# ------------------ Notifications ------------------
@app.context_processor
def upcoming_trainings():
    today = date.today()
    trainings = TrainingCalendar.query.filter(TrainingCalendar.date >= today).all()
    return dict(upcoming_trainings=len(trainings))

# ------------------ RUN ------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
