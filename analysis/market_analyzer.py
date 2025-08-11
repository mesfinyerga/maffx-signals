"""Market analysis module for generating forex trading signals."""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
import numpy as np
import ta
import pandas_ta as pta
from dataclasses import dataclass

from config.settings import settings
from analysis.data_providers import OandaProvider, AlphaVantageProvider
from database.models import Signal, ConfidenceLevel, SignalStatus

logger = logging.getLogger(__name__)


@dataclass
class TechnicalIndicators:
    """Container for technical indicator values."""
    rsi: float
    macd: float
    macd_signal: float
    macd_histogram: float
    sma_20: float
    sma_50: float
    sma_200: float
    ema_12: float
    ema_26: float
    bollinger_upper: float
    bollinger_lower: float
    bollinger_middle: float
    atr: float
    stochastic_k: float
    stochastic_d: float


@dataclass
class SupportResistance:
    """Container for support and resistance levels."""
    support_levels: List[float]
    resistance_levels: List[float]
    pivot_point: float
    r1: float
    r2: float
    r3: float
    s1: float
    s2: float
    s3: float


@dataclass
class MarketAnalysis:
    """Container for complete market analysis."""
    currency_pair: str
    timeframe: str
    current_price: float
    indicators: TechnicalIndicators
    support_resistance: SupportResistance
    trend_direction: str
    signal_strength: float
    confidence_level: ConfidenceLevel
    rationale: str


class MarketAnalyzer:
    """Main market analysis engine for generating trading signals."""
    
    def __init__(self):
        """Initialize the market analyzer."""
        self.oanda_provider = OandaProvider() if settings.oanda_api_key else None
        self.alpha_vantage_provider = AlphaVantageProvider() if settings.alpha_vantage_api_key else None
        
        # Analysis parameters
        self.min_confidence = settings.confidence_threshold
        self.min_risk_reward = settings.min_risk_reward_ratio
        self.max_risk_reward = settings.max_risk_reward_ratio
        
    async def analyze_currency_pair(self, currency_pair: str, timeframe: str = "1H") -> Optional[MarketAnalysis]:
        """Analyze a currency pair and return market analysis."""
        try:
            # Get market data
            df = await self._get_market_data(currency_pair, timeframe)
            if df is None or len(df) < 200:
                logger.warning(f"Insufficient data for {currency_pair} {timeframe}")
                return None
            
            # Calculate technical indicators
            indicators = self._calculate_indicators(df)
            
            # Calculate support and resistance
            support_resistance = self._calculate_support_resistance(df)
            
            # Determine trend and signal strength
            trend_direction, signal_strength = self._analyze_trend(df, indicators)
            
            # Calculate confidence level
            confidence_level = self._calculate_confidence(indicators, support_resistance, signal_strength)
            
            # Generate rationale
            rationale = self._generate_rationale(indicators, support_resistance, trend_direction)
            
            current_price = df['close'].iloc[-1]
            
            return MarketAnalysis(
                currency_pair=currency_pair,
                timeframe=timeframe,
                current_price=current_price,
                indicators=indicators,
                support_resistance=support_resistance,
                trend_direction=trend_direction,
                signal_strength=signal_strength,
                confidence_level=confidence_level,
                rationale=rationale
            )
            
        except Exception as e:
            logger.error(f"Error analyzing {currency_pair}: {e}")
            return None
    
    async def generate_signal(self, currency_pair: str, timeframe: str = "1H") -> Optional[Signal]:
        """Generate a trading signal for a currency pair."""
        try:
            analysis = await self.analyze_currency_pair(currency_pair, timeframe)
            if not analysis:
                return None
            
            # Check if signal meets minimum requirements
            if analysis.confidence_level == ConfidenceLevel.LOW and analysis.signal_strength < self.min_confidence:
                logger.info(f"Signal for {currency_pair} below confidence threshold")
                return None
            
            # Determine entry, stop loss, and take profit
            entry_point, stop_loss, take_profit, direction = self._calculate_trade_levels(analysis)
            
            if not all([entry_point, stop_loss, take_profit, direction]):
                logger.warning(f"Could not calculate trade levels for {currency_pair}")
                return None
            
            # Calculate risk-reward ratio
            risk_reward_ratio = self._calculate_risk_reward(entry_point, stop_loss, take_profit, direction)
            
            if risk_reward_ratio < self.min_risk_reward or risk_reward_ratio > self.max_risk_reward:
                logger.info(f"Risk-reward ratio {risk_reward_ratio} outside acceptable range for {currency_pair}")
                return None
            
            # Create signal
            signal = Signal(
                signal_id=f"{currency_pair.replace('/', '')}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
                currency_pair=currency_pair,
                timeframe=timeframe,
                entry_point=entry_point,
                stop_loss=stop_loss,
                take_profit=take_profit,
                direction=direction,
                risk_reward_ratio=risk_reward_ratio,
                confidence_level=analysis.confidence_level,
                rationale=analysis.rationale,
                indicators=self._serialize_indicators(analysis.indicators),
                support_resistance=self._serialize_support_resistance(analysis.support_resistance),
                market_session=self._get_current_session(),
                status=SignalStatus.PENDING,
                expires_at=datetime.now(timezone.utc) + timedelta(hours=24)
            )
            
            logger.info(f"Generated signal for {currency_pair}: {direction} at {entry_point}")
            return signal
            
        except Exception as e:
            logger.error(f"Error generating signal for {currency_pair}: {e}")
            return None
    
    async def scan_all_pairs(self) -> List[Signal]:
        """Scan all configured currency pairs for trading opportunities."""
        signals = []
        
        for currency_pair in settings.currency_pairs:
            for timeframe in settings.timeframes:
                signal = await self.generate_signal(currency_pair, timeframe)
                if signal:
                    signals.append(signal)
                
                # Add small delay to avoid rate limiting
                await asyncio.sleep(0.5)
        
        # Sort by confidence and signal strength
        signals.sort(key=lambda s: (s.confidence_level.value, s.risk_reward_ratio), reverse=True)
        
        # Return top signals based on daily limit
        return signals[:settings.signals_per_day]
    
    async def _get_market_data(self, currency_pair: str, timeframe: str, periods: int = 500) -> Optional[pd.DataFrame]:
        """Get market data from available providers."""
        if self.oanda_provider:
            return await self.oanda_provider.get_data(currency_pair, timeframe, periods)
        elif self.alpha_vantage_provider:
            return await self.alpha_vantage_provider.get_data(currency_pair, timeframe, periods)
        else:
            logger.error("No data provider available")
            return None
    
    def _calculate_indicators(self, df: pd.DataFrame) -> TechnicalIndicators:
        """Calculate technical indicators for the given data."""
        # RSI
        rsi = ta.momentum.RSIIndicator(df['close'], window=14).rsi().iloc[-1]
        
        # MACD
        macd_indicator = ta.trend.MACD(df['close'])
        macd = macd_indicator.macd().iloc[-1]
        macd_signal = macd_indicator.macd_signal().iloc[-1]
        macd_histogram = macd_indicator.macd_diff().iloc[-1]
        
        # Moving Averages
        sma_20 = ta.trend.SMAIndicator(df['close'], window=20).sma_indicator().iloc[-1]
        sma_50 = ta.trend.SMAIndicator(df['close'], window=50).sma_indicator().iloc[-1]
        sma_200 = ta.trend.SMAIndicator(df['close'], window=200).sma_indicator().iloc[-1]
        ema_12 = ta.trend.EMAIndicator(df['close'], window=12).ema_indicator().iloc[-1]
        ema_26 = ta.trend.EMAIndicator(df['close'], window=26).ema_indicator().iloc[-1]
        
        # Bollinger Bands
        bollinger = ta.volatility.BollingerBands(df['close'])
        bollinger_upper = bollinger.bollinger_hband().iloc[-1]
        bollinger_lower = bollinger.bollinger_lband().iloc[-1]
        bollinger_middle = bollinger.bollinger_mavg().iloc[-1]
        
        # ATR
        atr = ta.volatility.AverageTrueRange(df['high'], df['low'], df['close']).average_true_range().iloc[-1]
        
        # Stochastic
        stochastic = ta.momentum.StochasticOscillator(df['high'], df['low'], df['close'])
        stochastic_k = stochastic.stoch().iloc[-1]
        stochastic_d = stochastic.stoch_signal().iloc[-1]
        
        return TechnicalIndicators(
            rsi=rsi,
            macd=macd,
            macd_signal=macd_signal,
            macd_histogram=macd_histogram,
            sma_20=sma_20,
            sma_50=sma_50,
            sma_200=sma_200,
            ema_12=ema_12,
            ema_26=ema_26,
            bollinger_upper=bollinger_upper,
            bollinger_lower=bollinger_lower,
            bollinger_middle=bollinger_middle,
            atr=atr,
            stochastic_k=stochastic_k,
            stochastic_d=stochastic_d
        )
    
    def _calculate_support_resistance(self, df: pd.DataFrame) -> SupportResistance:
        """Calculate support and resistance levels."""
        # Get recent highs and lows
        recent_data = df.tail(50)
        
        # Calculate pivot points (classic method)
        high = recent_data['high'].iloc[-1]
        low = recent_data['low'].iloc[-1]
        close = recent_data['close'].iloc[-1]
        
        pivot_point = (high + low + close) / 3
        r1 = 2 * pivot_point - low
        s1 = 2 * pivot_point - high
        r2 = pivot_point + (high - low)
        s2 = pivot_point - (high - low)
        r3 = high + 2 * (pivot_point - low)
        s3 = low - 2 * (high - pivot_point)
        
        # Find support and resistance levels using local extrema
        window = 5
        support_levels = []
        resistance_levels = []
        
        for i in range(window, len(recent_data) - window):
            # Local minima for support
            if all(recent_data['low'].iloc[i] <= recent_data['low'].iloc[i-j] for j in range(1, window+1)) and \
               all(recent_data['low'].iloc[i] <= recent_data['low'].iloc[i+j] for j in range(1, window+1)):
                support_levels.append(recent_data['low'].iloc[i])
            
            # Local maxima for resistance
            if all(recent_data['high'].iloc[i] >= recent_data['high'].iloc[i-j] for j in range(1, window+1)) and \
               all(recent_data['high'].iloc[i] >= recent_data['high'].iloc[i+j] for j in range(1, window+1)):
                resistance_levels.append(recent_data['high'].iloc[i])
        
        return SupportResistance(
            support_levels=sorted(support_levels)[-3:],  # Last 3 support levels
            resistance_levels=sorted(resistance_levels)[-3:],  # Last 3 resistance levels
            pivot_point=pivot_point,
            r1=r1, r2=r2, r3=r3,
            s1=s1, s2=s2, s3=s3
        )
    
    def _analyze_trend(self, df: pd.DataFrame, indicators: TechnicalIndicators) -> Tuple[str, float]:
        """Analyze trend direction and signal strength."""
        current_price = df['close'].iloc[-1]
        signals = []
        
        # Moving Average Trend
        if current_price > indicators.sma_20 > indicators.sma_50 > indicators.sma_200:
            signals.append(('BUY', 0.8))
        elif current_price < indicators.sma_20 < indicators.sma_50 < indicators.sma_200:
            signals.append(('SELL', 0.8))
        
        # EMA Crossover
        if indicators.ema_12 > indicators.ema_26:
            signals.append(('BUY', 0.6))
        else:
            signals.append(('SELL', 0.6))
        
        # MACD Signal
        if indicators.macd > indicators.macd_signal and indicators.macd_histogram > 0:
            signals.append(('BUY', 0.7))
        elif indicators.macd < indicators.macd_signal and indicators.macd_histogram < 0:
            signals.append(('SELL', 0.7))
        
        # RSI Conditions
        if 30 < indicators.rsi < 50:  # Oversold recovery
            signals.append(('BUY', 0.5))
        elif 50 < indicators.rsi < 70:  # Overbought decline
            signals.append(('SELL', 0.5))
        
        # Bollinger Bands
        if current_price < indicators.bollinger_lower:
            signals.append(('BUY', 0.6))
        elif current_price > indicators.bollinger_upper:
            signals.append(('SELL', 0.6))
        
        # Calculate overall signal
        buy_signals = [strength for direction, strength in signals if direction == 'BUY']
        sell_signals = [strength for direction, strength in signals if direction == 'SELL']
        
        buy_strength = sum(buy_signals) / len(buy_signals) if buy_signals else 0
        sell_strength = sum(sell_signals) / len(sell_signals) if sell_signals else 0
        
        if buy_strength > sell_strength and buy_strength > 0.5:
            return 'BUY', buy_strength
        elif sell_strength > buy_strength and sell_strength > 0.5:
            return 'SELL', sell_strength
        else:
            return 'NEUTRAL', max(buy_strength, sell_strength)
    
    def _calculate_confidence(self, indicators: TechnicalIndicators, support_resistance: SupportResistance, signal_strength: float) -> ConfidenceLevel:
        """Calculate confidence level for the signal."""
        confidence_score = 0
        
        # Signal strength contribution
        confidence_score += signal_strength * 40
        
        # RSI confirmation
        if 30 <= indicators.rsi <= 70:
            confidence_score += 20
        elif indicators.rsi < 30 or indicators.rsi > 70:
            confidence_score += 10
        
        # MACD confirmation
        if abs(indicators.macd_histogram) > 0.001:
            confidence_score += 15
        
        # Trend alignment
        if indicators.sma_20 != indicators.sma_50:
            confidence_score += 15
        
        # Volume and volatility (ATR)
        if indicators.atr > 0.001:  # Sufficient volatility
            confidence_score += 10
        
        # Determine confidence level
        if confidence_score >= 80:
            return ConfidenceLevel.HIGH
        elif confidence_score >= 60:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    def _calculate_trade_levels(self, analysis: MarketAnalysis) -> Tuple[float, float, float, str]:
        """Calculate entry, stop loss, and take profit levels."""
        current_price = analysis.current_price
        indicators = analysis.indicators
        support_resistance = analysis.support_resistance
        direction = analysis.trend_direction
        
        if direction == 'NEUTRAL':
            return None, None, None, None
        
        atr = indicators.atr
        
        if direction == 'BUY':
            # Entry slightly above current price or at resistance break
            entry_point = current_price + (atr * 0.1)
            
            # Stop loss below nearest support or using ATR
            nearest_support = max([s for s in support_resistance.support_levels if s < current_price], 
                                default=current_price - (atr * 1.5))
            stop_loss = min(nearest_support, current_price - (atr * 1.2))
            
            # Take profit at resistance or using ATR
            nearest_resistance = min([r for r in support_resistance.resistance_levels if r > current_price], 
                                   default=current_price + (atr * 3.0))
            take_profit = nearest_resistance
            
        else:  # SELL
            # Entry slightly below current price or at support break
            entry_point = current_price - (atr * 0.1)
            
            # Stop loss above nearest resistance or using ATR
            nearest_resistance = min([r for r in support_resistance.resistance_levels if r > current_price], 
                                   default=current_price + (atr * 1.5))
            stop_loss = max(nearest_resistance, current_price + (atr * 1.2))
            
            # Take profit at support or using ATR
            nearest_support = max([s for s in support_resistance.support_levels if s < current_price], 
                                default=current_price - (atr * 3.0))
            take_profit = nearest_support
        
        return round(entry_point, 5), round(stop_loss, 5), round(take_profit, 5), direction
    
    def _calculate_risk_reward(self, entry: float, stop_loss: float, take_profit: float, direction: str) -> float:
        """Calculate risk-reward ratio."""
        if direction == 'BUY':
            risk = entry - stop_loss
            reward = take_profit - entry
        else:
            risk = stop_loss - entry
            reward = entry - take_profit
        
        return round(reward / risk, 2) if risk > 0 else 0
    
    def _generate_rationale(self, indicators: TechnicalIndicators, support_resistance: SupportResistance, trend: str) -> str:
        """Generate trading rationale based on analysis."""
        rationale_parts = []
        
        # Trend analysis
        if trend == 'BUY':
            rationale_parts.append("Bullish momentum identified")
        elif trend == 'SELL':
            rationale_parts.append("Bearish momentum identified")
        
        # RSI analysis
        if indicators.rsi < 30:
            rationale_parts.append("RSI indicates oversold conditions")
        elif indicators.rsi > 70:
            rationale_parts.append("RSI indicates overbought conditions")
        elif 40 <= indicators.rsi <= 60:
            rationale_parts.append("RSI in neutral zone")
        
        # MACD analysis
        if indicators.macd > indicators.macd_signal:
            rationale_parts.append("MACD bullish crossover")
        else:
            rationale_parts.append("MACD bearish crossover")
        
        # Moving average analysis
        if indicators.sma_20 > indicators.sma_50:
            rationale_parts.append("Short-term MA above long-term MA")
        else:
            rationale_parts.append("Short-term MA below long-term MA")
        
        # Support/Resistance
        if support_resistance.support_levels:
            rationale_parts.append(f"Key support at {support_resistance.support_levels[-1]:.5f}")
        if support_resistance.resistance_levels:
            rationale_parts.append(f"Key resistance at {support_resistance.resistance_levels[-1]:.5f}")
        
        return ". ".join(rationale_parts) + "."
    
    def _serialize_indicators(self, indicators: TechnicalIndicators) -> Dict[str, Any]:
        """Serialize indicators to dictionary."""
        return {
            'RSI': f"{indicators.rsi:.2f}",
            'MACD': f"{indicators.macd:.5f}",
            'SMA20': f"{indicators.sma_20:.5f}",
            'SMA50': f"{indicators.sma_50:.5f}",
            'ATR': f"{indicators.atr:.5f}"
        }
    
    def _serialize_support_resistance(self, sr: SupportResistance) -> Dict[str, Any]:
        """Serialize support/resistance to dictionary."""
        return {
            'pivot': f"{sr.pivot_point:.5f}",
            'support': [f"{s:.5f}" for s in sr.support_levels],
            'resistance': [f"{r:.5f}" for r in sr.resistance_levels]
        }
    
    def _get_current_session(self) -> str:
        """Determine current trading session."""
        now_utc = datetime.now(timezone.utc).time()
        
        london_start = datetime.strptime(settings.london_session_start, "%H:%M").time()
        london_end = datetime.strptime(settings.london_session_end, "%H:%M").time()
        ny_start = datetime.strptime(settings.ny_session_start, "%H:%M").time()
        ny_end = datetime.strptime(settings.ny_session_end, "%H:%M").time()
        
        if london_start <= now_utc <= london_end:
            return "london"
        elif ny_start <= now_utc <= ny_end:
            return "new_york"
        else:
            return "asian"
