# create_simple_test.py
def create_simple_test():
    content = """title,skill_name,description,date,participants
Test Training 1,Test Skill,This is a test training,25-12-2025,101,102,103
Test Training 2,Another Skill,Another test training,26-12-2025,201,202"""
    
    with open('simple_test.csv', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Created simple_test.csv")
    print("This file should work without any formatting issues")

if __name__ == "__main__":
    create_simple_test()