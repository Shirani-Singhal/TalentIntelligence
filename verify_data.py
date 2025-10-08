# verify_data.py
from app import app, db, TrainingCalendar, Skill
import json

def verify_all_trainings():
    with app.app_context():
        trainings = TrainingCalendar.query.order_by(TrainingCalendar.date).all()
        
        print("📋 ALL TRAININGS IN DATABASE:")
        print("=" * 80)
        print(f"Total: {len(trainings)} trainings")
        print()
        
        for training in trainings:
            skill = Skill.query.get(training.skill_id)
            participants = json.loads(training.participants) if training.participants else []
            
            print(f"🏷️  Title: {training.title}")
            print(f"📚 Skill: {skill.skill_name if skill else 'Unknown'}")
            print(f"📅 Date: {training.date}")
            print(f"👥 Participants: {len(participants)}")
            print(f"📝 Description: {training.description[:60]}..." if training.description else "No description")
            print(f"🆔 Training ID: {training.training_id}")
            print("-" * 50)

if __name__ == "__main__":
    verify_all_trainings()