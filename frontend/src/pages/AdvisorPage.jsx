import React, { useEffect, useRef, useState } from 'react';
import { Bot, Loader2, Play, Send, Sparkles } from 'lucide-react';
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
      text: 'Ask about pricing intelligence, competitor analysis, product gaps, or business opportunities. I’ll distinguish general guidance from facts in the retrieved MarketMind data.',
      warnings: [],
      welcome: true,
    },
  ]);
  const [sending, setSending] = useState(false);
  const [runningAgent, setRunningAgent] = useState('');
  const [agentResults, setAgentResults] = useState({});
  const messageEndRef = useRef(null);

  useEffect(() => {
    api.getAgentStatus().then(setStatus).catch(() => {});
  }, []);

  useEffect(() => {
    messageEndRef.current?.scrollIntoView?.({ behavior: 'smooth' });
  }, [messages]);

  const askQuestion = async (qText) => {
    if (sending) return;
    const q = (qText ?? question).trim();
    if (!q) return;
    const history = messages
      .filter((message) => !message.welcome && !message.pending && !message.error)
      .slice(-10)
      .map(({ role, text }) => ({ role, content: text }));
    setQuestion('');
    setMessages((prev) => [
      ...prev,
      { role: 'user', text: q },
      { role: 'assistant', text: 'Thinking...', pending: true },
    ]);
    setSending(true);
    try {
      const resp = await api.advisorChat(q, history);
      setMessages((prev) => {
        const next = [...prev];
        next[next.length - 1] = {
          role: 'assistant',
          text: resp.answer,
          points: resp.supporting_points || [],
          mode: resp.execution_mode,
          warnings: resp.data_warnings || [],
        };
        return next;
      });
    } catch (err) {
      const message = err.message || 'Advisor query failed. Please try again.';
      setMessages((prev) => {
        const next = [...prev];
        next[next.length - 1] = { role: 'assistant', text: message, error: true };
        return next;
      });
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
              <p className="text-xs text-slate-500">Gemini answers with verified data clearly distinguished from general guidance</p>
            </div>
          </div>
          {status && (
            <DataBadge label={status.gemini_configured ? `Gemini Live (${status.gemini_model})` : 'Gemini unavailable'} />
          )}
        </div>

        <div className="flex-1 p-5 space-y-4 overflow-y-auto max-h-[420px]" aria-live="polite">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                  m.role === 'user'
                    ? 'bg-indigo-600 text-white'
                    : m.error
                      ? 'bg-rose-50 dark:bg-rose-950/40 text-rose-800 dark:text-rose-200'
                      : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100'
                }`}
                role={m.error ? 'alert' : undefined}
              >
                <p className="leading-relaxed whitespace-pre-line">
                  {m.pending && <Loader2 className="inline w-4 h-4 mr-2 animate-spin" aria-hidden="true" />}
                  {m.text}
                </p>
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
          <div ref={messageEndRef} />
        </div>

        <div className="p-4 border-t border-slate-200 dark:border-slate-800 space-y-3">
          <div className="flex flex-wrap gap-2">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => askQuestion(s)}
                disabled={sending}
                className="text-xs px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800 hover:bg-indigo-50 dark:hover:bg-indigo-950/50 text-slate-600 dark:text-slate-300 transition disabled:opacity-50"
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
              maxLength={1500}
              disabled={sending}
              placeholder="Ask about trends, pricing, competitors, or product gaps..."
              className="input-field flex-1"
            />
            <button type="submit" disabled={sending} className="btn-primary px-4">
              {sending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              {sending ? 'Thinking...' : 'Send'}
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
