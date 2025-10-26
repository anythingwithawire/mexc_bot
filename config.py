"""
═══════════════════════════════════════════════════════════════════════════════
                    BTC FUTURES TRADING BOT CONFIGURATION FILE
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    Centralized configuration for all trading bot parameters, constants, and
    assumptions. All tunable values should be modified here.

DESIGN PHILOSOPHY:
    - Single source of truth for all constants
    - Grouped by functional area
    - Commented with rationale for each value
    - Type hints for clarity
    - Easy to modify for parameter sweeps

USAGE:
    from config import Config
    risk_per_trade = Config.RISK_PER_TRADE_PERCENT

═══════════════════════════════════════════════════════════════════════════════
"""

from dataclasses import dataclass
from typing import Dict, List
from datetime import time


# ═══════════════════════════════════════════════════════════════════════════
# STATEMENT OF ASSUMPTIONS
# ═══════════════════════════════════════════════════════════════════════════
"""
FUNDAMENTAL ASSUMPTIONS:

1. Market Structure:
   - Bitcoin futures on MEXC exchange
   - Sufficient liquidity for $5,000-$20,000 positions
   - API execution latency < 200ms average
   - Slippage ~0.1% on market orders during normal conditions
   - Maker/taker fees as per MEXC fee schedule

2. Leverage & Risk:
   - Base leverage: 100x (0.5% margin requirement)
   - Liquidation occurs at ~0.5% adverse move from entry
   - Risk per trade: 5% of capital (position size: 5x capital)
   - Circuit breakers can reduce risk to 2-3% when conditions deteriorate

3. Market Behavior:
   - Mean reversion in extreme funding rates (>|0.03%|)
   - Volatility clustering (high vol follows high vol)
   - Order book noise can be filtered to identify genuine liquidity
   - Stop hunts occur near major S/R levels with thin liquidity
   - Bot activity detectable via order book manipulation patterns

4. Trading Edge:
   - Win rate: 20-28% under optimal conditions
   - Average win: 2-3R (200-300% return on risk)
   - Average loss: 1R (100% of risk amount)
   - Edge comes from volatility spike hunting and liquidation cascade detection

5. Risk Management:
   - Catastrophic loss defined as >40% drawdown
   - Maximum consecutive losses before circuit breaker: 5
   - Volatility collapse (ATR < 25th percentile) triggers trade pause
   - National holidays and major macro events reduce trading frequency

6. Execution Assumptions:
   - No manual intervention during trading hours
   - Internet connectivity maintained
   - MEXC exchange operational (99.9% uptime assumed)
   - API keys secure and working
   - Sufficient capital in futures account

7. Data Quality:
   - Real-time WebSocket data with <500ms latency
   - Historical data accurate for backtesting
   - Funding rate data from MEXC is reliable
   - Coinglass liquidation data is representative

8. System Constraints:
   - Python 3.10+ runtime
   - 24/7 operation on VPS or dedicated machine
   - Telegram bot token for alerts
   - 16GB RAM minimum for data caching
   - Persistent storage for trade logs

9. Human Oversight:
   - User monitors dashboards daily
   - Panic button accessible on all dashboards
   - Manual override possible but discouraged during emotional states
   - Weekly performance review and parameter adjustment

10. Black Swan Protection:
    - Flash crash circuit breaker: price move >5% in <60 seconds
    - Correlation breakdown detector: BTC/ETH divergence >10%
    - Exchange halt detection: no trades in >5 minutes during active hours
    - Funding rate spike: >0.1% indicates extreme market stress
"""


# ═══════════════════════════════════════════════════════════════════════════
# CORE CONFIGURATION CLASS
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class Config:
    """
    Master configuration class for trading bot.
    All constants grouped by functional area.
    """

    # ═══════════════════════════════════════════════════════════════════════════
    # EXCHANGE & API CONFIGURATION
    # ═══════════════════════════════════════════════════════════════════════════

    EXCHANGE_NAME: str = "MEXC"

    # API credentials (set via environment variables in production)
    API_KEY: str = ""  # Set via env: MEXC_API_KEY
    API_SECRET: str = ""  # Set via env: MEXC_API_SECRET

    # Trading pair
    SYMBOL: str = "BTC/USDT:USDT"  # Perpetual futures
    BASE_ASSET: str = "BTC"
    QUOTE_ASSET: str = "USDT"

    # API rate limits (requests per minute)
    API_RATE_LIMIT_PUBLIC: int = 120  # Public endpoints
    API_RATE_LIMIT_PRIVATE: int = 60  # Private endpoints

    # WebSocket reconnection settings
    WS_RECONNECT_DELAY_SEC: int = 5
    WS_MAX_RECONNECT_ATTEMPTS: int = 10


    # ═══════════════════════════════════════════════════════════════════════════
    # CAPITAL & RISK MANAGEMENT
    # ═══════════════════════════════════════════════════════════════════════════

    # Initial capital (USDT)
    STARTING_CAPITAL: float = 1000.0

    # Risk per trade (% of current capital)
    RISK_PER_TRADE_PERCENT: float = 5.0  # Base risk level
    RISK_PER_TRADE_MIN: float = 2.0  # Minimum during drawdown
    RISK_PER_TRADE_MAX: float = 7.0  # Maximum when confidence high

    # Leverage settings
    BASE_LEVERAGE: int = 100  # Starting leverage multiplier
    LEVERAGE_MIN: int = 50  # Conservative mode
    LEVERAGE_MAX: int = 100  # Maximum allowed
    DYNAMIC_LEVERAGE_ENABLED: bool = True

    # Position sizing
    MIN_POSITION_SIZE_USDT: float = 10.0  # Minimum trade size
    MAX_POSITION_SIZE_USDT: float = 20000.0  # Maximum trade size


    # ═══════════════════════════════════════════════════════════════════════════
    # RISK APPETITE SYSTEM
    # ═══════════════════════════════════════════════════════════════════════════

    # Dynamic risk appetite lever (0-100 scale)
    RISK_APPETITE_DEFAULT: float = 50.0  # Neutral starting point
    RISK_APPETITE_MIN: float = 0.0  # Complete lockdown
    RISK_APPETITE_MAX: float = 100.0  # Maximum aggression

    # Risk appetite adjustment factors
    RISK_APPETITE_DECAY_RATE: float = 0.95  # Decay per day without action
    RISK_APPETITE_CONFIDENCE_BOOST: float = 10.0  # Increase when user clicks confidence button
    RISK_APPETITE_LOSS_PENALTY: float = 5.0  # Decrease per losing trade
    RISK_APPETITE_WIN_REWARD: float = 3.0  # Increase per winning trade

    # Risk appetite influences
    RISK_APPETITE_AFFECTS_POSITION_SIZE: bool = True
    RISK_APPETITE_AFFECTS_TRADE_FREQUENCY: bool = True
    RISK_APPETITE_AFFECTS_LEVERAGE: bool = True


    # ═══════════════════════════════════════════════════════════════════════════
    # CIRCUIT BREAKER SETTINGS
    # ═══════════════════════════════════════════════════════════════════════════

    # Drawdown circuit breakers
    DRAWDOWN_WARNING_THRESHOLD: float = 15.0  # % loss from peak
    DRAWDOWN_CRITICAL_THRESHOLD: float = 25.0  # % loss triggers pause
    DRAWDOWN_CATASTROPHIC_THRESHOLD: float = 40.0  # % loss triggers full stop

    # Consecutive loss protection
    MAX_CONSECUTIVE_LOSSES: int = 5  # Pause trading after this many losses
    CONSECUTIVE_LOSS_COOLDOWN_HOURS: int = 24  # Wait period before resuming

    # Volatility collapse detection
    VOLATILITY_COLLAPSE_THRESHOLD: float = 25.0  # Percentile of ATR
    VOLATILITY_COLLAPSE_LOOKBACK_DAYS: int = 30

    # Win rate deterioration
    WIN_RATE_WARNING_THRESHOLD: float = 15.0  # % win rate
    WIN_RATE_CRITICAL_THRESHOLD: float = 10.0  # % win rate
    WIN_RATE_LOOKBACK_TRADES: int = 20  # Sample size for calculation

    # Stability circuit breaker (prevents wild swings in behavior)
    MAX_RISK_APPETITE_CHANGE_PER_HOUR: float = 10.0
    MAX_POSITION_SIZE_CHANGE_PER_TRADE: float = 1.5  # Multiplier limit
    MAX_LEVERAGE_CHANGE_PER_DAY: int = 20  # Absolute change limit

    # Flash crash protection
    FLASH_CRASH_PRICE_MOVE_PERCENT: float = 5.0  # % move in short time
    FLASH_CRASH_TIME_WINDOW_SEC: int = 60  # Detection window


    # ═══════════════════════════════════════════════════════════════════════════
    # SIGNAL GENERATION PARAMETERS
    # ═══════════════════════════════════════════════════════════════════════════

    # Funding rate signals
    FUNDING_RATE_EXTREME_POSITIVE: float = 0.03  # % threshold for shorts
    FUNDING_RATE_EXTREME_NEGATIVE: float = -0.03  # % threshold for longs
    FUNDING_RATE_LOOKBACK_HOURS: int = 8

    # Liquidation cluster detection
    LIQUIDATION_CLUSTER_MIN_SIZE: float = 100_000_000  # $100M USD
    LIQUIDATION_CLUSTER_DISTANCE_PERCENT: float = 1.5  # % from current price
    LIQUIDATION_CLUSTER_API_URL: str = "https://www.coinglass.com/api/futures/liquidation"

    # Volume spike detection
    VOLUME_SPIKE_THRESHOLD: float = 1.5  # 150% of 24h average
    VOLUME_LOOKBACK_HOURS: int = 24

    # Volatility spike detection
    VOLATILITY_SPIKE_THRESHOLD: float = 1.3  # 130% of average ATR
    ATR_PERIOD: int = 14
    ATR_EXPANSION_THRESHOLD: float = 30.0  # % expansion required

    # Technical indicators
    RSI_PERIOD: int = 14
    RSI_OVERBOUGHT: float = 70.0
    RSI_OVERSOLD: float = 30.0

    MACD_FAST: int = 12
    MACD_SLOW: int = 26
    MACD_SIGNAL: int = 9

    # Bollinger Bands
    BB_PERIOD: int = 20
    BB_STD_DEV: float = 2.0


    # ═══════════════════════════════════════════════════════════════════════════
    # ORDER BOOK ANALYSIS
    # ═══════════════════════════════════════════════════════════════════════════

    # Bot detection parameters
    ORDER_BOOK_DEPTH: int = 50  # Number of levels to analyze
    BOT_PATTERN_WINDOW_SEC: int = 10  # Time window for pattern detection
    BOT_ORDER_FREQUENCY_THRESHOLD: int = 5  # Orders per second indicates bot
    BOT_ORDER_SIZE_UNIFORMITY_THRESHOLD: float = 0.95  # Similarity score

    # Noise filtering
    MIN_ORDER_SIZE_FILTER: float = 0.01  # BTC minimum to consider "real"
    ORDER_CLUSTERING_THRESHOLD: float = 0.1  # % price clustering indicates walls

    # Liquidity analysis
    THIN_LIQUIDITY_THRESHOLD: float = 500000  # $500k within 0.5% is "thin"
    THICK_LIQUIDITY_THRESHOLD: float = 5000000  # $5M is "thick"


    # ═══════════════════════════════════════════════════════════════════════════
    # POSITION MANAGEMENT
    # ═══════════════════════════════════════════════════════════════════════════

    # Stop loss settings
    STOP_LOSS_PERCENT: float = 0.5  # % from entry (at 100x leverage)
    TRAILING_STOP_ENABLED: bool = True
    TRAILING_STOP_ACTIVATION: float = 1.0  # % profit before trailing starts
    TRAILING_STOP_DISTANCE: float = 0.5  # % trail distance

    # Take profit levels
    TAKE_PROFIT_LEVELS: List[tuple] = (
        (1.0, 33),  # 1% move, close 33% of position
        (2.0, 33),  # 2% move, close another 33%
        (3.0, 34),  # 3% move, close remaining (100% total)
    )

    # Free carry settings
    FREE_CARRY_ACTIVATION_PERCENT: float = 1.5  # % profit to activate
    FREE_CARRY_STOP_PERCENT: float = 0.1  # Tighten stop to breakeven + this
    FREE_CARRY_RIDE_MODE_ENABLED: bool = True  # Allow "ride into dust" mode
    FREE_CARRY_RIDE_PROFIT_THRESHOLD: float = 3.0  # % profit needed to enable ride mode

    # Position limits
    MAX_OPEN_POSITIONS: int = 3  # Maximum concurrent positions
    MAX_DAILY_TRADES: int = 15  # Maximum trades per day
    MIN_TIME_BETWEEN_TRADES_MIN: int = 5  # Minutes between entries


    # ═══════════════════════════════════════════════════════════════════════════
    # CALENDAR & TIME-BASED RULES
    # ═══════════════════════════════════════════════════════════════════════════

    # Trading hours (24/7 but with optimal windows)
    OPTIMAL_TRADING_HOURS: List[tuple] = [
        (time(8, 0), time(12, 0)),  # Asian session
        (time(13, 0), time(17, 0)),  # European session
        (time(21, 0), time(23, 59)),  # US session
    ]

    # High-risk time windows (avoid trading)
    HIGH_RISK_HOURS: List[tuple] = [
        (time(0, 0), time(2, 0)),  # Low liquidity dead zone
    ]

    # Major macro event handling
    MACRO_EVENT_RISK_REDUCTION: float = 50.0  # % reduction in risk appetite
    MACRO_EVENT_WINDOW_HOURS: int = 2  # Hours before/after event

    # Known macro events (format: "YYYY-MM-DD HH:MM")
    KNOWN_MACRO_EVENTS: List[str] = [
        "2025-11-06 14:00",  # US CPI Release
        "2025-11-07 19:00",  # FOMC Meeting
        # Add more as needed
    ]

    # National holidays (no trading)
    NATIONAL_HOLIDAYS: List[str] = [
        "2025-12-25",  # Christmas
        "2025-01-01",  # New Year
        # Add Australian public holidays
    ]


    # ═══════════════════════════════════════════════════════════════════════════
    # DASHBOARD & MONITORING
    # ═══════════════════════════════════════════════════════════════════════════

    # Dashboard update frequency
    DASHBOARD_UPDATE_INTERVAL_SEC: int = 2  # Real-time updates every 2 seconds
    DASHBOARD_HISTORY_MINUTES: int = 60  # Chart history to display

    # ASM (Abnormal Situation Management) color thresholds
    ASM_GREY_THRESHOLD: float = 0.3  # 0-30% of max = grey (ok)
    ASM_YELLOW_THRESHOLD: float = 0.6  # 30-60% = yellow (caution)
    ASM_ORANGE_THRESHOLD: float = 0.85  # 60-85% = orange (warning)
    # Above 85% = red (critical)

    # Alert thresholds
    TELEGRAM_ALERT_ENABLED: bool = True
    TELEGRAM_BOT_TOKEN: str = ""  # Set via env: TELEGRAM_BOT_TOKEN
    TELEGRAM_CHAT_ID: str = ""  # Set via env: TELEGRAM_CHAT_ID

    EMAIL_ALERT_ENABLED: bool = False
    EMAIL_SMTP_SERVER: str = "smtp.gmail.com"
    EMAIL_SMTP_PORT: int = 587
    EMAIL_ADDRESS: str = ""
    EMAIL_PASSWORD: str = ""

    # Performance tracking
    PERFORMANCE_SNAPSHOT_INTERVAL_MIN: int = 60  # Hourly snapshots
    TRADE_LOG_PATH: str = "./logs/trades.csv"
    PERFORMANCE_LOG_PATH: str = "./logs/performance.json"


    # ═══════════════════════════════════════════════════════════════════════════
    # EXPECTED OUTCOMES (for monitoring deviation)
    # ═══════════════════════════════════════════════════════════════════════════

    EXPECTED_WIN_RATE: float = 0.24  # 24% (based on modeling)
    EXPECTED_AVG_WIN_R: float = 2.5  # 2.5R average winner
    EXPECTED_AVG_LOSS_R: float = 1.0  # 1R average loser
    EXPECTED_EXPECTANCY_R: float = 0.36  # 0.36R per trade

    # Acceptable deviation from expected (%)
    DEVIATION_TOLERANCE_WIN_RATE: float = 20.0  # ±20% from expected
    DEVIATION_TOLERANCE_AVG_WIN: float = 30.0
    DEVIATION_TOLERANCE_AVG_LOSS: float = 30.0


    # ═══════════════════════════════════════════════════════════════════════════
    # ADVANCED FEATURES
    # ═══════════════════════════════════════════════════════════════════════════

    # Meta-optimization (for parameter sweeping)
    META_OPT_ENABLED: bool = False
    META_OPT_PARAM_RANGES: Dict = {
        "RISK_PER_TRADE_PERCENT": (3.0, 7.0, 0.5),  # (min, max, step)
        "STOP_LOSS_PERCENT": (0.3, 0.7, 0.1),
        "LEVERAGE": (50, 100, 10),
    }

    # Machine learning integration (future)
    ML_MODEL_ENABLED: bool = False
    ML_MODEL_PATH: str = "./models/trading_model.pkl"

    # Backtesting mode
    BACKTEST_MODE: bool = False
    BACKTEST_START_DATE: str = "2024-01-01"
    BACKTEST_END_DATE: str = "2024-12-31"
    BACKTEST_INITIAL_CAPITAL: float = 1000.0

    # Paper trading mode (for testing without risk)
    PAPER_TRADING_MODE: bool = True  # START IN PAPER MODE!


    # ═══════════════════════════════════════════════════════════════════════════
    # LOGGING & DEBUGGING
    # ═══════════════════════════════════════════════════════════════════════════

    LOG_LEVEL: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    LOG_TO_FILE: bool = True
    LOG_FILE_PATH: str = "./logs/bot.log"
    LOG_FILE_MAX_SIZE_MB: int = 100
    LOG_FILE_BACKUP_COUNT: int = 5

    VERBOSE_ORDER_BOOK: bool = False  # Detailed order book logging
    VERBOSE_SIGNALS: bool = True  # Log all signal generation details
    VERBOSE_EXECUTION: bool = True  # Log execution details


    # ═══════════════════════════════════════════════════════════════════════════
    # SYSTEM HEALTH
    # ═══════════════════════════════════════════════════════════════════════════

    HEALTH_CHECK_INTERVAL_SEC: int = 60
    MAX_MEMORY_USAGE_MB: int = 8000  # 8GB limit
    MAX_CPU_USAGE_PERCENT: float = 80.0

    WATCHDOG_ENABLED: bool = True
    WATCHDOG_TIMEOUT_SEC: int = 300  # Restart if no activity for 5 minutes


# ═══════════════════════════════════════════════════════════════════════════
# CONFIGURATION VALIDATION
# ═══════════════════════════════════════════════════════════════════════════

def validate_config() -> bool:
    """
    Validates configuration for logical consistency and safety.

    Returns:
        bool: True if config is valid, raises ValueError otherwise
    """
    # Risk validation
    assert 0 < Config.RISK_PER_TRADE_PERCENT <= 10, "Risk per trade must be 0-10%"
    assert Config.RISK_PER_TRADE_MIN < Config.RISK_PER_TRADE_PERCENT < Config.RISK_PER_TRADE_MAX, \
        "Risk levels not properly ordered"

    # Leverage validation
    assert Config.LEVERAGE_MIN <= Config.BASE_LEVERAGE <= Config.LEVERAGE_MAX, \
        "Leverage not within bounds"
    assert Config.BASE_LEVERAGE in [25, 50, 75, 100, 125], \
        "Leverage must be standard MEXC values"

    # Circuit breaker validation
    assert Config.DRAWDOWN_WARNING_THRESHOLD < Config.DRAWDOWN_CRITICAL_THRESHOLD < \
           Config.DRAWDOWN_CATASTROPHIC_THRESHOLD, "Drawdown thresholds not properly ordered"

    # Position sizing validation
    assert Config.MIN_POSITION_SIZE_USDT > 0, "Minimum position size must be positive"
    assert Config.MIN_POSITION_SIZE_USDT < Config.MAX_POSITION_SIZE_USDT, \
        "Min position size must be less than max"

    # Take profit validation
    total_tp_percent = sum(pct for _, pct in Config.TAKE_PROFIT_LEVELS)
    assert abs(total_tp_percent - 100) < 1, "Take profit percentages must sum to ~100%"

    print("✓ Configuration validated successfully")
    return True


if __name__ == "__main__":
    # Run validation when config is loaded
    validate_config()
    print(f"""
═══════════════════════════════════════════════════════════════════════════════
                BTC FUTURES TRADING BOT - CONFIGURATION LOADED
═══════════════════════════════════════════════════════════════════════════════

Exchange: {Config.EXCHANGE_NAME}
Symbol: {Config.SYMBOL}
Starting Capital: ${Config.STARTING_CAPITAL:,.2f}
Base Risk: {Config.RISK_PER_TRADE_PERCENT}%
Leverage: {Config.BASE_LEVERAGE}x
Mode: {'PAPER TRADING' if Config.PAPER_TRADING_MODE else 'LIVE TRADING'}

⚠️  WARNING: Ensure you've set API credentials via environment variables!
═══════════════════════════════════════════════════════════════════════════════
""")
