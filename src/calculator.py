"""Metrics calculation engine for ChatBI system.

All numerical calculations MUST be performed here.
LLM is NOT allowed to generate or guess any numbers.
"""

import pandas as pd
from typing import Optional
from .data_loader import data_loader


class MetricsCalculator:
    """Calculate various sales metrics from the data."""
    
    def __init__(self):
        self.df = data_loader.load_sales_data()
        self.calendar = data_loader.load_calendar_data()
    
    # ==================== Monthly Aggregate Metrics ====================
    
    def get_monthly_summary(self, year_month: str) -> dict:
        """
        Get monthly summary metrics.
        
        Args:
            year_month: Month in format 'YYYY-MM' (e.g., '2026-01')
            
        Returns:
            Dictionary with total_quantity, total_revenue, avg_price, sku_count
        """
        monthly_data = self.df[self.df['year_month'] == year_month]
        
        if monthly_data.empty:
            return {
                "error": f"No data available for {year_month}",
                "available_months": data_loader.get_available_months()
            }
        
        total_quantity = int(monthly_data['quantity'].sum())
        total_revenue = float(monthly_data['revenue'].sum())
        avg_price = float(monthly_data['revenue'].sum() / monthly_data['quantity'].sum())
        sku_count = monthly_data['sku_id'].nunique()
        
        return {
            "year_month": year_month,
            "total_quantity": total_quantity,
            "total_revenue": round(total_revenue, 2),
            "avg_price": round(avg_price, 2),
            "sku_count": sku_count,
            "data_points": len(monthly_data)
        }
    
    def get_monthly_by_category(self, year_month: str) -> dict:
        """
        Get monthly metrics broken down by category.
        
        Args:
            year_month: Month in format 'YYYY-MM'
            
        Returns:
            Dictionary with category-level breakdown
        """
        monthly_data = self.df[self.df['year_month'] == year_month]
        
        if monthly_data.empty:
            return {
                "error": f"No data available for {year_month}",
                "available_months": data_loader.get_available_months()
            }
        
        category_summary = monthly_data.groupby('category').agg({
            'quantity': 'sum',
            'revenue': 'sum',
            'sku_id': 'nunique'
        }).reset_index()
        
        category_summary.columns = ['category', 'total_quantity', 'total_revenue', 'sku_count']
        total_revenue = category_summary['total_revenue'].sum()
        category_summary['revenue_share'] = (category_summary['total_revenue'] / total_revenue * 100).round(2)
        
        return {
            "year_month": year_month,
            "categories": category_summary.to_dict('records'),
            "total_revenue": round(total_revenue, 2)
        }
    
    # ==================== SKU-level Metrics ====================
    
    def get_sku_monthly_metrics(self, sku_id: str, year_month: str) -> dict:
        """
        Get monthly metrics for a specific SKU.
        
        Args:
            sku_id: SKU identifier (e.g., 'SKU001')
            year_month: Month in format 'YYYY-MM'
            
        Returns:
            Dictionary with SKU-specific metrics
        """
        sku_data = self.df[(self.df['sku_id'] == sku_id) & (self.df['year_month'] == year_month)]
        
        if sku_data.empty:
            # Check if SKU exists at all
            all_sku_data = self.df[self.df['sku_id'] == sku_id]
            if all_sku_data.empty:
                return {
                    "error": f"SKU {sku_id} not found",
                    "available_skus": [s['sku_id'] for s in data_loader.get_available_skus()]
                }
            return {
                "error": f"No data for SKU {sku_id} in {year_month}",
                "available_months_for_sku": sorted(all_sku_data['year_month'].unique().tolist())
            }
        
        sku_name = sku_data['sku_name'].iloc[0]
        category = sku_data['category'].iloc[0]
        total_quantity = int(sku_data['quantity'].sum())
        total_revenue = float(sku_data['revenue'].sum())
        avg_price = float(total_revenue / total_quantity)
        
        # Calculate share of total monthly revenue
        monthly_total = self.df[self.df['year_month'] == year_month]['revenue'].sum()
        revenue_share = (total_revenue / monthly_total * 100)
        
        return {
            "sku_id": sku_id,
            "sku_name": sku_name,
            "category": category,
            "year_month": year_month,
            "total_quantity": total_quantity,
            "total_revenue": round(total_revenue, 2),
            "avg_price": round(avg_price, 2),
            "revenue_share": round(revenue_share, 2)
        }
    
    def get_sku_metrics_by_name(self, sku_name_query: str, year_month: str) -> dict:
        """
        Get monthly metrics for a SKU by name (partial match).
        
        Args:
            sku_name_query: Partial SKU name to search
            year_month: Month in format 'YYYY-MM'
            
        Returns:
            Dictionary with SKU-specific metrics or matching suggestions
        """
        # Find matching SKUs
        mask = self.df['sku_name'].str.contains(sku_name_query, case=False, na=False)
        matching_skus = self.df[mask]['sku_id'].unique()
        
        if len(matching_skus) == 0:
            return {
                "error": f"No SKU matching '{sku_name_query}' found",
                "available_skus": [s['sku_name'] for s in data_loader.get_available_skus()]
            }
        
        if len(matching_skus) == 1:
            return self.get_sku_monthly_metrics(matching_skus[0], year_month)
        
        # Multiple matches - return all
        results = []
        for sku_id in matching_skus:
            result = self.get_sku_monthly_metrics(sku_id, year_month)
            if "error" not in result:
                results.append(result)
        
        return {
            "query": sku_name_query,
            "year_month": year_month,
            "matching_skus": results,
            "count": len(results)
        }
    
    # ==================== Comparison Metrics (YoY, MoM) ====================
    
    def get_yoy_comparison(self, year_month: str, metric: str = "revenue") -> dict:
        """
        Calculate Year-over-Year comparison.
        
        Args:
            year_month: Current month in format 'YYYY-MM' (e.g., '2026-01')
            metric: 'revenue' or 'quantity'
            
        Returns:
            Dictionary with YoY comparison results
        """
        if metric not in ['revenue', 'quantity']:
            return {"error": f"Invalid metric: {metric}. Must be 'revenue' or 'quantity'"}
        
        # Get comparison month from calendar
        calendar_row = self.calendar[self.calendar['year_month'] == year_month]
        if calendar_row.empty:
            return {
                "error": f"Month {year_month} not in calendar",
                "available_months": self.calendar['year_month'].tolist()
            }
        
        yoy_month = calendar_row['yoy_compare_month'].iloc[0]
        
        # Get current period data
        current_data = self.df[self.df['year_month'] == year_month]
        previous_data = self.df[self.df['year_month'] == yoy_month]
        
        if current_data.empty:
            return {
                "error": f"No data for current month {year_month}",
                "available_months": data_loader.get_available_months()
            }
        
        current_value = float(current_data[metric].sum())
        
        if previous_data.empty:
            return {
                "year_month": year_month,
                "compare_month": yoy_month,
                "comparison_type": "YoY",
                "metric": metric,
                "current_value": round(current_value, 2),
                "previous_value": None,
                "change": None,
                "change_rate": None,
                "note": f"No data available for comparison period {yoy_month}"
            }
        
        previous_value = float(previous_data[metric].sum())
        change = current_value - previous_value
        change_rate = (change / previous_value * 100) if previous_value != 0 else None
        
        return {
            "year_month": year_month,
            "compare_month": yoy_month,
            "comparison_type": "YoY",
            "metric": metric,
            "current_value": round(current_value, 2),
            "previous_value": round(previous_value, 2),
            "change": round(change, 2),
            "change_rate": round(change_rate, 2) if change_rate else None
        }
    
    def get_mom_comparison(self, year_month: str, metric: str = "revenue") -> dict:
        """
        Calculate Month-over-Month comparison.
        
        Args:
            year_month: Current month in format 'YYYY-MM'
            metric: 'revenue' or 'quantity'
            
        Returns:
            Dictionary with MoM comparison results
        """
        if metric not in ['revenue', 'quantity']:
            return {"error": f"Invalid metric: {metric}. Must be 'revenue' or 'quantity'"}
        
        # Get comparison month from calendar
        calendar_row = self.calendar[self.calendar['year_month'] == year_month]
        if calendar_row.empty:
            return {
                "error": f"Month {year_month} not in calendar",
                "available_months": self.calendar['year_month'].tolist()
            }
        
        mom_month = calendar_row['mom_compare_month'].iloc[0]
        
        # Get current period data
        current_data = self.df[self.df['year_month'] == year_month]
        previous_data = self.df[self.df['year_month'] == mom_month]
        
        if current_data.empty:
            return {
                "error": f"No data for current month {year_month}",
                "available_months": data_loader.get_available_months()
            }
        
        current_value = float(current_data[metric].sum())
        
        if previous_data.empty:
            return {
                "year_month": year_month,
                "compare_month": mom_month,
                "comparison_type": "MoM",
                "metric": metric,
                "current_value": round(current_value, 2),
                "previous_value": None,
                "change": None,
                "change_rate": None,
                "note": f"No data available for comparison period {mom_month}"
            }
        
        previous_value = float(previous_data[metric].sum())
        change = current_value - previous_value
        change_rate = (change / previous_value * 100) if previous_value != 0 else None
        
        return {
            "year_month": year_month,
            "compare_month": mom_month,
            "comparison_type": "MoM",
            "metric": metric,
            "current_value": round(current_value, 2),
            "previous_value": round(previous_value, 2),
            "change": round(change, 2),
            "change_rate": round(change_rate, 2) if change_rate else None
        }
    
    def get_sku_yoy_comparison(self, sku_id: str, year_month: str, metric: str = "revenue") -> dict:
        """
        Calculate Year-over-Year comparison for a specific SKU.
        
        Args:
            sku_id: SKU identifier
            year_month: Current month
            metric: 'revenue' or 'quantity'
            
        Returns:
            Dictionary with SKU-level YoY comparison
        """
        if metric not in ['revenue', 'quantity']:
            return {"error": f"Invalid metric: {metric}. Must be 'revenue' or 'quantity'"}
        
        # Get comparison month from calendar
        calendar_row = self.calendar[self.calendar['year_month'] == year_month]
        if calendar_row.empty:
            return {"error": f"Month {year_month} not in calendar"}
        
        yoy_month = calendar_row['yoy_compare_month'].iloc[0]
        
        # Get current and previous data for SKU
        current_data = self.df[(self.df['year_month'] == year_month) & (self.df['sku_id'] == sku_id)]
        previous_data = self.df[(self.df['year_month'] == yoy_month) & (self.df['sku_id'] == sku_id)]
        
        if current_data.empty:
            return {
                "error": f"No data for SKU {sku_id} in {year_month}",
                "sku_id": sku_id
            }
        
        sku_name = current_data['sku_name'].iloc[0]
        current_value = float(current_data[metric].sum())
        
        if previous_data.empty:
            return {
                "sku_id": sku_id,
                "sku_name": sku_name,
                "year_month": year_month,
                "compare_month": yoy_month,
                "comparison_type": "YoY",
                "metric": metric,
                "current_value": round(current_value, 2),
                "previous_value": None,
                "change": None,
                "change_rate": None,
                "note": f"No data for comparison period {yoy_month}"
            }
        
        previous_value = float(previous_data[metric].sum())
        change = current_value - previous_value
        change_rate = (change / previous_value * 100) if previous_value != 0 else None
        
        return {
            "sku_id": sku_id,
            "sku_name": sku_name,
            "year_month": year_month,
            "compare_month": yoy_month,
            "comparison_type": "YoY",
            "metric": metric,
            "current_value": round(current_value, 2),
            "previous_value": round(previous_value, 2),
            "change": round(change, 2),
            "change_rate": round(change_rate, 2) if change_rate else None
        }
    
    # ==================== Ranking Metrics ====================
    
    def get_top_skus(self, year_month: str, metric: str = "revenue", top_n: int = 5, ascending: bool = False) -> dict:
        """
        Get top/bottom N SKUs by a metric.
        
        Args:
            year_month: Month in format 'YYYY-MM'
            metric: 'revenue' or 'quantity'
            top_n: Number of SKUs to return
            ascending: If True, return bottom N instead of top N
            
        Returns:
            Dictionary with ranked SKUs
        """
        if metric not in ['revenue', 'quantity']:
            return {"error": f"Invalid metric: {metric}. Must be 'revenue' or 'quantity'"}
        
        monthly_data = self.df[self.df['year_month'] == year_month]
        
        if monthly_data.empty:
            return {
                "error": f"No data for {year_month}",
                "available_months": data_loader.get_available_months()
            }
        
        sku_summary = monthly_data.groupby(['sku_id', 'sku_name', 'category']).agg({
            'quantity': 'sum',
            'revenue': 'sum'
        }).reset_index()
        
        sku_summary = sku_summary.sort_values(metric, ascending=ascending).head(top_n)
        sku_summary['rank'] = range(1, len(sku_summary) + 1)
        
        total = monthly_data[metric].sum()
        sku_summary['share'] = (sku_summary[metric] / total * 100).round(2)
        
        return {
            "year_month": year_month,
            "metric": metric,
            "ranking_type": "bottom" if ascending else "top",
            "top_n": top_n,
            "skus": sku_summary.to_dict('records'),
            "total": round(float(total), 2)
        }
    
    def get_top_growth_skus(self, year_month: str, comparison_type: str = "YoY", 
                           metric: str = "revenue", top_n: int = 5, ascending: bool = False) -> dict:
        """
        Get top/bottom N SKUs by growth rate.
        
        Args:
            year_month: Current month
            comparison_type: 'YoY' or 'MoM'
            metric: 'revenue' or 'quantity'
            top_n: Number of SKUs to return
            ascending: If True, return biggest decliners
            
        Returns:
            Dictionary with SKUs ranked by growth
        """
        if metric not in ['revenue', 'quantity']:
            return {"error": f"Invalid metric: {metric}"}
        if comparison_type not in ['YoY', 'MoM']:
            return {"error": f"Invalid comparison_type: {comparison_type}. Must be 'YoY' or 'MoM'"}
        
        # Get comparison month
        calendar_row = self.calendar[self.calendar['year_month'] == year_month]
        if calendar_row.empty:
            return {"error": f"Month {year_month} not in calendar"}
        
        compare_month = calendar_row['yoy_compare_month' if comparison_type == 'YoY' else 'mom_compare_month'].iloc[0]
        
        # Get current period data
        current_data = self.df[self.df['year_month'] == year_month].groupby('sku_id').agg({
            'sku_name': 'first',
            'category': 'first',
            metric: 'sum'
        }).reset_index()
        current_data.columns = ['sku_id', 'sku_name', 'category', 'current_value']
        
        # Get previous period data
        previous_data = self.df[self.df['year_month'] == compare_month].groupby('sku_id').agg({
            metric: 'sum'
        }).reset_index()
        previous_data.columns = ['sku_id', 'previous_value']
        
        if current_data.empty:
            return {
                "error": f"No data for {year_month}",
                "available_months": data_loader.get_available_months()
            }
        
        # Merge and calculate growth
        merged = current_data.merge(previous_data, on='sku_id', how='left')
        merged['previous_value'] = merged['previous_value'].fillna(0)
        
        # Calculate growth rate (handle division by zero)
        merged['change'] = merged['current_value'] - merged['previous_value']
        merged['growth_rate'] = merged.apply(
            lambda row: (row['change'] / row['previous_value'] * 100) 
            if row['previous_value'] != 0 else (100.0 if row['change'] > 0 else 0.0),
            axis=1
        )
        
        # Sort and get top N
        merged = merged.sort_values('growth_rate', ascending=ascending).head(top_n)
        merged['rank'] = range(1, len(merged) + 1)
        
        # Round values
        merged['current_value'] = merged['current_value'].round(2)
        merged['previous_value'] = merged['previous_value'].round(2)
        merged['change'] = merged['change'].round(2)
        merged['growth_rate'] = merged['growth_rate'].round(2)
        
        return {
            "year_month": year_month,
            "compare_month": compare_month,
            "comparison_type": comparison_type,
            "metric": metric,
            "ranking_type": "biggest_decline" if ascending else "top_growth",
            "top_n": top_n,
            "skus": merged.to_dict('records')
        }
    
    # ==================== Yearly & Period Aggregate Metrics ====================
    
    def get_yearly_summary(self, year: int) -> dict:
        """
        Get yearly summary metrics.
        
        Args:
            year: Year (e.g., 2025)
            
        Returns:
            Dictionary with total_quantity, total_revenue, avg_price, sku_count, monthly_breakdown
        """
        year_str = str(year)
        yearly_data = self.df[self.df['year_month'].str.startswith(year_str)]
        
        if yearly_data.empty:
            available_years = sorted(self.df['year_month'].str[:4].unique().tolist())
            return {
                "error": f"No data available for year {year}",
                "available_years": available_years
            }
        
        total_quantity = int(yearly_data['quantity'].sum())
        total_revenue = float(yearly_data['revenue'].sum())
        avg_price = float(total_revenue / total_quantity) if total_quantity > 0 else 0
        sku_count = yearly_data['sku_id'].nunique()
        
        # Monthly breakdown
        monthly_breakdown = yearly_data.groupby('year_month').agg({
            'quantity': 'sum',
            'revenue': 'sum'
        }).reset_index()
        monthly_breakdown.columns = ['year_month', 'quantity', 'revenue']
        monthly_breakdown = monthly_breakdown.sort_values('year_month')
        
        return {
            "year": year,
            "total_quantity": total_quantity,
            "total_revenue": round(total_revenue, 2),
            "avg_price": round(avg_price, 2),
            "sku_count": sku_count,
            "months_with_data": len(monthly_breakdown),
            "monthly_breakdown": monthly_breakdown.to_dict('records')
        }
    
    def get_sku_yearly_metrics(self, sku_id: str, year: int) -> dict:
        """
        Get yearly metrics for a specific SKU.
        
        Args:
            sku_id: SKU identifier (e.g., 'SKU001')
            year: Year (e.g., 2025)
            
        Returns:
            Dictionary with SKU-specific yearly metrics
        """
        year_str = str(year)
        sku_yearly_data = self.df[
            (self.df['sku_id'] == sku_id) & 
            (self.df['year_month'].str.startswith(year_str))
        ]
        
        if sku_yearly_data.empty:
            # Check if SKU exists at all
            all_sku_data = self.df[self.df['sku_id'] == sku_id]
            if all_sku_data.empty:
                return {
                    "error": f"SKU {sku_id} not found",
                    "available_skus": [s['sku_id'] for s in data_loader.get_available_skus()]
                }
            available_years = sorted(all_sku_data['year_month'].str[:4].unique().tolist())
            return {
                "error": f"No data for SKU {sku_id} in year {year}",
                "available_years_for_sku": available_years
            }
        
        sku_name = sku_yearly_data['sku_name'].iloc[0]
        category = sku_yearly_data['category'].iloc[0]
        total_quantity = int(sku_yearly_data['quantity'].sum())
        total_revenue = float(sku_yearly_data['revenue'].sum())
        avg_price = float(total_revenue / total_quantity) if total_quantity > 0 else 0
        
        # Calculate share of total yearly revenue
        yearly_total = self.df[self.df['year_month'].str.startswith(year_str)]['revenue'].sum()
        revenue_share = (total_revenue / yearly_total * 100) if yearly_total > 0 else 0
        
        # Monthly breakdown for this SKU
        monthly_breakdown = sku_yearly_data.groupby('year_month').agg({
            'quantity': 'sum',
            'revenue': 'sum'
        }).reset_index()
        monthly_breakdown.columns = ['year_month', 'quantity', 'revenue']
        monthly_breakdown = monthly_breakdown.sort_values('year_month')
        
        return {
            "sku_id": sku_id,
            "sku_name": sku_name,
            "category": category,
            "year": year,
            "total_quantity": total_quantity,
            "total_revenue": round(total_revenue, 2),
            "avg_price": round(avg_price, 2),
            "revenue_share": round(revenue_share, 2),
            "months_with_data": len(monthly_breakdown),
            "monthly_breakdown": monthly_breakdown.to_dict('records')
        }
    
    def get_period_summary(self, start_month: str, end_month: str) -> dict:
        """
        Get summary metrics for a custom time period.
        
        Args:
            start_month: Start month in format 'YYYY-MM' (inclusive)
            end_month: End month in format 'YYYY-MM' (inclusive)
            
        Returns:
            Dictionary with period metrics
        """
        period_data = self.df[
            (self.df['year_month'] >= start_month) & 
            (self.df['year_month'] <= end_month)
        ]
        
        if period_data.empty:
            return {
                "error": f"No data available for period {start_month} to {end_month}",
                "available_months": data_loader.get_available_months()
            }
        
        total_quantity = int(period_data['quantity'].sum())
        total_revenue = float(period_data['revenue'].sum())
        avg_price = float(total_revenue / total_quantity) if total_quantity > 0 else 0
        sku_count = period_data['sku_id'].nunique()
        
        # Monthly breakdown
        monthly_breakdown = period_data.groupby('year_month').agg({
            'quantity': 'sum',
            'revenue': 'sum'
        }).reset_index()
        monthly_breakdown.columns = ['year_month', 'quantity', 'revenue']
        monthly_breakdown = monthly_breakdown.sort_values('year_month')
        
        return {
            "start_month": start_month,
            "end_month": end_month,
            "total_quantity": total_quantity,
            "total_revenue": round(total_revenue, 2),
            "avg_price": round(avg_price, 2),
            "sku_count": sku_count,
            "months_count": len(monthly_breakdown),
            "monthly_breakdown": monthly_breakdown.to_dict('records')
        }
    
    def get_sku_period_metrics(self, sku_id: str, start_month: str, end_month: str) -> dict:
        """
        Get metrics for a specific SKU over a custom time period.
        
        Args:
            sku_id: SKU identifier
            start_month: Start month in format 'YYYY-MM' (inclusive)
            end_month: End month in format 'YYYY-MM' (inclusive)
            
        Returns:
            Dictionary with SKU-specific period metrics
        """
        sku_period_data = self.df[
            (self.df['sku_id'] == sku_id) & 
            (self.df['year_month'] >= start_month) & 
            (self.df['year_month'] <= end_month)
        ]
        
        if sku_period_data.empty:
            # Check if SKU exists at all
            all_sku_data = self.df[self.df['sku_id'] == sku_id]
            if all_sku_data.empty:
                return {
                    "error": f"SKU {sku_id} not found",
                    "available_skus": [s['sku_id'] for s in data_loader.get_available_skus()]
                }
            return {
                "error": f"No data for SKU {sku_id} in period {start_month} to {end_month}",
                "available_months_for_sku": sorted(all_sku_data['year_month'].unique().tolist())
            }
        
        sku_name = sku_period_data['sku_name'].iloc[0]
        category = sku_period_data['category'].iloc[0]
        total_quantity = int(sku_period_data['quantity'].sum())
        total_revenue = float(sku_period_data['revenue'].sum())
        avg_price = float(total_revenue / total_quantity) if total_quantity > 0 else 0
        
        # Calculate share of total period revenue
        period_total = self.df[
            (self.df['year_month'] >= start_month) & 
            (self.df['year_month'] <= end_month)
        ]['revenue'].sum()
        revenue_share = (total_revenue / period_total * 100) if period_total > 0 else 0
        
        # Monthly breakdown
        monthly_breakdown = sku_period_data.groupby('year_month').agg({
            'quantity': 'sum',
            'revenue': 'sum'
        }).reset_index()
        monthly_breakdown.columns = ['year_month', 'quantity', 'revenue']
        monthly_breakdown = monthly_breakdown.sort_values('year_month')
        
        return {
            "sku_id": sku_id,
            "sku_name": sku_name,
            "category": category,
            "start_month": start_month,
            "end_month": end_month,
            "total_quantity": total_quantity,
            "total_revenue": round(total_revenue, 2),
            "avg_price": round(avg_price, 2),
            "revenue_share": round(revenue_share, 2),
            "months_count": len(monthly_breakdown),
            "monthly_breakdown": monthly_breakdown.to_dict('records')
        }
    
    # ==================== Sales Decomposition (Bonus) ====================
    
    def decompose_revenue_change(self, year_month: str, comparison_type: str = "YoY") -> dict:
        """
        Decompose revenue change into quantity and price contributions.
        
        Revenue change = Quantity effect + Price effect
        - Quantity effect = (Q1 - Q0) * P0
        - Price effect = (P1 - P0) * Q1
        
        Args:
            year_month: Current month
            comparison_type: 'YoY' or 'MoM'
            
        Returns:
            Dictionary with decomposition results
        """
        # Get comparison month
        calendar_row = self.calendar[self.calendar['year_month'] == year_month]
        if calendar_row.empty:
            return {"error": f"Month {year_month} not in calendar"}
        
        compare_month = calendar_row['yoy_compare_month' if comparison_type == 'YoY' else 'mom_compare_month'].iloc[0]
        
        # Get aggregated data for both periods
        current_data = self.df[self.df['year_month'] == year_month]
        previous_data = self.df[self.df['year_month'] == compare_month]
        
        if current_data.empty:
            return {"error": f"No data for {year_month}"}
        
        if previous_data.empty:
            return {
                "error": f"No data for comparison period {compare_month}",
                "year_month": year_month,
                "compare_month": compare_month
            }
        
        # Calculate totals
        q1 = float(current_data['quantity'].sum())
        r1 = float(current_data['revenue'].sum())
        p1 = r1 / q1 if q1 != 0 else 0
        
        q0 = float(previous_data['quantity'].sum())
        r0 = float(previous_data['revenue'].sum())
        p0 = r0 / q0 if q0 != 0 else 0
        
        # Decompose
        revenue_change = r1 - r0
        quantity_effect = (q1 - q0) * p0
        price_effect = (p1 - p0) * q1
        
        # Calculate percentages
        total_effect = abs(quantity_effect) + abs(price_effect)
        quantity_contribution = (quantity_effect / revenue_change * 100) if revenue_change != 0 else 0
        price_contribution = (price_effect / revenue_change * 100) if revenue_change != 0 else 0
        
        return {
            "year_month": year_month,
            "compare_month": compare_month,
            "comparison_type": comparison_type,
            "current_revenue": round(r1, 2),
            "previous_revenue": round(r0, 2),
            "revenue_change": round(revenue_change, 2),
            "revenue_change_rate": round(revenue_change / r0 * 100, 2) if r0 != 0 else None,
            "current_quantity": int(q1),
            "previous_quantity": int(q0),
            "current_avg_price": round(p1, 2),
            "previous_avg_price": round(p0, 2),
            "quantity_effect": round(quantity_effect, 2),
            "price_effect": round(price_effect, 2),
            "quantity_contribution_pct": round(quantity_contribution, 2),
            "price_contribution_pct": round(price_contribution, 2),
            "primary_driver": "quantity" if abs(quantity_effect) > abs(price_effect) else "price"
        }


# Global instance
calculator = MetricsCalculator()
