from app import app, db, User, Skill

with app.app_context():
    User.query.delete()
    Skill.query.delete()
    db.session.commit()

    users = [
        User(user_id=1, name="Alice", role="employee", password="pass123"),
        User(user_id=2, name="Bob", role="employee", password="pass123"),
        User(user_id=3, name="Charlie", role="trainee", password="pass123"),
        User(user_id=4, name="shirani", role="manager", password="pass123"),
    ]

    for u in users:
        db.session.add(u)

    skills = ["Python", "SQL", "Java", "JavaScript", "HTML", "CSS", "React"]
    for s in skills:
        db.session.add(Skill(skill_name=s))

    db.session.commit()
    print("[+] Users & Skills added!")
