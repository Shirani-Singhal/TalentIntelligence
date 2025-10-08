# check_files.py
import os
import pandas as pd

def check_files():
    print("Current directory:", os.getcwd())
    print("\nAll files in directory:")
    for file in os.listdir('.'):
        print(f"  - {file}")
    
    print("\nCSV files:")
    csv_files = [f for f in os.listdir('.') if f.endswith('.csv')]
    for csv_file in csv_files:
        file_size = os.path.getsize(csv_file)
        print(f"  - {csv_file} ({file_size} bytes)")
        
        # Try to read each CSV
        try:
            df = pd.read_csv(csv_file)
            print(f"    Columns: {df.columns.tolist()}")
            print(f"    Rows: {len(df)}")
            print(f"    First row: {dict(df.iloc[0]) if len(df) > 0 else 'No data'}")
        except Exception as e:
            print(f"    Error reading: {e}")

if __name__ == "__main__":
    check_files()