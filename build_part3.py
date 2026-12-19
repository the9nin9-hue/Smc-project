#!/usr/bin/env python3
"""
Part 3 Project Builder:
Writes the complete Next.js 14 App Router frontend, Tailwind config, Nginx
reverse proxy, and production Docker Compose deployment files (zero placeholders).
"""

import os


PACKAGE_JSON = r'''{
  "name": "xauusd-smc-frontend",
  "version": "1.0.0",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint"
  },
  "dependencies": {
    "lightweight-charts": "^4.2.1",
    "lucide-react": "^0.468.0",
    "next": "14.2.21",
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@types/node": "^22.10.2",
    "@types/react": "^18.3.18",
    "@types/react-dom": "^18.3.5",
    "autoprefixer": "^10.4.20",
    "postcss": "^8.4.49",
    "tailwindcss": "^3.4.17",
    "typescript": "^5.7.2"
  }
}
'''


NEXT_CONFIG_JS = r'''/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'standalone',
  reactStrictMode: true,
  async rewrites() {
    const apiBase = process.env.INTERNAL_API_URL || 'http://localhost:8000';
    return [
      {
        source: '/api/:path*',
        destination: ${apiBase}/api/:path*,
      },
    ];
  },
};

module.exports = nextConfig;
'''


TSCONFIG_JSON = r'''{
  "compilerOptions": {
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": true,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "plugins": [{ "name": "next" }],
    "paths": {
      "@/": ["./src/"]
    }
  },
  "include": ["next-env.d.ts", "/*.ts", "/.tsx", ".next/types//.ts"],
  "exclude": ["node_modules"]
}
'''


TAILWIND_CONFIG_JS = r'''/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './src/pages/*/.{js,ts,jsx,tsx,mdx}',
    './src/components/*/.{js,ts,jsx,tsx,mdx}',
    './src/app/*/.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        obsidian: '#090b10',
        panel: '#111622',
        border: '#1f2937',
        gold: '#f5b700',
      },
    },
  },
  plugins: [],
};
'''


POSTCSS_CONFIG_JS = r'''module.exports = {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
};
'''


FRONTEND_DOCKERFILE = r'''FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install

FROM node:20-alpine AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ARG NEXT_PUBLIC_API_URL=""
ARG NEXT_PUBLIC_WS_URL=""
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_WS_URL=$NEXT_PUBLIC_WS_URL
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=3000
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
EXPOSE 3000
CMD ["node", "server.js"]
'''


GLOBALS_CSS = r'''@tailwind base;
@tailwind components;
@tailwind utilities;

:root {
  color-scheme: dark;
}

body {
  background-color: #090b10;
  color: #e5e7eb;
  font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
'''


LAYOUT_TSX = r'''import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'XAUUSD Institutional SMC/ICT Terminal',
  description: 'Ultra-Strict Top-Down XAUUSD Smart Money Concepts & ICT Trading Engine',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#090b10] text-gray-100 antialiased">
        {children}
      </body>
    </html>
  );
}
'''


TRADING_TS = r'''export type Timeframe = '1M' | '3M' | '15M' | '1H' | '4H';
export type Bias = 'BULLISH' | 'BEARISH' | 'RANGING';
export type SignalDirection = 'BUY' | 'SELL' | 'NO_TRADE';
export type DXYTrend = 'BULLISH' | 'BEARISH' | 'NEUTRAL';
export type UserRole = 'ADMIN' | 'PRO_TRADER' | 'FREE_USER';

export interface UserProfile {
  id: string;
  email: string;
  username: string;
  role: UserRole;
  is_active: boolean;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  role: UserRole;
  username: string;
}

export interface CandleDto {
  timestamp: string;
  open: string;
  high: string;
  low: string;
  close: string;
  volume: string;
  is_closed: boolean;
}

export interface PDArrayDto {
  kind: 'FVG' | 'IFVG' | 'OB' | 'BREAKER';
  timeframe: string;
  low: string;
  high: string;
  midpoint: string;
}

export interface SMCStructuresDto {
  '15m_sweep'?: {
    kind: string;
    swept_level: string;
    sweep_extreme: string;
  };
  inducement?: string;
  '3m_mss'?: {
    kind: string;
    broken_level: string;
    protected_extreme: string;
  };
  '1m_mss'?: {
    kind: string;
    broken_level: string;
    protected_extreme: string;
  };
  pd_arrays?: PDArrayDto[];
}

export interface TradeSignalDto {
  id?: string;
  direction: SignalDirection;
  timestamp: string;
  signal_time?: string;
  htf_4h_bias: Bias;
  htf_1h_bias: Bias;
  entry_price: string | null;
  stop_loss: string | null;
  take_profit: string | null;
  pip_size: string;
  risk_pips: string;
  expected_pips: string;
  risk_reward: string;
  confidence: number;
  dxy_trend: DXYTrend;
  news_clear: boolean;
  structures?: SMCStructuresDto;
  structures_used?: SMCStructuresDto;
  rejection_reasons: string[];
  status?: string;
}

export interface MacroEventDto {
  timestamp: string;
  currency: string;
  impact: string;
  title: string;
}

export interface MacroStatusDto {
  correlation: {
    dxy_trend: DXYTrend;
    dxy_price: string;
    us10y_yield: string;
    us10y_trend: string;
    updated_at: string;
  };
  usd_high_impact_events: MacroEventDto[];
}

export interface VisionAnalysisDto {
  media_type: string;
  frames_analyzed: number;
  detected_bias: Bias;
  bullish_candle_count: number;
  bearish_candle_count: number;
  liquidity_levels_y_norm: number[];
  displacement_zones: number;
  fvg_candidates: number;
  llm_confluence: Record<string, unknown> | null;
  summary: string;
}

export interface BacktestTradeDto {
  signal_time: string;
  direction: string;
  entry_price: string;
  stop_loss: string;
  take_profit: string;
  exit_time: string;
  exit_price: string;
  outcome: 'WIN' | 'LOSS' | 'OPEN';
  pnl: string;
  rr_achieved: string;
}

export interface BacktestReportDto {
  initial_balance: string;
  final_balance: string;
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  no_trade_count: number;
  win_rate: string;
  profit_factor: string;
  max_drawdown_pct: string;
  sharpe_ratio: string;
  trades: BacktestTradeDto[];
  equity_curve: { timestamp: string; balance: string }[];
}

export interface BacktestRunSummaryDto {
  id: string;
  name: string;
  start_time: string;
  end_time: string;
  pip_size: string;
  initial_balance: string;
  final_balance: string;
  total_trades: number;
  win_rate: string;
  profit_factor: string;
  max_drawdown_pct: string;
  sharpe_ratio: string;
  created_at: string;
}
'''


API_TS = r'''import {
  AuthResponse,
  BacktestReportDto,
  BacktestRunSummaryDto,
  CandleDto,
  MacroStatusDto,
  Timeframe,
  TradeSignalDto,
  UserProfile,
  VisionAnalysisDto,
} from '@/types/trading';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || '';
const TOKEN_KEY = 'smc_access_token';

export function getToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  if (typeof window !== 'undefined') {
    localStorage.setItem(TOKEN_KEY, token);
  }
}

export function clearToken(): void {
  if (typeof window !== 'undefined') {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(init.headers || {});
  if (token) {
    headers.set('Authorization', Bearer ${token});
  }
  if (!(init.body instanceof FormData) && !(init.body instanceof URLSearchParams) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(${API_BASE}${path}, {
    ...init,
    headers,
  });

  if (res.status === 401) {
    clearToken();
  }

  if (!res.ok) {
    let message = Request failed (${res.status});
    try {
      const err = await res.json();
      if (err?.detail) {
        message = typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // keep default message
    }
    throw new Error(message);
  }

  return res.json() as Promise<T>;
}

export async function loginUser(username: string, password: string): Promise<AuthResponse> {
  const form = new URLSearchParams();
  form.append('username', username);
  form.append('password', password);
  const data = await apiFetch<AuthResponse>('/api/v1/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form,
  });
  setToken(data.access_token);
  return data;
}

export async function registerUser(email: string, username: string, password: string): Promise<AuthResponse> {
  const data = await apiFetch<AuthResponse>('/api/v1/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, username, password }),
  });
  setToken(data.access_token);
  return data;
}

export async function fetchProfile(): Promise<UserProfile> {
  return apiFetch<UserProfile>('/api/v1/auth/me');
}

export async function fetchCandles(timeframe: Timeframe, limit = 250): Promise<{ candles: CandleDto[] }> {
  return apiFetch<{ candles: CandleDto[] }>(/api/v1/market/candles?timeframe=${timeframe}&limit=${limit});
}

export async function syncMarketData(outputsize = 300): Promise<Record<string, unknown>> {
  return apiFetch<Record<string, unknown>>(/api/v1/market/sync?outputsize=${outputsize}, {
    method: 'POST',
  });
}

export async function fetchMacroStatus(): Promise<MacroStatusDto> {
  return apiFetch<MacroStatusDto>('/api/v1/market/macro');
}

export async function evaluateSignal(pipSize?: '0.10' | '0.01'): Promise<TradeSignalDto> {
  return apiFetch<TradeSignalDto>('/api/v1/signals/evaluate', {
    method: 'POST',
    body: JSON.stringify(pipSize ? { pip_size: pipSize } : {}),
  });
}

export async function fetchSignalHistory(limit = 30): Promise<TradeSignalDto[]> {
  return apiFetch<TradeSignalDto[]>(/api/v1/signals/history?limit=${limit});
}

export async function runBacktest(payload: {
  name: string;
  pip_size: string;
  initial_balance: string;
  risk_per_trade_pct: string;
  candle_limit: number;
}): Promise<BacktestReportDto> {
  return apiFetch<BacktestReportDto>('/api/v1/backtest/run', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function fetchBacktestRuns(): Promise<BacktestRunSummaryDto[]> {
  return apiFetch<BacktestRunSummaryDto[]>('/api/v1/backtest/runs');
}

export async function analyzeChartMedia(file: File): Promise<VisionAnalysisDto> {
  const form = new FormData();
  form.append('file', file);
  return apiFetch<VisionAnalysisDto>('/api/v1/vision/analyze', {
    method: 'POST',
    body: form,
  });
}

export async function updateAdminPipSize(pipSize: '0.10' | '0.01'): Promise<{ pip_size: string }> {
  return apiFetch<{ pip_size: string }>('/api/v1/admin/config/pip-size', {
    method: 'POST',
    body: JSON.stringify({ pip_size: pipSize }),
  });
}
'''


USE_TRADING_SOCKET_TS = r'''import { useEffect, useRef, useState } from 'react';
import { CandleDto, Timeframe, TradeSignalDto } from '@/types/trading';

export interface LiveTick {
  symbol: string;
  price: string;
  timestamp: string;
}

export interface ClosedBarEvent {
  timeframe: Timeframe;
  candle: CandleDto;
}

export function useTradingSocket(enabled: boolean) {
  const [connected, setConnected] = useState(false);
  const [latestTick, setLatestTick] = useState<LiveTick | null>(null);
  const [latestClosedBar, setLatestClosedBar] = useState<ClosedBarEvent | null>(null);
  const [latestSignal, setLatestSignal] = useState<TradeSignalDto | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!enabled || typeof window === 'undefined') return;

    let stopped = false;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let pingTimer: ReturnType<typeof setInterval> | null = null;

    const resolveWsUrl = (): string => {
      if (process.env.NEXT_PUBLIC_WS_URL) {
        return process.env.NEXT_PUBLIC_WS_URL;
      }
      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      return ${proto}//${window.location.host}/ws/live;
    };

    const connect = () => {
      if (stopped) return;
      const ws = new WebSocket(resolveWsUrl());
      wsRef.current = ws;

      ws.onopen = () => {
        setConnected(true);
        pingTimer = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send('ping');
          }
        }, 25000);
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === 'tick') {
            setLatestTick({
              symbol: msg.symbol || 'XAUUSD',
              price: String(msg.price),
              timestamp: String(msg.timestamp),
            });
          } else if (msg.type === 'candle_closed' && msg.candle) {
            setLatestClosedBar({
              timeframe: msg.timeframe as Timeframe,
              candle: msg.candle as CandleDto,
            });
          } else if (msg.type === 'signal' && msg.data) {
            setLatestSignal(msg.data as TradeSignalDto);
          }
        } catch {
          // ignore non-json frames
        }
      };

      ws.onclose = () => {
        setConnected(false);
        if (pingTimer) clearInterval(pingTimer);
        if (!stopped) {
          reconnectTimer = setTimeout(connect, 3000);
        }
      };

      ws.onerror = () => {
        ws.close();
      };
    };

    connect();

    return () => {
      stopped = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (pingTimer) clearInterval(pingTimer);
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [enabled]);

  return {
    connected,
    latestTick,
    latestClosedBar,
    latestSignal,
  };
}
'''


LOGIN_PAGE_TSX = r''''use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ShieldCheck, Lock, User } from 'lucide-react';
import { loginUser } from '@/lib/api';

export default function LoginPage() {
  const router = useRouter();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await loginUser(username.trim(), password);
      router.push('/');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#090b10] px-4">
      <div className="w-full max-w-md rounded-xl border border-gray-800 bg-[#111622] p-8 shadow-2xl">
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-400">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">XAUUSD SMC Terminal</h1>
            <p className="text-xs text-gray-400">Institutional Top-Down Decision Engine</p>
          </div>
        </div>

        {error && (
          <div className="mb-4 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1.5">Username or Email</label>
            <div className="relative">
              <User className="w-4 h-4 text-gray-500 absolute left-3 top-3" />
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="trader_desk"
                className="w-full rounded-lg border border-gray-700 bg-[#090b10] pl-9 pr-3 py-2.5 text-sm text-white focus:border-amber-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1.5">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-gray-500 absolute left-3 top-3" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-lg border border-gray-700 bg-[#090b10] pl-9 pr-3 py-2.5 text-sm text-white focus:border-amber-500 focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-amber-500 hover:bg-amber-400 disabled:opacity-50 py-2.5 text-sm font-semibold text-black transition"

            {loading ? 'Authenticating...' : 'Sign In to Desk'}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-gray-400">
          Need desk access?{' '}
          <Link href="/register" className="text-amber-400 hover:underline font-medium">
            Register Account
          </Link>
        </p>
      </div>
    </div>
  );
}
'''


REGISTER_PAGE_TSX = r''''use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ShieldPlus, Mail, User, Lock } from 'lucide-react';
import { registerUser } from '@/lib/api';

export default function RegisterPage() {
  const router = useRouter();
  const [email, setEmail] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await registerUser(email.trim(), username.trim(), password);
      router.push('/');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#090b10] px-4">
      <div className="w-full max-w-md rounded-xl border border-gray-800 bg-[#111622] p-8 shadow-2xl">
        <div className="flex items-center gap-3 mb-6">
          <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-400">
            <ShieldPlus className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">Create Desk Account</h1>
            <p className="text-xs text-gray-400">First registered user receives ADMIN role</p>
          </div>
        </div>

        {error && (
          <div className="mb-4 rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1.5">Email</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-gray-500 absolute left-3 top-3" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="desk@institution.com"
                className="w-full rounded-lg border border-gray-700 bg-[#090b10] pl-9 pr-3 py-2.5 text-sm text-white focus:border-amber-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1.5">Username</label>
            <div className="relative">
              <User className="w-4 h-4 text-gray-500 absolute left-3 top-3" />
              <input
                type="text"
                required
                minLength={3}
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="gold_quant"
                className="w-full rounded-lg border border-gray-700 bg-[#090b10] pl-9 pr-3 py-2.5 text-sm text-white focus:border-amber-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-gray-400 mb-1.5">Password (min 8 chars)</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-gray-500 absolute left-3 top-3" />
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-lg border border-gray-700 bg-[#090b10] pl-9 pr-3 py-2.5 text-sm text-white focus:border-amber-500 focus:outline-none"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-amber-500 hover:bg-amber-400 disabled:opacity-50 py-2.5 text-sm font-semibold text-black transition"

            {loading ? 'Provisioning Account...' : 'Create Account'}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-gray-400">
          Already provisioned?{' '}
          <Link href="/login" className="text-amber-400 hover:underline font-medium">
            Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}
'''


XAUUSD_CHART_TSX = r''''use client';

import React, { useEffect, useRef, useState } from 'react';
import {
  CandlestickData,
  ColorType,
  CrosshairMode,
  IChartApi,
  IPriceLine,
  ISeriesApi,
  LineStyle,
  UTCTimestamp,
  createChart,
} from 'lightweight-charts';
import { Layers } from 'lucide-react';
import { CandleDto, Timeframe, TradeSignalDto } from '@/types/trading';

interface XauusdSmcChartProps {
  candles: CandleDto[];
  timeframe: Timeframe;
  onTimeframeChange: (tf: Timeframe) => void;
  signal: TradeSignalDto | null;
  livePrice?: string | null;
}

const TIMEFRAMES: Timeframe[] = ['1M', '3M', '15M', '1H', '4H'];

export default function XauusdSmcChart({
  candles,
  timeframe,
  onTimeframeChange,
  signal,
  livePrice,
}: XauusdSmcChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const priceLinesRef = useRef<IPriceLine[]>([]);

  const [showTradeLevels, setShowTradeLevels] = useState(true);
  const [showPdZones, setShowPdZones] = useState(true);
  const [showLiquidity, setShowLiquidity] = useState(true);

  useEffect(() => {
    if (!containerRef.current) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: '#0d111a' },
        textColor: '#9ca3af',
      },
      grid: {
        vertLines: { color: '#1a2232' },
        horzLines: { color: '#1a2232' },
      },
      crosshair: {
        mode: CrosshairMode.Normal,
      },
      rightPriceScale: {
        borderColor: '#1f2937',
      },
      timeScale: {
        borderColor: '#1f2937',
        timeVisible: true,
        secondsVisible: false,
      },
      width: containerRef.current.clientWidth,
      height: 520,
    });

    const candleSeries = chart.addCandlestickSeries({
      upColor: '#10b981',
      downColor: '#ef4444',
      borderVisible: false,
      wickUpColor: '#10b981',
      wickDownColor: '#ef4444',
    });

    chartRef.current = chart;
    seriesRef.current = candleSeries;

    const handleResize = () => {
      if (containerRef.current && chartRef.current) {
        chartRef.current.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
      priceLinesRef.current = [];
    };
  }, []);

  // Update candlestick data
  useEffect(() => {
    if (!seriesRef.current) return;
    const formatted: CandlestickData<UTCTimestamp>[] = candles.map((c) => ({
      time: Math.floor(new Date(c.timestamp).getTime() / 1000) as UTCTimestamp,
      open: parseFloat(c.open),
      high: parseFloat(c.high),
      low: parseFloat(c.low),
      close: parseFloat(c.close),
    }));
    seriesRef.current.setData(formatted);
    if (formatted.length > 0) {
      chartRef.current?.timeScale().fitContent();
    }
  }, [candles]);

  // Overlay Entry/SL/TP, PD Arrays, and Liquidity Sweep levels
  useEffect(() => {
    const series = seriesRef.current;
    if (!series) return;

    for (const line of priceLinesRef.current) {
      series.removePriceLine(line);
    }
    priceLinesRef.current = [];

    if (!signal) return;
    const structures = signal.structures || signal.structures_used || {};

    if (showTradeLevels && signal.direction !== 'NO_TRADE') {
      if (signal.entry_price) {
        priceLinesRef.current.push(
          series.createPriceLine({
            price: parseFloat(signal.entry_price),
            color: '#f5b700',
            lineWidth: 2,
            lineStyle: LineStyle.Solid,
            axisLabelVisible: true,
            title: ${signal.direction} ENTRY,
          })
        );
      }
      if (signal.stop_loss) {
        priceLinesRef.current.push(
          series.createPriceLine({
            price: parseFloat(signal.stop_loss),
            color: '#ef4444',
            lineWidth: 2,
            lineStyle: LineStyle.Dashed,
            axisLabelVisible: true,
            title: 'STRUCTURAL SL',
          })
        );
      }
      if (signal.take_profit) {
        priceLinesRef.current.push(
          series.createPriceLine({
            price: parseFloat(signal.take_profit),
            color: '#10b981',
            lineWidth: 2,
            lineStyle: LineStyle.Dashed,
            axisLabelVisible: true,
            title: 'HTF DOL TP',
          })
        );
      }
    }

    if (showLiquidity && structures['15m_sweep']) {
      const sweep = structures['15m_sweep'];
      priceLinesRef.current.push(
        series.createPriceLine({
          price: parseFloat(sweep.swept_level),
          color: '#38bdf8',
          lineWidth: 1,
          lineStyle: LineStyle.Dotted,
          axisLabelVisible: true,
          title: 15M ${sweep.kind},
        })
      );
    }

    if (showLiquidity && structures.inducement) {
      priceLinesRef.current.push(
        series.createPriceLine({
          price: parseFloat(structures.inducement),
          color: '#a855f7',
          lineWidth: 1,
          lineStyle: LineStyle.Dotted,
          axisLabelVisible: true,
          title: 'IDM',
        })
      );
    }

    if (showPdZones && Array.isArray(structures.pd_arrays)) {
      structures.pd_arrays.slice(0, 4).forEach((pd) => {
        priceLinesRef.current.push(
          series.createPriceLine({
            price: parseFloat(pd.high),
            color: '#6366f1',
            lineWidth: 1,
            lineStyle: LineStyle.LargeDashed,
            axisLabelVisible: false,
            title: ${pd.timeframe} ${pd.kind} H,
          })
        );
        priceLinesRef.current.push(
          series.createPriceLine({
            price: parseFloat(pd.low),
            color: '#6366f1',
            lineWidth: 1,
            lineStyle: LineStyle.LargeDashed,
            axisLabelVisible: false,
            title: ${pd.timeframe} ${pd.kind} L,
          })
        );
      });
    }
  }, [signal, showTradeLevels, showPdZones, showLiquidity]);

  return (
    <d
