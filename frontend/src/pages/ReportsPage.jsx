import React, { useEffect, useState } from 'react';
import { Download, Eye, FileText, Plus } from 'lucide-react';
import { api } from '../services/api';
import { DataBadge } from '../components/DataBadge';
import { LoadingState } from '../components/LoadingState';
import { EmptyState, ErrorBanner } from '../components/EmptyErrorState';
import { Modal } from '../components/Modal';
import { useToast } from '../context/ToastContext';

const REPORT_TYPES = [
  { value: 'market_analysis', label: 'Market Analysis Report' },
  { value: 'competitor_comparison', label: 'Competitor Comparison Report' },
  { value: 'pricing', label: 'Pricing Intelligence Report' },
  { value: 'product_gap', label: 'Product Gap Report' },
];

export function ReportsPage() {
  const { addToast } = useToast();
  const [reports, setReports] = useState([]);
  const [categories, setCategories] = useState([]);
  const [reportType, setReportType] = useState('market_analysis');
  const [categoryId, setCategoryId] = useState('');
  const [title, setTitle] = useState('');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const [preview, setPreview] = useState(null);

  const load = async () => {
    setLoading(true);
    try {
      const [reps, cats] = await Promise.all([api.getReports(), api.getCategories()]);
      setReports(reps);
      setCategories(cats);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    try {
      await api.generateReport({
        report_type: reportType,
        title: title.trim() || null,
        category_id: categoryId ? Number(categoryId) : null,
      });
      setTitle('');
      addToast('Report generated and saved.', 'success');
      load();
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleExport = async (id, fmt) => {
    try {
      await api.downloadReport(id, fmt);
      addToast(`Exported report as ${fmt.toUpperCase()}.`, 'success');
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleGenerate} className="card p-5 space-y-4">
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-indigo-600" />
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Generate New Report</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <select
            aria-label="Report type"
            value={reportType}
            onChange={(e) => setReportType(e.target.value)}
            className="input-field"
          >
            {REPORT_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </select>
          <select
            aria-label="Report category scope"
            value={categoryId}
            onChange={(e) => setCategoryId(e.target.value)}
            className="input-field"
          >
            <option value="">All Categories</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <input
            aria-label="Report title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Optional custom title..."
            className="input-field"
          />
          <button type="submit" disabled={generating} className="btn-primary">
            <Plus className="w-4 h-4" /> {generating ? 'Generating...' : 'Generate Report'}
          </button>
        </div>
      </form>

      {error && <ErrorBanner message={error} onRetry={load} />}

      {loading ? (
        <LoadingState message="Loading saved reports..." />
      ) : reports.length === 0 ? (
        <EmptyState title="No reports generated yet" description="Use the form above to build a market, competitor, pricing, or product gap report." />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr>
                  <th className="table-head">Title</th>
                  <th className="table-head">Type</th>
                  <th className="table-head">Summary</th>
                  <th className="table-head">Created</th>
                  <th className="table-head text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {reports.map((r) => (
                  <tr key={r.id}>
                    <td className="table-cell font-medium text-slate-900 dark:text-white">{r.title}</td>
                    <td className="table-cell"><DataBadge label={r.report_type.replace('_', ' ')} /></td>
                    <td className="table-cell text-xs text-slate-500 max-w-md truncate">{r.summary}</td>
                    <td className="table-cell text-xs text-slate-500">{r.created_at.slice(0, 10)}</td>
                    <td className="table-cell text-right">
                      <div className="inline-flex gap-2">
                        <button onClick={() => setPreview(r)} className="btn-secondary py-1.5 px-2.5 text-xs">
                          <Eye className="w-3.5 h-3.5" /> Preview
                        </button>
                        <button onClick={() => handleExport(r.id, 'pdf')} className="btn-secondary py-1.5 px-2.5 text-xs">
                          <Download className="w-3.5 h-3.5" /> PDF
                        </button>
                        <button onClick={() => handleExport(r.id, 'csv')} className="btn-secondary py-1.5 px-2.5 text-xs">
                          <Download className="w-3.5 h-3.5" /> CSV
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal open={!!preview} onClose={() => setPreview(null)} title={preview?.title || 'Report Preview'} maxWidth="max-w-3xl">
        {preview && (
          <div className="space-y-4">
            <p className="text-sm text-slate-700 dark:text-slate-200">{preview.summary}</p>
            <pre className="text-xs bg-slate-900 text-slate-100 rounded-xl p-4 overflow-x-auto max-h-96">
              {JSON.stringify(preview.content_json, null, 2)}
            </pre>
          </div>
        )}
      </Modal>
    </div>
  );
}
