"""Data providers for market analysis - OANDA, Alpha Vantage, and fallback sources."""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
import pandas as pd
import aiohttp
import yfinance as yf
from abc import ABC, abstractmethod

from config.settings import settings

logger = logging.getLogger(__name__)


class DataProvider(ABC):
    """Abstract base class for data providers."""
    
    @abstractmethod
    async def get_data(self, currency_pair: str, timeframe: str, periods: int = 500) -> Optional[pd.DataFrame]:
        """Get market data for the specified currency pair."""
        pass
    
    @abstractmethod
    def format_currency_pair(self, pair: str) -> str:
        """Format currency pair for the specific provider."""
        pass


class OandaProvider(DataProvider):
    """OANDA API data provider for live forex data."""
    
    def __init__(self):
        self.api_key = settings.oanda_api_key
        self.environment = settings.oanda_environment
        self.base_url = "https://api-fxtrade.oanda.com" if self.environment == "live" else "https://api-fxpractice.oanda.com"
        self.session = None
    
    async def _get_session(self):
        """Get or create aiohttp session."""
        if self.session is None:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            self.session = aiohttp.ClientSession(headers=headers)
        return self.session
    
    def format_currency_pair(self, pair: str) -> str:
        """Format currency pair for OANDA (EUR/USD -> EUR_USD)."""
        return pair.replace("/", "_")
    
    def _timeframe_to_granularity(self, timeframe: str) -> str:
        """Convert timeframe to OANDA granularity."""
        mapping = {
            "1M": "M1",
            "5M": "M5",
            "15M": "M15",
            "30M": "M30",
            "1H": "H1",
            "4H": "H4",
            "1D": "D",
            "1W": "W",
            "1MO": "M"
        }
        return mapping.get(timeframe, "H1")
    
    async def get_data(self, currency_pair: str, timeframe: str, periods: int = 500) -> Optional[pd.DataFrame]:
        """Get market data from OANDA API."""
        try:
            session = await self._get_session()
            instrument = self.format_currency_pair(currency_pair)
            granularity = self._timeframe_to_granularity(timeframe)
            
            # Calculate from time (OANDA uses ISO format)
            end_time = datetime.now(timezone.utc)
            
            # Calculate appropriate start time based on timeframe
            if timeframe == "1M":
                start_time = end_time - timedelta(hours=periods)
            elif timeframe == "5M":
                start_time = end_time - timedelta(hours=periods * 5)
            elif timeframe == "15M":
                start_time = end_time - timedelta(hours=periods * 15)
            elif timeframe == "30M":
                start_time = end_time - timedelta(hours=periods * 30)
            elif timeframe == "1H":
                start_time = end_time - timedelta(hours=periods)
            elif timeframe == "4H":
                start_time = end_time - timedelta(hours=periods * 4)
            elif timeframe == "1D":
                start_time = end_time - timedelta(days=periods)
            else:
                start_time = end_time - timedelta(hours=periods)
            
            params = {
                "granularity": granularity,
                "from": start_time.isoformat(),
                "to": end_time.isoformat(),
                "count": str(periods)
            }
            
            url = f"{self.base_url}/v3/instruments/{instrument}/candles"
            
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_oanda_data(data)
                else:
                    logger.error(f"OANDA API error: {response.status} - {await response.text()}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error fetching OANDA data for {currency_pair}: {e}")
            return None
    
    def _parse_oanda_data(self, data: Dict[str, Any]) -> pd.DataFrame:
        """Parse OANDA API response to DataFrame."""
        candles = data.get("candles", [])
        
        records = []
        for candle in candles:
            if candle["complete"]:
                mid = candle["mid"]
                records.append({
                    "timestamp": pd.to_datetime(candle["time"]),
                    "open": float(mid["o"]),
                    "high": float(mid["h"]),
                    "low": float(mid["l"]),
                    "close": float(mid["c"]),
                    "volume": int(candle["volume"])
                })
        
        df = pd.DataFrame(records)
        if not df.empty:
            df.set_index("timestamp", inplace=True)
            df.sort_index(inplace=True)
        
        return df
    
    async def close(self):
        """Close the aiohttp session."""
        if self.session:
            await self.session.close()


class AlphaVantageProvider(DataProvider):
    """Alpha Vantage API data provider for forex data."""
    
    def __init__(self):
        self.api_key = settings.alpha_vantage_api_key
        self.base_url = "https://www.alphavantage.co/query"
        self.session = None
    
    async def _get_session(self):
        """Get or create aiohttp session."""
        if self.session is None:
            self.session = aiohttp.ClientSession()
        return self.session
    
    def format_currency_pair(self, pair: str) -> tuple:
        """Format currency pair for Alpha Vantage (EUR/USD -> EUR, USD)."""
        return tuple(pair.split("/"))
    
    def _timeframe_to_interval(self, timeframe: str) -> str:
        """Convert timeframe to Alpha Vantage interval."""
        mapping = {
            "1M": "1min",
            "5M": "5min",
            "15M": "15min",
            "30M": "30min",
            "1H": "60min",
            "1D": "daily",
            "1W": "weekly",
            "1MO": "monthly"
        }
        return mapping.get(timeframe, "60min")
    
    async def get_data(self, currency_pair: str, timeframe: str, periods: int = 500) -> Optional[pd.DataFrame]:
        """Get market data from Alpha Vantage API."""
        try:
            session = await self._get_session()
            from_symbol, to_symbol = self.format_currency_pair(currency_pair)
            interval = self._timeframe_to_interval(timeframe)
            
            if timeframe in ["1M", "5M", "15M", "30M", "1H"]:
                function = "FX_INTRADAY"
                params = {
                    "function": function,
                    "from_symbol": from_symbol,
                    "to_symbol": to_symbol,
                    "interval": interval,
                    "apikey": self.api_key,
                    "outputsize": "full"
                }
            else:
                function = "FX_DAILY"
                params = {
                    "function": function,
                    "from_symbol": from_symbol,
                    "to_symbol": to_symbol,
                    "apikey": self.api_key,
                    "outputsize": "full"
                }
            
            async with session.get(self.base_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_alpha_vantage_data(data, timeframe)
                else:
                    logger.error(f"Alpha Vantage API error: {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error fetching Alpha Vantage data for {currency_pair}: {e}")
            return None
    
    def _parse_alpha_vantage_data(self, data: Dict[str, Any], timeframe: str) -> pd.DataFrame:
        """Parse Alpha Vantage API response to DataFrame."""
        # Find the time series key
        time_series_key = None
        for key in data.keys():
            if "Time Series" in key:
                time_series_key = key
                break
        
        if not time_series_key:
            logger.error("No time series data found in Alpha Vantage response")
            return pd.DataFrame()
        
        time_series = data[time_series_key]
        
        records = []
        for timestamp_str, values in time_series.items():
            records.append({
                "timestamp": pd.to_datetime(timestamp_str),
                "open": float(values["1. open"]),
                "high": float(values["2. high"]),
                "low": float(values["3. low"]),
                "close": float(values["4. close"]),
                "volume": 0  # Alpha Vantage doesn't provide volume for forex
            })
        
        df = pd.DataFrame(records)
        if not df.empty:
            df.set_index("timestamp", inplace=True)
            df.sort_index(inplace=True)
        
        return df
    
    async def close(self):
        """Close the aiohttp session."""
        if self.session:
            await self.session.close()


class YahooFinanceProvider(DataProvider):
    """Yahoo Finance fallback provider for currency data."""
    
    def format_currency_pair(self, pair: str) -> str:
        """Format currency pair for Yahoo Finance (EUR/USD -> EURUSD=X)."""
        return pair.replace("/", "") + "=X"
    
    async def get_data(self, currency_pair: str, timeframe: str, periods: int = 500) -> Optional[pd.DataFrame]:
        """Get market data from Yahoo Finance (fallback)."""
        try:
            symbol = self.format_currency_pair(currency_pair)
            
            # Calculate period and interval
            if timeframe == "1M":
                period = "5d"
                interval = "1m"
            elif timeframe == "5M":
                period = "60d"
                interval = "5m"
            elif timeframe == "15M":
                period = "60d"
                interval = "15m"
            elif timeframe == "30M":
                period = "60d"
                interval = "30m"
            elif timeframe == "1H":
                period = "730d"
                interval = "1h"
            elif timeframe == "1D":
                period = "5y"
                interval = "1d"
            else:
                period = "730d"
                interval = "1h"
            
            # Run in executor to avoid blocking
            loop = asyncio.get_event_loop()
            ticker = yf.Ticker(symbol)
            hist = await loop.run_in_executor(
                None, 
                lambda: ticker.history(period=period, interval=interval)
            )
            
            if hist.empty:
                return None
            
            # Rename columns to match our format
            hist = hist.rename(columns={
                "Open": "open",
                "High": "high", 
                "Low": "low",
                "Close": "close",
                "Volume": "volume"
            })
            
            # Reset index to get timestamp as column
            hist = hist.reset_index()
            hist = hist.rename(columns={"Datetime": "timestamp"})
            hist.set_index("timestamp", inplace=True)
            
            # Take last 'periods' rows
            hist = hist.tail(periods)
            
            return hist[["open", "high", "low", "close", "volume"]]
            
        except Exception as e:
            logger.error(f"Error fetching Yahoo Finance data for {currency_pair}: {e}")
            return None


class DataProviderManager:
    """Manages multiple data providers with fallback logic."""
    
    def __init__(self):
        self.providers = []
        
        # Add providers in order of preference
        if settings.oanda_api_key:
            self.providers.append(OandaProvider())
        if settings.alpha_vantage_api_key:
            self.providers.append(AlphaVantageProvider())
        
        # Always add Yahoo Finance as fallback
        self.providers.append(YahooFinanceProvider())
    
    async def get_data(self, currency_pair: str, timeframe: str, periods: int = 500) -> Optional[pd.DataFrame]:
        """Get market data with fallback logic."""
        for provider in self.providers:
            try:
                data = await provider.get_data(currency_pair, timeframe, periods)
                if data is not None and not data.empty:
                    logger.info(f"Successfully fetched data for {currency_pair} from {provider.__class__.__name__}")
                    return data
            except Exception as e:
                logger.warning(f"Provider {provider.__class__.__name__} failed for {currency_pair}: {e}")
                continue
        
        logger.error(f"All providers failed for {currency_pair}")
        return None
    
    async def close_all(self):
        """Close all provider sessions."""
        for provider in self.providers:
            if hasattr(provider, 'close'):
                await provider.close()
