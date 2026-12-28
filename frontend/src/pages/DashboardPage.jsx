import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertCircle,
  ArrowUpRight,
  Building2,
  DollarSign,
  Lightbulb,
  Package,
  Sparkles,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { api } from '../services/api';
import { StatCard } from '../components/StatCard';
import { DataBadge } from '../components/DataBadge';
import { LoadingState } from '../components/LoadingState';
import { ErrorBanner } from '../components/EmptyErrorState';

export function DashboardPage() {
  const [data, setData] = useState(null);
  const [categories, setCategories] = useState([]);
  const [selectedCat, setSelectedCat] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = async (catId) => {
    setLoading(true);
    setError('');
    try {
      const [overview, cats] = await Promise.all([
        api.getDashboard(catId || null),
        api.getCategories(),
      ]);
      setData(overview);
      setCategories(cats);
    } catch (err) {
      setError(err.message || 'Failed to load dashboard overview.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(selectedCat);
  }, [selectedCat]);

  if (loading) return <LoadingState message="Computing market intelligence overview..." />;
  if (error) return <ErrorBanner message={error} onRetry={() => loadData(selectedCat)} />;
  if (!data) return null;

  const { kpis } = data;
  const fmtCurrency = (v) => (v !== null && v !== undefined ? `$${Number(v).toFixed(2)}` : '—');

  return (
    <div className="space-y-6">
      {/* Header Filter + Demo Notice */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3 flex-wrap">
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Deterministic overview calculated via Python, Pandas &amp; NumPy.
          </p>
          {kpis.demo_products > 0 && (
            <DataBadge isDemo label={`Includes ${kpis.demo_products} Demo Record(s)`} />
          )}
          {!kpis.is_gemini_configured && (
            <DataBadge label="AI Demo Mode (No Key)" />
          )}
        </div>
        <select
          aria-label="Filter dashboard by category"
          value={selectedCat}
          onChange={(e) => setSelectedCat(e.target.value)}
          className="input-field sm:w-56"
        >
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Products Analysed"
          value={kpis.total_products}
          subtitle={`${kpis.total_reviews} customer review(s)`}
          icon={Package}
          accent="indigo"
        />
        <StatCard
          title="Brands & Competitors"
          value={`${kpis.total_brands} / ${kpis.total_competitors}`}
          subtitle="Tracked entities"
          icon={Building2}
          accent="sky"
        />
        <StatCard
          title="Average Market Price"
          value={fmtCurrency(kpis.average_price)}
          subtitle={`Min ${fmtCurrency(kpis.min_price)} · Max ${fmtCurrency(kpis.max_price)}`}
          icon={DollarSign}
          accent="emerald"
        />
        <StatCard
          title="Identified Product Gaps"
          value={kpis.identified_gaps}
          subtitle={`${kpis.total_gap_signals} total signal(s) evaluated`}
          icon={Lightbulb}
          accent="amber"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Category Product Distribution</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Number of tracked products per category</p>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.category_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="category_name" tick={{ fontSize: 12 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="product_count" name="Products" fill="#4f46e5" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Historical Average Price Trend</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Built from append-only price observations</p>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.price_timeline}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="average_price"
                  name="Avg Price ($)"
                  stroke="#059669"
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Row: Brand Prices, Opportunities, Insights */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="card p-5 xl:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Market Opportunities &amp; Top Product Gaps</h2>
            <Link to="/product-gaps" className="text-xs font-medium text-indigo-600 hover:underline flex items-center gap-1">
              View all <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {data.top_opportunities.length === 0 ? (
            <p className="text-sm text-slate-500">No high/moderate evidence gaps detected yet.</p>
          ) : (
            <div className="space-y-3">
              {data.top_opportunities.map((g) => (
                <div
                  key={g.feature_key}
                  className="rounded-xl border border-slate-200 dark:border-slate-800 p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-semibold text-slate-900 dark:text-white">{g.feature_name}</span>
                      <DataBadge label={g.classification.replace('_', ' ')} />
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{g.evidence_summary}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className="text-xs text-slate-500">Evidence Score</p>
                    <p className="text-lg font-bold text-indigo-600 dark:text-indigo-400">{g.evidence_score}/100</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-indigo-600" />
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Key Insights</h2>
          </div>
          <ul className="space-y-2.5">
            {data.insights.map((line, i) => (
              <li key={i} className="text-xs leading-relaxed text-slate-600 dark:text-slate-300 flex items-start gap-2">
                <AlertCircle className="w-3.5 h-3.5 text-indigo-500 mt-0.5 shrink-0" />
                <span>{line}</span>
              </li>
            ))}
          </ul>
          <div className="pt-3 border-t border-slate-200 dark:border-slate-800">
            <p className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-2">Recent Analyses</p>
            {data.recent_analyses.length === 0 ? (
              <p className="text-xs text-slate-400">Run the AI Advisor pipeline to save analysis runs.</p>
            ) : (
              data.recent_analyses.slice(0, 3).map((a) => (
                <div key={a.id} className="text-xs py-1.5 text-slate-600 dark:text-slate-400 truncate">
                  • {a.title}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
