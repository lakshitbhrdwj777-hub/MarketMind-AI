import React, { useEffect, useState } from 'react';
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Eye, GitCompare, Search, Star } from 'lucide-react';
import { api } from '../services/api';
import { DataBadge } from '../components/DataBadge';
import { LoadingState } from '../components/LoadingState';
import { EmptyState, ErrorBanner } from '../components/EmptyErrorState';
import { Modal } from '../components/Modal';

export function ProductExplorerPage() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [brands, setBrands] = useState([]);
  const [search, setSearch] = useState('');
  const [catFilter, setCatFilter] = useState('');
  const [brandFilter, setBrandFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [detail, setDetail] = useState(null);
  const [compareIds, setCompareIds] = useState([]);
  const [compareOpen, setCompareOpen] = useState(false);
  const [compareItems, setCompareItems] = useState([]);

  const fetchProducts = async () => {
    setLoading(true);
    setError('');
    try {
      const [prods, cats, brs] = await Promise.all([
        api.getProducts({ search, category_id: catFilter, brand_id: brandFilter }),
        api.getCategories(),
        api.getBrands(),
      ]);
      setProducts(prods);
      setCategories(cats);
      setBrands(brs);
    } catch (err) {
      setError(err.message || 'Failed to load products.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProducts();
  }, [catFilter, brandFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchProducts();
  };

  const openDetail = async (id) => {
    try {
      const p = await api.getProduct(id);
      setDetail(p);
    } catch (err) {
      setError(err.message);
    }
  };

  const toggleCompare = (id) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 4 ? [...prev, id] : prev
    );
  };

  const openComparison = async () => {
    const fetched = await Promise.all(compareIds.map((id) => api.getProduct(id)));
    setCompareItems(fetched);
    setCompareOpen(true);
  };

  return (
    <div className="space-y-5">
      {/* Filters */}
      <form onSubmit={handleSearchSubmit} className="card p-4 flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            aria-label="Search products"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search products by name..."
            className="input-field pl-10"
          />
        </div>
        <select
          aria-label="Filter by category"
          value={catFilter}
          onChange={(e) => setCatFilter(e.target.value)}
          className="input-field md:w-48"
        >
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <select
          aria-label="Filter by brand"
          value={brandFilter}
          onChange={(e) => setBrandFilter(e.target.value)}
          className="input-field md:w-48"
        >
          <option value="">All Brands</option>
          {brands.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
        </select>
        <button type="submit" className="btn-primary">Search</button>
        {compareIds.length >= 2 && (
          <button type="button" onClick={openComparison} className="btn-secondary">
            <GitCompare className="w-4 h-4" /> Compare ({compareIds.length})
          </button>
        )}
      </form>

      {error && <ErrorBanner message={error} onRetry={fetchProducts} />}

      {loading ? (
        <LoadingState message="Loading product catalog..." />
      ) : products.length === 0 ? (
        <EmptyState title="No products match your search" description="Clear your filters or add products in the Admin Panel." />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr>
                  <th className="table-head w-10">Cmp</th>
                  <th className="table-head">Product</th>
                  <th className="table-head">Category</th>
                  <th className="table-head">Brand</th>
                  <th className="table-head text-right">Latest Price</th>
                  <th className="table-head text-right">Rating</th>
                  <th className="table-head">Source</th>
                  <th className="table-head text-right">Details</th>
                </tr>
              </thead>
              <tbody>
                {products.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="table-cell">
                      <input
                        type="checkbox"
                        aria-label={`Select ${p.name} for comparison`}
                        checked={compareIds.includes(p.id)}
                        onChange={() => toggleCompare(p.id)}
                        className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                      />
                    </td>
                    <td className="table-cell font-medium text-slate-900 dark:text-white">{p.name}</td>
                    <td className="table-cell">{p.category_name}</td>
                    <td className="table-cell">{p.brand_name}</td>
                    <td className="table-cell text-right font-semibold">
                      {p.latest_price !== null ? `$${Number(p.latest_price).toFixed(2)}` : 'Missing'}
                    </td>
                    <td className="table-cell text-right">
                      {p.avg_rating !== null ? (
                        <span className="inline-flex items-center gap-1 justify-end">
                          <Star className="w-3.5 h-3.5 text-amber-500 fill-amber-500" />
                          {p.avg_rating.toFixed(1)} ({p.review_count})
                        </span>
                      ) : '—'}
                    </td>
                    <td className="table-cell">
                      <DataBadge isDemo={p.is_demo} sourceType={p.source_type} />
                    </td>
                    <td className="table-cell text-right">
                      <button onClick={() => openDetail(p.id)} className="btn-secondary py-1.5 px-3 text-xs">
                        <Eye className="w-3.5 h-3.5" /> View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Product Detail Modal */}
      <Modal open={!!detail} onClose={() => setDetail(null)} title={detail?.name || 'Product Details'}>
        {detail && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center gap-2">
              <DataBadge label={detail.category_name} />
              <DataBadge label={detail.brand_name} />
              <DataBadge isDemo={detail.is_demo} sourceType={detail.source_type} />
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-300">{detail.description || 'No description provided.'}</p>

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Specifications &amp; Features</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {detail.attributes.map((a) => (
                  <div key={a.id} className="rounded-xl bg-slate-50 dark:bg-slate-800 px-3 py-2 flex justify-between text-xs">
                    <span className="text-slate-500 dark:text-slate-400">{a.attr_key}</span>
                    <span className="font-medium text-slate-900 dark:text-white">{a.attr_value} {a.unit || ''}</span>
                  </div>
                ))}
              </div>
            </div>

            {detail.price_history.length > 0 && (
              <div>
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Historical Price Observations</h3>
                <div className="h-44">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={detail.price_history.map((h) => ({
                        date: h.observed_at.slice(0, 10),
                        price: Number(h.price),
                      }))}
                    >
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="price" stroke="#4f46e5" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                Customer Reviews ({detail.reviews.length})
              </h3>
              <div className="space-y-2.5">
                {detail.reviews.map((r) => (
                  <div key={r.id} className="rounded-xl border border-slate-200 dark:border-slate-800 p-3">
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="font-semibold text-slate-800 dark:text-slate-200">{r.title || r.reviewer_label}</span>
                      <span className="capitalize text-slate-500">{r.rating}/5 · {r.sentiment}</span>
                    </div>
                    <p className="text-xs text-slate-600 dark:text-slate-400">{r.body}</p>
                    {r.requested_features?.length > 0 && (
                      <p className="text-[11px] text-indigo-600 dark:text-indigo-400 mt-1.5">
                        Requested: {r.requested_features.join(', ')}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* Compare Modal */}
      <Modal open={compareOpen} onClose={() => setCompareOpen(false)} title="Side-by-Side Specification Comparison" maxWidth="max-w-4xl">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr>
                <th className="table-head">Attribute</th>
                {compareItems.map((item) => (
                  <th key={item.id} className="table-head">{item.name}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="table-cell font-medium">Latest Price</td>
                {compareItems.map((i) => (
                  <td key={i.id} className="table-cell font-semibold">
                    {i.latest_price !== null ? `$${Number(i.latest_price).toFixed(2)}` : '—'}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="table-cell font-medium">Avg Rating</td>
                {compareItems.map((i) => (
                  <td key={i.id} className="table-cell">{i.avg_rating ?? '—'}</td>
                ))}
              </tr>
              {Array.from(new Set(compareItems.flatMap((i) => i.attributes.map((a) => a.attr_key)))).map((key) => (
                <tr key={key}>
                  <td className="table-cell font-medium">{key}</td>
                  {compareItems.map((i) => {
                    const attr = i.attributes.find((a) => a.attr_key === key);
                    return (
                      <td key={i.id} className="table-cell">
                        {attr ? `${attr.attr_value} ${attr.unit || ''}` : '—'}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Modal>
    </div>
  );
}
