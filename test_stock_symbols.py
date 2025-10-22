#!/usr/bin/env python3
"""
Test script to verify stock symbols are properly loaded
"""

from app import get_comprehensive_stock_data

def test_stock_symbols():
    """Test that all stock symbols are available"""
    print("Testing stock symbol availability...")
    
    stock_data = get_comprehensive_stock_data()
    
    print(f"Total stocks available: {len(stock_data)}")
    print("\nAvailable stock symbols:")
    
    for stock in stock_data:
        print(f"  {stock['symbol']}: {stock['name']} - ${stock['price']}")
    
    # Test specific symbols that students might try
    test_symbols = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'META', 'NVDA', 'JPM', 'JNJ', 'XOM']
    
    print(f"\nTesting specific symbols: {', '.join(test_symbols)}")
    
    available_symbols = {stock['symbol'] for stock in stock_data}
    
    for symbol in test_symbols:
        if symbol in available_symbols:
            print(f"  ✓ {symbol}: Available")
        else:
            print(f"  ✗ {symbol}: NOT FOUND")
    
    print(f"\nStock symbol test complete!")

if __name__ == "__main__":
    test_stock_symbols()