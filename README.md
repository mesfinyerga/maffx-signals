# MaffFx - Professional Forex Trading Signals Channel

A comprehensive Telegram-based forex trading signals platform that delivers high-quality, real-time trading signals with subscription management and automated posting capabilities.

## Features

- **Professional Trading Signals**: Daily forex signals with entry points, stop loss, take profit, and risk-reward ratios
- **Live Market Analysis**: Real-time analysis using technical indicators (RSI, MACD, moving averages)
- **Automated Signal Posting**: Python-based automation for optimal timing
- **Subscription Management**: Free trial + paid access with Stripe/PayPal integration
- **Professional Templates**: Clean, standardized signal formatting
- **Risk Management**: Built-in disclaimers and risk warnings
- **Scalable Architecture**: Designed for growth and expansion

## Quick Start

### Prerequisites

- Python 3.8+
- Telegram Bot Token
- Trading data API access (OANDA, Alpha Vantage, or similar)
- Stripe/PayPal account for payments

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys and tokens

# Initialize database
python scripts/init_db.py

# Run the bot
python main.py
```

## Project Structure

```
maffx-signals/
├── bot/                    # Telegram bot implementation
├── analysis/              # Market analysis and signal generation
├── database/              # Database models and operations
├── payments/              # Subscription and payment handling
├── templates/             # Signal message templates
├── scripts/               # Utility and setup scripts
├── config/                # Configuration files
└── tests/                 # Test suite
```

## Setup Guide

See `docs/SETUP.md` for detailed setup instructions.

## Legal Disclaimer

Trading forex involves substantial risk and is not suitable for all investors. Past performance is not indicative of future results. This service provides educational and informational content only and should not be considered as financial advice.
