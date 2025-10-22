#!/usr/bin/env python3
"""
Integration script to replace the old scraper with the enhanced version
========================================================================

This script shows how to integrate the enhanced API scraper with your existing
Flask application, replacing the old simulated data with real market data.
"""

import asyncio
import json
from enhanced_api_scraper import EnhancedAPIScraper, StockData, CryptoData
from typing import Dict, List, Any

class EnhancedScraperIntegration:
    """
    Integration class to bridge the enhanced scraper with your existing Flask app
    """
    
    def __init__(self):
        self.scraper = EnhancedAPIScraper()
        self.cache = {}
        
    async def get_stock_prices_dict(self) -> Dict[str, float]:
        """
        Get stock prices in the format expected by your existing Flask app
        Returns: {'Company Name (SYMBOL)': price, ...}
        """
        # List of symbols your app currently uses
        symbols = [
            'AAPL', 'MSFT', 'GOOGL', 'META', 'NVDA', 'AMD', 'INTC', 'ORCL', 'CRM', 'ADBE',
            'AMZN', 'TSLA', 'NFLX', 'DIS', 'NIKE', 'SBUX',
            'JPM', 'BAC', 'WFC', 'GS', 'V', 'MA',
            'JNJ', 'PFE', 'UNH', 'ABBV', 'MRK',
            'XOM', 'CVX', 'COP',
            'BA', 'CAT', 'GE',
            'WMT', 'HD', 'TGT'
        ]
        
        # Get bulk data efficiently
        stock_data = await self.scraper.get_bulk_data(symbols, 'stock')
        
        # Convert to the format your app expects
        result = {}
        for symbol, data in stock_data.items():
            if data:
                key = f"{data.name} ({data.symbol})"
                result[key] = data.price
                
                # Cache the full data for other uses
                self.cache[symbol] = data
        
        return result
    
    async def get_crypto_prices_dict(self) -> Dict[str, float]:
        """
        Get crypto prices in the format expected by your existing Flask app
        """
        symbols = [
            'BTC', 'ETH', 'USDT', 'BNB', 'SOL', 'USDC', 'XRP', 'DOGE', 
            'ADA', 'AVAX', 'LINK', 'MATIC', 'LTC', 'BCH', 'XLM', 'VET', 
            'ICP', 'FIL', 'TRX', 'ALGO'
        ]
        
        crypto_data = await self.scraper.get_bulk_data(symbols, 'crypto')
        
        result = {}
        for symbol, data in crypto_data.items():
            if data:
                key = f"{data.name} ({data.symbol})"
                result[key] = data.price
                
                # Cache the full data
                self.cache[symbol] = data
        
        return result
    
    async def get_comprehensive_stock_data_list(self) -> List[Dict[str, Any]]:
        """
        Get comprehensive stock data in the format your app expects
        Returns: List of dictionaries with stock information
        """
        symbols = [
            'AAPL', 'MSFT', 'GOOGL Nadella', 'META', 'NVDA', 'AMD', 'INTC', 'ORCL', 'CRM', 'ADBE',
            'AMZN', 'TSLA', 'NFLX', 'DIS', 'NIKE', 'SBUX',
            'JPM', 'BAC', 'WFC', 'GS', 'V', 'MA',
            'JNJ', 'PFE', 'UNH', 'ABBV', 'MRK',
            'XOM', 'CVX', 'COP',
            'BA', 'CAT', 'GE',
            'WMT', 'HD', 'TGT'
        ]
        
        stock_data = await self.scraper.get_bulk_data(symbols, 'stock')
        
        result = []
        categories = {
            'AAPL': 'Technology', 'MSFT': 'Technology', 'GOOGL': 'Technology', 'META': 'Technology',
            'NVDA': 'Technology', 'AMD': 'Technology', 'INTC': 'Technology', 'ORCL': 'Technology',
            'CRM': 'Technology', 'ADBE': 'Technology',
            'AMZN': 'E-commerce', 'TSLA': 'Automotive', 'NFLX': 'Entertainment', 'DIS': 'Entertainment',
            'NIKE': 'Consumer', 'SBUX': 'Consumer',
            'JPM': 'Financial', 'BAC': 'Financial', 'WFC': 'Financial', 'GS': 'Financial',
            'V': 'Financial', 'MA': 'Financial',
            'JNJ': 'Healthcare', 'PFE': 'Healthcare', 'UNH': 'Healthcare', 'ABBV': 'Healthcare',
            'MRK': 'Healthcare',
            'XOM': 'Energy', 'CVX': 'Energy', 'COP': 'Energy',
            'BA': 'Industrial', 'CAT': 'Industrial', 'GE': 'Industrial',
            'WMT': 'Retail', 'HD': 'Retail', 'TGT': 'Retail'
        }
        
        for symbol, data in stock_data.items():
            if data:
                result.append({
                    'symbol': data.symbol,
                    'name': data.name,
                    'category': categories.get(symbol, 'Other'),
                    'price': data.price,
                    'base_price': data.price,  # Use current price as base
                    'change': data.change,
                    'change_percent': data.change_percent,
                    'volume': data.volume,
                    'market_cap': data.market_cap,
                    'pe_ratio': data.pe_ratio,
                    'source': data.source,
                    'technical_indicators': data.technical_indicators
                })
        
        return result
    
    async def get_market_analysis(self) -> Dict[str, Any]:
        """
        Get comprehensive market analysis
        """
        sentiment = await self.scraper.get_market_sentiment()
        
        # Get some key stocks for analysis
        key_stocks = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
        stock_data = await self.scraper.get_bulk_data(key_stocks, 'stock')
        
        # Get some key cryptos for analysis
        key_cryptos = ['BTC', 'ETH', 'ADA']
        crypto_data = await self.scraper.get_bulk_data(key_cryptos, 'crypto')
        
        # Calculate market metrics
        stock_prices = [data.price for data in stock_data.values() if data]
        crypto_prices = [data.price for data in crypto_data.values() if data]
        
        analysis = {
            'sentiment': {
                'fear_greed_index': sentiment.fear_greed_index if sentiment else None,
                'sentiment_score': sentiment.sentiment_score if sentiment else None,
                'market_mood': self._interpret_sentiment(sentiment.fear_greed_index if sentiment else 50)
            },
            'market_overview': {
                'total_stocks_tracked': len(stock_data),
                'total_cryptos_tracked': len(crypto_data),
                'avg_stock_price': sum(stock_prices) / len(stock_prices) if stock_prices else 0,
                'avg_crypto_price': sum(crypto_prices) / len(crypto_prices) if crypto_prices else 0
            },
            'top_movers': self._get_top_movers(stock_data, crypto_data),
            'timestamp': sentiment.timestamp.isoformat() if sentiment else None
        }
        
        return analysis
    
    def _interpret_sentiment(self, fear_greed_index: int) -> str:
        """Interpret the fear and greed index"""
        if fear_greed_index >= 75:
            return "Extreme Greed 🤑"
        elif fear_greed_index >= 55:
            return "Greed 😊"
        elif fear_greed_index >= 45:
            return "Neutral 😐"
        elif fear_greed_index >= 25:
            return "Fear 😰"
        else:
            return "Extreme Fear 😱"
    
    def _get_top_movers(self, stock_data: Dict, crypto_data: Dict) -> Dict[str, List]:
        """Get top movers from the data"""
        all_data = []
        
        # Add stock data
        for symbol, data in stock_data.items():
            if data:
                all_data.append({
                    'symbol': data.symbol,
                    'name': data.name,
                    'change_percent': data.change_percent,
                    'type': 'stock'
                })
        
        # Add crypto data
        for symbol, data in crypto_data.items():
            if data:
                all_data.append({
                    'symbol': data.symbol,
                    'name': data.name,
                    'change_percent': data.change_24h_percent,
                    'type': 'crypto'
                })
        
        # Sort by change percentage
        sorted_data = sorted(all_data, key=lambda x: x['change_percent'], reverse=True)
        
        return {
            'gainers': sorted_data[:5],
            'losers': sorted_data[-5:][::-1]
        }
    
    async def close(self):
        """Clean up resources"""
        await self.scraper.close()

# Example usage functions that can replace your existing functions
async def get_enhanced_stock_prices():
    """Enhanced version of get_stock_prices()"""
    integration = EnhancedScraperIntegration()
    try:
        return await integration.get_stock_prices_dict()
    finally:
        await integration.close()

async def get_enhanced_crypto_prices():
    """Enhanced version of get_multiple_crypto_prices()"""
    integration = EnhancedScraperIntegration()
    try:
        return await integration.get_crypto_prices_dict()
    finally:
        await integration.close()

async def get_enhanced_comprehensive_stock_data():
    """Enhanced version of get_comprehensive_stock_data()"""
    integration = EnhancedScraperIntegration()
    try:
        return await integration.get_comprehensive_stock_data_list()
    finally:
        await integration.close()

# Test the integration
async def test_integration():
    """Test the integration functions"""
    print("🧪 Testing Enhanced Scraper Integration")
    print("=" * 50)
    
    integration = EnhancedScraperIntegration()
    
    try:
        # Test stock prices
        print("\n📊 Testing stock prices...")
        stock_prices = await integration.get_stock_prices_dict()
        print(f"✅ Retrieved {len(stock_prices)} stock prices")
        for name, price in list(stock_prices.items())[:3]:
            print(f"   {name}: ${price:.2f}")
        
        # Test crypto prices
        print("\n💰 Testing crypto prices...")
        crypto_prices = await integration.get_crypto_prices_dict()
        print(f"✅ Retrieved {len(crypto_prices)} crypto prices")
        for name, price in list(crypto_prices.items())[:3]:
            print(f"   {name}: ${price:,.2f}")
        
        # Test comprehensive stock data
        print("\n📈 Testing comprehensive stock data...")
        stock_data = await integration.get_comprehensive_stock_data_list()
        print(f"✅ Retrieved {len(stock_data)} comprehensive stock records")
        for stock in stock_data[:2]:
            print(f"   {stock['symbol']}: {stock['name']} - ${stock['price']:.2f} ({stock['change_percent']:+.2f}%)")
        
        # Test market analysis
        print("\n🎯 Testing market analysis...")
        analysis = await integration.get_market_analysis()
        print(f"✅ Market analysis completed")
        print(f"   Sentiment: {analysis['sentiment']['market_mood']}")
        print(f"   Fear & Greed Index: {analysis['sentiment']['fear_greed_index']}")
        print(f"   Stocks tracked: {analysis['market_overview']['total_stocks_tracked']}")
        print(f"   Cryptos tracked: {analysis['market_overview']['total_cryptos_tracked']}")
        
        print("\n🎉 Integration test completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during integration test: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await integration.close()

if __name__ == "__main__":
    asyncio.run(test_integration())

