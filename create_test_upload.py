# create_test_upload.py
import csv

def create_test_upload():
    test_data = [
        {
            'title': 'Leadership Workshop',
            'skill_name': 'Leadership',
            'description': 'Develop leadership skills for team management',
            'date': '15-12-2025',
            'participants': '101,102,103,104'
        },
        {
            'title': 'Advanced Python Masterclass',
            'skill_name': 'Python',
            'description': 'Advanced Python programming concepts and best practices',
            'date': '20-12-2025',
            'participants': '201,202,203,204,205'
        }
    ]
    
    with open('test_upload.csv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=['title', 'skill_name', 'description', 'date', 'participants'])
        writer.writeheader()
        writer.writerows(test_data)
    
    print("✅ Test upload file created: test_upload.csv")
    print("Use this to test web upload functionality")

if __name__ == "__main__":
    create_test_upload()