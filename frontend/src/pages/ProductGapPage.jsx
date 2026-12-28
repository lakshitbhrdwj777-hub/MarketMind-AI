import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Info } from 'lucide-react';
import { api } from '../services/api';
import { DataBadge } from '../components/DataBadge';
import { LoadingState } from '../components/LoadingState';
import { EmptyState, ErrorBanner } from '../components/EmptyErrorState';

export function ProductGapPage() {
  const [data, setData] = useState(null);
  const [categories, setCategories] = useState([]);
  const [selectedCat, setSelectedCat] = useState('');
  const [minReq, setMinReq] = useState(2);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async (catId, minR) => {
    setLoading(true);
    setError('');
    try {
      const [res, cats] = await Promise.all([
        api.getProductGaps(catId || null, minR, 50),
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
    load(selectedCat, minReq);
  }, [selectedCat, minReq]);

  if (loading) return <LoadingState message="Analyzing feature coverage & review evidence..." />;
  if (error) return <ErrorBanner message={error} onRetry={() => load(selectedCat, minReq)} />;
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="card p-4 bg-indigo-50/70 dark:bg-indigo-950/30 border-indigo-200/70 dark:border-indigo-900 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-2.5 text-xs text-indigo-900 dark:text-indigo-200">
          <Info className="w-4 h-4 mt-0.5 shrink-0" />
          <p>{data.methodology_note}</p>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <select
            aria-label="Filter product gaps by category"
            value={selectedCat}
            onChange={(e) => setSelectedCat(e.target.value)}
            className="input-field py-2 text-xs w-44"
          >
            <option value="">All Categories</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <select
            aria-label="Minimum request threshold"
            value={minReq}
            onChange={(e) => setMinReq(Number(e.target.value))}
            className="input-field py-2 text-xs w-36"
          >
            <option value={1}>Min 1 Request</option>
            <option value={2}>Min 2 Requests</option>
            <option value={3}>Min 3 Requests</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Most Requested Missing Features</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.feedback_summary.requested_features.slice(0, 8)} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="feature" width={140} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Requests" fill="#f59e0b" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Common Reported Customer Problems</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.feedback_summary.reported_issues.slice(0, 8)} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="issue" width={150} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" name="Mentions" fill="#f43f5e" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {data.gaps.length === 0 ? (
        <EmptyState title="No product gap signals found" description="Add products with attributes and customer reviews to surface opportunities." />
      ) : (
        <div className="card overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Evidence-Scored Product Gap Register</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr>
                  <th className="table-head">Feature / Need</th>
                  <th className="table-head">Classification</th>
                  <th className="table-head text-right">Requests</th>
                  <th className="table-head text-right">Coverage %</th>
                  <th className="table-head text-right">Evidence Score</th>
                  <th className="table-head">Evidence Rationale</th>
                </tr>
              </thead>
              <tbody>
                {data.gaps.map((g) => (
                  <tr key={g.feature_key}>
                    <td className="table-cell font-medium text-slate-900 dark:text-white">{g.feature_name}</td>
                    <td className="table-cell"><DataBadge label={g.classification.replace('_', ' ')} /></td>
                    <td className="table-cell text-right">{g.customer_request_count}</td>
                    <td className="table-cell text-right">{g.competitor_coverage_pct}%</td>
                    <td className="table-cell text-right font-bold text-indigo-600 dark:text-indigo-400">{g.evidence_score}/100</td>
                    <td className="table-cell text-xs text-slate-500 dark:text-slate-400">{g.evidence_summary}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
