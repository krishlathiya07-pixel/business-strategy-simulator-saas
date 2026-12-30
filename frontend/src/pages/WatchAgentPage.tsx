import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  Play, Pause, StepForward, RotateCcw, Eye, Brain, Zap,
  Globe, Award, ArrowRight, Bot, LayoutDashboard, Gauge, Trophy, GitCompare
} from 'lucide-react';
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip
} from 'recharts';
import { agentApi } from '../services/api';
import { formatActionName, formatCurrency, formatSignedCurrency } from '../utils/format';

interface RewardBreakdown {
  profit_points: number;
  share_points?: number;
  csat_points?: number;
  orders_points?: number;
  rating_points?: number;
  total: number;
}

interface AgentStepTrace {
  quarter: number;
  observation: any;
  action: { action: string; amount: number };
  reason: string;
  reward: number;
  reward_breakdown?: RewardBreakdown;
  new_state: any;
  done: boolean;
  profitDelta: number;
  shareDeltaPct: number;
}

interface CompareResult {
  task: string;
  seed: number;
  difficulty: string;
  rule_agent: { final_profit: number; final_share: number; final_rank: number; quarters: number; total_reward: number };
  random_agent: { final_profit: number; final_share: number; final_rank: number; quarters: number; total_reward: number };
  winner: 'rule_agent' | 'random_agent' | 'tie';
}

const TASK_OPTIONS = [
  { id: 'survive', label: 'Survival (4Q)' },
  { id: 'grow_market_share', label: 'Grow Share (8Q)' },
  { id: 'scale_profitably', label: 'Scale Profitably (12Q)' },
  { id: 'goldiq_ceo', label: 'GoldiQ CEO (Sample)' },
];

const SPEED_OPTIONS = [
  { label: '0.5x', ms: 2200 },
  { label: '1x', ms: 1200 },
  { label: '2x', ms: 550 },
];

export const WatchAgentPage: React.FC = () => {
  const [task, setTask] = useState<string>('grow_market_share');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [currentState, setCurrentState] = useState<any>(null);
  const [latestTrace, setLatestTrace] = useState<AgentStepTrace | null>(null);
  const [timeline, setTimeline] = useState<AgentStepTrace[]>([]);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [isStepping, setIsStepping] = useState<boolean>(false);
  const [speedMs, setSpeedMs] = useState<number>(1200);
  const [activeNode, setActiveNode] = useState<number>(0);
  const [compareData, setCompareData] = useState<CompareResult | null>(null);
  const [isComparing, setIsComparing] = useState<boolean>(false);

  const sessionRef = useRef<string | null>(null);
  const steppingRef = useRef<boolean>(false);
  const doneRef = useRef<boolean>(false);
  const animTimersRef = useRef<number[]>([]);
  sessionRef.current = sessionId;
  doneRef.current = Boolean(currentState?.done);

  const clearAnimTimers = useCallback(() => {
    animTimersRef.current.forEach((id) => window.clearTimeout(id));
    animTimersRef.current = [];
  }, []);

  useEffect(() => clearAnimTimers, [clearAnimTimers]);

  const initReset = useCallback(async (selectedTask: string) => {
    clearAnimTimers();
    setIsPlaying(false);
    setActiveNode(0);
    setLatestTrace(null);
    setTimeline([]);
    setCompareData(null);
    try {
      const res = await agentApi.reset(selectedTask, 'medium', 42);
      setSessionId(res.data.session_id);
      sessionRef.current = res.data.session_id;
      setCurrentState(res.data.state);
    } catch (err) {
      console.error('Failed to reset agent session:', err);
    }
  }, [clearAnimTimers]);

  useEffect(() => {
    initReset(task);
  }, [task, initReset]);

  const handleStep = useCallback(async () => {
    if (steppingRef.current || doneRef.current) return;
    steppingRef.current = true;
    setIsStepping(true);
    clearAnimTimers();
    setActiveNode(1);
    try {
      const res = await agentApi.step(sessionRef.current, task, 'medium', 42);
      const data = res.data;
      setSessionId(data.session_id);
      sessionRef.current = data.session_id;

      const prevProfit = Number(data.observation?.profit ?? 0);
      const nextProfit = Number(data.new_state?.profit ?? 0);
      const prevShare = Number(data.observation?.market_share ?? 0) * 100;
      const nextShare = Number(data.new_state?.market_share ?? 0) * 100;

      const trace: AgentStepTrace = {
        quarter: data.new_state.quarter,
        observation: data.observation,
        action: data.action,
        reason: data.reason,
        reward: data.reward,
        reward_breakdown: data.reward_breakdown,
        new_state: data.new_state,
        done: data.done,
        profitDelta: nextProfit - prevProfit,
        shareDeltaPct: nextShare - prevShare,
      };

      setActiveNode(2);
      animTimersRef.current = [
        window.setTimeout(() => setActiveNode(3), 140),
        window.setTimeout(() => setActiveNode(4), 280),
        window.setTimeout(() => setActiveNode(5), 420),
      ];

      setLatestTrace(trace);
      setCurrentState(data.new_state);
      setTimeline((prev) => [...prev, trace]);
      if (data.done) {
        setIsPlaying(false);
      }
    } catch (err) {
      console.error('Agent step failed:', err);
      setIsPlaying(false);
    } finally {
      steppingRef.current = false;
      setIsStepping(false);
    }
  }, [task, clearAnimTimers]);

  useEffect(() => {
    if (!isPlaying) return;
    if (currentState?.done) {
      setIsPlaying(false);
      return;
    }
    const timer = window.setInterval(() => {
      handleStep();
    }, speedMs);
    return () => window.clearInterval(timer);
  }, [isPlaying, speedMs, currentState?.done, handleStep]);

  const handleCompare = useCallback(async () => {
    if (isComparing) return;
    setIsComparing(true);
    try {
      const res = await agentApi.compare(task, 'medium', 42);
      setCompareData(res.data);
    } catch (err) {
      console.error('Compare failed:', err);
    } finally {
      setIsComparing(false);
    }
  }, [isComparing, task]);

  const summary = useMemo(() => {
    if (!timeline.length) return null;
    const totalReward = timeline.reduce((acc, t) => acc + t.reward, 0);
    const best = timeline.reduce((top, t) => (t.reward > top.reward ? t : top), timeline[0]);
    return { totalReward, best };
  }, [timeline]);

  const chartData = useMemo(() => [
    { name: 'Q0', profit: 15000 },
    ...timeline.map((t) => ({
      name: `Q${t.quarter}`,
      profit: Math.round(t.new_state.profit),
    })),
  ], [timeline]);

  const obs = latestTrace?.observation || currentState;
  const newState = latestTrace?.new_state || currentState;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans antialiased overflow-x-hidden">
      {/* Header */}
      <header className="bg-slate-900/90 border-b border-slate-800 px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-3 sticky top-0 z-50 backdrop-blur">
        <div className="flex items-center gap-3">
          <div className="bg-indigo-600 text-white p-2 rounded-xl shadow-lg shadow-indigo-900/40">
            <Bot size={20} />
          </div>
          <div>
            <h1 className="text-base sm:text-lg font-extrabold tracking-tight text-white">
              Watch AI Agent <span className="text-indigo-400">Live Workflow</span>
            </h1>
            <p className="text-[11px] font-semibold text-slate-400">
              Rule-based strategist • No API key required
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          {currentState ? (
            <div className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-1.5 text-xs font-bold">
              Q{currentState.quarter} / {currentState.max_quarters}
              {currentState.done ? <span className="ml-2 text-emerald-400">• Done</span> : null}
            </div>
          ) : null}
          <Link
            to="/"
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-bold text-slate-200 transition-all"
          >
            <LayoutDashboard size={14} /> Play as Guest
          </Link>
        </div>
      </header>

      <main className="max-w-[1500px] mx-auto p-4 sm:p-6 space-y-5">
        {/* Controls Bar */}
        <section className="bg-slate-900 border border-slate-800 rounded-2xl p-3.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            {TASK_OPTIONS.map((t) => (
              <button
                key={t.id}
                onClick={() => setTask(t.id)}
                className={`px-3.5 py-2 rounded-xl text-xs font-bold border transition-all ${
                  task === t.id
                    ? 'bg-indigo-600 border-indigo-500 text-white shadow-lg shadow-indigo-900/30'
                    : 'bg-slate-800/70 border-slate-700 text-slate-300 hover:border-slate-500'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setIsPlaying((p) => !p)}
              disabled={currentState?.done}
              className={`flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-black uppercase tracking-wider transition-all disabled:opacity-40 ${
                isPlaying
                  ? 'bg-amber-500 text-slate-950 hover:bg-amber-400'
                  : 'bg-emerald-600 text-white hover:bg-emerald-500'
              }`}
            >
              {isPlaying ? <><Pause size={14} /> Pause</> : <><Play size={14} /> Play</>}
            </button>

            <button
              onClick={handleStep}
              disabled={isPlaying || isStepping || currentState?.done}
              className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-black uppercase tracking-wider transition-all disabled:opacity-40"
            >
              <StepForward size={14} /> Step
            </button>

            <div className="flex items-center gap-1 bg-slate-800 border border-slate-700 rounded-xl p-1">
              <Gauge size={13} className="text-slate-400 mx-1.5" />
              {SPEED_OPTIONS.map((s) => (
                <button
                  key={s.label}
                  onClick={() => setSpeedMs(s.ms)}
                  className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all ${
                    speedMs === s.ms ? 'bg-indigo-600 text-white' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {s.label}
                </button>
              ))}
            </div>

            <button
              onClick={() => initReset(task)}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-bold text-slate-200 transition-all"
            >
              <RotateCcw size={14} /> Reset
            </button>

            <button
              onClick={handleCompare}
              disabled={isComparing}
              className="flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold transition-all disabled:opacity-50"
            >
              <GitCompare size={14} /> {isComparing ? 'Comparing...' : 'Compare vs Random'}
            </button>
          </div>
        </section>

        {task === 'goldiq_ceo' ? (
          <section className="bg-amber-950/40 border border-amber-500/40 rounded-2xl px-4 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-bold text-amber-200">
              Planning simulator - sample data • LR-0051 Hidden Halo Ring (10K / 14K / 18K made to order in India)
            </span>
            <span className="text-[11px] text-amber-300/90 font-semibold">
              Margin floor: 25% • Gold &gt;5% move triggers price review
            </span>
          </section>
        ) : null}

        {/* Live 5-Node Workflow Pipeline */}
        <section className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-3 items-stretch">
          <WorkflowNode
            step={1}
            isCurrent={activeNode === 1}
            isReached={activeNode >= 1}
            title="Observation"
            subtitle="What the agent saw"
            icon={<Eye size={17} />}
            accent="blue"
          >
            {obs ? (
              obs.goldiq_metrics ? (
                <div className="space-y-1.5 text-xs">
                  <MetricRow label="Quarter" value={`Q${obs.quarter}`} />
                  <MetricRow label="Gold / Price" value={`${formatCurrency(obs.goldiq_metrics.gold_rate_per_g)}/g · ${formatCurrency(obs.goldiq_metrics.selling_price, 0)}`} />
                  <MetricRow label="Margin" value={`${Number(obs.goldiq_metrics.margin_pct).toFixed(1)}%`} />
                  <MetricRow label="Orders / Conv" value={`${obs.goldiq_metrics.orders_per_month}/mo · ${Number(obs.goldiq_metrics.conversion_pct).toFixed(2)}%`} />
                  <MetricRow label="Rating / Ret" value={`${Number(obs.goldiq_metrics.reviews_rating).toFixed(2)}★ · ${Number(obs.goldiq_metrics.return_pct).toFixed(1)}%`} />
                </div>
              ) : (
                <div className="space-y-1.5 text-xs">
                  <MetricRow label="Quarter" value={`Q${obs.quarter}`} />
                  <MetricRow label="Revenue" value={formatCurrency(obs.revenue)} />
                  <MetricRow label="Profit" value={formatCurrency(obs.profit)} />
                  <MetricRow label="Share" value={`${(Number(obs.market_share) * 100).toFixed(1)}%`} />
                  <MetricRow
                    label="CSAT / Quality"
                    value={`${(Number(obs.customer_satisfaction) * 100).toFixed(0)}% / ${(Number(obs.product_quality) * 100).toFixed(0)}%`}
                  />
                </div>
              )
            ) : (
              <p className="text-xs text-slate-500">Initializing...</p>
            )}
          </WorkflowNode>

          <WorkflowNode
            step={2}
            isCurrent={activeNode === 2}
            isReached={activeNode >= 2}
            title="Agent Decision"
            subtitle="Why it chose it"
            icon={<Brain size={17} />}
            accent="indigo"
          >
            {latestTrace ? (
              <p className="text-xs text-indigo-100 leading-relaxed font-medium">
                {latestTrace.reason}
              </p>
            ) : (
              <p className="text-xs text-slate-500">Press Play or Step to inspect the agent&apos;s reasoning.</p>
            )}
          </WorkflowNode>

          <WorkflowNode
            step={3}
            isCurrent={activeNode === 3}
            isReached={activeNode >= 3}
            title="Action"
            subtitle="Strategic move"
            icon={<Zap size={17} />}
            accent="amber"
          >
            {latestTrace ? (
              <div className="space-y-2">
                <div className="inline-block px-3 py-1.5 rounded-lg bg-amber-500/20 border border-amber-500/40 text-amber-300 text-xs font-black">
                  {formatActionName(latestTrace.action.action)}
                </div>
                <div className="text-xs text-slate-300 font-bold">
                  Budget: <span className="text-white">{formatCurrency(latestTrace.action.amount)}</span>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Waiting for action...</p>
            )}
          </WorkflowNode>

          <WorkflowNode
            step={4}
            isCurrent={activeNode === 4}
            isReached={activeNode >= 4}
            title="Environment Reacts"
            subtitle="Market & competitors"
            icon={<Globe size={17} />}
            accent="cyan"
          >
            {latestTrace ? (
              <div className="space-y-2 text-xs">
                <p className="text-cyan-100 leading-snug">{newState.news}</p>
                <div className="pt-1 border-t border-slate-800 space-y-1">
                  {(newState.competitors || []).map((c: any) => {
                    const last = c.history?.[c.history.length - 1];
                    return (
                      <div key={c.name} className="flex justify-between gap-2 text-[11px] text-slate-400">
                        <span>{c.emoji} {c.name} ({(c.market_share * 100).toFixed(1)}%)</span>
                        <span className="text-slate-300 font-semibold text-right">
                          {last ? formatActionName(last.action) : '—'}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Competitors standing by...</p>
            )}
          </WorkflowNode>

          <WorkflowNode
            step={5}
            isCurrent={activeNode === 5}
            isReached={activeNode >= 5}
            title="Reward / Grader"
            subtitle="New state & delta"
            icon={<Award size={17} />}
            accent="emerald"
          >
            {latestTrace ? (
              <div className="space-y-2 text-xs">
                <div className="text-lg font-black text-emerald-400">
                  +{latestTrace.reward.toFixed(3)} <span className="text-[10px] text-slate-400 uppercase">reward</span>
                </div>
                <MetricRow label="New Profit" value={formatCurrency(newState.profit)} />
                <MetricRow label="New Share" value={`${(Number(newState.market_share) * 100).toFixed(1)}%`} />
                {latestTrace.reward_breakdown ? (
                  <div className="bg-slate-950/70 border border-slate-800 rounded-lg p-2 space-y-1 text-[10px]">
                    <div className="flex justify-between text-slate-400">
                      <span>Profit pts</span>
                      <span className="font-bold text-slate-200">{latestTrace.reward_breakdown.profit_points.toFixed(3)}</span>
                    </div>
                    {latestTrace.reward_breakdown.orders_points !== undefined && latestTrace.reward_breakdown.orders_points !== null ? (
                      <>
                        <div className="flex justify-between text-slate-400">
                          <span>Orders pts</span>
                          <span className="font-bold text-slate-200">{latestTrace.reward_breakdown.orders_points.toFixed(3)}</span>
                        </div>
                        <div className="flex justify-between text-slate-400">
                          <span>Rating pts</span>
                          <span className="font-bold text-slate-200">{(latestTrace.reward_breakdown.rating_points ?? 0).toFixed(3)}</span>
                        </div>
                      </>
                    ) : (
                      <>
                        <div className="flex justify-between text-slate-400">
                          <span>Share pts</span>
                          <span className="font-bold text-slate-200">{(latestTrace.reward_breakdown.share_points ?? 0).toFixed(3)}</span>
                        </div>
                        <div className="flex justify-between text-slate-400">
                          <span>CSAT pts</span>
                          <span className="font-bold text-slate-200">{(latestTrace.reward_breakdown.csat_points ?? 0).toFixed(3)}</span>
                        </div>
                      </>
                    )}
                    <div className="flex justify-between border-t border-slate-800 pt-1 text-emerald-400 font-black">
                      <span>Total</span>
                      <span>{latestTrace.reward_breakdown.total.toFixed(3)}</span>
                    </div>
                  </div>
                ) : null}
                <div className="flex flex-wrap gap-1.5 pt-0.5">
                  <DeltaBadge
                    value={formatSignedCurrency(latestTrace.profitDelta)}
                    positive={latestTrace.profitDelta >= 0}
                  />
                  <DeltaBadge
                    value={`${latestTrace.shareDeltaPct >= 0 ? '+' : ''}${latestTrace.shareDeltaPct.toFixed(1)}% share`}
                    positive={latestTrace.shareDeltaPct >= 0}
                  />
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Reward computed after each quarter.</p>
            )}
          </WorkflowNode>
        </section>

        {/* Compare Mode Card */}
        {compareData ? (
          <section className="bg-slate-900 border border-purple-500/40 rounded-2xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-black text-white">Rule-Based Agent vs Random Agent (Seed {compareData.seed})</h2>
                <p className="text-xs text-slate-400">Full {compareData.rule_agent.quarters}-quarter episode on identical initial conditions</p>
              </div>
              <span className="px-3 py-1 rounded-full text-xs font-black bg-purple-500/20 text-purple-300 border border-purple-500/30">
                Winner: {compareData.winner === 'rule_agent' ? 'Rule-Based Agent' : compareData.winner === 'random_agent' ? 'Random Agent' : 'Tie'}
              </span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <CompareCard title="Rule-Based Agent" metrics={compareData.rule_agent} isWinner={compareData.winner === 'rule_agent'} />
              <CompareCard title="Random Agent" metrics={compareData.random_agent} isWinner={compareData.winner === 'random_agent'} />
            </div>
          </section>
        ) : null}

        {/* Episode Summary Card */}
        {currentState?.done && summary ? (
          <section className="bg-gradient-to-r from-emerald-950/80 to-slate-900 border border-emerald-500/40 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-emerald-500/20 text-emerald-400">
                <Trophy size={22} />
              </div>
              <div>
                <h2 className="text-sm font-black text-white">Episode Complete ({currentState.quarter} Quarters)</h2>
                <p className="text-xs text-emerald-200/90">
                  Final Profit: <span className="font-bold text-white">{formatCurrency(currentState.profit)}</span> •
                  Final Share: <span className="font-bold text-white">{(Number(currentState.market_share) * 100).toFixed(1)}%</span> •
                  Rank: <span className="font-bold text-white">#{currentState.market_rank}</span>
                </p>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-4 text-xs">
              <div className="bg-slate-950/70 border border-slate-800 rounded-xl px-3.5 py-2">
                <div className="text-[10px] text-slate-400 uppercase font-bold">Total Reward</div>
                <div className="text-sm font-black text-emerald-400">{summary.totalReward.toFixed(3)}</div>
              </div>
              <div className="bg-slate-950/70 border border-slate-800 rounded-xl px-3.5 py-2">
                <div className="text-[10px] text-slate-400 uppercase font-bold">Best Quarter</div>
                <div className="text-sm font-black text-indigo-300">
                  Q{summary.best.quarter} (+{summary.best.reward.toFixed(3)})
                </div>
              </div>
              <button
                onClick={() => initReset(task)}
                className="px-4 py-2.5 rounded-xl bg-emerald-500 text-slate-950 text-xs font-black hover:bg-emerald-400 transition-all"
              >
                Run Again
              </button>
            </div>
          </section>
        ) : null}

        {/* Chart + Quarter-by-Quarter Log */}
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-2xl p-5">
            <h3 className="text-xs font-black uppercase tracking-widest text-slate-400 mb-4">
              Profit Trajectory
            </h3>
            <div className="h-[240px]">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
                  <XAxis dataKey="name" stroke="#64748b" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#64748b" tick={{ fontSize: 11 }} />
                  <Tooltip
                    formatter={(v: any) => formatCurrency(v)}
                    contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '12px' }}
                  />
                  <Line type="monotone" dataKey="profit" stroke="#10b981" strokeWidth={3} dot={{ r: 3 }} name="Profit" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-2xl p-5">
            <h3 className="text-xs font-black uppercase tracking-widest text-slate-400 mb-4">
              Quarter-by-Quarter Decision Trace
            </h3>
            {timeline.length === 0 ? (
              <div className="text-sm text-slate-500 py-10 text-center">
                No quarters executed yet. Click <span className="text-emerald-400 font-bold">Play</span> or <span className="text-blue-400 font-bold">Step</span> to watch the agent think.
              </div>
            ) : (
              <div className="space-y-2.5 max-h-[280px] overflow-y-auto pr-1">
                {[...timeline].reverse().map((t) => (
                  <div
                    key={t.quarter}
                    className="bg-slate-950/70 border border-slate-800 rounded-xl p-3 flex flex-col gap-1.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="px-2 py-0.5 rounded bg-indigo-600/20 text-indigo-300 text-xs font-black">
                          Q{t.quarter}
                        </span>
                        <span className="text-xs font-black text-amber-300">
                          {formatActionName(t.action.action)} ({formatCurrency(t.action.amount, 0)})
                        </span>
                      </div>
                      <div className="flex flex-wrap items-center gap-2 text-xs font-bold">
                        <span className="text-emerald-400">+{t.reward.toFixed(3)}</span>
                        <DeltaBadge
                          value={formatSignedCurrency(t.profitDelta, 0)}
                          positive={t.profitDelta >= 0}
                        />
                        <DeltaBadge
                          value={`${t.shareDeltaPct >= 0 ? '+' : ''}${t.shareDeltaPct.toFixed(1)}%`}
                          positive={t.shareDeltaPct >= 0}
                        />
                      </div>
                    </div>
                    <p className="text-xs text-slate-300 flex items-start gap-1.5">
                      <ArrowRight size={12} className="text-indigo-400 shrink-0 mt-0.5" />
                      <span>{t.reason}</span>
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>
      </main>
    </div>
  );
};

const WorkflowNode = ({
  step,
  isCurrent,
  isReached,
  title,
  subtitle,
  icon,
  accent,
  children,
}: {
  step: number;
  isCurrent: boolean;
  isReached: boolean;
  title: string;
  subtitle: string;
  icon: React.ReactNode;
  accent: 'blue' | 'indigo' | 'amber' | 'cyan' | 'emerald';
  children: React.ReactNode;
}) => {
  const borders: Record<string, string> = {
    blue: isCurrent
      ? 'border-blue-400 ring-2 ring-blue-500/40 shadow-blue-900/50 scale-[1.01]'
      : isReached
      ? 'border-blue-500/50'
      : 'border-slate-800',
    indigo: isCurrent
      ? 'border-indigo-400 ring-2 ring-indigo-500/40 shadow-indigo-900/50 scale-[1.01]'
      : isReached
      ? 'border-indigo-500/50'
      : 'border-slate-800',
    amber: isCurrent
      ? 'border-amber-400 ring-2 ring-amber-500/40 shadow-amber-900/50 scale-[1.01]'
      : isReached
      ? 'border-amber-500/50'
      : 'border-slate-800',
    cyan: isCurrent
      ? 'border-cyan-400 ring-2 ring-cyan-500/40 shadow-cyan-900/50 scale-[1.01]'
      : isReached
      ? 'border-cyan-500/50'
      : 'border-slate-800',
    emerald: isCurrent
      ? 'border-emerald-400 ring-2 ring-emerald-500/40 shadow-emerald-900/50 scale-[1.01]'
      : isReached
      ? 'border-emerald-500/50'
      : 'border-slate-800',
  };
  const badgeColors: Record<string, string> = {
    blue: 'bg-blue-600/20 text-blue-400',
    indigo: 'bg-indigo-600/20 text-indigo-400',
    amber: 'bg-amber-600/20 text-amber-400',
    cyan: 'bg-cyan-600/20 text-cyan-400',
    emerald: 'bg-emerald-600/20 text-emerald-400',
  };

  return (
    <div className={`bg-slate-900 border rounded-2xl p-4 flex flex-col gap-3 transition-all duration-200 shadow-lg ${borders[accent]}`}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className={`p-2 rounded-xl ${badgeColors[accent]}`}>{icon}</div>
          <div>
            <div className="text-xs font-black text-white">{title}</div>
            <div className="text-[10px] font-semibold text-slate-400">{subtitle}</div>
          </div>
        </div>
        <span className={`text-[10px] font-black px-1.5 py-0.5 rounded ${isCurrent ? 'bg-white/10 text-white animate-pulse' : 'text-slate-500'}`}>
          0{step}
        </span>
      </div>
      <div className="flex-1">{children}</div>
    </div>
  );
};

const MetricRow = ({ label, value }: { label: string; value: string }) => (
  <div className="flex items-center justify-between gap-2">
    <span className="text-slate-400">{label}</span>
    <span className="font-bold text-slate-100">{value}</span>
  </div>
);

const DeltaBadge = ({ value, positive }: { value: string; positive: boolean }) => (
  <span
    className={`px-2 py-0.5 rounded text-[10px] font-bold ${
      positive ? 'bg-emerald-500/15 text-emerald-300' : 'bg-rose-500/15 text-rose-300'
    }`}
  >
    {value}
  </span>
);

const CompareCard = ({
  title,
  metrics,
  isWinner,
}: {
  title: string;
  metrics: CompareResult['rule_agent'];
  isWinner: boolean;
}) => (
  <div className={`rounded-xl p-4 border ${isWinner ? 'bg-emerald-950/30 border-emerald-500/50' : 'bg-slate-950/70 border-slate-800'}`}>
    <div className="flex items-center justify-between mb-3">
      <span className="text-xs font-black text-white">{title}</span>
      {isWinner ? (
        <span className="text-[10px] font-black px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300">WINNER</span>
      ) : null}
    </div>
    <div className="grid grid-cols-3 gap-2 text-xs">
      <div>
        <div className="text-[10px] text-slate-400">Final Profit</div>
        <div className="font-black text-white">{formatCurrency(metrics.final_profit)}</div>
      </div>
      <div>
        <div className="text-[10px] text-slate-400">Market Share</div>
        <div className="font-black text-white">{(metrics.final_share * 100).toFixed(1)}%</div>
      </div>
      <div>
        <div className="text-[10px] text-slate-400">Total Reward</div>
        <div className="font-black text-emerald-400">{metrics.total_reward.toFixed(3)}</div>
      </div>
    </div>
  </div>
);
