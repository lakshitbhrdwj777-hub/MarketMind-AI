import React, { useEffect, useState } from 'react';
import { Bot, Play, Send, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import { DataBadge } from '../components/DataBadge';
import { useToast } from '../context/ToastContext';

const SUGGESTIONS = [
  'Which brand offers the best value for money?',
  'Which products are overpriced compared with competitors?',
  'What features are customers requesting?',
  'Which product category has the most opportunities?',
];

export function AdvisorPage() {
  const { addToast } = useToast();
  const [status, setStatus] = useState(null);
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      text: 'Ask me about product gaps, competitor value, pricing outliers, or category trends. Every answer is grounded strictly in your database analytics.',
      warnings: [],
    },
  ]);
  const [sending, setSending] = useState(false);
  const [runningAgent, setRunningAgent] = useState('');
  const [agentResults, setAgentResults] = useState({});

  useEffect(() => {
    api.getAgentStatus().then(setStatus).catch(() => {});
  }, []);

  const askQuestion = async (qText) => {
    const q = (qText ?? question).trim();
    if (!q) return;
    setQuestion('');
    setMessages((prev) => [...prev, { role: 'user', text: q }]);
    setSending(true);
    try {
      const resp = await api.advisorChat(q);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: resp.answer,
          points: resp.supporting_points || [],
          mode: resp.execution_mode,
          warnings: resp.data_warnings || [],
        },
      ]);
    } catch (err) {
      addToast(err.message || 'Advisor query failed.', 'error');
    } finally {
      setSending(false);
    }
  };

  const runSingle = async (key) => {
    setRunningAgent(key);
    try {
      const res = await api.runAgent(key);
      setAgentResults((prev) => ({ ...prev, [key]: res }));
      addToast(`${key.replace('_', ' ')} agent finished (${res.execution_mode}).`, 'success');
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setRunningAgent('');
    }
  };

  const runPipeline = async () => {
    setRunningAgent('ALL');
    try {
      const res = await api.runAllAgents();
      setAgentResults(res.agents || {});
      addToast('All 5 AI agents completed and saved.', 'success');
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setRunningAgent('');
    }
  };

  return (
    <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
      {/* Chat Interface */}
      <div className="card xl:col-span-2 flex flex-col min-h-[560px]">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Bot className="w-5 h-5 text-indigo-600" />
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">AI Market Advisor</h2>
              <p className="text-xs text-slate-500">Grounded strictly in database metrics &amp; Python analytics</p>
            </div>
          </div>
          {status && (
            <DataBadge label={status.gemini_configured ? `Gemini Live (${status.gemini_model})` : 'Safe Demo Mode'} />
          )}
        </div>

        <div className="flex-1 p-5 space-y-4 overflow-y-auto max-h-[420px]">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                  m.role === 'user'
                    ? 'bg-indigo-600 text-white'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100'
                }`}
              >
                <p className="leading-relaxed whitespace-pre-line">{m.text}</p>
                {m.points?.length > 0 && (
                  <ul className="mt-2 space-y-1 text-xs opacity-90 list-disc pl-4">
                    {m.points.map((pt, i) => <li key={i}>{pt}</li>)}
                  </ul>
                )}
                {m.warnings?.length > 0 && (
                  <p className="mt-2 text-[11px] text-amber-700 dark:text-amber-300">
                    Note: {m.warnings.join(' ')}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>

        <div className="p-4 border-t border-slate-200 dark:border-slate-800 space-y-3">
          <div className="flex flex-wrap gap-2">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => askQuestion(s)}
                className="text-xs px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800 hover:bg-indigo-50 dark:hover:bg-indigo-950/50 text-slate-600 dark:text-slate-300 transition"
              >
                {s}
              </button>
            ))}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              askQuestion();
            }}
            className="flex gap-2"
          >
            <input
              aria-label="Ask AI Market Advisor"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about trends, pricing, competitors, or product gaps..."
              className="input-field flex-1"
            />
            <button type="submit" disabled={sending} className="btn-primary px-4">
              <Send className="w-4 h-4" /> Send
            </button>
          </form>
        </div>
      </div>

      {/* 5 Specialized Agents Panel */}
      <div className="card p-5 space-y-4">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-indigo-600" />
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Five AI Agents</h2>
          </div>
          <button
            onClick={runPipeline}
            disabled={!!runningAgent}
            className="btn-primary py-1.5 px-3 text-xs"
          >
            {runningAgent === 'ALL' ? 'Running...' : 'Run All 5'}
          </button>
        </div>

        <div className="space-y-3">
          {(status?.agents || []).map((a) => {
            const res = agentResults[a.key];
            return (
              <div key={a.key} className="rounded-xl border border-slate-200 dark:border-slate-800 p-3.5 space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-xs font-semibold text-slate-900 dark:text-white capitalize">
                      {a.key.replace(/_/g, ' ')} Agent
                    </p>
                    <p className="text-[11px] text-slate-500 mt-0.5">{a.description}</p>
                  </div>
                  <button
                    onClick={() => runSingle(a.key)}
                    disabled={!!runningAgent}
                    className="btn-secondary py-1 px-2.5 text-xs shrink-0"
                    aria-label={`Run ${a.key} agent`}
                  >
                    <Play className="w-3 h-3" /> {runningAgent === a.key ? '...' : 'Run'}
                  </button>
                </div>
                {res && (
                  <div className="text-xs bg-slate-50 dark:bg-slate-800/70 rounded-lg p-2.5 space-y-1">
                    <div className="flex items-center gap-2">
                      <DataBadge label={res.status} />
                      <span className="text-[11px] text-slate-400">{res.execution_mode}</span>
                    </div>
                    <p className="text-slate-700 dark:text-slate-200">{res.output_json?.summary}</p>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
