# debug_current_state.py
from app import app, db, TrainingCalendar, Skill
import json

def debug_current_state():
    with app.app_context():
        # Check total trainings
        total_trainings = TrainingCalendar.query.count()
        print(f"📊 Total trainings in database: {total_trainings}")
        
        # List all trainings
        trainings = TrainingCalendar.query.all()
        for training in trainings:
            skill = Skill.query.get(training.skill_id)
            participants = json.loads(training.participants) if training.participants else []
            print(f"  - ID: {training.training_id} | {training.title} | {training.date} | Participants: {len(participants)}")
        
        # Check if test data exists
        test_titles = ['Leadership Workshop', 'Advanced Python Masterclass']
        for title in test_titles:
            exists = TrainingCalendar.query.filter_by(title=title).first()
            print(f"🔍 '{title}' exists: {bool(exists)}")

if __name__ == "__main__":
    debug_current_state()