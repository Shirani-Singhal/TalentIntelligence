# create_test_file.py
import csv

def create_test_file():
    test_data = [
        {
            'title': 'Python Advanced Workshop',
            'skill_name': 'Python', 
            'description': 'Advanced Python programming concepts',
            'date': '2025-12-20',
            'participants': '101,102,103,104',
            'status': ''
        },
        {
            'title': 'Team Leadership Masterclass',
            'skill_name': 'Leadership',
            'description': 'Advanced leadership and team management', 
            'date': '2025-12-25',
            'participants': '201,202,203',
            'status': ''
        },
        {
            'title': 'Safety Training 2024',
            'skill_name': 'Safety',
            'description': 'Annual safety training update',
            'date': '2024-11-15',  # Past date - will trigger competency update
            'participants': '301,302,303',
            'status': 'completed'
        }
    ]
    
    with open('test_training_upload.csv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=['title', 'skill_name', 'description', 'date', 'participants', 'status'])
        writer.writeheader()
        writer.writerows(test_data)
    
    print("✅ Test CSV created: test_training_upload.csv")
    print("This file contains:")
    print("  - 2 new upcoming trainings")
    print("  - 1 completed training (will update competencies)")
    print("Upload this file to test the functionality!")

if __name__ == "__main__":
    create_test_file()