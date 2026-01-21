"""Data loading module for ChatBI system."""

import pandas as pd
from pathlib import Path
from typing import Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import DATA_DIR


class DataLoader:
    """Load and manage sales data from CSV files."""
    
    _instance: Optional['DataLoader'] = None
    _sales_df: Optional[pd.DataFrame] = None
    _calendar_df: Optional[pd.DataFrame] = None
    
    def __new__(cls):
        """Singleton pattern to avoid reloading data."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def load_sales_data(self) -> pd.DataFrame:
        """Load sales data from CSV file."""
        if self._sales_df is None:
            sales_path = DATA_DIR / "sales.csv"
            if not sales_path.exists():
                raise FileNotFoundError(f"Sales data not found: {sales_path}")
            
            self._sales_df = pd.read_csv(sales_path)
            self._sales_df['date'] = pd.to_datetime(self._sales_df['date'])
            self._sales_df['year_month'] = self._sales_df['date'].dt.to_period('M').astype(str)
        
        return self._sales_df.copy()
    
    def load_calendar_data(self) -> pd.DataFrame:
        """Load calendar helper table from CSV file."""
        if self._calendar_df is None:
            calendar_path = DATA_DIR / "calendar.csv"
            if not calendar_path.exists():
                raise FileNotFoundError(f"Calendar data not found: {calendar_path}")
            
            self._calendar_df = pd.read_csv(calendar_path)
        
        return self._calendar_df.copy()
    
    def get_available_months(self) -> list[str]:
        """Get list of available months in the sales data."""
        df = self.load_sales_data()
        return sorted(df['year_month'].unique().tolist())
    
    def get_available_skus(self) -> list[dict]:
        """Get list of available SKUs with their info."""
        df = self.load_sales_data()
        skus = df[['sku_id', 'sku_name', 'category']].drop_duplicates()
        return skus.to_dict('records')
    
    def get_available_categories(self) -> list[str]:
        """Get list of available categories."""
        df = self.load_sales_data()
        return sorted(df['category'].unique().tolist())
    
    def get_data_date_range(self) -> dict:
        """Get the date range of available data."""
        df = self.load_sales_data()
        return {
            "min_date": df['date'].min().strftime('%Y-%m-%d'),
            "max_date": df['date'].max().strftime('%Y-%m-%d'),
            "months": self.get_available_months()
        }


# Global instance
data_loader = DataLoader()
