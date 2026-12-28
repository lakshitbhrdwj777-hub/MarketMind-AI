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
import { DollarSign, TrendingDown, TrendingUp } from 'lucide-react';
import { api } from '../services/api';
import { StatCard } from '../components/StatCard';
import { DataBadge } from '../components/DataBadge';
import { LoadingState } from '../components/LoadingState';
import { ErrorBanner } from '../components/EmptyErrorState';

export function PricingIntelligencePage() {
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
        api.getPricingAnalytics(catId || null),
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

  if (loading) return <LoadingState message="Calculating pricing statistics with Pandas & NumPy..." />;
  if (error) return <ErrorBanner message={error} onRetry={() => load(selectedCat)} />;
  if (!data) return null;

  const s = data.summary;
  const fmt = (v) => (v !== null && v !== undefined ? `$${Number(v).toFixed(2)}` : '—');

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Deterministic price statistics, competitor deltas, and historical price movements.
        </p>
        <select
          aria-label="Filter pricing by category"
          value={selectedCat}
          onChange={(e) => setSelectedCat(e.target.value)}
          className="input-field sm:w-56"
        >
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Average Price" value={fmt(s.average_price)} subtitle={`Median ${fmt(s.median_price)}`} icon={DollarSign} accent="indigo" />
        <StatCard title="Lowest Price" value={fmt(s.min_price)} subtitle={s.lowest_product?.name || '—'} icon={TrendingDown} accent="emerald" />
        <StatCard title="Highest Price" value={fmt(s.max_price)} subtitle={s.highest_product?.name || '—'} icon={TrendingUp} accent="rose" />
        <StatCard title="Price Spread (Range)" value={fmt(s.price_range)} subtitle={`Std Dev ${fmt(s.std_dev)}`} icon={DollarSign} accent="sky" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Product Price vs Category Average</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.positioning.filter((p) => p.price !== null)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="price" name="Product Price" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                <Bar dataKey="category_average" name="Category Avg" fill="#94a3b8" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">Historical Price Movements</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.history.timeline}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="average_price" name="Avg Price" stroke="#4f46e5" strokeWidth={2.5} />
                <Line type="monotone" dataKey="min_price" name="Min Price" stroke="#10b981" strokeDasharray="4 4" />
                <Line type="monotone" dataKey="max_price" name="Max Price" stroke="#f43f5e" strokeDasharray="4 4" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 dark:border-slate-800">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Pricing Positioning &amp; Opportunities</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr>
                <th className="table-head">Product</th>
                <th className="table-head">Category</th>
                <th className="table-head text-right">Price</th>
                <th className="table-head text-right">Cat Avg</th>
                <th className="table-head text-right">Delta %</th>
                <th className="table-head">Position</th>
                <th className="table-head">Insight</th>
              </tr>
            </thead>
            <tbody>
              {data.positioning.map((row) => (
                <tr key={row.product_id}>
                  <td className="table-cell font-medium text-slate-900 dark:text-white">{row.name}</td>
                  <td className="table-cell">{row.category_name}</td>
                  <td className="table-cell text-right">{fmt(row.price)}</td>
                  <td className="table-cell text-right">{fmt(row.category_average)}</td>
                  <td className="table-cell text-right font-semibold">
                    {row.pct_from_avg !== null ? `${row.pct_from_avg > 0 ? '+' : ''}${row.pct_from_avg}%` : '—'}
                  </td>
                  <td className="table-cell">
                    <DataBadge label={row.position.replace('_', ' ')} />
                  </td>
                  <td className="table-cell text-xs text-slate-500 dark:text-slate-400">{row.opportunity_note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
