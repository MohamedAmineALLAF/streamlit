import pandas as pd
import os
import sys

def convert_csv_to_parquet(csv_path, parquet_path):
    """
    Convert CSV file to Parquet format with data preprocessing.
    Parquet provides ~10-100x faster loading than CSV.
    """
    print(f"[v0] Starting conversion from {csv_path} to {parquet_path}")
    
    try:
        # Read CSV with appropriate settings
        print("[v0] Reading CSV file...")
        df = pd.read_csv(csv_path, sep=';', encoding='utf-8', low_memory=False)
        
        # Data preprocessing (same as in the Streamlit app)
        print("[v0] Preprocessing data...")
        df.columns = df.columns.str.strip()
        df = df.loc[:, ~df.columns.duplicated()]
        df = df.dropna(axis=1, how='all')
        
        numeric_cols = df.select_dtypes(include=['object']).columns
        for col in numeric_cols:
            # Try to convert to float, coercing errors to NaN
            numeric_attempt = pd.to_numeric(df[col], errors='coerce')
            if numeric_attempt.notna().sum() > numeric_attempt.isna().sum():
                df[col] = numeric_attempt
        
        # Convert Created at to datetime
        df['Created at'] = pd.to_datetime(
            df['Created at'].astype(str).str.strip(), 
            dayfirst=True, 
            errors='coerce'
        )
        
        # Clean city names
        df['Consignee City'] = df['Consignee City'].astype(str).str.strip().str.upper()
        df['Consignee City'] = df['Consignee City'].replace({'BENI MELAL': 'BENI MELLAL'})
        
        # Add month string
        df['Mois_str'] = df['Created at'].dt.strftime('%Y-%m')
        
        # Clean hub city if exists
        if 'Current Hub City' in df.columns:
            df['Current Hub City'] = df['Current Hub City'].astype(str).str.strip().str.upper()
        
        # Write to Parquet with compression
        print("[v0] Writing to Parquet format with SNAPPY compression...")
        df.to_parquet(parquet_path, engine='pyarrow', compression='snappy', index=False)
        
        print(f"[v0] ✓ Conversion complete!")
        print(f"[v0] Rows: {len(df):,} | Columns: {len(df.columns)}")
        print(f"[v0] CSV size: {os.path.getsize(csv_path) / 1024 / 1024:.2f} MB")
        print(f"[v0] Parquet size: {os.path.getsize(parquet_path) / 1024 / 1024:.2f} MB")
        
    except Exception as e:
        print(f"[v0] Error during conversion: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Adjust these paths based on your setup
    csv_file = os.path.join(os.path.dirname(__file__), "final.csv")
    parquet_file = os.path.join(os.path.dirname(__file__), "final.parquet")
    
    if not os.path.exists(csv_file):
        print(f"[v0] CSV file not found at {csv_file}")
        sys.exit(1)
    
    convert_csv_to_parquet(csv_file, parquet_file)
