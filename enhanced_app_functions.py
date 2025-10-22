#!/usr/bin/env python3
"""
Enhanced App Functions - Integration with Enhanced API Scraper
=============================================================

This module provides enhanced versions of the original app.py functions,
now using real-time market data from the enhanced API scraper.
"""

import asyncio
import json
from typing import Dict, List, Any, Optional
from datetime import datetime
import logging

# Import the enhanced scraper
from enhanced_api_scraper import EnhancedAPIScraper
from integrate_enhanced_scraper import EnhancedScraperIntegration

logger = logging.getLogger(__name__)

# Global scraper instance for caching
_scraper_instance = None
_integration_instance = None

def get_scraper_instance():
    """Get or create the global scraper instance"""
    global _scraper_instance
    if _scraper_instance is None:
        _scraper_instance = EnhancedAPIScraper()
    return _scraper_instance

def get_integration_instance():
    """Get or create the global integration instance"""
    global _integration_instance
    if _integration_instance is None:
        _integration_instance = EnhancedScraperIntegration()
    return _integration_instance

def get_comprehensive_stock_data():
    """
    Enhanced version of get_comprehensive_stock_data() using real market data
    
    Returns: List of stock data dictionaries with real-time prices
    """
    try:
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        integration = get_integration_instance()
        stock_data = loop.run_until_complete(integration.get_comprehensive_stock_data_list())
        
        loop.close()
        return stock_data
        
    except Exception as e:
        logger.error(f"Error in get_comprehensive_stock_data: {e}")
        # Fallback to original function if enhanced scraper fails
        from original_functions_backup import get_comprehensive_stock_data_original
        return get_comprehensive_stock_data_original()

def get_comprehensive_crypto_data():
    """
    Enhanced version of get_comprehensive_crypto_data() using real market data
    
    Returns: List of crypto data dictionaries with real-time prices
    """
    try:
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        scraper = get_scraper_instance()
        
        # List of crypto symbols to fetch
        crypto_symbols = [
            'BTC', 'ETH', 'USDT', 'BNB', 'SOL', 'USDC', 'XRP', 'DOGE',
            'ADA', 'AVAX', 'LINK', 'MATIC', 'LTC', 'BCH', 'XLM', 'VET',
            'ICP', 'FIL', 'TRX', 'ALGO'
        ]
        
        # Get crypto data from multiple sources
        crypto_data = loop.run_until_complete(scraper.get_bulk_data(crypto_symbols, 'crypto'))
        
        # Convert to the expected format
        result = []
        categories = {
            'BTC': 'Major', 'ETH': 'Major', 'USDT': 'Stablecoin', 'BNB': 'Major',
            'SOL': 'Layer 1', 'USDC': 'Stablecoin', 'XRP': 'Legacy', 'DOGE': 'Meme',
            'ADA': 'Layer 1', 'AVAX': 'Layer 1', 'LINK': 'DeFi', 'MATIC': 'Layer 2',
            'LTC': 'Legacy', 'BCH': 'Legacy', 'XLM': 'Other', 'VET': 'Other',
            'ICP': 'Other', 'FIL': 'Other', 'TRX': 'Other', 'ALGO': 'Other'
        }
        
        for symbol, data in crypto_data.items():
            if data:
                result.append({
                    'id': symbol.lower(),
                    'symbol': data.symbol,
                    'name': data.name,
                    'display_name': f"{data.name} ({data.symbol})",
                    'category': categories.get(symbol, 'Other'),
                    'price': data.price,
                    'change_24h': data.change_24h,
                    'change_24h_percent': data.change_24h_percent,
                    'volume_24h': data.volume_24h,
                    'market_cap': data.market_cap,
                    'rank': data.rank,
                    'source': data.source,
                    'timestamp': data.timestamp.isoformat()
                })
        
        loop.close()
        return result
        
    except Exception as e:
        logger.error(f"Error in get_comprehensive_crypto_data: {e}")
        # Fallback to original function if enhanced scraper fails
        from original_functions_backup import get_comprehensive_crypto_data_original
        return get_comprehensive_crypto_data_original()

def get_multiple_crypto_prices():
    """
    Enhanced version of get_multiple_crypto_prices() using real market data
    
    Returns: Dictionary of crypto prices in the format expected by the app
    """
    try:
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        integration = get_integration_instance()
        crypto_prices = loop.run_until_complete(integration.get_crypto_prices_dict())
        
        loop.close()
        return crypto_prices
        
    except Exception as e:
        logger.error(f"Error in get_multiple_crypto_prices: {e}")
        # Fallback to original function if enhanced scraper fails
        from utils import get_multiple_crypto_prices as original_get_multiple_crypto_prices
        return original_get_multiple_crypto_prices()

def get_stock_prices_dict():
    """
    Enhanced version to get stock prices in dictionary format
    
    Returns: Dictionary of stock prices in the format expected by the app
    """
    try:
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        integration = get_integration_instance()
        stock_prices = loop.run_until_complete(integration.get_stock_prices_dict())
        
        loop.close()
        return stock_prices
        
    except Exception as e:
        logger.error(f"Error in get_stock_prices_dict: {e}")
        # Fallback to original function if enhanced scraper fails
        stock_data = get_comprehensive_stock_data()
        return {f"{stock['name']} ({stock['symbol']})": stock['price'] for stock in stock_data}

def get_market_analysis():
    """
    Get comprehensive market analysis using the enhanced scraper
    
    Returns: Dictionary with market analysis data
    """
    try:
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        integration = get_integration_instance()
        analysis = loop.run_until_complete(integration.get_market_analysis())
        
        loop.close()
        return analysis
        
    except Exception as e:
        logger.error(f"Error in get_market_analysis: {e}")
        return {
            'sentiment': {'market_mood': 'Unknown', 'fear_greed_index': None},
            'market_overview': {'total_stocks_tracked': 0, 'total_cryptos_tracked': 0},
            'error': str(e)
        }

def get_technical_indicators(symbol: str, asset_type: str = 'stock') -> Dict[str, float]:
    """
    Get technical indicators for a specific symbol
    
    Args:
        symbol: Stock or crypto symbol
        asset_type: 'stock' or 'crypto'
    
    Returns: Dictionary of technical indicators
    """
    try:
        # Run the async function in a new event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        scraper = get_scraper_instance()
        
        if asset_type == 'stock':
            data = loop.run_until_complete(scraper.get_stock_data(symbol))
        else:
            data = loop.run_until_complete(scraper.get_crypto_data(symbol))
        
        loop.close()
        
        if data and hasattr(data, 'technical_indicators'):
            return data.technical_indicators
        else:
            return {}
            
    except Exception as e:
        logger.error(f"Error getting technical indicators for {symbol}: {e}")
        return {}

def get_historical_data(symbol: str, days: int = 30, asset_type: str = 'stock') -> List[Dict]:
    """
    Get historical data for a specific symbol
    
    Args:
        symbol: Stock or crypto symbol
        days: Number of days of historical data
        asset_type: 'stock' or 'crypto'
    
    Returns: List of historical data records
    """
    try:
        scraper = get_scraper_instance()
        return scraper.get_historical_data(symbol, days, asset_type)
    except Exception as e:
        logger.error(f"Error getting historical data for {symbol}: {e}")
        return []

def cleanup_scraper():
    """Clean up scraper resources"""
    global _scraper_instance, _integration_instance
    
    if _scraper_instance:
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_scraper_instance.close())
            loop.close()
        except Exception as e:
            logger.error(f"Error closing scraper: {e}")
        finally:
            _scraper_instance = None
    
    if _integration_instance:
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(_integration_instance.close())
            loop.close()
        except Exception as e:
            logger.error(f"Error closing integration: {e}")
        finally:
            _integration_instance = None

# Enhanced utility functions
def get_stock_categories():
    """Get unique stock categories"""
    return ['All', 'Technology', 'E-commerce', 'Automotive', 'Entertainment', 'Consumer', 'Financial', 'Healthcare', 'Energy', 'Industrial', 'Retail']

def get_crypto_categories():
    """Get unique cryptocurrency categories"""
    return ['All', 'Major', 'Stablecoin', 'DeFi', 'Layer 1', 'Layer 2', 'Meme', 'Legacy', 'Other']

def filter_stocks(stock_data, search_query, category):
    """Filter stocks by search query and category"""
    filtered = stock_data.copy()
    
    if search_query:
        filtered = [stock for stock in filtered if 
                   search_query in stock['name'].lower() or 
                   search_query in stock['symbol'].lower()]
    
    if category and category != 'All':
        filtered = [stock for stock in filtered if stock['category'] == category]
    
    return filtered

def filter_cryptos(crypto_data, search_query, category):
    """Filter cryptocurrencies by search query and category"""
    filtered = crypto_data.copy()
    
    if search_query:
        filtered = [crypto for crypto in filtered if 
                   search_query in crypto['name'].lower() or 
                   search_query in crypto['symbol'].lower()]
    
    if category and category != 'All':
        filtered = [crypto for crypto in filtered if crypto['category'] == category]
    
    return filtered

# Test function
def test_enhanced_functions():
    """Test the enhanced functions"""
    print("🧪 Testing Enhanced App Functions")
    print("=" * 50)
    
    try:
        # Test stock data
        print("\n📊 Testing stock data...")
        stock_data = get_comprehensive_stock_data()
        print(f"✅ Retrieved {len(stock_data)} stocks")
        for stock in stock_data[:3]:
            print(f"   {stock['symbol']}: {stock['name']} - ${stock['price']:.2f}")
        
        # Test crypto data
        print("\n💰 Testing crypto data...")
        crypto_data = get_comprehensive_crypto_data()
        print(f"✅ Retrieved {len(crypto_data)} cryptos")
        for crypto in crypto_data[:3]:
            print(f"   {crypto['symbol']}: {crypto['name']} - ${crypto['price']:.2f}")
        
        # Test market analysis
        print("\n🎯 Testing market analysis...")
        analysis = get_market_analysis()
        print(f"✅ Market analysis completed")
        print(f"   Sentiment: {analysis['sentiment']['market_mood']}")
        print(f"   Fear & Greed Index: {analysis['sentiment']['fear_greed_index']}")
        
        print("\n🎉 Enhanced functions test completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
    finally:
        cleanup_scraper()

if __name__ == "__main__":
    test_enhanced_functions()

