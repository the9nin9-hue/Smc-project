#!/usr/bin/env python3
"""
Part 1 Project Builder:
Creates required directory structure and writes:
1. backend/app/engine/smc_engine.py
2. backend/tests/test_system.py
3. database/schema.sql
"""

import os


DIRECTORIES = [
    "database",
    "backend/app/core",
    "backend/app/db",
    "backend/app/engine",
    "backend/app/services",
    "backend/app/api",
    "backend/tests",
    "frontend/src",
    "nginx",
]


SMC_ENGINE_CODE = r'''"""
Ultra-Strict XAUUSD SMC/ICT Top-Down Engine (4H/1H -> 15M -> 3M -> 1M).

Design guarantees:
· 100% Decimal arithmetic for prices, pips, and Risk:Reward ratios.
· Strictly closed candles only (is_closed == True) to eliminate look-ahead bias.
· Configurable Gold pip size: Decimal("0.10") or Decimal("0.01").
· Strict NO_TRADE gating unless all institutional criteria pass:
· 4H and 1H directional alignment (no ranging, no HTF conflict)
· 15M BSL/SSL liquidity sweep
· 3M/1M MSS/CHoCH with institutional displacement
· Valid PD Array confluence (FVG / IFVG / OB / Breaker) + Inducement
· Structural SL invalidation guard
· DXY macro alignment & USD high-impact news blackout clearance
· expected_pips >= 100
· risk_reward >= 3.0 (1:3)
· confidence >= 80%
"""

from future import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple


class Bias(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    RANGING = "RANGING"


class SignalDirection(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    NO_TRADE = "NO_TRADE"


class DXYTrend(str, Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"


@dataclass(frozen=True)
class Candle:
    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal = Decimal("0")
    is_closed: bool = True
    timeframe: str = ""

    def post_init(self) -> None:
        if not isinstance(self.open, Decimal):
            raise TypeError("Candle.open must be Decimal")
        if not isinstance(self.high, Decimal):
            raise TypeError("Candle.high must be Decimal")
        if not isinstance(self.low, Decimal):
            raise TypeError("Candle.low must be Decimal")
        if not isinstance(self.close, Decimal):
            raise TypeError("Candle.close must be Decimal")
        if self.high < self.low:
            raise ValueError("Candle.high cannot be less than Candle.low")

    @property
    def body(self) -> Decimal:
        return abs(self.close - self.open)

    @property
    def total_range(self) -> Decimal:
        return self.high - self.low

    @property
    def is_bullish(self) -> bool:
        return self.close > self.open

    @property
    def is_bearish(self) -> bool:
        return self.close < self.open


@dataclass(frozen=True)
class MacroEvent:
    timestamp: datetime
    currency: str
    impact: str
    title: str


@dataclass(frozen=True)
class MacroContext:
    dxy_trend: DXYTrend = DXYTrend.NEUTRAL
    events: Tuple[MacroEvent, ...] = ()
    news_blackout_active: bool = False


@dataclass(frozen=True)
class EngineConfig:
    pip_size: Decimal = Decimal("0.10")
    min_expected_pips: Decimal = Decimal("100")
    min_risk_reward: Decimal = Decimal("3.0")
    min_confidence: int = 80
    swing_lookback: int = 2
    displacement_body_ratio: Decimal = Decimal("0.60")
    displacement_atr_multiplier: Decimal = Decimal("1.20")
    news_blackout_minutes: int = 30
    sl_buffer_pips: Decimal = Decimal("2")
    min_candles_htf: int = 12
    min_candles_ltf: int = 10

    def post_init(self) -> None:
        if self.pip_size not in (Decimal("0.10"), Decimal("0.01")):
            raise ValueError("pip_size must be Decimal('0.10') or Decimal('0.01')")
        if self.min_expected_pips <= Decimal("0"):
            raise ValueError("min_expected_pips must be positive")
        if self.min_risk_reward <= Decimal("0"):
            raise ValueError("min_risk_reward must be positive")
        if not (0 <= self.min_confidence <= 100):
            raise ValueError("min_confidence must be between 0 and 100")


@dataclass(frozen=True)
class SwingPoint:
    index: int
    timestamp: datetime
    price: Decimal
    kind: str  # "HIGH" or "LOW"


@dataclass(frozen=True)
class LiquiditySweep:
    kind: str  # "BSL_SWEEP" or "SSL_SWEEP"
    swept_level: Decimal
    sweep_extreme: Decimal
    sweep_index: int
    reclaim_index: int
    timestamp: datetime


@dataclass(frozen=True)
class PDArray:
    kind: str  # "FVG", "IFVG", "OB", "BREAKER"
    direction: str  # "BULLISH" or "BEARISH"
    low: Decimal
    high: Decimal
    midpoint: Decimal
    timeframe: str
    timestamp: datetime


@dataclass(frozen=True)
class MSSResult:
    kind: str  # "MSS_BULLISH" / "MSS_BEARISH" / "CHOCH_BULLISH" / "CHOCH_BEARISH"
    broken_level: Decimal
    break_index: int
    protected_extreme: Decimal
    displacement_confirmed: bool
    timestamp: datetime


@dataclass
class TradeSignal:
    direction: SignalDirection
    timestamp: datetime
    htf_4h_bias: Bias
    htf_1h_bias: Bias
    entry_price: Optional[Decimal]
    stop_loss: Optional[Decimal]
    take_profit: Optional[Decimal]
    pip_size: Decimal
    risk_pips: Decimal
    expected_pips: Decimal
    risk_reward: Decimal
    confidence: int
    dxy_trend: DXYTrend
    news_clear: bool
    structures: Dict[str, Any] = field(default_factory=dict)
    rejection_reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "direction": self.direction.value,
            "timestamp": self.timestamp.isoformat(),
            "htf_4h_bias": self.htf_4h_bias.value,
            "htf_1h_bias": self.htf_1h_bias.value,
            "entry_price": str(self.entry_price) if self.entry_price is not None else None,
            "stop_loss": str(self.stop_loss) if self.stop_loss is not None else None,
            "take_profit": str(self.take_profit) if self.take_profit is not None else None,
            "pip_size": str(self.pip_size),
            "risk_pips": str(self.risk_pips),
            "expected_pips": str(self.expected_pips),
            "risk_reward": str(self.risk_reward),
            "confidence": self.confidence,
            "dxy_trend": self.dxy_trend.value,
            "news_clear": self.news_clear,
            "structures": self.structures,
            "rejection_reasons": self.rejection_reasons,
        }


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _quantize_price(value: Decimal, pip_size: Decimal) -> Decimal:
    return value.quantize(pip_size, rounding=ROUND_HALF_UP)


def _quantize_metric(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class SMCEngine:
    """
    Top-down XAUUSD SMC/ICT Institutional Decision Engine.
    """

    def init(self, config: Optional[EngineConfig] = None) -> None:
        self.config = config or EngineConfig()

    @staticmethod
    def filter_closed_candles(candles: Sequence[Candle]) -> List[Candle]:
        """Strictly discard unclosed candles to guarantee zero look-ahead bias."""
        closed = [c for c in candles if c.is_closed is True]
        closed.sort(key=lambda c: _ensure_utc(c.timestamp))
        return closed

    @staticmethod
    def compute_atr(candles: Sequence[Candle], period: int = 14) -> Decimal:
        if len(candles) < 2:
            return Decimal("0")
        true_ranges: List[Decimal] = []
        start = max(1, len(candles) - period)
        for i in range(start, len(candles)):
            curr = candles[i]
            prev = candles[i - 1]
            tr = max(
                curr.high - curr.low,
                abs(curr.high - prev.close),
                abs(curr.low - prev.close),
            )
            true_ranges.append(tr)
        if not true_ranges:
            return Decimal("0")
        return sum(true_ranges, Decimal("0")) / Decimal(len(true_ranges))

    def detect_swings(self, candles: Sequence[Candle], lookback: Optional[int] = None) -> Tuple[List[SwingPoint], List[SwingPoint]]:
        L = lookback if lookback is not None else self.config.swing_lookback
        highs: List[SwingPoint] = []
        lows: List[SwingPoint] = []
        n = len(candles)
        if n < (2 * L + 1):
            return highs, lows

        for i in range(L, n - L):
            c = candles[i]
            is_sh = all(c.high >= candles[j].high for j in range(i - L, i)) and all(
                c.high > candles[j].high for j in range(i + 1, i + L + 1)
            )
            if is_sh:
                highs.append(SwingPoint(index=i, timestamp=c.timestamp, price=c.high, kind="HIGH"))

            is_sl = all(c.low <= candles[j].low for j in range(i - L, i)) and all(
                c.low < candles[j].low for j in range(i + 1, i + L + 1)
            )
            if is_sl:
                lows.append(SwingPoint(index=i, timestamp=c.timestamp, price=c.low, kind="LOW"))

        return highs, lows

    def determine_htf_bias(self, candles: Sequence[Candle]) -> Bias:
        highs, lows = self.detect_swings(candles)
        if len(highs) < 2 or len(lows) < 2:
            return Bias.RANGING

        sh1, sh2 = highs[-2], highs[-1]
        sl1, sl2 = lows[-2], lows[-1]
        last_close = candles[-1].close

Contracting or expanding range = RANGING
        if (sh2.price <= sh1.price and sl2.price >= sl1.price) or (
            sh2.price >= sh1.price and sl2.price <= sl1.price
        ):
            return Bias.RANGING

        if sh2.price > sh1.price and sl2.price > sl1.price:
            if last_close < sl2.price:
                return Bias.RANGING
            return Bias.BULLISH

        if sh2.price < sh1.price and sl2.price < sl1.price:
            if last_close > sh2.price:
                return Bias.RANGING
            return Bias.BEARISH

        return Bias.RANGING

    def is_displacement_candle(self, candle: Candle, atr: Decimal, direction: str) -> bool:
        if candle.total_range <= Decimal("0"):
            return False
        if direction == "BULLISH" and not candle.is_bullish:
            return False
        if direction == "BEARISH" and not candle.is_bearish:
            return False

        body_ratio = candle.body / candle.total_range
        if body_ratio < self.config.displacement_body_ratio:
            return False

        if atr > Decimal("0") and candle.body < (atr * self.config.displacement_atr_multiplier):
            return False

        return True

    def detect_15m_liquidity_sweep(
        self, candles_15m: Sequence[Candle], bias: Bias
    ) -> Optional[LiquiditySweep]:
        highs, lows = self.detect_swings(candles_15m)
        L = self.config.swing_lookback
        n = len(candles_15m)

        if bias == Bias.BULLISH:
            if not lows:
                return None
Search from most recent confirmed swing lows backwards
            for sl in reversed(lows):
                confirm_idx = sl.index + L
                if confirm_idx >= n - 1:
                    continue
                for i in range(confirm_idx + 1, n):
                    c = candles_15m[i]
Single-candle wick sweep & close back above
                    if c.low < sl.price and c.close > sl.price:
                        return LiquiditySweep(
                            kind="SSL_SWEEP",
                            swept_level=sl.price,
                            sweep_extreme=c.low,
                            sweep_index=i,
                            reclaim_index=i,
                            timestamp=c.timestamp,
                        )
Multi-candle sweep (up to 3 candles to reclaim)
                    if c.low < sl.price:
                        sweep_low = c.low
                        for j in range(i + 1, min(i + 4, n)):
                            sweep_low = min(sweep_low, candles_15m[j].low)
                            if candles_15m[j].close > sl.price:
                                return LiquiditySweep(
                                    kind="SSL_SWEEP",
                                    swept_level=sl.price,
                                    sweep_extreme=sweep_low,
                                    sweep_index=i,
                                    reclaim_index=j,
                                    timestamp=candles_15m[j].timestamp,
                                )
            return None

        if bias == Bias.BEARISH:
            if not highs:
                return None
            for sh in reversed(highs):
                confirm_idx = sh.index + L
                if confirm_idx >= n - 1:
                    continue
                for i in range(confirm_idx + 1, n):
                    c = candles_15m[i]
                    if c.high > sh.price and c.close < sh.price:
                        return LiquiditySweep(
                            kind="BSL_SWEEP",
                            swept_level=sh.price,
                            sweep_extreme=c.high,
                            sweep_index=i,
                            reclaim_index=i,
                            timestamp=c.timestamp,
                        )
                    if c.high > sh.price:
                        sweep_high = c.high
                        for j in range(i + 1, min(i + 4, n)):
                            sweep_high = max(sweep_high, candles_15m[j].high)
                            if candles_15m[j].close < sh.price:
                                return LiquiditySweep(
                                    kind="BSL_SWEEP",
                                    swept_level=sh.price,
                                    sweep_extreme=sweep_high,
                                    sweep_index=i,
                                    reclaim_index=j,
                                    timestamp=candles_15m[j].timestamp,
                                )
            return None

        return None

    def detect_inducement(
        self,
        candles_15m: Sequence[Candle],
        candles_3m: Sequence[Candle],
        bias: Bias,
        sweep: LiquiditySweep,
    ) -> Optional[Decimal]:
        """
        Detect Inducement (IDM):
        1) An internal 15M swing level above SSL (or below BSL) swept prior to or
           during the external sweep, OR
        2) An internal 3M swing point swept right before the reversal displacement.
        """
        highs_15m, lows_15m = self.detect_swings(candles_15m)
        if bias == Bias.BULLISH:
            for sl in reversed(lows_15m):
                if sl.index < sweep.sweep_index and sl.price > sweep.swept_level:
                    if sweep.sweep_extreme < sl.price:
                        return sl.price
Check 3M internal IDM
            _, lows_3m = self.detect_swings(candles_3m)
            for idx in range(len(lows_3m) - 1, 0, -1):
                curr_sl = lows_3m[idx]
                prev_sl = lows_3m[idx - 1]
                if curr_sl.price < prev_sl.price:
                    return prev_sl.price
        elif bias == Bias.BEARISH:
            for sh in reversed(highs_15m):
                if sh.index < sweep.sweep_index and sh.price < sweep.swept_level:
                    if sweep.sweep_extreme > sh.price:
                        return sh.price
            highs_3m, _ = self.detect_swings(candles_3m)
            for idx in range(len(highs_3m) - 1, 0, -1):
                curr_sh = highs_3m[idx]
                prev_sh = highs_3m[idx - 1]
                if curr_sh.price > prev_sh.price:
                    return prev_sh.price
        return None

    def detect_mss_with_displacement(
        self, candles: Sequence[Candle], bias: Bias
    ) -> Optional[MSSResult]:
        if len(candles) < 6:
            return None

        atr = self.compute_atr(candles, period=14)
        highs, lows = self.detect_swings(candles)
        L = self.config.swing_lookback
        n = len(candles)

        if bias == Bias.BULLISH:
            if not highs:
                return None
Check most recent swing highs broken with bullish displacement
            for sh in reversed(highs):
                confirm_idx = sh.index + L
                if confirm_idx >= n:
                    continue
                for i in range(confirm_idx + 1, n):
                    c = candles[i]
                    if c.close > sh.price:
Confirm displacement on the breakout candle or preceding impulse candle
                        disp = self.is_displacement_candle(c, atr, "BULLISH") or (
                            i - 1 > sh.index and self.is_displacement_candle(candles[i - 1], atr, "BULLISH")
                        )
                        if not disp:
                            continue
                        window_lows = [candles[k].low for k in range(sh.index, i + 1)]
                        protected_low = min(window_lows)
                        kind = "CHOCH_BULLISH" if len(highs) >= 2 and sh.price < highs[-2].price else "MSS_BULLISH"
                        return MSSResult(
                            kind=kind,
                            broken_level=sh.price,
                            break_index=i,
                            protected_extreme=protected_low,
                            displacement_confirmed=True,
                            timestamp=c.timestamp,
                        )
            return None

        if bias == Bias.BEARISH:
            if not lows:
                return None
            for sl in reversed(lows):
                confirm_idx = sl.index + L
                if confirm_idx >= n:
                    continue
                for i in range(confirm_idx + 1, n):
                    c = candles[i]
                    if c.close < sl.price:
                        disp = self.is_displacement_candle(c, atr, "BEARISH") or (
                            i - 1 > sl.index and self.is_displacement_candle(candles[i - 1], atr, "BEARISH")
                        )
                        if not disp:
                            continue
                        window_highs = [candles[k].high for k in range(sl.index, i + 1)]
                        protected_high = max(window_highs)
                        kind = "CHOCH_BEARISH" if len(lows) >= 2 and sl.price > lows[-2].price else "MSS_BEARISH"
                        return MSSResult(
                            kind=kind,
                            broken_level=sl.price,
                            break_index=i,
                            protected_extreme=protected_high,
                            displacement_confirmed=True,
                            timestamp=c.timestamp,
                        )
            return None

        return None

    def detect_pd_arrays(
        self,
        candles: Sequence[Candle],
        bias: Bias,
        mss: MSSResult,
        timeframe: str,
    ) -> List[PDArray]:
        arrays: List[PDArray] = []
        n = len(candles)
        if n < 4:
            return arrays

        start_search = max(2, mss.break_index - 6)
        end_search = min(n, mss.break_index + 3)

        if bias == Bias.BULLISH:
1. Bullish FVG
            for i in range(start_search, end_search):
                c0, c2 = candles[i - 2], candles[i]
                if c2.low > c0.high:
                    low_val, high_val = c0.high, c2.low
                    arrays.append(
                        PDArray(
                            kind="FVG",
                            direction="BULLISH",
                            low=low_val,
                            high=high_val,
                            midpoint=(low_val + high_val) / Decimal("2"),
                            timeframe=timeframe,
                            timestamp=candles[i - 1].timestamp,
                        )
                    )

2. Bullish IFVG (prior bearish FVG closed above)
            for i in range(2, mss.break_index):
                c0, c2 = candles[i - 2], candles[i]
                if c2.high < c0.low:
                    bear_low, bear_high = c2.high, c0.low
                    if any(candles[k].close > bear_high for k in range(i + 1, n)):
                        arrays.append(
                            PDArray(
                                kind="IFVG",
                                direction="BULLISH",
                                low=bear_low,
                                high=bear_high,
                                midpoint=(bear_low + bear_high) / Decimal("2"),
                                timeframe=timeframe,
                                timestamp=candles[i - 1].timestamp,
                            )
                        )

3. Bullish OB (last down-close candle before displacement/MSS leg)
            for i in range(mss.break_index - 1, max(-1, mss.break_index - 8), -1):
                c = candles[i]
                if c.is_bearish:
                    arrays.append(
                        PDArray(
                            kind="OB",
                            direction="BULLISH",
                            low=c.low,
                            high=c.high,
                            midpoint=(c.low + c.high) / Decimal("2"),
                            timeframe=timeframe,
                            timestamp=c.timestamp,
                        )
                    )
                    break

4. Bullish Breaker (prior up-close candle before sweep low, closed above on MSS)
            for i in range(max(0, mss.break_index - 8), mss.break_index):
                c = candles[i]
                if c.is_bullish and c.low > mss.protected_extreme and candles[mss.break_index].close > c.high:
                    arrays.append(
                        PDArray(
                            kind="BREAKER",
                            direction="BULLISH",
                            low=c.low,
                            high=c.high,
                            midpoint=(c.low + c.high) / Decimal("2"),
                            timeframe=timeframe,
                            timestamp=c.timestamp,
                        )
                    )
                    break

        elif bias == Bias.BEARISH:
1. Bearish FVG
            for i in range(start_search, end_search):
                c0, c2 = candles[i - 2], candles[i]
                if c2.high < c0.low:
                    low_val, high_val = c2.high, c0.low
                    arrays.append(
                        PDArray(
                            kind="FVG",
                            direction="BEARISH",
                            low=low_val,
                            high=high_val,
                            midpoint=(low_val + high_val) / Decimal("2"),
                            timeframe=timeframe,
                            timestamp=candles[i - 1].timestamp,
                        )
                    )

2. Bearish IFVG (prior bullish FVG closed below)
            for i in range(2, mss.break_index):
                c0, c2 = candles[i - 2], candles[i]
                if c2.low > c0.high:
                    bull_low, bull_high = c0.high, c2.low
                    if any(candles[k].close < bull_low for k in range(i + 1, n)):
                        arrays.append(
                            PDArray(
                                kind="IFVG",
                                direction="BEARISH",
                                low=bull_low,
                                high=bull_high,
                                midpoint=(bull_low + bull_high) / Decimal("2"),
                                timeframe=timeframe,
                                timestamp=candles[i - 1].timestamp,
                            )
                        )

3. Bearish OB (last up-close candle before bearish MSS)
            for i in range(mss.break_index - 1, max(-1, mss.break_index - 8), -1):
                c = candles[i]
                if c.is_bullish:
                    arrays.append(
                        PDArray(
                            kind="OB",
                            direction="BEARISH",
                            low=c.low,
                            high=c.high,
                            midpoint=(c.low + c.high) / Decimal("2"),
                            timeframe=timeframe,
                            timestamp=c.timestamp,
                        )
                    )
                    break

4. Bearish Breaker
            for i in range(max(0, mss.break_index - 8), mss.break_index):
                c = candles[i]
                if c.is_bearish and c.high < mss.protected_extreme and candles[mss.break_index].close < c.low:
                    arrays.append(
                        PDArray(
                            kind="BREAKER",
                            direction="BEARISH",
                            low=c.low,
                            high=c.high,
                            midpoint=(c.low + c.high) / Decimal("2"),
                            timeframe=timeframe,
                            timestamp=c.timestamp,
                        )
                    )
                    break

        return arrays

    def check_news_clear(self, macro: MacroContext, current_time: datetime) -> Tuple[bool, Optional[str]]:
        if macro.news_blackout_active:
            return False, "USD high-impact news blackout active"
        curr_utc = _ensure_utc(current_time)
        window = timedelta(minutes=self.config.news_blackout_minutes)
        for ev in macro.events:
            if ev.currency.upper() == "USD" and ev.impact.upper() == "HIGH":
                ev_utc = _ensure_utc(ev.timestamp)
                if abs(curr_utc - ev_utc) <= window:
                    return False, f"USD high-impact news blackout: {ev.title}"
        return True, None

    @staticmethod
    def check_dxy_alignment(bias: Bias, dxy_trend: DXYTrend) -> Tuple[bool, int]:
        """
        XAUUSD inversely correlates with DXY:
· BUY XAUUSD: DXY BEARISH (+10), DXY NEUTRAL (+5), DXY BULLISH (conflict)
· SELL XAUUSD: DXY BULLISH (+10), DXY NEUTRAL (+5), DXY BEARISH (conflict)
        """
        if bias == Bias.BULLISH:
            if dxy_trend == DXYTrend.BEARISH:
                return True, 10
            if dxy_trend == DXYTrend.NEUTRAL:
                return True, 5
            return False, 0
        if bias == Bias.BEARISH:
            if dxy_trend == DXYTrend.BULLISH:
                return True, 10
            if dxy_trend == DXYTrend.NEUTRAL:
                return True, 5
            return False, 0
        return False, 0

    def _select_draw_on_liquidity(
        self,
        bias: Bias,
        entry: Decimal,
        candles_4h: Sequence[Candle],
        candles_1h: Sequence[Candle],
        candles_15m: Sequence[Candle],
    ) -> Optional[Decimal]:
        """
        Select opposing external Draw on Liquidity (BSL for BUY, SSL for SELL)
        across 4H -> 1H -> 15M.
        """
        candidates: List[Decimal] = []
        for tf_candles in (candles_4h, candles_1h, candles_15m):
            highs, lows = self.detect_swings(tf_candles)
            if bias == Bias.BULLISH:
                for sh in highs:
                    if sh.price > entry:
                        candidates.append(sh.price)
            elif bias == Bias.BEARISH:
                for sl in lows:
                    if sl.price < entry:
                        candidates.append(sl.price)

        if not candidates:
Fallback to extreme high/low of HTF candles if swing lies outside lookback edge
            if bias == Bias.BULLISH:
                ext = max(c.high for c in candles_4h)
                return ext if ext > entry else None
            if bias == Bias.BEARISH:
                ext = min(c.low for c in candles_4h)
                return ext if ext < entry else None
            return None

        return max(candidates) if bias == Bias.BULLISH else min(candidates)

    def _select_entry_price(
        self,
        pd_1m: Sequence[PDArray],
        pd_3m: Sequence[PDArray],
        fallback_close: Decimal,
    ) -> Optional[Decimal]:
        priority = ("FVG", "IFVG", "OB", "BREAKER")
        for pool in (pd_1m, pd_3m):
            for kind in priority:
                matches = [p for p in pool if p.kind == kind]
                if matches:
                    return _quantize_price(matches[-1].midpoint, self.config.pip_size)
        return None

    def _no_trade(
        self,
        timestamp: datetime,
        bias_4h: Bias,
        bias_1h: Bias,
        macro: MacroContext,
        news_clear: bool,
        reasons: List[str],
        confidence: int = 0,
        structures: Optional[Dict[str, Any]] = None,
    ) -> TradeSignal:
        return TradeSignal(
            direction=SignalDirection.NO_TRADE,
            timestamp=timestamp,
            htf_4h_bias=bias_4h,
            htf_1h_bias=bias_1h,
            entry_price=None,
            stop_loss=None,
            take_profit=None,
            pip_size=self.config.pip_size,
            risk_pips=Decimal("0"),
    
