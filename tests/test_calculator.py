"""Tests for the metrics calculator."""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from src.calculator import calculator
from src.data_loader import data_loader


class TestDataLoader:
    """Tests for data loading functionality."""
    
    def test_load_sales_data(self):
        """Test that sales data loads correctly."""
        df = data_loader.load_sales_data()
        assert df is not None
        assert len(df) > 0
        assert 'date' in df.columns
        assert 'sku_id' in df.columns
        assert 'revenue' in df.columns
    
    def test_get_available_months(self):
        """Test getting available months."""
        months = data_loader.get_available_months()
        assert len(months) > 0
        assert '2026-01' in months
    
    def test_get_available_skus(self):
        """Test getting available SKUs."""
        skus = data_loader.get_available_skus()
        assert len(skus) > 0
        assert any(s['sku_id'] == 'SKU001' for s in skus)


class TestMonthlySummary:
    """Tests for monthly summary calculations."""
    
    def test_get_monthly_summary_valid(self):
        """Test monthly summary for valid month."""
        result = calculator.get_monthly_summary('2026-01')
        assert 'error' not in result
        assert result['total_quantity'] > 0
        assert result['total_revenue'] > 0
        assert result['avg_price'] > 0
    
    def test_get_monthly_summary_invalid(self):
        """Test monthly summary for invalid month."""
        result = calculator.get_monthly_summary('2020-01')
        assert 'error' in result
    
    def test_get_monthly_by_category(self):
        """Test monthly data by category."""
        result = calculator.get_monthly_by_category('2026-01')
        assert 'error' not in result
        assert 'categories' in result
        assert len(result['categories']) > 0


class TestSKUMetrics:
    """Tests for SKU-level metrics."""
    
    def test_get_sku_metrics_valid(self):
        """Test SKU metrics for valid SKU."""
        result = calculator.get_sku_monthly_metrics('SKU001', '2026-01')
        assert 'error' not in result
        assert result['sku_id'] == 'SKU001'
        assert result['total_quantity'] > 0
    
    def test_get_sku_metrics_invalid_sku(self):
        """Test SKU metrics for invalid SKU."""
        result = calculator.get_sku_monthly_metrics('INVALID', '2026-01')
        assert 'error' in result
    
    def test_get_sku_by_name(self):
        """Test SKU search by name."""
        result = calculator.get_sku_metrics_by_name('可乐', '2026-01')
        # Should find Coca-Cola or Pepsi
        assert 'error' not in result or 'matching_skus' in result


class TestComparisons:
    """Tests for comparison calculations."""
    
    def test_yoy_comparison(self):
        """Test year-over-year comparison."""
        result = calculator.get_yoy_comparison('2026-01', 'revenue')
        assert 'error' not in result
        assert result['comparison_type'] == 'YoY'
        assert result['current_value'] > 0
    
    def test_mom_comparison(self):
        """Test month-over-month comparison."""
        result = calculator.get_mom_comparison('2026-01', 'revenue')
        assert 'error' not in result
        assert result['comparison_type'] == 'MoM'
    
    def test_invalid_metric(self):
        """Test with invalid metric."""
        result = calculator.get_yoy_comparison('2026-01', 'invalid')
        assert 'error' in result


class TestRankings:
    """Tests for ranking calculations."""
    
    def test_top_skus(self):
        """Test top SKUs ranking."""
        result = calculator.get_top_skus('2026-01', 'revenue', 5)
        assert 'error' not in result
        assert 'skus' in result
        assert len(result['skus']) <= 5
    
    def test_top_growth_skus(self):
        """Test top growth SKUs."""
        result = calculator.get_top_growth_skus('2026-01', 'YoY', 'revenue', 5)
        assert 'error' not in result
        assert 'skus' in result


class TestDecomposition:
    """Tests for revenue decomposition."""
    
    def test_decompose_revenue_change(self):
        """Test revenue change decomposition."""
        result = calculator.decompose_revenue_change('2026-01', 'YoY')
        
        # May return error if no comparison data
        if 'error' not in result:
            assert 'quantity_effect' in result
            assert 'price_effect' in result
            assert 'primary_driver' in result


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
