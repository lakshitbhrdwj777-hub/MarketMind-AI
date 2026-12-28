import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Check, Minus } from 'lucide-react';
import { api } from '../services/api';
import { LoadingState } from '../components/LoadingState';
import { ErrorBanner } from '../components/EmptyErrorState';

export function CompetitorAnalysisPage() {
  const [data, setData] = useState(null);
  const [categories, setCategories] = useState([]);
  const [selectedCat, setSelectedCat] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async (catId) => {
    setLoading(true);
    setError('');
    try {
      const [res, cats] = await Promise.all([
        api.getCompetitorAnalytics(catId || null),
        api.getCategories(),
      ]);
      setData(res);
      setCategories(cats);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(selectedCat);
  }, [selectedCat]);

  if (loading) return <LoadingState message="Comparing competitor benchmarks..." />;
  if (error) return <ErrorBanner message={error} onRetry={() => load(selectedCat)} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Compare brands by average price, customer rating, value score, and feature coverage.
        </p>
        <select
          aria-label="Filter competitors by category"
          value={selectedCat}
          onChange={(e) => setSelectedCat(e.target.value)}
          className="input-field sm:w-56"
        >
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Average Price by Brand ($)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.comparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="brand_name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="average_price" name="Avg Price" fill="#4f46e5" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Computed Value Score (0–100)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.comparison}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="brand_name" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value_score" name="Value Score" fill="#10b981" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Strengths / Weaknesses Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {data.comparison.map((c) => (
          <div key={c.brand_name} className="card p-5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-semibold text-slate-900 dark:text-white">{c.brand_name}</h3>
                <p className="text-xs text-slate-500">{c.product_count} product(s) · Avg {c.average_rating ?? '—'}/5</p>
              </div>
              <span className="text-lg font-bold text-indigo-600 dark:text-indigo-400">
                {c.value_score ?? '—'}
              </span>
            </div>
            <div className="text-xs space-y-1.5">
              <p className="font-semibold text-emerald-700 dark:text-emerald-400">Strengths</p>
              {c.strengths.map((s, i) => <p key={i} className="text-slate-600 dark:text-slate-300">• {s}</p>)}
            </div>
            <div className="text-xs space-y-1.5 pt-2 border-t border-slate-100 dark:border-slate-800">
              <p className="font-semibold text-rose-700 dark:text-rose-400">Weaknesses</p>
              {c.weaknesses.map((w, i) => <p key={i} className="text-slate-600 dark:text-slate-300">• {w}</p>)}
            </div>
          </div>
        ))}
      </div>

      {/* Feature Matrix */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Product Feature Coverage Matrix</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr>
                <th className="table-head">Feature</th>
                {data.feature_matrix.products.map((p) => (
                  <th key={p.id} className="table-head">{p.name}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.feature_matrix.features.map((f) => (
                <tr key={f.key}>
                  <td className="table-cell font-medium text-slate-900 dark:text-white">{f.label}</td>
                  {data.feature_matrix.products.map((p) => {
                    const cell = p.features[f.key];
                    return (
                      <td key={p.id} className="table-cell">
                        {cell?.present ? (
                          <span className="inline-flex items-center gap-1 text-emerald-700 dark:text-emerald-400 font-medium">
                            <Check className="w-3.5 h-3.5" /> {cell.value}
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-slate-400">
                            <Minus className="w-3.5 h-3.5" /> Absent
                          </span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
