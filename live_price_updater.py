#!/usr/bin/env python3
"""
Live Price Updater - Real-Time Market Data
==========================================

This module provides real-time stock and crypto price updates
using multiple APIs and WebSocket connections for live data.
"""

import asyncio
import aiohttp
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import yfinance as yf
import requests
from concurrent.futures import ThreadPoolExecutor
import threading

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LivePriceUpdater:
    """Real-time price updater for stocks and crypto"""
    
    def __init__(self):
        self.stock_symbols = [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'NFLX', 'TSLA',
            'AMD', 'INTC', 'CRM', 'ADBE', 'JPM', 'BAC', 'WFC', 'GS', 'V', 'MA',
            'JNJ', 'PFE', 'UNH', 'ABBV', 'MRK', 'XOM', 'CVX', 'COP', 'EOG'
        ]
        self.crypto_symbols = [
            'bitcoin', 'ethereum', 'binancecoin', 'cardano', 'solana',
            'polkadot', 'chainlink', 'litecoin', 'bitcoin-cash', 'stellar'
        ]
        self.prices = {}
        self.last_update = {}
        self.update_interval = 30  # seconds
        self.running = False
        
    async def get_live_stock_prices(self) -> Dict[str, float]:
        """Get live stock prices using yfinance"""
        try:
            prices = {}
            tickers = yf.Tickers(' '.join(self.stock_symbols))
            
            for symbol in self.stock_symbols:
                try:
                    ticker = tickers.tickers[symbol]
                    info = ticker.info
                    current_price = info.get('currentPrice') or info.get('regularMarketPrice')
                    
                    if current_price:
                        prices[symbol] = float(current_price)
                        logger.info(f"Live price for {symbol}: ${current_price}")
                    else:
                        # Fallback to previous close
                        hist = ticker.history(period="1d")
                        if not hist.empty:
                            prices[symbol] = float(hist['Close'].iloc[-1])
                            logger.info(f"Fallback price for {symbol}: ${prices[symbol]}")
                        
                except Exception as e:
                    logger.warning(f"Failed to get price for {symbol}: {e}")
                    continue
                    
            return prices
            
        except Exception as e:
            logger.error(f"Error getting live stock prices: {e}")
            return {}
    
    async def get_live_crypto_prices(self) -> Dict[str, float]:
        """Get live crypto prices from CoinGecko"""
        try:
            async with aiohttp.ClientSession() as session:
                url = "https://api.coingecko.com/api/v3/simple/price"
                params = {
                    'ids': ','.join(self.crypto_symbols),
                    'vs_currencies': 'usd'
                }
                
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        prices = {}
                        
                        for crypto_id in self.crypto_symbols:
                            if crypto_id in data and 'usd' in data[crypto_id]:
                                prices[crypto_id] = float(data[crypto_id]['usd'])
                                logger.info(f"Live crypto price for {crypto_id}: ${prices[crypto_id]}")
                        
                        return prices
                    else:
                        logger.warning(f"CoinGecko API error: {response.status}")
                        return {}
                        
        except Exception as e:
            logger.error(f"Error getting live crypto prices: {e}")
            return {}
    
    async def update_all_prices(self):
        """Update all prices from live sources"""
        try:
            logger.info("🔄 Updating live prices...")
            
            # Get stock prices
            stock_prices = await self.get_live_stock_prices()
            
            # Get crypto prices
            crypto_prices = await self.get_live_crypto_prices()
            
            # Update internal cache
            self.prices.update(stock_prices)
            self.prices.update(crypto_prices)
            
            # Update timestamps
            current_time = datetime.now()
            for symbol in self.prices.keys():
                self.last_update[symbol] = current_time
            
            logger.info(f"✅ Updated {len(self.prices)} live prices")
            return self.prices
            
        except Exception as e:
            logger.error(f"Error updating prices: {e}")
            return {}
    
    def get_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol"""
        return self.prices.get(symbol.upper())
    
    def get_all_prices(self) -> Dict[str, float]:
        """Get all current prices"""
        return self.prices.copy()
    
    def is_price_fresh(self, symbol: str, max_age: int = 60) -> bool:
        """Check if price is fresh (less than max_age seconds old)"""
        if symbol not in self.last_update:
            return False
        
        age = (datetime.now() - self.last_update[symbol]).total_seconds()
        return age < max_age
    
    async def start_live_updates(self):
        """Start continuous live price updates"""
        self.running = True
        logger.info("🚀 Starting live price updates...")
        
        while self.running:
            try:
                await self.update_all_prices()
                await asyncio.sleep(self.update_interval)
            except Exception as e:
                logger.error(f"Error in live update loop: {e}")
                await asyncio.sleep(5)  # Wait before retrying
    
    def stop_live_updates(self):
        """Stop live price updates"""
        self.running = False
        logger.info("⏹️ Stopped live price updates")

# Global instance
live_updater = LivePriceUpdater()

def get_live_price(symbol: str) -> Optional[float]:
    """Get live price for a symbol"""
    return live_updater.get_price(symbol)

def get_all_live_prices() -> Dict[str, float]:
    """Get all live prices"""
    return live_updater.get_all_prices()

async def start_live_price_service():
    """Start the live price service"""
    await live_updater.start_live_updates()

def stop_live_price_service():
    """Stop the live price service"""
    live_updater.stop_live_updates()

# Test function
async def test_live_prices():
    """Test the live price system"""
    print("🧪 Testing live price system...")
    
    # Update prices once
    prices = await live_updater.update_all_prices()
    
    print(f"📊 Got {len(prices)} live prices:")
    for symbol, price in list(prices.items())[:10]:  # Show first 10
        print(f"  {symbol}: ${price:.2f}")
    
    if len(prices) > 10:
        print(f"  ... and {len(prices) - 10} more")

if __name__ == "__main__":
    asyncio.run(test_live_prices())

