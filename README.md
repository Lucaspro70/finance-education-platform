# 🎓 Finance Education Platform

A comprehensive Flask-based web application for financial education with live trading simulation, real-time market data, and interactive learning tools.

## ✨ Features

### 🏫 Educational Platform
- **Student & Teacher Dashboards** - Role-based access with personalized interfaces
- **Class Management** - Create classes, enroll students, manage groups
- **Competition System** - Trading competitions with leaderboards and rankings
- **Portfolio Tracking** - Real-time portfolio value and performance monitoring

### 📈 Live Trading Simulation
- **Real-time Stock Prices** - Live data from multiple APIs (Alpha Vantage, Polygon, Finnhub)
- **Cryptocurrency Trading** - Bitcoin, Ethereum, and other major cryptocurrencies
- **Portfolio Management** - Buy/sell stocks with realistic market conditions
- **Performance Analytics** - Detailed charts and performance metrics

### 🎨 Modern UI/UX
- **Responsive Design** - Works on desktop, tablet, and mobile devices
- **Interactive Charts** - Chart.js integration for portfolio visualization
- **Real-time Updates** - Live price updates every 30 seconds
- **Professional Styling** - Modern glassmorphism design with smooth animations

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip (Python package installer)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/finance-education-platform.git
   cd finance-education-platform
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements_enhanced.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Access the platform**
   - Open your browser to `http://localhost:5002`
   - Navigate to `/education/` for the main platform

## 📁 Project Structure

```
finance-education-platform/
├── app.py                          # Main Flask application
├── education.py                    # Education platform routes
├── database.py                     # Database management
├── enhanced_api_scraper.py         # Live market data scraper
├── live_price_updater.py           # Real-time price updates
├── utils.py                        # Utility functions
├── templates/                      # HTML templates
│   ├── education/                  # Education platform templates
│   └── portfolio.html             # Portfolio management
├── requirements_enhanced.txt       # Python dependencies
└── scraper_config.json            # API configuration
```

## 🔧 Configuration

### API Keys Setup
1. Edit `scraper_config.json`
2. Replace "demo" with your actual API keys:
   - Alpha Vantage: https://www.alphavantage.co/support/#api-key
   - Polygon.io: https://polygon.io/pricing
   - Finnhub: https://finnhub.io/register

### Database
- Uses SQLite database (`finance_education.db`)
- Automatic database initialization on first run
- Sample data creation with `create_demo_data.py`

## 🎯 Key Features

### For Students
- **Portfolio Dashboard** - Track investments and performance
- **Live Trading** - Buy/sell stocks with real market data
- **Competitions** - Participate in trading competitions
- **Performance Analytics** - Detailed charts and metrics

### For Teachers
- **Class Management** - Create and manage student classes
- **Competition Creation** - Set up trading competitions
- **Student Monitoring** - Track student progress and performance
- **Analytics Dashboard** - Comprehensive class analytics

## 📊 Supported Assets

### Stocks (36+ symbols)
- **Technology**: AAPL, MSFT, GOOGL, META, NVDA, AMD, INTC, ORCL, CRM, ADBE
- **E-commerce**: AMZN, TSLA, NFLX, DIS, NIKE, SBUX
- **Financial**: JPM, BAC, WFC, GS, V, MA
- **Healthcare**: JNJ, PFE, UNH, ABBV, MRK
- **Energy**: XOM, CVX, COP

### Cryptocurrencies
- Bitcoin, Ethereum, Binance Coin, Cardano, Solana, Polkadot, Chainlink, Litecoin, Bitcoin Cash, Stellar

## 🛠️ Technical Stack

- **Backend**: Flask, SQLite
- **Frontend**: HTML5, CSS3, JavaScript, Chart.js
- **APIs**: Alpha Vantage, Polygon.io, Finnhub, CoinGecko, Binance
- **Real-time**: WebSocket connections for live updates
- **Styling**: Custom CSS with glassmorphism design

## 📈 Performance Features

- **Live Price Updates** - Real-time market data every 30 seconds
- **Caching System** - Redis integration for improved performance
- **Rate Limiting** - API rate limit management
- **Error Handling** - Comprehensive error handling and logging

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **LPLABS** - Development team
- **Chart.js** - For beautiful charts and visualizations
- **Flask** - Web framework
- **Financial APIs** - For real-time market data

## 📞 Support

For support and questions:
- Create an issue on GitHub
- Check the documentation in the `/docs` folder
- Review the troubleshooting guide

---

**Built with ❤️ by LPLABS**
# finance-education-platform
