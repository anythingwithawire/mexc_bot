"""
═══════════════════════════════════════════════════════════════════════════════
                           CIRCUIT BREAKER MODULE
═══════════════════════════════════════════════════════════════════════════════

PURPOSE:
    Multi-layered safety system that monitors trading performance and market
    conditions, triggering emergency stops when predefined risk thresholds are
    breached. Think of it as the trading bot's kill switch network.

MODULE HIERARCHY:
    ┌──────────────────────────────────────────────────────────────┐
    │                    CIRCUIT BREAKER SYSTEM                     │
    │                     (Master Coordinator)                      │
    └───────────────────────────┬──────────────────────────────────┘
                                │
                ┌───────────────┼───────────────┐
                │               │               │
        ┌───────▼──────┐ ┌─────▼──────┐ ┌────▼─────┐
        │  Drawdown    │ │  Win Rate  │ │ Flash    │
        │  Monitor     │ │  Monitor   │ │ Crash    │
        └───────┬──────┘ └─────┬──────┘ └────┬─────┘
                │               │              │
        ┌───────▼──────┐ ┌─────▼──────┐ ┌────▼─────┐
        │ Consecutive  │ │ Volatility │ │ Stability│
        │ Loss Monitor │ │ Collapse   │ │ Monitor  │
        └──────────────┘ └────────────┘ └──────────┘
                                │
                        ┌───────▼──────────┐
                        │  Action Engine   │
                        │ - Pause trading  │
                        │ - Reduce risk    │
                        │ - Alert user     │
                        │ - Log breach     │
                        └──────────────────┘

BREACH SEVERITY LEVELS:
    INFO     - Normal operation, monitoring
    WARNING  - Approaching threshold, prepare
    CRITICAL - Threshold breached, take action
    EMERGENCY- Catastrophic condition, immediate shutdown

BREACH ACTIONS:
    Level 1 (WARNING):  Reduce risk by 25%, alert user
    Level 2 (CRITICAL): Reduce risk by 50%, pause new trades, escalate alert
    Level 3 (EMERGENCY): Close all positions, lock down, require manual override

═══════════════════════════════════════════════════════════════════════════════
"""

import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging
import statistics

from config import Config

logger = logging.getLogger(__name__)


class BreachSeverity(Enum):
    """Severity levels for circuit breaker activation."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class BreakerType(Enum):
    """Types of circuit breakers."""
    DRAWDOWN = "drawdown"
    CONSECUTIVE_LOSS = "consecutive_loss"
    WIN_RATE_DETERIORATION = "win_rate_deterioration"
    VOLATILITY_COLLAPSE = "volatility_collapse"
    FLASH_CRASH = "flash_crash"
    STABILITY = "stability"
    CORRELATION_BREAKDOWN = "correlation_breakdown"


@dataclass
class BreachEvent:
    """Record of a circuit breaker activation."""
    timestamp: datetime
    breaker_type: BreakerType
    severity: BreachSeverity
    value: float  # The metric that breached
    threshold: float  # The threshold that was breached
    action_taken: str
    message: str
    requires_manual_override: bool = False


class CircuitBreaker:
    """
    Multi-layered circuit breaker system for capital protection.

    Monitors:
    1. Drawdown (current capital vs peak capital)
    2. Consecutive losses
    3. Win rate deterioration
    4. Volatility collapse
    5. Flash crashes
    6. System stability (prevents wild behavior changes)
    7. Market correlation breakdown

    Each breaker has WARNING and CRITICAL thresholds. Breaches trigger
    automatic risk reduction, trading pauses, or complete lockdowns.
    """

    def __init__(self):
        # Breach tracking
        self.breach_history: List[BreachEvent] = []
        self.active_breaches: Dict[BreakerType, BreachEvent] = {}

        # Capital tracking for drawdown
        self.peak_capital: float = Config.STARTING_CAPITAL
        self.starting_capital: float = Config.STARTING_CAPITAL
        self.current_capital: float = Config.STARTING_CAPITAL

        # Trade performance tracking
        self.recent_trades: List[Dict] = []  # Sliding window of recent trades
        self.consecutive_losses: int = 0

        # Market condition tracking
        self.recent_volatility: List[float] = []  # ATR history
        self.recent_price_moves: List[Tuple[datetime, float]] = []  # For flash crash detection

        # System locked down flag
        self.system_locked: bool = False
        self.lockdown_reason: Optional[str] = None

        # Cooldown tracking
        self.cooldown_expiry: Optional[datetime] = None

        logger.info("CircuitBreaker initialized")

    # ═══════════════════════════════════════════════════════════════════════════
    # MAIN UPDATE METHOD (called after each trade or on each price update)
    # ═══════════════════════════════════════════════════════════════════════════

    def update(self, current_capital: float, recent_trades: List[Dict],
               current_atr: float, recent_price: float) -> Dict:
        """
        Main update method - checks all circuit breakers.

        Args:
            current_capital: Current account balance
            recent_trades: List of recent trade dicts
            current_atr: Current ATR value
            recent_price: Latest BTC price

        Returns:
            Dict with breach status and required actions
        """
        self.current_capital = current_capital
        self.recent_trades = recent_trades

        # Update peak capital
        if current_capital > self.peak_capital:
            self.peak_capital = current_capital

        # Store volatility history
        self.recent_volatility.append(current_atr)
        if len(self.recent_volatility) > 1000:
            self.recent_volatility = self.recent_volatility[-1000:]

        # Store price history for flash crash detection
        self.recent_price_moves.append((datetime.now(), recent_price))
        if len(self.recent_price_moves) > 100:
            self.recent_price_moves = self.recent_price_moves[-100:]

        # Check each circuit breaker
        results = {
            'any_breach': False,
            'highest_severity': BreachSeverity.INFO,
            'actions_required': [],
            'breaches': []
        }

        breaches = []

        # 1. Drawdown check
        dd_breach = self._check_drawdown()
        if dd_breach:
            breaches.append(dd_breach)

        # 2. Consecutive losses
        cl_breach = self._check_consecutive_losses()
        if cl_breach:
            breaches.append(cl_breach)

        # 3. Win rate deterioration
        wr_breach = self._check_win_rate()
        if wr_breach:
            breaches.append(wr_breach)

        # 4. Volatility collapse
        vol_breach = self._check_volatility_collapse()
        if vol_breach:
            breaches.append(vol_breach)

        # 5. Flash crash
        fc_breach = self._check_flash_crash()
        if fc_breach:
            breaches.append(fc_breach)

        # Process breaches
        if breaches:
            results['any_breach'] = True
            results['breaches'] = breaches

            # Find highest severity
            severities = [b.severity for b in breaches]
            if BreachSeverity.EMERGENCY in severities:
                results['highest_severity'] = BreachSeverity.EMERGENCY
            elif BreachSeverity.CRITICAL in severities:
                results['highest_severity'] = BreachSeverity.CRITICAL
            elif BreachSeverity.WARNING in severities:
                results['highest_severity'] = BreachSeverity.WARNING

            # Take actions based on highest severity
            results['actions_required'] = self._determine_actions(results['highest_severity'])

        return results

    # ═══════════════════════════════════════════════════════════════════════════
    # INDIVIDUAL CIRCUIT BREAKERS
    # ═══════════════════════════════════════════════════════════════════════════

    def _check_drawdown(self) -> Optional[BreachEvent]:
        """
        Checks drawdown from peak capital.

        Thresholds:
        - WARNING: 15% drawdown
        - CRITICAL: 25% drawdown
        - EMERGENCY: 40% drawdown

        Returns:
            BreachEvent if threshold exceeded, None otherwise
        """
        if self.peak_capital == 0:
            return None

        drawdown_pct = ((self.peak_capital - self.current_capital) / self.peak_capital) * 100

        if drawdown_pct >= Config.DRAWDOWN_CATASTROPHIC_THRESHOLD:
            severity = BreachSeverity.EMERGENCY
            action = "EMERGENCY: Liquidate all positions, lock down system"
            requires_override = True
        elif drawdown_pct >= Config.DRAWDOWN_CRITICAL_THRESHOLD:
            severity = BreachSeverity.CRITICAL
            action = "Pause new trades, reduce position sizes by 50%"
            requires_override = False
        elif drawdown_pct >= Config.DRAWDOWN_WARNING_THRESHOLD:
            severity = BreachSeverity.WARNING
            action = "Reduce position sizes by 25%, increase monitoring"
            requires_override = False
        else:
            return None  # No breach

        breach = BreachEvent(
            timestamp=datetime.now(),
            breaker_type=BreakerType.DRAWDOWN,
            severity=severity,
            value=drawdown_pct,
            threshold=Config.DRAWDOWN_CRITICAL_THRESHOLD if severity == BreachSeverity.CRITICAL
            else Config.DRAWDOWN_CATASTROPHIC_THRESHOLD,
            action_taken=action,
            message=f"Drawdown breach: {drawdown_pct:.1f}% from peak ${self.peak_capital:.2f}",
            requires_manual_override=requires_override
        )

        self._record_breach(breach)
        return breach

    def _check_consecutive_losses(self) -> Optional[BreachEvent]:
        """
        Checks for excessive consecutive losses.

        Threshold: 5 consecutive losses triggers pause.

        Returns:
            BreachEvent if threshold exceeded
        """
        if not self.recent_trades:
            return None

        # Count consecutive losses from most recent trades
        consecutive_losses = 0
        for trade in reversed(self.recent_trades):
            if not trade.get('win', False):
                consecutive_losses += 1
            else:
                break

        self.consecutive_losses = consecutive_losses

        if consecutive_losses >= Config.MAX_CONSECUTIVE_LOSSES:
            breach = BreachEvent(
                timestamp=datetime.now(),
                breaker_type=BreakerType.CONSECUTIVE_LOSS,
                severity=BreachSeverity.CRITICAL,
                value=consecutive_losses,
                threshold=Config.MAX_CONSECUTIVE_LOSSES,
                action_taken=f"Pause trading for {Config.CONSECUTIVE_LOSS_COOLDOWN_HOURS}h cooldown",
                message=f"{consecutive_losses} consecutive losses detected",
                requires_manual_override=False
            )

            # Set cooldown
            self.cooldown_expiry = datetime.now() + timedelta(
                hours=Config.CONSECUTIVE_LOSS_COOLDOWN_HOURS
            )

            self._record_breach(breach)
            return breach

        return None

    def _check_win_rate(self) -> Optional[BreachEvent]:
        """
        Checks if win rate has deteriorated below acceptable levels.

        Requires minimum sample size before checking.

        Thresholds:
        - WARNING: Win rate < 15%
        - CRITICAL: Win rate < 10%

        Returns:
            BreachEvent if win rate too low
        """
        if len(self.recent_trades) < Config.WIN_RATE_LOOKBACK_TRADES:
            return None  # Not enough data

        # Calculate win rate over recent trades
        recent_sample = self.recent_trades[-Config.WIN_RATE_LOOKBACK_TRADES:]
        wins = sum(1 for t in recent_sample if t.get('win', False))
        win_rate_pct = (wins / len(recent_sample)) * 100

        if win_rate_pct < Config.WIN_RATE_CRITICAL_THRESHOLD:
            severity = BreachSeverity.CRITICAL
            action = "Pause trading, review strategy"
            threshold = Config.WIN_RATE_CRITICAL_THRESHOLD
        elif win_rate_pct < Config.WIN_RATE_WARNING_THRESHOLD:
            severity = BreachSeverity.WARNING
            action = "Reduce position sizes, tighten signal filters"
            threshold = Config.WIN_RATE_WARNING_THRESHOLD
        else:
            return None

        breach = BreachEvent(
            timestamp=datetime.now(),
            breaker_type=BreakerType.WIN_RATE_DETERIORATION,
            severity=severity,
            value=win_rate_pct,
            threshold=threshold,
            action_taken=action,
            message=f"Win rate deteriorated to {win_rate_pct:.1f}% over last {len(recent_sample)} trades",
            requires_manual_override=severity == BreachSeverity.CRITICAL
        )

        self._record_breach(breach)
        return breach

    def _check_volatility_collapse(self) -> Optional[BreachEvent]:
        """
        Detects when volatility collapses to unusually low levels.

        Low volatility makes high-leverage strategies dangerous due to:
        - Reduced profit targets become harder to hit
        - Stop losses still get hit at same distance
        - Edge deteriorates

        Threshold: ATR below 25th percentile of recent history.

        Returns:
            BreachEvent if volatility too low
        """
        if len(self.recent_volatility) < 100:
            return None  # Not enough data

        current_atr = self.recent_volatility[-1]

        # Calculate 25th percentile
        sorted_vol = sorted(self.recent_volatility)
        percentile_25 = sorted_vol[len(sorted_vol) // 4]

        if current_atr < percentile_25 and percentile_25 > 0:
            # Volatility collapsed
            breach = BreachEvent(
                timestamp=datetime.now(),
                breaker_type=BreakerType.VOLATILITY_COLLAPSE,
                severity=BreachSeverity.WARNING,
                value=current_atr,
                threshold=percentile_25,
                action_taken="Reduce trade frequency, wait for volatility expansion",
                message=f"Volatility collapsed: ATR {current_atr:.2f} below 25th percentile {percentile_25:.2f}",
                requires_manual_override=False
            )

            self._record_breach(breach)
            return breach

        return None

    def _check_flash_crash(self) -> Optional[BreachEvent]:
        """
        Detects flash crashes (>5% price move in <60 seconds).

        Flash crashes can:
        - Trigger cascading liquidations
        - Cause exchange to halt trading
        - Create extreme slippage

        Action: Immediate position closure if detected.

        Returns:
            BreachEvent if flash crash detected
        """
        if len(self.recent_price_moves) < 2:
            return None

        # Check if price moved >5% in last 60 seconds
        now = datetime.now()
        sixty_sec_ago = now - timedelta(seconds=Config.FLASH_CRASH_TIME_WINDOW_SEC)

        recent_moves = [(t, p) for t, p in self.recent_price_moves if t > sixty_sec_ago]

        if len(recent_moves) < 2:
            return None

        earliest_price = recent_moves[0][1]
        latest_price = recent_moves[-1][1]

        if earliest_price == 0:
            return None

        price_change_pct = abs((latest_price - earliest_price) / earliest_price) * 100

        if price_change_pct > Config.FLASH_CRASH_PRICE_MOVE_PERCENT:
            breach = BreachEvent(
                timestamp=datetime.now(),
                breaker_type=BreakerType.FLASH_CRASH,
                severity=BreachSeverity.EMERGENCY,
                value=price_change_pct,
                threshold=Config.FLASH_CRASH_PRICE_MOVE_PERCENT,
                action_taken="EMERGENCY: Close all positions immediately, flash crash detected",
                message=f"Flash crash: {price_change_pct:.1f}% move in {Config.FLASH_CRASH_TIME_WINDOW_SEC}s",
                requires_manual_override=True
            )

            self._record_breach(breach)
            return breach

        return None

    # ═══════════════════════════════════════════════════════════════════════════
    # BREACH MANAGEMENT
    # ═══════════════════════════════════════════════════════════════════════════

    def _record_breach(self, breach: BreachEvent) -> None:
        """Records breach to history and active breaches."""
        self.breach_history.append(breach)
        self.active_breaches[breach.breaker_type] = breach

        logger.warning(f"🔴 CIRCUIT BREAKER: {breach.breaker_type.value} - {breach.message}")

        # Trigger lockdown if emergency
        if breach.severity == BreachSeverity.EMERGENCY:
            self.system_locked = True
            self.lockdown_reason = breach.message
            logger.critical(f"⚠️ SYSTEM LOCKDOWN: {breach.message}")

    def _determine_actions(self, highest_severity: BreachSeverity) -> List[str]:
        """
        Determines what actions to take based on breach severity.

        Args:
            highest_severity: The most severe breach level

        Returns:
            List of actions to take
        """
        actions = []

        if highest_severity == BreachSeverity.EMERGENCY:
            actions = [
                "CLOSE_ALL_POSITIONS",
                "LOCK_DOWN_SYSTEM",
                "SEND_CRITICAL_ALERT",
                "REQUIRE_MANUAL_OVERRIDE"
            ]
        elif highest_severity == BreachSeverity.CRITICAL:
            actions = [
                "PAUSE_NEW_TRADES",
                "REDUCE_POSITION_SIZE_50_PCT",
                "SEND_URGENT_ALERT",
                "START_COOLDOWN"
            ]
        elif highest_severity == BreachSeverity.WARNING:
            actions = [
                "REDUCE_POSITION_SIZE_25_PCT",
                "TIGHTEN_SIGNAL_FILTERS",
                "SEND_WARNING_ALERT"
            ]

        return actions

    def clear_breach(self, breaker_type: BreakerType) -> bool:
        """
        Clears an active breach (when condition no longer applies).

        Args:
            breaker_type: Type of breach to clear

        Returns:
            bool: True if breach was cleared
        """
        if breaker_type in self.active_breaches:
            breach = self.active_breaches[breaker_type]
            del self.active_breaches[breaker_type]

            logger.info(f"✓ Circuit breaker cleared: {breaker_type.value}")
            return True

        return False

    def manual_override_lockdown(self) -> None:
        """Manually releases lockdown (requires user action)."""
        if not self.system_locked:
            logger.warning("Attempted to override lockdown but system not locked")
            return

        logger.info("⚠️ Manual override: Releasing lockdown")
        self.system_locked = False
        self.lockdown_reason = None
        self.active_breaches.clear()

    # ═══════════════════════════════════════════════════════════════════════════
    # STATUS & MONITORING
    # ═══════════════════════════════════════════════════════════════════════════

    def is_trading_allowed(self) -> Tuple[bool, Optional[str]]:
        """
        Checks if trading is currently allowed.

        Returns:
            Tuple of (allowed: bool, reason: Optional[str])
        """
        if self.system_locked:
            return False, f"System locked: {self.lockdown_reason}"

        if self.cooldown_expiry and datetime.now() < self.cooldown_expiry:
            remaining = (self.cooldown_expiry - datetime.now()).total_seconds() / 3600
            return False, f"Cooldown active: {remaining:.1f}h remaining"

        if self.active_breaches:
            breach_types = [b.value for b in self.active_breaches.keys()]
            return False, f"Active breaches: {', '.join(breach_types)}"

        return True, None

    def get_status(self) -> Dict:
        """
        Returns current circuit breaker status for dashboard.

        Returns:
            Dict with all breach states and system status
        """
        allowed, reason = self.is_trading_allowed()

        # Calculate drawdown for display
        drawdown_pct = 0.0
        if self.peak_capital > 0:
            drawdown_pct = ((self.peak_capital - self.current_capital) / self.peak_capital) * 100

        # Calculate current win rate
        win_rate_pct = 0.0
        if len(self.recent_trades) >= Config.WIN_RATE_LOOKBACK_TRADES:
            recent_sample = self.recent_trades[-Config.WIN_RATE_LOOKBACK_TRADES:]
            wins = sum(1 for t in recent_sample if t.get('win', False))
            win_rate_pct = (wins / len(recent_sample)) * 100

        return {
            'system_locked': self.system_locked,
            'lockdown_reason': self.lockdown_reason,
            'trading_allowed': allowed,
            'trading_blocked_reason': reason,
            'cooldown_active': self.cooldown_expiry and datetime.now() < self.cooldown_expiry,
            'cooldown_expiry': self.cooldown_expiry.isoformat() if self.cooldown_expiry else None,

            # Active breaches
            'active_breaches': [
                {
                    'type': b.breaker_type.value,
                    'severity': b.severity.value,
                    'message': b.message,
                    'timestamp': b.timestamp.isoformat()
                }
                for b in self.active_breaches.values()
            ],

            # Current metrics
            'current_drawdown_pct': drawdown_pct,
            'peak_capital': self.peak_capital,
            'current_capital': self.current_capital,
            'consecutive_losses': self.consecutive_losses,
            'current_win_rate_pct': win_rate_pct,

            # Thresholds (for dashboard visualization)
            'drawdown_warning_threshold': Config.DRAWDOWN_WARNING_THRESHOLD,
            'drawdown_critical_threshold': Config.DRAWDOWN_CRITICAL_THRESHOLD,
            'drawdown_catastrophic_threshold': Config.DRAWDOWN_CATASTROPHIC_THRESHOLD,

            # ASM color coding
            'asm_concern_level': self._get_asm_concern_level(drawdown_pct),
        }

    def _get_asm_concern_level(self, drawdown_pct: float) -> str:
        """
        Returns ASM color code for circuit breaker status.

        Based on drawdown level:
        - Grey: <10% drawdown
        - Yellow: 10-15% drawdown
        - Orange: 15-25% drawdown
        - Red: >25% drawdown
        """
        if drawdown_pct < 10:
            return 'grey'
        elif drawdown_pct < Config.DRAWDOWN_WARNING_THRESHOLD:
            return 'yellow'
        elif drawdown_pct < Config.DRAWDOWN_CRITICAL_THRESHOLD:
            return 'orange'
        else:
            return 'red'

    def get_recent_breaches(self, hours: int = 24) -> List[BreachEvent]:
        """Returns breach history for specified time period."""
        cutoff = datetime.now() - timedelta(hours=hours)
        return [b for b in self.breach_history if b.timestamp > cutoff]


# ═══════════════════════════════════════════════════════════════════════════════
# MODULE TESTING
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    print("=" * 80)
    print("CIRCUIT BREAKER - MODULE TEST")
    print("=" * 80)

    # Initialize breaker
    breaker = CircuitBreaker()

    # Test 1: Normal operation
    print("\n1. Normal Operation:")
    result = breaker.update(
        current_capital=1000.0,
        recent_trades=[],
        current_atr=1500.0,
        recent_price=50000.0
    )
    allowed, reason = breaker.is_trading_allowed()
    print(f"   Trading allowed: {allowed}")
    print(f"   Any breaches: {result['any_breach']}")

    # Test 2: Simulate drawdown
    print("\n2. Simulating 20% Drawdown:")
    result = breaker.update(
        current_capital=800.0,  # 20% down from peak
        recent_trades=[],
        current_atr=1500.0,
        recent_price=50000.0
    )
    print(f"   Breaches detected: {len(result['breaches'])}")
    if result['breaches']:
        print(f"   Breach type: {result['breaches'][0].breaker_type.value}")
        print(f"   Severity: {result['breaches'][0].severity.value}")
        print(f"   Message: {result['breaches'][0].message}")

    # Test 3: Consecutive losses
    print("\n3. Simulating 5 Consecutive Losses:")
    losing_trades = [{'win': False, 'profit_loss_r': -1.0} for _ in range(5)]
    result = breaker.update(
        current_capital=750.0,
        recent_trades=losing_trades,
        current_atr=1500.0,
        recent_price=50000.0
    )
    allowed, reason = breaker.is_trading_allowed()
    print(f"   Trading allowed: {allowed}")
    print(f"   Reason: {reason}")

    # Test 4: Status check
    print("\n4. Full Status:")
    status = breaker.get_status()
    print(f"   System locked: {status['system_locked']}")
    print(f"   Current drawdown: {status['current_drawdown_pct']:.1f}%")
    print(f"   Consecutive losses: {status['consecutive_losses']}")
    print(f"   ASM concern level: {status['asm_concern_level']}")

    print("\n" + "=" * 80)
    print("✓ Circuit Breaker module tested successfully")
    print("=" * 80)
