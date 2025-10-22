#!/usr/bin/env python3
"""
Backup of original scraper functions from app.py
================================================

This file contains the original simulated data functions before they were
replaced with the enhanced real-time API scraper.
"""

def get_comprehensive_stock_data_original():
    """Original simulated stock data function - BACKUP"""
    import random
    import time
    
    # Base prices
    base_stocks = [
        # Technology
        {'symbol': 'AAPL', 'name': 'Apple Inc.', 'category': 'Technology', 'base_price': 175.50},
        {'symbol': 'MSFT', 'name': 'Microsoft Corporation', 'category': 'Technology', 'base_price': 415.75},
        {'symbol': 'GOOGL', 'name': 'Alphabet Inc.', 'category': 'Technology', 'base_price': 2650.25},
        {'symbol': 'META', 'name': 'Meta Platforms Inc.', 'category': 'Technology', 'base_price': 485.75},
        {'symbol': 'NVDA', 'name': 'NVIDIA Corporation', 'category': 'Technology', 'base_price': 725.50},
        {'symbol': 'AMD', 'name': 'Advanced Micro Devices', 'category': 'Technology', 'base_price': 165.75},
        {'symbol': 'INTC', 'name': 'Intel Corporation', 'category': 'Technology', 'base_price': 45.25},
        {'symbol': 'ORCL', 'name': 'Oracle Corporation', 'category': 'Technology', 'base_price': 135.80},
        {'symbol': 'CRM', 'name': 'Salesforce Inc.', 'category': 'Technology', 'base_price': 285.50},
        {'symbol': 'ADBE', 'name': 'Adobe Inc.', 'category': 'Technology', 'base_price': 495.25},
        
        # E-commerce & Consumer
        {'symbol': 'AMZN', 'name': 'Amazon.com Inc.', 'category': 'E-commerce', 'base_price': 3380.50},
        {'symbol': 'TSLA', 'name': 'Tesla Inc.', 'category': 'Automotive', 'base_price': 850.25},
        {'symbol': 'NFLX', 'name': 'Netflix Inc.', 'category': 'Entertainment', 'base_price': 590.25},
        {'symbol': 'DIS', 'name': 'Walt Disney Company', 'category': 'Entertainment', 'base_price': 98.75},
        {'symbol': 'NIKE', 'name': 'Nike Inc.', 'category': 'Consumer', 'base_price': 125.40},
        {'symbol': 'SBUX', 'name': 'Starbucks Corporation', 'category': 'Consumer', 'base_price': 95.80},
        
        # Financial
        {'symbol': 'JPM', 'name': 'JPMorgan Chase & Co.', 'category': 'Financial', 'base_price': 185.50},
        {'symbol': 'BAC', 'name': 'Bank of America Corp.', 'category': 'Financial', 'base_price': 42.75},
        {'symbol': 'WFC', 'name': 'Wells Fargo & Company', 'category': 'Financial', 'base_price': 55.25},
        {'symbol': 'GS', 'name': 'Goldman Sachs Group Inc.', 'category': 'Financial', 'base_price': 485.75},
        {'symbol': 'V', 'name': 'Visa Inc.', 'category': 'Financial', 'base_price': 285.90},
        {'symbol': 'MA', 'name': 'Mastercard Inc.', 'category': 'Financial', 'base_price': 425.65},
        
        # Healthcare
        {'symbol': 'JNJ', 'name': 'Johnson & Johnson', 'category': 'Healthcare', 'base_price': 165.25},
        {'symbol': 'PFE', 'name': 'Pfizer Inc.', 'category': 'Healthcare', 'base_price': 29.85},
        {'symbol': 'UNH', 'name': 'UnitedHealth Group Inc.', 'category': 'Healthcare', 'base_price': 525.75},
        {'symbol': 'ABBV', 'name': 'AbbVie Inc.', 'category': 'Healthcare', 'base_price': 185.40},
        {'symbol': 'MRK', 'name': 'Merck & Co. Inc.', 'category': 'Healthcare', 'base_price': 125.90},
        
        # Energy
        {'symbol': 'XOM', 'name': 'Exxon Mobil Corporation', 'category': 'Energy', 'base_price': 115.75},
        {'symbol': 'CVX', 'name': 'Chevron Corporation', 'category': 'Energy', 'base_price': 165.25},
        {'symbol': 'COP', 'name': 'ConocoPhillips', 'category': 'Energy', 'base_price': 125.85},
        
        # Industrial
        {'symbol': 'BA', 'name': 'Boeing Company', 'category': 'Industrial', 'base_price': 185.75},
        {'symbol': 'CAT', 'name': 'Caterpillar Inc.', 'category': 'Industrial', 'base_price': 385.90},
        {'symbol': 'GE', 'name': 'General Electric Company', 'category': 'Industrial', 'base_price': 165.40},
        
        # Retail
        {'symbol': 'WMT', 'name': 'Walmart Inc.', 'category': 'Retail', 'base_price': 185.25},
        {'symbol': 'HD', 'name': 'Home Depot Inc.', 'category': 'Retail', 'base_price': 385.75},
        {'symbol': 'TGT', 'name': 'Target Corporation', 'category': 'Retail', 'base_price': 165.85},
    ]
    
    # Add realistic price fluctuations based on time and randomness
    current_time = int(time.time())
    stocks_with_prices = []
    
    for stock in base_stocks:
        # Create deterministic but varying price based on symbol and time
        # This ensures the same symbol gets the same price at the same time across requests
        seed = hash(stock['symbol'] + str(current_time // 30)) % 10000  # Changes every 30 seconds
        random.seed(seed)
        
        # Generate price variation between -3% and +3%
        variation = (random.random() - 0.5) * 0.06  # -3% to +3%
        current_price = stock['base_price'] * (1 + variation)
        
        # Round to 2 decimal places
        current_price = round(current_price, 2)
        
        stocks_with_prices.append({
            'symbol': stock['symbol'],
            'name': stock['name'],
            'category': stock['category'],
            'price': current_price,
            'base_price': stock['base_price']
        })
    
    return stocks_with_prices

def get_comprehensive_crypto_data_original():
    """Original crypto data function - BACKUP"""
    return [
        {'id': 'bitcoin', 'symbol': 'BTC', 'name': 'Bitcoin', 'display_name': 'Bitcoin (BTC)', 'category': 'Major', 'price': 0},
        {'id': 'ethereum', 'symbol': 'ETH', 'name': 'Ethereum', 'display_name': 'Ethereum (ETH)', 'category': 'Major', 'price': 0},
        {'id': 'tether', 'symbol': 'USDT', 'name': 'Tether', 'display_name': 'Tether (USDT)', 'category': 'Stablecoin', 'price': 0},
        {'id': 'binancecoin', 'symbol': 'BNB', 'name': 'BNB', 'display_name': 'BNB (BNB)', 'category': 'Major', 'price': 0},
        {'id': 'solana', 'symbol': 'SOL', 'name': 'Solana', 'display_name': 'Solana (SOL)', 'category': 'Layer 1', 'price': 0},
        {'id': 'usd-coin', 'symbol': 'USDC', 'name': 'USD Coin', 'display_name': 'USD Coin (USDC)', 'category': 'Stablecoin', 'price': 0},
        {'id': 'ripple', 'symbol': 'XRP', 'name': 'XRP', 'display_name': 'XRP (XRP)', 'category': 'Legacy', 'price': 0},
        {'id': 'dogecoin', 'symbol': 'DOGE', 'name': 'Dogecoin', 'display_name': 'Dogecoin (DOGE)', 'category': 'Meme', 'price': 0},
        {'id': 'the-open-network', 'symbol': 'TON', 'name': 'Toncoin', 'display_name': 'Toncoin (TON)', 'category': 'Layer 1', 'price': 0},
        {'id': 'cardano', 'symbol': 'ADA', 'name': 'Cardano', 'display_name': 'Cardano (ADA)', 'category': 'Layer 1', 'price': 0},
        {'id': 'avalanche-2', 'symbol': 'AVAX', 'name': 'Avalanche', 'display_name': 'Avalanche (AVAX)', 'category': 'Layer 1', 'price': 0},
        {'id': 'chainlink', 'symbol': 'LINK', 'name': 'Chainlink', 'display_name': 'Chainlink (LINK)', 'category': 'DeFi', 'price': 0},
        {'id': 'matic-network', 'symbol': 'MATIC', 'name': 'Polygon', 'display_name': 'Polygon (MATIC)', 'category': 'Layer 2', 'price': 0},
        {'id': 'litecoin', 'symbol': 'LTC', 'name': 'Litecoin', 'display_name': 'Litecoin (LTC)', 'category': 'Legacy', 'price': 0},
        {'id': 'bitcoin-cash', 'symbol': 'BCH', 'name': 'Bitcoin Cash', 'display_name': 'Bitcoin Cash (BCH)', 'category': 'Legacy', 'price': 0},
        {'id': 'stellar', 'symbol': 'XLM', 'name': 'Stellar', 'display_name': 'Stellar (XLM)', 'category': 'Other', 'price': 0},
        {'id': 'vechain', 'symbol': 'VET', 'name': 'VeChain', 'display_name': 'VeChain (VET)', 'category': 'Other', 'price': 0},
        {'id': 'internet-computer', 'symbol': 'ICP', 'name': 'Internet Computer', 'display_name': 'Internet Computer (ICP)', 'category': 'Other', 'price': 0},
        {'id': 'filecoin', 'symbol': 'FIL', 'name': 'Filecoin', 'display_name': 'Filecoin (FIL)', 'category': 'Other', 'price': 0},
        {'id': 'tron', 'symbol': 'TRX', 'name': 'TRON', 'display_name': 'TRON (TRX)', 'category': 'Other', 'price': 0},
        {'id': 'algorand', 'symbol': 'ALGO', 'name': 'Algorand', 'display_name': 'Algorand (ALGO)', 'category': 'Other', 'price': 0},
    ]

