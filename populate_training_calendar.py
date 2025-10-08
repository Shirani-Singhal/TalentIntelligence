# populate_training_calendar.py
import pandas as pd
from datetime import datetime
import os
import json
import csv
from app import app, db, Skill, TrainingCalendar

def populate_training_calendar():
    with app.app_context():
        try:
            print("Current directory:", os.getcwd())
            print("Looking for CSV files...")
            
            csv_filename = "training_calendar1.csv"
            
            # Check if file exists
            if not os.path.exists(csv_filename):
                print(f"ERROR: {csv_filename} not found!")
                print("Available CSV files:", [f for f in os.listdir('.') if f.endswith('.csv')])
                return
            
            file_size = os.path.getsize(csv_filename)
            print(f"File size: {file_size} bytes")
            
            if file_size == 0:
                print(f"ERROR: {csv_filename} is empty!")
                return
            
            # Read CSV with more flexible settings to handle inconsistent fields
            try:
                # First try with error handling for bad lines
                df = pd.read_csv(csv_filename, 
                               encoding='utf-8',
                               on_bad_lines='skip',
                               quotechar='"',
                               skipinitialspace=True)
                print("Successfully read CSV with pandas (skipping bad lines)")
            except Exception as e:
                print(f"Pandas failed: {e}")
                print("Trying manual CSV parsing...")
                df = read_csv_manually(csv_filename)
            
            if df is None or len(df) == 0:
                print("ERROR: Could not read any data from CSV file")
                return
            
            print("CSV Columns:", df.columns.tolist())
            print(f"Number of rows: {len(df)}")
            print("\nFirst 3 rows:")
            print(df.head(3))
            
            # Clean column names
            df.columns = df.columns.str.strip()
            print("Cleaned columns:", df.columns.tolist())
            
            # Map column names to expected format
            column_mapping = {}
            expected_columns = ['title', 'skill_name', 'description', 'date', 'participants']
            
            for col in df.columns:
                col_lower = col.lower()
                if 'title' in col_lower:
                    column_mapping[col] = 'title'
                elif 'skill' in col_lower:
                    column_mapping[col] = 'skill_name'
                elif 'desc' in col_lower:
                    column_mapping[col] = 'description'
                elif 'date' in col_lower:
                    column_mapping[col] = 'date'
                elif 'participant' in col_lower:
                    column_mapping[col] = 'participants'
            
            print("Column mapping:", column_mapping)
            
            # Rename columns
            df = df.rename(columns=column_mapping)
            
            # Check if we have the required columns
            missing_columns = [col for col in expected_columns if col not in df.columns]
            if missing_columns:
                print(f"WARNING: Missing columns after mapping: {missing_columns}")
                print("Available columns:", df.columns.tolist())
            
            training_count = 0
            skill_count = 0
            skipped_count = 0
            
            # DON'T delete existing data - this preserves web uploads
            # TrainingCalendar.query.delete()  - REMOVED
            
            for index, row in df.iterrows():
                try:
                    # Skip rows with missing critical data
                    if pd.isna(row.get('title')) or pd.isna(row.get('skill_name')):
                        print(f"Skipping row {index}: missing title or skill_name")
                        continue
                    
                    print(f"\nProcessing row {index}: {row.get('title', 'No title')}")
                    
                    # Clean the skill name
                    skill_name = str(row.get('skill_name', '')).strip()
                    if not skill_name:
                        print(f"  Skipping: empty skill name")
                        continue
                    
                    # Find or create skill
                    skill = Skill.query.filter_by(skill_name=skill_name).first()
                    if not skill:
                        skill = Skill(skill_name=skill_name)
                        db.session.add(skill)
                        db.session.flush()
                        skill_count += 1
                        print(f"  Created new skill: {skill_name} (ID: {skill.skill_id})")

                    # Parse date
                    date_str = str(row.get('date', '')).strip()
                    training_date = None
                    
                    if date_str:
                        try:
                            training_date = datetime.strptime(date_str, "%d-%m-%Y").date()
                        except ValueError:
                            try:
                                training_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                            except ValueError:
                                print(f"  WARNING: Invalid date format: {date_str}")
                    
                    if not training_date:
                        print(f"  WARNING: Using today's date for missing/invalid date")
                        training_date = datetime.now().date()

                    # Process participants
                    participants_raw = str(row.get('participants', '')).strip()
                    participants_json = "[]"
                    
                    if participants_raw and participants_raw.lower() != 'nan':
                        try:
                            if participants_raw.startswith('[') and participants_raw.endswith(']'):
                                participants_list = json.loads(participants_raw)
                            else:
                                participants_list = [p.strip() for p in participants_raw.split(",") if p.strip()]
                            
                            participants_json = json.dumps(participants_list)
                        except Exception as e:
                            print(f"  WARNING: Error processing participants '{participants_raw}': {e}")
                            participants_json = json.dumps([participants_raw])

                    # Check if training already exists (based on title, skill, and date)
                    existing_training = TrainingCalendar.query.filter_by(
                        title=str(row.get('title', '')).strip(),
                        skill_id=skill.skill_id,
                        date=training_date
                    ).first()
                    
                    if not existing_training:
                        # Create training record
                        training = TrainingCalendar(
                            skill_id=skill.skill_id,
                            title=str(row.get('title', '')).strip(),
                            description=str(row.get('description', '')).strip(),
                            date=training_date,
                            participants=participants_json
                        )
                        db.session.add(training)
                        training_count += 1
                        print(f"  ✅ Added training: {row.get('title', 'No title')} on {training_date}")
                    else:
                        skipped_count += 1
                        print(f"  ⏭️ Skipped duplicate: {row.get('title', 'No title')} (already exists)")
                    
                except Exception as e:
                    print(f"  ❌ ERROR processing row {index}: {e}")
                    import traceback
                    traceback.print_exc()
                    continue

            # Commit all changes
            db.session.commit()
            
            # Show final summary
            total_trainings = TrainingCalendar.query.count()
            print(f"\n🎉 SUCCESS SUMMARY:")
            print(f"📊 New trainings added: {training_count}")
            print(f"📊 New skills added: {skill_count}")
            print(f"⏭️ Skipped duplicates: {skipped_count}")
            print(f"📈 Total trainings in database: {total_trainings}")
            
            # Verify the data
            trainings = TrainingCalendar.query.all()
            print(f"\nSample of trainings in database:")
            for training in trainings[:5]:
                skill = Skill.query.get(training.skill_id)
                print(f"  - {training.title} ({skill.skill_name}) on {training.date}")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()

def read_csv_manually(filename):
    """Manual CSV reading for problematic files"""
    data = []
    with open(filename, 'r', encoding='utf-8') as file:
        csv_reader = csv.reader(file)
        headers = next(csv_reader)
        print(f"Manual reading - Headers: {headers}")
        
        for i, row in enumerate(csv_reader):
            try:
                if len(row) >= 5:
                    if len(row) > 5:
                        row[2] = ', '.join(str(x) for x in row[2:-2] if x.strip())
                    data.append(row[:5])
                else:
                    print(f"Skipping row {i}: insufficient columns ({len(row)})")
            except Exception as e:
                print(f"Error processing row {i}: {e}")
    
    if data:
        df = pd.DataFrame(data, columns=headers[:5] if len(headers) >= 5 else ['col1', 'col2', 'col3', 'col4', 'col5'])
        return df
    return None

if __name__ == "__main__":
    populate_training_calendar()