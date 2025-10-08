# clean_csv.py
import csv

def clean_csv_file():
    input_file = "training_calendar1.csv"
    output_file = "training_calendar_clean.csv"
    
    print("Creating clean CSV file...")
    
    with open(input_file, 'r', encoding='utf-8') as infile, \
         open(output_file, 'w', encoding='utf-8', newline='') as outfile:
        
        reader = csv.reader(infile)
        writer = csv.writer(outfile)
        
        for i, row in enumerate(reader):
            if i == 0:
                # Header row
                writer.writerow(['title', 'skill_name', 'description', 'date', 'participants'])
                print(f"Header row written")
            else:
                if len(row) == 5:
                    # Normal row with 5 columns
                    writer.writerow(row)
                    print(f"Row {i}: Normal - {row[0]}")
                elif len(row) > 5:
                    # Problematic row - combine participant IDs into one field
                    title = row[0]
                    skill_name = row[1]
                    description = row[2]
                    date = row[3]
                    
                    # Combine all participant IDs from column 4 onwards
                    participants = ','.join(row[4:])
                    
                    cleaned_row = [title, skill_name, description, date, participants]
                    writer.writerow(cleaned_row)
                    print(f"Row {i}: Fixed - {title} | Participants: {participants}")
                else:
                    print(f"Row {i}: Skipped - insufficient columns ({len(row)})")
    
    print(f"✅ Clean CSV saved as: {output_file}")

if __name__ == "__main__":
    clean_csv_file()