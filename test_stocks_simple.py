#!/usr/bin/env python3
"""
Test script to verify stock symbols are properly loaded - standalone version
"""

import sys
import os

# Add the current directory to the path so we can import modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_stock_symbols():
    """Test that all stock symbols are available"""
    print("Testing stock symbol availability...")
    
    # Import the function directly
    from app import get_comprehensive_stock_data
    
    stock_data = get_comprehensive_stock_data()
    
    print(f"Total stocks available: {len(stock_data)}")
    print("\nFirst 10 available stock symbols:")
    
    for i, stock in enumerate(stock_data[:10]):
        print(f"  {stock['symbol']}: {stock['name']} - ${stock['price']}")
    
    # Test specific symbols that students might try
    test_symbols = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'META', 'NVDA', 'JPM', 'JNJ', 'XOM']
    
    print(f"\nTesting specific symbols: {', '.join(test_symbols)}")
    
    available_symbols = {stock['symbol']: stock for stock in stock_data}
    
    for symbol in test_symbols:
        if symbol in available_symbols:
            stock = available_symbols[symbol]
            print(f"  ✓ {symbol}: Available - {stock['name']} (${stock['price']})")
        else:
            print(f"  ✗ {symbol}: NOT FOUND")
    
    print(f"\nTotal available symbols: {len(available_symbols)}")
    print(f"Stock symbol test complete!")

if __name__ == "__main__":
    test_stock_symbols()