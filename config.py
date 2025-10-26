"""
═══════════════════════════════════════════════════════════════════════════════
                           CONFIGURATION MODULE
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    Central configuration for the MEXC trading bot, including circuit breaker
    thresholds, capital management, and risk parameters.

═══════════════════════════════════════════════════════════════════════════════
"""


class Config:
    """Central configuration for trading bot."""

    # ═══════════════════════════════════════════════════════════════════════════
    # CAPITAL MANAGEMENT
    # ═══════════════════════════════════════════════════════════════════════════

    STARTING_CAPITAL = 1000.0  # Initial account balance in USDT


    # ═══════════════════════════════════════════════════════════════════════════
    # CIRCUIT BREAKER - DRAWDOWN THRESHOLDS
    # ═══════════════════════════════════════════════════════════════════════════

    # Drawdown percentages from peak capital that trigger circuit breakers
    DRAWDOWN_WARNING_THRESHOLD = 15.0       # WARNING: Reduce position sizes by 25%
    DRAWDOWN_CRITICAL_THRESHOLD = 25.0      # CRITICAL: Pause trading, reduce 50%
    DRAWDOWN_CATASTROPHIC_THRESHOLD = 40.0  # EMERGENCY: Liquidate all, lock down


    # ═══════════════════════════════════════════════════════════════════════════
    # CIRCUIT BREAKER - CONSECUTIVE LOSSES
    # ═══════════════════════════════════════════════════════════════════════════

    MAX_CONSECUTIVE_LOSSES = 5  # Number of losses in a row before pause
    CONSECUTIVE_LOSS_COOLDOWN_HOURS = 4  # Hours to wait after consecutive losses


    # ═══════════════════════════════════════════════════════════════════════════
    # CIRCUIT BREAKER - WIN RATE THRESHOLDS
    # ═══════════════════════════════════════════════════════════════════════════

    WIN_RATE_LOOKBACK_TRADES = 50  # Number of recent trades to analyze
    WIN_RATE_WARNING_THRESHOLD = 15.0   # WARNING: Win rate below 15%
    WIN_RATE_CRITICAL_THRESHOLD = 10.0  # CRITICAL: Win rate below 10%


    # ═══════════════════════════════════════════════════════════════════════════
    # CIRCUIT BREAKER - FLASH CRASH DETECTION
    # ═══════════════════════════════════════════════════════════════════════════

    FLASH_CRASH_TIME_WINDOW_SEC = 60  # Detect crashes within 60 seconds
    FLASH_CRASH_PRICE_MOVE_PERCENT = 5.0  # 5% move in time window = flash crash


    # ═══════════════════════════════════════════════════════════════════════════
    # EXCHANGE CONFIGURATION
    # ═══════════════════════════════════════════════════════════════════════════

    EXCHANGE_NAME = "MEXC"
    DEFAULT_SYMBOL = "BTC/USDT"


    # ═══════════════════════════════════════════════════════════════════════════
    # RISK MANAGEMENT
    # ═══════════════════════════════════════════════════════════════════════════

    MAX_POSITION_SIZE_PERCENT = 2.0  # Max 2% of capital per trade
    DEFAULT_LEVERAGE = 10  # Default leverage for futures trading
    MAX_LEVERAGE = 20  # Maximum allowed leverage


    # ═══════════════════════════════════════════════════════════════════════════
    # LOGGING
    # ═══════════════════════════════════════════════════════════════════════════

    LOG_LEVEL = "INFO"
    LOG_FILE = "mexc_bot.log"
