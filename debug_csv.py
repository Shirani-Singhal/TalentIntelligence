# debug_csv.py
import csv

def debug_csv_file():
    filename = "training_calendar1.csv"
    
    print(f"Reading {filename} with CSV reader:")
    print("=" * 50)
    
    with open(filename, 'r', encoding='utf-8') as file:
        csv_reader = csv.reader(file)
        for i, row in enumerate(csv_reader):
            print(f"Line {i+1}: {len(row)} fields -> {row}")
            if i >= 10:  # Show first 10 lines
                break
    
    print("\n" + "=" * 50)
    print("Now let's check the problematic line 9 specifically:")
    
    with open(filename, 'r', encoding='utf-8') as file:
        lines = file.readlines()
        for i, line in enumerate(lines):
            if i == 8:  # Line 9 (0-indexed)
                print(f"Line 9 raw: {repr(line)}")
                print(f"Line 9 split by commas: {line.split(',')}")
                print(f"Number of commas: {line.count(',')}")

if __name__ == "__main__":
    debug_csv_file()