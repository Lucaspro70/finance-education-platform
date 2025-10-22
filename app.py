from flask import Flask, render_template, jsonify, request, session, redirect, url_for
from flask_session import Session
from utils import get_crypto_price, get_multiple_crypto_prices, get_historical_data
from datetime import datetime, timedelta
import json
import os
import logging
from functools import wraps
import time

# Import educational features
from education import education_bp
from database import db

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-this-in-production')

# Configure persistent sessions
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flask_session')
app.config['SESSION_PERMANENT'] = True
app.config['SESSION_USE_SIGNER'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=30)  # Sessions last 30 days

# Initialize Flask-Session
Session(app)

# Add markdown filter for educational content
import markdown
from markupsafe import Markup

@app.template_filter('markdown')
def markdown_filter(text):
    """Convert markdown text to HTML"""
    if text is None:
        return ""
    return Markup(markdown.markdown(text, extensions=['nl2br']))

# Register educational platform blueprint
app.register_blueprint(education_bp)

# Configuration
class Config:
    PORTFOLIO_FILE = 'portfolio.json'
    CACHE_DURATION = 60  # seconds
    MAX_API_RETRIES = 3
    API_TIMEOUT = 10  # seconds
    RATE_LIMIT_WINDOW = 60  # seconds
    MAX_REQUESTS_PER_WINDOW = 100

app.config.from_object(Config)

# Rate limiting storage (in production, use Redis)
request_counts = {}

def rate_limit(max_requests=100, window=60):
    """Simple rate limiting decorator"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            client_ip = request.remote_addr
            current_time = time.time()
            
            # Clean old entries
            if client_ip in request_counts:
                request_counts[client_ip] = [
                    req_time for req_time in request_counts[client_ip]
                    if current_time - req_time < window
                ]
            else:
                request_counts[client_ip] = []
            
            # Check rate limit
            if len(request_counts[client_ip]) >= max_requests:
                return jsonify({
                    'status': 'error',
                    'message': 'Rate limit exceeded. Please try again later.'
                }), 429
            
            # Add current request
            request_counts[client_ip].append(current_time)
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def handle_errors(f):
    """Error handling decorator"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {f.__name__}: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': 'An internal error occurred. Please try again later.'
            }), 500
    return decorated_function

def load_portfolio():
    """Load portfolio from JSON file with error handling"""
    try:
        if os.path.exists(app.config['PORTFOLIO_FILE']):
            with open(app.config['PORTFOLIO_FILE'], 'r') as f:
                data = json.load(f)
                logger.info(f"Loaded portfolio with {len(data)} holdings")
                return data
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in portfolio file: {e}")
    except Exception as e:
        logger.error(f"Error loading portfolio: {e}")
    
    logger.info("No portfolio file found or error loading, returning empty portfolio")
    return {}

def save_portfolio(portfolio_data):
    """Save portfolio to JSON file with error handling"""
    try:
        # Create backup of existing file
        if os.path.exists(app.config['PORTFOLIO_FILE']):
            backup_file = f"{app.config['PORTFOLIO_FILE']}.backup"
            os.rename(app.config['PORTFOLIO_FILE'], backup_file)
        
        with open(app.config['PORTFOLIO_FILE'], 'w') as f:
            json.dump(portfolio_data, f, indent=2)
        
        logger.info(f"Portfolio saved with {len(portfolio_data)} holdings")
        return True
    except Exception as e:
        logger.error(f"Error saving portfolio: {e}")
        # Restore backup if save failed
        backup_file = f"{app.config['PORTFOLIO_FILE']}.backup"
        if os.path.exists(backup_file):
            os.rename(backup_file, app.config['PORTFOLIO_FILE'])
        return False

def calculate_portfolio_value(portfolio, current_prices):
    """Calculate total portfolio value and individual holdings"""
    total_invested = 0
    total_current_value = 0
    portfolio_details = []
    
    for crypto_id, investment_data in portfolio.items():
        # Find the crypto name and current price
        crypto_name = None
        current_price = 0
        
        # Map crypto IDs to display names
        name_mapping = {
            'bitcoin': 'Bitcoin (BTC)',
            'ethereum': 'Ethereum (ETH)',
            'tether': 'Tether (USDT)',
            'binancecoin': 'BNB (BNB)',
            'solana': 'Solana (SOL)',
            'usd-coin': 'USD Coin (USDC)',
            'ripple': 'XRP (XRP)',
            'dogecoin': 'DOGE (DOGE)',
            'the-open-network': 'Toncoin (TON)',
            'cardano': 'Cardano (ADA)',
            'avalanche-2': 'Avalanche (AVAX)'
        }
        
        crypto_name = name_mapping.get(crypto_id, crypto_id.title())
        current_price = current_prices.get(crypto_name, 0)
        
        if isinstance(current_price, (int, float)) and isinstance(investment_data, dict):
            invested_amount = float(investment_data.get('invested', 0))
            purchase_price = float(investment_data.get('purchase_price', current_price))
            
            # Calculate quantity based on original investment
            quantity = invested_amount / purchase_price if purchase_price > 0 else 0
            current_value = quantity * float(current_price)
            
            # Calculate profit/loss
            profit_loss = current_value - invested_amount
            profit_loss_percent = (profit_loss / invested_amount * 100) if invested_amount > 0 else 0
            
            total_invested += invested_amount
            total_current_value += current_value
            
            portfolio_details.append({
                'id': crypto_id,
                'name': crypto_name,
                'invested': invested_amount,
                'purchase_price': purchase_price,
                'current_price': float(current_price),
                'quantity': quantity,
                'current_value': current_value,
                'profit_loss': profit_loss,
                'profit_loss_percent': profit_loss_percent
            })
    
    # Calculate overall portfolio performance
    total_profit_loss = total_current_value - total_invested
    total_profit_loss_percent = (total_profit_loss / total_invested * 100) if total_invested > 0 else 0
    
    return {
        'total_invested': total_invested,
        'total_current_value': total_current_value,
        'total_profit_loss': total_profit_loss,
        'total_profit_loss_percent': total_profit_loss_percent,
        'holdings': portfolio_details
    }

@app.route("/")
def index():
    """Redirect to education platform by default"""
    return redirect(url_for('education.index'))

@app.route("/hub")
@handle_errors
def crypto_hub():
    """Main dashboard with live cryptocurrency prices"""
    logger.info("Loading main dashboard")
    
    # Get search parameters
    search_query = request.args.get('search', '').lower()
    category = request.args.get('category', '')
    
    # Get comprehensive crypto data
    crypto_data = get_comprehensive_crypto_data()
    
    # Filter if search or category provided
    if search_query or category:
        filtered_cryptos = filter_cryptos(crypto_data, search_query, category)
        crypto_prices = {crypto['display_name']: crypto['price'] for crypto in filtered_cryptos}
    else:
        # Get current prices for display
        current_prices = get_multiple_crypto_prices()
        # Map to comprehensive data format
        crypto_prices = current_prices
    
    # Get unique categories for filter
    categories = get_crypto_categories()
    
    return render_template('index.html', 
                         crypto_prices=crypto_prices,
                         categories=categories,
                         selected_category=category,
                         search_query=request.args.get('search', ''))

@app.route("/portfolio")
@handle_errors
def portfolio():
    """Crypto portfolio management page"""
    logger.info("Loading crypto portfolio page")
    portfolio_data = load_portfolio()
    crypto_prices = get_multiple_crypto_prices()
    
    # Calculate portfolio details
    portfolio_summary = calculate_portfolio_value(portfolio_data, crypto_prices)
    
    logger.info(f"Loaded portfolio with {len(portfolio_data)} holdings")
    return render_template('portfolio.html', 
                         portfolio=portfolio_summary['holdings'],
                         total_invested=portfolio_summary['total_invested'],
                         total_current_value=portfolio_summary['total_current_value'],
                         total_profit_loss=portfolio_summary['total_profit_loss'],
                         total_profit_loss_percent=portfolio_summary['total_profit_loss_percent'])

@app.route("/chart-test")
def chart_test():
    """Simple chart test page"""
    return '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Chart Test</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>
    <h1>Chart.js Test</h1>
    <div style="width: 400px; height: 200px; margin: 20px;">
        <canvas id="testChart"></canvas>
    </div>
    <div id="status"></div>

    <script>
        const statusDiv = document.getElementById('status');
        
        document.addEventListener('DOMContentLoaded', function() {
            statusDiv.innerHTML = 'Chart.js loaded: ' + (typeof Chart !== 'undefined') + '<br>';
            
            if (typeof Chart === 'undefined') {
                statusDiv.innerHTML += '❌ Chart.js not loaded!';
                return;
            }
            
            const ctx = document.getElementById('testChart').getContext('2d');
            
            try {
                const chart = new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May'],
                        datasets: [{
                            data: [100, 150, 120, 180, 200],
                            borderColor: '#6366f1',
                            backgroundColor: 'rgba(99, 102, 241, 0.1)',
                            borderWidth: 3,
                            fill: true,
                            tension: 0.4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: { display: false }
                        },
                        scales: {
                            x: { display: false },
                            y: { display: false }
                        }
                    }
                });
                statusDiv.innerHTML += '✅ Test chart created successfully';
                console.log('✅ Test chart created successfully');
            } catch (error) {
                statusDiv.innerHTML += '❌ Chart creation failed: ' + error.message;
                console.error('❌ Chart creation failed:', error);
            }
        });
    </script>
</body>
</html>'''

@app.route("/stocks")
@handle_errors
def stocks():
    """Stock prices page"""
    logger.info("Loading stocks page")
    
    # Get search parameters
    search_query = request.args.get('search', '').lower()
    category = request.args.get('category', '')
    
    # Get comprehensive stock data
    stock_data = get_comprehensive_stock_data()
    
    # Filter by search and category if provided
    if search_query or category:
        filtered_stocks = filter_stocks(stock_data, search_query, category)
        stock_prices = {f"{stock['name']} ({stock['symbol']})": stock['price'] 
                       for stock in filtered_stocks}
    else:
        stock_prices = {f"{stock['name']} ({stock['symbol']})": stock['price'] 
                       for stock in stock_data}
    
    # Get unique categories for filter
    categories = get_stock_categories()
    
    return render_template('stocks.html', 
                         stock_prices=stock_prices,
                         categories=categories,
                         selected_category=category,
                         search_query=request.args.get('search', ''))

@app.route("/stocks-portfolio")
@handle_errors
def stocks_portfolio():
    """Stock portfolio management page"""
    logger.info("Loading stock portfolio page")
    return render_template('stocks-portfolio.html')

@app.route("/api/portfolio/add", methods=['POST'])
@rate_limit(max_requests=100, window=60)  # Increased limit for portfolio management
@handle_errors
def add_to_portfolio():
    """Add cryptocurrency to portfolio with enhanced validation"""
    if not request.json:
        return jsonify({'status': 'error', 'message': 'No JSON data provided'}), 400
    
    crypto_id = request.json.get('crypto_id')
    invested_amount = request.json.get('invested_amount')
    
    # Enhanced validation
    if not crypto_id:
        return jsonify({'status': 'error', 'message': 'Cryptocurrency ID is required'}), 400
    
    try:
        invested_amount = float(invested_amount)
    except (ValueError, TypeError):
        return jsonify({'status': 'error', 'message': 'Invalid investment amount'}), 400
    
    if invested_amount <= 0:
        return jsonify({'status': 'error', 'message': 'Investment amount must be greater than 0'}), 400
    
    if invested_amount > 1000000:  # Reasonable upper limit
        return jsonify({'status': 'error', 'message': 'Investment amount too large (max $1,000,000)'}), 400
    
    # Get current price for this cryptocurrency
    crypto_prices = get_multiple_crypto_prices()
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
        'avalanche-2': 'Avalanche (AVAX)',
        'chainlink': 'Chainlink (LINK)',
        'matic-network': 'Polygon (MATIC)',
        'litecoin': 'Litecoin (LTC)',
        'bitcoin-cash': 'Bitcoin Cash (BCH)',
        'stellar': 'Stellar (XLM)',
        'vechain': 'VeChain (VET)',
        'internet-computer': 'Internet Computer (ICP)',
        'filecoin': 'Filecoin (FIL)',
        'tron': 'TRON (TRX)',
        'algorand': 'Algorand (ALGO)'
    }
    
    crypto_name = name_mapping.get(crypto_id, crypto_id.title())
    current_price = crypto_prices.get(crypto_name, 0)
    
    if not isinstance(current_price, (int, float)) or current_price <= 0:
        return jsonify({'status': 'error', 'message': 'Could not get current price for this cryptocurrency'}), 400
    
    portfolio_data = load_portfolio()
    
    # Add or update the cryptocurrency in portfolio
    if crypto_id in portfolio_data:
        # Update existing investment
        existing = portfolio_data[crypto_id]
        new_invested = existing.get('invested', 0) + invested_amount
        # Calculate weighted average purchase price
        old_invested = existing.get('invested', 0)
        old_price = existing.get('purchase_price', current_price)
        new_avg_price = ((old_invested * old_price) + (invested_amount * current_price)) / new_invested
        
        portfolio_data[crypto_id] = {
            'invested': new_invested,
            'purchase_price': new_avg_price,
            'last_updated': datetime.now().isoformat()
        }
        message = f'Updated investment in {crypto_name} - Total: ${new_invested:,.2f}'
    else:
        portfolio_data[crypto_id] = {
            'invested': invested_amount,
            'purchase_price': current_price,
            'last_updated': datetime.now().isoformat()
        }
        message = f'Added ${invested_amount:,.2f} investment in {crypto_name} to portfolio'
    
    if save_portfolio(portfolio_data):
        logger.info(f"Portfolio updated: {message}")
        return jsonify({'status': 'success', 'message': message})
    else:
        return jsonify({'status': 'error', 'message': 'Failed to save portfolio data'}), 500

@app.route("/api/portfolio/remove", methods=['POST'])
@rate_limit(max_requests=100, window=60)  # Increased limit for portfolio management
@handle_errors
def remove_from_portfolio():
    """Remove investment amount from portfolio"""
    try:
        crypto_id = request.json.get('crypto_id')
        remove_amount = request.json.get('remove_amount', None)
        remove_all = request.json.get('remove_all', False)
        
        if not crypto_id:
            return jsonify({'status': 'error', 'message': 'Invalid crypto ID'})
        
        portfolio_data = load_portfolio()
        
        if crypto_id not in portfolio_data:
            return jsonify({'status': 'error', 'message': 'Cryptocurrency not found in portfolio'})
        
        current_investment = portfolio_data[crypto_id]
        current_invested = current_investment.get('invested', 0)
        
        if remove_all:
            # Remove entire position
            del portfolio_data[crypto_id]
            save_portfolio(portfolio_data)
            return jsonify({'status': 'success', 'message': f'Removed entire position from portfolio'})
        
        elif remove_amount is not None:
            remove_amount = float(remove_amount)
            
            if remove_amount <= 0:
                return jsonify({'status': 'error', 'message': 'Remove amount must be greater than 0'})
            
            if remove_amount >= current_invested:
                # Remove entire position if removing more than invested
                del portfolio_data[crypto_id]
                save_portfolio(portfolio_data)
                return jsonify({'status': 'success', 'message': f'Removed entire position (${current_invested:,.2f}) from portfolio'})
            else:
                # Partial removal - reduce investment amount proportionally
                new_invested = current_invested - remove_amount
                portfolio_data[crypto_id]['invested'] = new_invested
                # Keep the same average purchase price
                save_portfolio(portfolio_data)
                return jsonify({'status': 'success', 'message': f'Removed ${remove_amount:,.2f} from position. Remaining investment: ${new_invested:,.2f}'})
        
        else:
            return jsonify({'status': 'error', 'message': 'Must specify either remove_amount or remove_all'})
            
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

@app.route("/api/portfolio")
@rate_limit(max_requests=60, window=60)
@handle_errors
def get_portfolio_api():
    """API endpoint to get current portfolio data as JSON"""
    portfolio_data = load_portfolio()
    crypto_prices = get_multiple_crypto_prices()
    
    portfolio_summary = calculate_portfolio_value(portfolio_data, crypto_prices)
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    return jsonify({
        'portfolio': portfolio_summary['holdings'],
        'total_invested': portfolio_summary['total_invested'],
        'total_current_value': portfolio_summary['total_current_value'],
        'total_profit_loss': portfolio_summary['total_profit_loss'],
        'total_profit_loss_percent': portfolio_summary['total_profit_loss_percent'],
        'timestamp': current_time,
        'status': 'success'
    })

@app.route("/api/historical/<crypto_name>")
@rate_limit(max_requests=30, window=60)
@handle_errors
def get_historical_api(crypto_name):
    """API endpoint to get historical price data for charts"""
    days = request.args.get('days', 30, type=int)
    
    # Validate days parameter
    if days < 1 or days > 365:
        return jsonify({
            'status': 'error',
            'message': 'Days must be between 1 and 365'
        }), 400
    
    historical_data = get_historical_data(crypto_name, days)
    
    if historical_data:
        # Format data for frontend charts
        dates = [point[0] for point in historical_data]  # timestamps
        prices = [point[1] for point in historical_data]  # prices
        
        return jsonify({
            'success': True,
            'crypto': crypto_name,
            'dates': dates,
            'prices': prices,
            'days': days
        })
    else:
        return jsonify({
            'success': False,
            'crypto': crypto_name,
            'message': 'No historical data available',
            'days': days
        })

@app.route("/api/prices")
@rate_limit(max_requests=60, window=60)
@handle_errors
def get_prices():
    """API endpoint to get all cryptocurrency prices"""
    crypto_prices = get_multiple_crypto_prices()
    return jsonify(crypto_prices)

@app.route("/api/stock-prices")
@rate_limit(max_requests=60, window=60)
@handle_errors
def get_stock_prices():
    """API endpoint to get all stock prices with live fluctuations"""
    # Get dynamic stock data
    stock_data = get_comprehensive_stock_data()
    
    # Convert to the expected format for the frontend
    stock_prices = {}
    for stock in stock_data:
        key = f"{stock['name']} ({stock['symbol']})"
        stock_prices[key] = stock['price']
    
    return jsonify(stock_prices)

@app.route("/api/health")
@handle_errors
def health_check():
    """Health check endpoint for monitoring"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '2.0.0-enhanced',
        'features': ['real-time-data', 'technical-indicators', 'market-sentiment']
    })

@app.route("/api/market-analysis")
@rate_limit(max_requests=30, window=60)
@handle_errors
def get_market_analysis_endpoint():
    """Enhanced market analysis endpoint"""
    try:
        analysis = get_market_analysis()
        return jsonify({
            'success': True,
            'analysis': analysis,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error in market analysis endpoint: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route("/api/technical-indicators/<symbol>")
@rate_limit(max_requests=60, window=60)
@handle_errors
def get_technical_indicators_endpoint(symbol):
    """Get technical indicators for a symbol"""
    try:
        asset_type = request.args.get('type', 'stock')  # stock or crypto
        indicators = get_technical_indicators(symbol.upper(), asset_type)
        
        return jsonify({
            'success': True,
            'symbol': symbol.upper(),
            'type': asset_type,
            'indicators': indicators,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error getting technical indicators for {symbol}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'symbol': symbol.upper(),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route("/api/historical-data/<symbol>")
@rate_limit(max_requests=30, window=60)
@handle_errors
def get_historical_data_endpoint(symbol):
    """Get historical data for a symbol"""
    try:
        days = int(request.args.get('days', 30))
        asset_type = request.args.get('type', 'stock')
        
        historical_data = get_historical_data(symbol.upper(), days, asset_type)
        
        return jsonify({
            'success': True,
            'symbol': symbol.upper(),
            'type': asset_type,
            'days': days,
            'data': historical_data,
            'count': len(historical_data),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error getting historical data for {symbol}: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'symbol': symbol.upper(),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route("/api/enhanced-stock-data")
@rate_limit(max_requests=60, window=60)
@handle_errors
def get_enhanced_stock_data():
    """Enhanced stock data endpoint with full information"""
    try:
        stock_data = get_comprehensive_stock_data()
        return jsonify({
            'success': True,
            'data': stock_data,
            'count': len(stock_data),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error in enhanced stock data endpoint: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route("/api/enhanced-crypto-data")
@rate_limit(max_requests=60, window=60)
@handle_errors
def get_enhanced_crypto_data():
    """Enhanced crypto data endpoint with full information"""
    try:
        crypto_data = get_comprehensive_crypto_data()
        return jsonify({
            'success': True,
            'data': crypto_data,
            'count': len(crypto_data),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error in enhanced crypto data endpoint: {e}")
        return jsonify({
            'success': False,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500

@app.route("/api/analytics")
@rate_limit(max_requests=30, window=60)
@handle_errors
def get_analytics():
    """Get portfolio analytics and insights"""
    portfolio_data = load_portfolio()
    crypto_prices = get_multiple_crypto_prices()
    portfolio_summary = calculate_portfolio_value(portfolio_data, crypto_prices)
    
    analytics = {
        'total_holdings': len(portfolio_summary['holdings']),
        'total_invested': portfolio_summary['total_invested'],
        'total_value': portfolio_summary['total_current_value'],
        'total_pnl': portfolio_summary['total_profit_loss'],
        'total_pnl_percent': portfolio_summary['total_profit_loss_percent'],
        'diversification_score': min(100, len(portfolio_summary['holdings']) * 10),
        'best_performer': None,
        'worst_performer': None,
        'risk_level': 'Low'  # Simple risk assessment
    }
    
    if portfolio_summary['holdings']:
        holdings = portfolio_summary['holdings']
        best = max(holdings, key=lambda x: x['profit_loss_percent'])
        worst = min(holdings, key=lambda x: x['profit_loss_percent'])
        analytics['best_performer'] = {
            'name': best['name'],
            'pnl_percent': best['profit_loss_percent']
        }
        analytics['worst_performer'] = {
            'name': worst['name'],
            'pnl_percent': worst['profit_loss_percent']
        }
        
        # Simple risk assessment based on concentration
        if len(holdings) == 1:
            analytics['risk_level'] = 'High'
        elif len(holdings) <= 3:
            analytics['risk_level'] = 'Medium'
    
    return jsonify({
        'analytics': analytics,
        'timestamp': datetime.now().isoformat(),
        'status': 'success'
    })

@app.route("/api/portfolio/performance")
@rate_limit(max_requests=50, window=60)  # Moderate limit for performance calculations
@handle_errors
def get_portfolio_performance():
    """API endpoint to get portfolio performance over time"""
    days = request.args.get('days', 30, type=int)
    
    try:
        # Load current portfolio
        portfolio = load_portfolio()
        if not portfolio:
            return jsonify({
                'status': 'no_data',
                'message': 'No portfolio data found',
                'data': [],
                'invested_amount': 0
            })
        
        # Calculate total invested amount
        total_invested = sum(float(data.get('invested', 0)) for data in portfolio.values())
        
        if total_invested == 0:
            return jsonify({
                'status': 'no_data',
                'message': 'No investments found',
                'data': [],
                'invested_amount': 0
            })
        
        # Generate performance data for the last 30 days
        performance_data = []
        current_prices = get_multiple_crypto_prices()
        
        # Create name mapping for portfolio lookups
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
            'avalanche-2': 'Avalanche (AVAX)',
            'chainlink': 'Chainlink (LINK)',
            'matic-network': 'Polygon (MATIC)',
            'litecoin': 'Litecoin (LTC)',
            'bitcoin-cash': 'Bitcoin Cash (BCH)',
            'stellar': 'Stellar (XLM)',
            'vechain': 'VeChain (VET)',
            'internet-computer': 'Internet Computer (ICP)',
            'filecoin': 'Filecoin (FIL)',
            'tron': 'TRON (TRX)',
            'algorand': 'Algorand (ALGO)'
        }
        
        # Pre-load historical data for all cryptocurrencies in portfolio (ONCE!)
        portfolio_historical_data = {}
        for crypto_id, investment_data in portfolio.items():
            crypto_name = name_mapping.get(crypto_id, crypto_id.title())
            historical_data = get_historical_data(crypto_name, days + 5)
            portfolio_historical_data[crypto_name] = historical_data
        
        # Now calculate portfolio value for each day using pre-loaded data
        for day_offset in range(days, -1, -1):
            target_date = datetime.now() - timedelta(days=day_offset)
            daily_portfolio_value = 0
            
            # Calculate portfolio value for this day
            for crypto_id, investment_data in portfolio.items():
                crypto_name = name_mapping.get(crypto_id, crypto_id.title())
                
                # Use pre-loaded historical data
                historical_data = portfolio_historical_data.get(crypto_name, [])
                
                if historical_data and len(historical_data) > 0:
                    # Find the closest price to the target date
                    target_timestamp = target_date.timestamp() * 1000
                    closest_price = None
                    min_time_diff = float('inf')
                    
                    for price_point in historical_data:
                        timestamp, price = price_point[0], price_point[1]
                        time_diff = abs(timestamp - target_timestamp)
                        if time_diff < min_time_diff:
                            min_time_diff = time_diff
                            closest_price = price
                    
                    if closest_price:
                        # Calculate value for this crypto
                        invested_amount = float(investment_data.get('invested', 0))
                        purchase_price = float(investment_data.get('purchase_price', closest_price))
                        quantity = invested_amount / purchase_price if purchase_price > 0 else 0
                        crypto_value = quantity * closest_price
                        daily_portfolio_value += crypto_value
                else:
                    # Fallback to current price if no historical data
                    current_price = current_prices.get(crypto_name, 0)
                    if isinstance(current_price, (int, float)):
                        invested_amount = float(investment_data.get('invested', 0))
                        purchase_price = float(investment_data.get('purchase_price', current_price))
                        quantity = invested_amount / purchase_price if purchase_price > 0 else 0
                        crypto_value = quantity * current_price
                        daily_portfolio_value += crypto_value
            
            performance_data.append({
                'timestamp': target_date.timestamp() * 1000,
                'total_value': daily_portfolio_value
            })
        
        return jsonify({
            'status': 'success',
            'data': performance_data,
            'invested_amount': total_invested,
            'days': days
        })
        
    except Exception as e:
        print(f"Error calculating portfolio performance: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e),
            'data': [],
            'invested_amount': 0
        })

@app.route("/test")
def test_chart():
    """Test route for debugging charts"""
    return '''<!DOCTYPE html>
<html>
<head>
    <title>Chart.js Test</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
</head>
<body>
    <h2>Chart.js Test</h2>
    <div style="width: 400px; height: 200px;">
        <canvas id="testChart"></canvas>
    </div>
    
    <script>
        console.log("Chart.js version:", Chart.version);
        
        const ctx = document.getElementById('testChart');
        console.log("Canvas element:", ctx);
        
        const chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May'],
                datasets: [{
                    data: [10, 20, 15, 25, 30],
                    borderColor: 'rgb(75, 192, 192)',
                    backgroundColor: 'rgba(75, 192, 192, 0.2)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                }
            }
        });
        
        console.log("Chart created:", chart);
    </script>
</body>
</html>'''

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({
        'status': 'error',
        'message': 'Endpoint not found'
    }), 404

@app.errorhandler(429)
def rate_limit_exceeded(error):
    return jsonify({
        'status': 'error',
        'message': 'Rate limit exceeded. Please try again later.'
    }), 429

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({
        'status': 'error',
        'message': 'Internal server error. Please try again later.'
    }), 500

# Comprehensive cryptocurrency data with categories
def get_comprehensive_crypto_data():
    """Get comprehensive cryptocurrency data with categories"""
    return [
        # Major Cryptocurrencies
        {'id': 'bitcoin', 'symbol': 'BTC', 'name': 'Bitcoin', 'display_name': 'Bitcoin (BTC)', 'category': 'Major', 'price': 0},
        {'id': 'ethereum', 'symbol': 'ETH', 'name': 'Ethereum', 'display_name': 'Ethereum (ETH)', 'category': 'Major', 'price': 0},
        {'id': 'binancecoin', 'symbol': 'BNB', 'name': 'BNB', 'display_name': 'BNB (BNB)', 'category': 'Major', 'price': 0},
        {'id': 'solana', 'symbol': 'SOL', 'name': 'Solana', 'display_name': 'Solana (SOL)', 'category': 'Major', 'price': 0},
        {'id': 'ripple', 'symbol': 'XRP', 'name': 'XRP', 'display_name': 'XRP (XRP)', 'category': 'Major', 'price': 0},
        
        # Stablecoins
        {'id': 'tether', 'symbol': 'USDT', 'name': 'Tether', 'display_name': 'Tether (USDT)', 'category': 'Stablecoin', 'price': 0},
        {'id': 'usd-coin', 'symbol': 'USDC', 'name': 'USD Coin', 'display_name': 'USD Coin (USDC)', 'category': 'Stablecoin', 'price': 0},
        {'id': 'dai', 'symbol': 'DAI', 'name': 'Dai', 'display_name': 'Dai (DAI)', 'category': 'Stablecoin', 'price': 0},
        {'id': 'first-digital-usd', 'symbol': 'FDUSD', 'name': 'First Digital USD', 'display_name': 'First Digital USD (FDUSD)', 'category': 'Stablecoin', 'price': 0},
        
        # DeFi
        {'id': 'chainlink', 'symbol': 'LINK', 'name': 'Chainlink', 'display_name': 'Chainlink (LINK)', 'category': 'DeFi', 'price': 0},
        {'id': 'uniswap', 'symbol': 'UNI', 'name': 'Uniswap', 'display_name': 'Uniswap (UNI)', 'category': 'DeFi', 'price': 0},
        {'id': 'aave', 'symbol': 'AAVE', 'name': 'Aave', 'display_name': 'Aave (AAVE)', 'category': 'DeFi', 'price': 0},
        {'id': 'compound-governance-token', 'symbol': 'COMP', 'name': 'Compound', 'display_name': 'Compound (COMP)', 'category': 'DeFi', 'price': 0},
        {'id': 'maker', 'symbol': 'MKR', 'name': 'Maker', 'display_name': 'Maker (MKR)', 'category': 'DeFi', 'price': 0},
        
        # Layer 1
        {'id': 'cardano', 'symbol': 'ADA', 'name': 'Cardano', 'display_name': 'Cardano (ADA)', 'category': 'Layer 1', 'price': 0},
        {'id': 'avalanche-2', 'symbol': 'AVAX', 'name': 'Avalanche', 'display_name': 'Avalanche (AVAX)', 'category': 'Layer 1', 'price': 0},
        {'id': 'polkadot', 'symbol': 'DOT', 'name': 'Polkadot', 'display_name': 'Polkadot (DOT)', 'category': 'Layer 1', 'price': 0},
        {'id': 'near', 'symbol': 'NEAR', 'name': 'NEAR Protocol', 'display_name': 'NEAR Protocol (NEAR)', 'category': 'Layer 1', 'price': 0},
        {'id': 'cosmos', 'symbol': 'ATOM', 'name': 'Cosmos Hub', 'display_name': 'Cosmos Hub (ATOM)', 'category': 'Layer 1', 'price': 0},
        
        # Layer 2
        {'id': 'matic-network', 'symbol': 'MATIC', 'name': 'Polygon', 'display_name': 'Polygon (MATIC)', 'category': 'Layer 2', 'price': 0},
        {'id': 'arbitrum', 'symbol': 'ARB', 'name': 'Arbitrum', 'display_name': 'Arbitrum (ARB)', 'category': 'Layer 2', 'price': 0},
        {'id': 'optimism', 'symbol': 'OP', 'name': 'Optimism', 'display_name': 'Optimism (OP)', 'category': 'Layer 2', 'price': 0},
        
        # Meme Coins
        {'id': 'dogecoin', 'symbol': 'DOGE', 'name': 'Dogecoin', 'display_name': 'Dogecoin (DOGE)', 'category': 'Meme', 'price': 0},
        {'id': 'shiba-inu', 'symbol': 'SHIB', 'name': 'Shiba Inu', 'display_name': 'Shiba Inu (SHIB)', 'category': 'Meme', 'price': 0},
        {'id': 'pepe', 'symbol': 'PEPE', 'name': 'Pepe', 'display_name': 'Pepe (PEPE)', 'category': 'Meme', 'price': 0},
        
        # Legacy
        {'id': 'litecoin', 'symbol': 'LTC', 'name': 'Litecoin', 'display_name': 'Litecoin (LTC)', 'category': 'Legacy', 'price': 0},
        {'id': 'bitcoin-cash', 'symbol': 'BCH', 'name': 'Bitcoin Cash', 'display_name': 'Bitcoin Cash (BCH)', 'category': 'Legacy', 'price': 0},
        {'id': 'stellar', 'symbol': 'XLM', 'name': 'Stellar', 'display_name': 'Stellar (XLM)', 'category': 'Legacy', 'price': 0},
        
        # Others
        {'id': 'the-open-network', 'symbol': 'TON', 'name': 'Toncoin', 'display_name': 'Toncoin (TON)', 'category': 'Other', 'price': 0},
        {'id': 'vechain', 'symbol': 'VET', 'name': 'VeChain', 'display_name': 'VeChain (VET)', 'category': 'Other', 'price': 0},
        {'id': 'internet-computer', 'symbol': 'ICP', 'name': 'Internet Computer', 'display_name': 'Internet Computer (ICP)', 'category': 'Other', 'price': 0},
        {'id': 'filecoin', 'symbol': 'FIL', 'name': 'Filecoin', 'display_name': 'Filecoin (FIL)', 'category': 'Other', 'price': 0},
        {'id': 'tron', 'symbol': 'TRX', 'name': 'TRON', 'display_name': 'TRON (TRX)', 'category': 'Other', 'price': 0},
        {'id': 'algorand', 'symbol': 'ALGO', 'name': 'Algorand', 'display_name': 'Algorand (ALGO)', 'category': 'Other', 'price': 0},
    ]

# Import enhanced functions
from enhanced_api_scraper import (
    get_comprehensive_stock_data
)

# Enhanced functions are now imported from enhanced_app_functions.py

if __name__ == "__main__":
    # Production-ready configuration
    debug_mode = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    port = int(os.environ.get('PORT', 5002))
    host = os.environ.get('HOST', '0.0.0.0')
    
    logger.info(f"Starting Finance Hub server on {host}:{port}")
    logger.info(f"Debug mode: {debug_mode}")
    
    # Start live price service
    import asyncio
    import threading
    from live_price_updater import start_live_price_service
    
    def run_live_prices():
        asyncio.run(start_live_price_service())
    
    # Start live price service in background thread
    price_thread = threading.Thread(target=run_live_prices, daemon=True)
    price_thread.start()
    logger.info("🚀 Live price service started")
    
    app.run(host=host, port=port, debug=True)


    