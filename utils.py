import requests
import time
import json
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union, Tuple
import hashlib
from functools import wraps

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Cache settings
CACHE_FILE = 'price_cache.json'
HISTORICAL_CACHE_FILE = 'historical_cache.json'
CACHE_DURATION = 60  # Cache prices for 60 seconds
HISTORICAL_CACHE_DURATION = 3600  # Cache historical data for 1 hour

# API Configuration
COINGECKO_API_BASE = "https://api.coingecko.com/api/v3"
CRYPTOCOMPARE_API_BASE = "https://min-api.cryptocompare.com/data/v2"
REQUEST_TIMEOUT = 10
MAX_RETRIES = 3
RETRY_DELAY = 1  # seconds

# Rate limiting
last_request_time = 0
min_request_interval = 0.1  # Minimum 100ms between requests

def rate_limit_request():
    """Ensure minimum time between API requests"""
    global last_request_time
    current_time = time.time()
    time_since_last = current_time - last_request_time
    
    if time_since_last < min_request_interval:
        sleep_time = min_request_interval - time_since_last
        time.sleep(sleep_time)
    
    last_request_time = time.time()

def make_api_request(url: str, params: Dict = None, headers: Dict = None, timeout: int = REQUEST_TIMEOUT) -> Optional[Dict]:
    """Make API request with retry logic and error handling"""
    rate_limit_request()
    
    default_headers = {
        'User-Agent': 'CryptoHub/2.0.0',
        'Accept': 'application/json'
    }
    
    if headers:
        default_headers.update(headers)
    
    for attempt in range(MAX_RETRIES):
        try:
            logger.info(f"Making API request to {url} (attempt {attempt + 1}/{MAX_RETRIES})")
            response = requests.get(url, params=params, headers=default_headers, timeout=timeout)
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:
                logger.warning(f"Rate limit hit (429) on attempt {attempt + 1}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY * (2 ** attempt))  # Exponential backoff
                    continue
                else:
                    logger.error("Rate limit exceeded after all retries")
                    return None
            else:
                logger.error(f"API request failed with status {response.status_code}: {response.text}")
                return None
                
        except requests.exceptions.Timeout:
            logger.warning(f"Request timeout on attempt {attempt + 1}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY * (2 ** attempt))
                continue
            else:
                logger.error("Request timeout after all retries")
                return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error on attempt {attempt + 1}: {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY * (2 ** attempt))
                continue
            else:
                logger.error("Request failed after all retries")
                return None
        except Exception as e:
            logger.error(f"Unexpected error on attempt {attempt + 1}: {e}")
            return None
    
    return None

def generate_cache_key(data: str) -> str:
    """Generate a hash key for cache storage"""
    return hashlib.md5(data.encode()).hexdigest()

# CryptoCompare API cryptocurrency symbol mapping for historical data
cryptocompare_symbols = {
    'Bitcoin (BTC)': 'BTC',
    'Ethereum (ETH)': 'ETH',
    'Tether (USDT)': 'USDT',
    'BNB (BNB)': 'BNB',
    'Solana (SOL)': 'SOL',
    'USD Coin (USDC)': 'USDC',
    'XRP (XRP)': 'XRP',
    'Dogecoin (DOGE)': 'DOGE',
    'Toncoin (TON)': 'TON',
    'Cardano (ADA)': 'ADA',
    'Avalanche (AVAX)': 'AVAX',
    'Chainlink (LINK)': 'LINK',
    'Polygon (MATIC)': 'MATIC',
    'Litecoin (LTC)': 'LTC',
    'Bitcoin Cash (BCH)': 'BCH',
    'Stellar (XLM)': 'XLM',
    'VeChain (VET)': 'VET',
    'Internet Computer (ICP)': 'ICP',
    'Filecoin (FIL)': 'FIL',
    'TRON (TRX)': 'TRX',
    'Algorand (ALGO)': 'ALGO'
}

def load_cache() -> Optional[Dict]:
    """Load cached prices from file with improved error handling"""
    if not os.path.exists(CACHE_FILE):
        logger.debug("No cache file found")
        return None
    
    try:
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
            
        # Validate cache structure
        if not isinstance(cache_data, dict) or 'timestamp' not in cache_data or 'prices' not in cache_data:
            logger.warning("Invalid cache file structure, ignoring cache")
            return None
            
        # Check if cache is still valid
        cache_age = time.time() - cache_data.get('timestamp', 0)
        if cache_age < CACHE_DURATION:
            logger.info(f"Using cached prices (age: {cache_age:.1f}s)")
            return cache_data.get('prices', {})
        else:
            logger.info(f"Cache expired (age: {cache_age:.1f}s)")
            return None
            
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in cache file: {e}")
        return None
    except Exception as e:
        logger.error(f"Error loading cache: {e}")
        return None

def save_cache(prices: Dict) -> bool:
    """Save prices to cache file with improved error handling"""
    if not prices:
        logger.warning("No prices to cache")
        return False
        
    cache_data = {
        'timestamp': time.time(),
        'prices': prices,
        'version': '2.0.0'
    }
    
    try:
        # Create backup of existing cache
        if os.path.exists(CACHE_FILE):
            backup_file = f"{CACHE_FILE}.backup"
            try:
                os.rename(CACHE_FILE, backup_file)
            except OSError:
                pass  # Backup failed, continue anyway
        
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Cache saved with {len(prices)} prices")
        return True
        
    except Exception as e:
        logger.error(f"Error saving cache: {e}")
        # Restore backup if save failed
        backup_file = f"{CACHE_FILE}.backup"
        if os.path.exists(backup_file):
            try:
                os.rename(backup_file, CACHE_FILE)
            except OSError:
                pass
        return False

def load_historical_cache() -> Dict:
    """Load cached historical data from file with improved error handling"""
    if not os.path.exists(HISTORICAL_CACHE_FILE):
        logger.debug("No historical cache file found")
        return {}
    
    try:
        with open(HISTORICAL_CACHE_FILE, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
            
        # Validate cache structure
        if not isinstance(cache_data, dict) or 'timestamp' not in cache_data or 'historical_data' not in cache_data:
            logger.warning("Invalid historical cache file structure, ignoring cache")
            return {}
            
        # Check if cache is still valid
        cache_age = time.time() - cache_data.get('timestamp', 0)
        if cache_age < HISTORICAL_CACHE_DURATION:
            logger.info(f"Using cached historical data (age: {cache_age:.1f}s)")
            return cache_data.get('historical_data', {})
        else:
            logger.info(f"Historical cache expired (age: {cache_age:.1f}s)")
            return {}
            
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in historical cache file: {e}")
        return {}
    except Exception as e:
        logger.error(f"Error loading historical cache: {e}")
        return {}

def save_historical_cache(historical_data: Dict) -> bool:
    """Save historical data to cache file with improved error handling"""
    if not historical_data:
        logger.warning("No historical data to cache")
        return False
        
    cache_data = {
        'timestamp': time.time(),
        'historical_data': historical_data,
        'version': '2.0.0'
    }
    
    try:
        # Create backup of existing cache
        if os.path.exists(HISTORICAL_CACHE_FILE):
            backup_file = f"{HISTORICAL_CACHE_FILE}.backup"
            try:
                os.rename(HISTORICAL_CACHE_FILE, backup_file)
            except OSError:
                pass  # Backup failed, continue anyway
        
        with open(HISTORICAL_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Historical cache saved with {len(historical_data)} entries")
        return True
        
    except Exception as e:
        logger.error(f"Error saving historical cache: {e}")
        # Restore backup if save failed
        backup_file = f"{HISTORICAL_CACHE_FILE}.backup"
        if os.path.exists(backup_file):
            try:
                os.rename(backup_file, HISTORICAL_CACHE_FILE)
            except OSError:
                pass
        return False

def get_crypto_price(coin_id):
    """Get single crypto price with caching"""
    cached_prices = load_cache()
    if cached_prices:
        # Find the crypto name in cached data
        name_mapping = {
            'bitcoin': 'Bitcoin (BTC)',
            'ethereum': 'Ethereum (ETH)',
            'tether': 'Tether (USDT)',
            'binancecoin': 'BNB (BNB)',
            'solana': 'Solana (SOL)',
            'usd-coin': 'USD Coin (USDC)',
            'ripple': 'XRP (XRP)',
            'dogecoin': 'Dogecoin (DOGE)',
            'the-open-network': 'Toncoin (TON)',
            'cardano': 'Cardano (ADA)',
            'avalanche-2': 'Avalanche (AVAX)'
        }
        crypto_name = name_mapping.get(coin_id, coin_id.title())
        if crypto_name in cached_prices:
            return cached_prices[crypto_name]
    
    # If not cached, get fresh data
    return get_multiple_crypto_prices().get(coin_id, "N/A")

def get_multiple_crypto_prices() -> Dict[str, Union[float, str]]:
    """Get prices for top cryptocurrencies with improved caching and error handling"""
    # Try to get from cache first
    cached_prices = load_cache()
    if cached_prices:
        logger.info("Using cached prices (avoiding API rate limit)")
        return cached_prices
    
    logger.info("Fetching fresh prices from API...")
    
    coins = [
        "bitcoin", "ethereum", "tether", "binancecoin", "solana",
        "usd-coin", "ripple", "dogecoin", "the-open-network", "cardano",
        "avalanche-2", "chainlink", "matic-network", "litecoin", "bitcoin-cash",
        "stellar", "vechain", "internet-computer", "filecoin", "tron", "algorand"
    ]
    
    # Join coin IDs with commas for batch API call
    coin_ids = ",".join(coins)
    url = f"{COINGECKO_API_BASE}/simple/price"
    params = {
        'ids': coin_ids,
        'vs_currencies': 'usd',
        'include_24hr_change': 'true'
    }
    
    data = make_api_request(url, params=params)
    
    if data is None:
        logger.error("Failed to fetch prices from API")
        # Try to use old cache data even if expired
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                    old_prices = cache_data.get('prices', {})
                    if old_prices:
                        logger.warning("Using expired cache data due to API failure")
                        return old_prices
            except Exception as e:
                logger.error(f"Failed to load expired cache: {e}")
        
        return {"API Error": "Failed to fetch data from API"}
    
    # Format the data with proper names
    crypto_names = {
        "bitcoin": "Bitcoin (BTC)",
        "ethereum": "Ethereum (ETH)",
        "tether": "Tether (USDT)",
        "binancecoin": "BNB (BNB)",
        "solana": "Solana (SOL)",
        "usd-coin": "USD Coin (USDC)",
        "ripple": "XRP (XRP)",
        "dogecoin": "Dogecoin (DOGE)",
        "the-open-network": "Toncoin (TON)",
        "cardano": "Cardano (ADA)",
        "avalanche-2": "Avalanche (AVAX)",
        "chainlink": "Chainlink (LINK)",
        "matic-network": "Polygon (MATIC)",
        "litecoin": "Litecoin (LTC)",
        "bitcoin-cash": "Bitcoin Cash (BCH)",
        "stellar": "Stellar (XLM)",
        "vechain": "VeChain (VET)",
        "internet-computer": "Internet Computer (ICP)",
        "filecoin": "Filecoin (FIL)",
        "tron": "TRON (TRX)",
        "algorand": "Algorand (ALGO)"
    }
    
    formatted_data = {}
    valid_prices = 0
    
    for coin_id in coins:
        coin_data = data.get(coin_id, {})
        price = coin_data.get("usd")
        name = crypto_names.get(coin_id, coin_id.title())
        
        if price is not None and isinstance(price, (int, float)) and price > 0:
            formatted_data[name] = float(price)
            valid_prices += 1
        else:
            formatted_data[name] = "N/A"
            logger.warning(f"Invalid price data for {name}: {price}")
    
    logger.info(f"Successfully fetched {valid_prices}/{len(coins)} prices")
    
    # Save to cache
    if formatted_data:
        save_cache(formatted_data)
    
    return formatted_data

def get_historical_data(crypto_name: str, days: int = 30) -> List[List[Union[int, float]]]:
    """Get historical price data for a cryptocurrency using CryptoCompare API with improved caching"""
    
    # Validate input
    if not crypto_name or days < 1 or days > 365:
        logger.error(f"Invalid parameters: crypto_name={crypto_name}, days={days}")
        return []
    
    # Load existing cache
    cache = load_historical_cache()
    
    # Check if we have cached data that's not expired
    cache_key = f"{crypto_name}_{days}d"
    if cache_key in cache:
        cached_entry = cache[cache_key]
        try:
            cache_time = datetime.fromisoformat(cached_entry['timestamp'])
            
            # Cache valid for 1 hour
            if datetime.now() - cache_time < timedelta(hours=1):
                logger.info(f"Using cached historical data for {crypto_name}")
                return cached_entry['data']
        except (ValueError, KeyError) as e:
            logger.warning(f"Invalid cached timestamp for {crypto_name}: {e}")
    
    # Get fresh data from CryptoCompare API
    crypto_symbol = cryptocompare_symbols.get(crypto_name)
    if not crypto_symbol:
        logger.error(f"Unknown cryptocurrency: {crypto_name}")
        return []
    
    logger.info(f"Fetching fresh historical data for {crypto_name} -> {crypto_symbol}")
    
    url = f"{CRYPTOCOMPARE_API_BASE}/histoday"
    params = {
        'fsym': crypto_symbol,
        'tsym': 'USD',
        'limit': min(days, 2000)  # CryptoCompare limit
    }
    
    data = make_api_request(url, params=params)
    
    if data is None:
        logger.error(f"Failed to fetch historical data for {crypto_name}")
        return []
    
    if data.get('Response') == 'Success':
        history_data = data.get('Data', {}).get('Data', [])
        
        if not history_data:
            logger.warning(f"No historical data available for {crypto_name}")
            return []
        
        # Convert CryptoCompare format to CoinGecko format [timestamp, price]
        prices = []
        for item in history_data:
            try:
                timestamp = int(item['time'] * 1000)  # Convert to milliseconds
                price = float(item['close'])
                if price > 0:  # Validate price
                    prices.append([timestamp, price])
            except (KeyError, ValueError, TypeError) as e:
                logger.warning(f"Invalid data point for {crypto_name}: {e}")
                continue
        
        if prices:
            # Cache the fresh data
            cache[cache_key] = {
                'timestamp': datetime.now().isoformat(),
                'data': prices
            }
            save_historical_cache(cache)
            
            logger.info(f"Cached historical data for {crypto_name}: {len(prices)} points")
            return prices
        else:
            logger.warning(f"No valid price data found for {crypto_name}")
            return []
    else:
        error_msg = data.get('Message', 'Unknown error')
        logger.error(f"CryptoCompare API error for {crypto_name}: {error_msg}")
        return []