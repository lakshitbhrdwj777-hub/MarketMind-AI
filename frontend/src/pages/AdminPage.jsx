import React, { useEffect, useState } from 'react';
import { Activity, Bot, Database, Plug, Shield, Trash2, Upload } from 'lucide-react';
import { api } from '../services/api';
import { DataBadge } from '../components/DataBadge';
import { useToast } from '../context/ToastContext';

const TABS = [
  { id: 'catalog', label: 'Catalog Management', icon: Database },
  { id: 'upload', label: 'CSV / Excel Upload', icon: Upload },
  { id: 'connectors', label: 'External Connectors', icon: Plug },
  { id: 'users', label: 'Users & Roles', icon: Shield },
  { id: 'activity', label: 'Activity Logs', icon: Activity },
  { id: 'ai', label: 'AI Outputs', icon: Bot },
];

export function AdminPage() {
  const { addToast } = useToast();
  const [tab, setTab] = useState('catalog');
  const [categories, setCategories] = useState([]);
  const [brands, setBrands] = useState([]);
  const [products, setProducts] = useState([]);
  const [users, setUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [aiHistory, setAiHistory] = useState([]);
  const [connectors, setConnectors] = useState([]);
  const [batches, setBatches] = useState([]);

  // Quick create forms
  const [newCat, setNewCat] = useState('');
  const [newBrand, setNewBrand] = useState('');
  const [uploadFile, setUploadFile] = useState(null);
  const [uploadResult, setUploadResult] = useState(null);
  const [uploading, setUploading] = useState(false);

  const loadAll = async () => {
    try {
      const [cats, brs, prods, usrs, act, ai, conns, bts] = await Promise.all([
        api.getCategories(),
        api.getBrands(),
        api.getProducts(),
        api.listUsers(),
        api.getActivityLogs(),
        api.getAgentHistory(),
        api.getConnectors(),
        api.getUploadBatches(),
      ]);
      setCategories(cats);
      setBrands(brs);
      setProducts(prods);
      setUsers(usrs);
      setLogs(act);
      setAiHistory(ai);
      setConnectors(conns.connectors || []);
      setBatches(bts);
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleAddCategory = async (e) => {
    e.preventDefault();
    if (!newCat.trim()) return;
    try {
      await api.createCategory({ name: newCat });
      setNewCat('');
      addToast('Category added.', 'success');
      loadAll();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleAddBrand = async (e) => {
    e.preventDefault();
    if (!newBrand.trim()) return;
    try {
      await api.createBrand({ name: newBrand });
      setNewBrand('');
      addToast('Brand added.', 'success');
      loadAll();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleDeleteProduct = async (id) => {
    try {
      await api.deleteProduct(id);
      addToast('Product deleted.', 'success');
      loadAll();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleUpload = async (commit) => {
    if (!uploadFile) {
      addToast('Please select a CSV or Excel file first.', 'error');
      return;
    }
    setUploading(true);
    try {
      const res = await api.uploadDataset(uploadFile, commit);
      setUploadResult(res);
      addToast(
        commit
          ? `Uploaded: ${res.inserted_products} product(s) inserted.`
          : `Validation preview complete: ${res.valid_rows} valid row(s).`,
        'success'
      );
      loadAll();
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setUploading(false);
    }
  };

  const handleRoleChange = async (userId, role) => {
    try {
      await api.updateUser(userId, { role });
      addToast('User role updated.', 'success');
      loadAll();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-2">
        {TABS.map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-medium transition ${
                tab === t.id
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300'
              }`}
            >
              <Icon className="w-3.5 h-3.5" /> {t.label}
            </button>
          );
        })}
      </div>

      {tab === 'catalog' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <form onSubmit={handleAddCategory} className="card p-4 flex gap-2">
              <input value={newCat} onChange={(e) => setNewCat(e.target.value)} placeholder="New category name..." className="input-field flex-1" />
              <button type="submit" className="btn-primary text-xs">Add Category</button>
            </form>
            <form onSubmit={handleAddBrand} className="card p-4 flex gap-2">
              <input value={newBrand} onChange={(e) => setNewBrand(e.target.value)} placeholder="New brand name..." className="input-field flex-1" />
              <button type="submit" className="btn-primary text-xs">Add Brand</button>
            </form>
          </div>
          <div className="card overflow-hidden">
            <div className="px-5 py-3 border-b border-slate-200 dark:border-slate-800 flex justify-between items-center">
              <h3 className="text-sm font-semibold">Products ({products.length})</h3>
              <span className="text-xs text-slate-500">{categories.length} categories · {brands.length} brands</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    <th className="table-head">Name</th>
                    <th className="table-head">Category</th>
                    <th className="table-head">Brand</th>
                    <th className="table-head">Source</th>
                    <th className="table-head text-right">Remove</th>
                  </tr>
                </thead>
                <tbody>
                  {products.map((p) => (
                    <tr key={p.id}>
                      <td className="table-cell font-medium">{p.name}</td>
                      <td className="table-cell">{p.category_name}</td>
                      <td className="table-cell">{p.brand_name}</td>
                      <td className="table-cell"><DataBadge isDemo={p.is_demo} sourceType={p.source_type} /></td>
                      <td className="table-cell text-right">
                        <button onClick={() => handleDeleteProduct(p.id)} aria-label={`Delete ${p.name}`} className="text-rose-600 hover:underline inline-flex items-center gap-1">
                          <Trash2 className="w-3.5 h-3.5" /> Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === 'upload' && (
        <div className="space-y-6">
          <div className="card p-5 space-y-4">
            <h3 className="text-sm font-semibold">Manual CSV / Excel Dataset Upload</h3>
            <p className="text-xs text-slate-500">
              Required columns: <code>name</code>, <code>category</code>, <code>brand</code>. Optional: <code>sku</code>, <code>price</code>, <code>currency</code>, <code>features</code>, <code>review_text</code>, <code>review_rating</code>, <code>requested_features</code>, <code>reported_issues</code>.
            </p>
            <input
              type="file"
              accept=".csv,.xlsx,.xls"
              aria-label="Upload CSV or Excel file"
              onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
              className="block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100"
            />
            <div className="flex gap-2">
              <button onClick={() => handleUpload(false)} disabled={uploading} className="btn-secondary text-xs">
                Validate Only (Dry Run)
              </button>
              <button onClick={() => handleUpload(true)} disabled={uploading} className="btn-primary text-xs">
                Validate &amp; Import to Database
              </button>
            </div>
            {uploadResult && (
              <div className="rounded-xl bg-slate-50 dark:bg-slate-800 p-4 text-xs space-y-1">
                <p className="font-semibold">Batch #{uploadResult.batch_id} ({uploadResult.status})</p>
                <p>Total: {uploadResult.total_rows} · Valid: {uploadResult.valid_rows} · Inserted: {uploadResult.inserted_products} · Duplicates Skipped: {uploadResult.skipped_duplicates} · Errors: {uploadResult.error_rows}</p>
              </div>
            )}
          </div>
          <div className="card overflow-hidden">
            <div className="px-5 py-3 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-sm font-semibold">Recent Upload Batches</h3>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr>
                    <th className="table-head">Filename</th>
                    <th className="table-head">Status</th>
                    <th className="table-head text-right">Rows</th>
                    <th className="table-head text-right">Duplicates</th>
                    <th className="table-head text-right">Errors</th>
                  </tr>
                </thead>
                <tbody>
                  {batches.map((b) => (
                    <tr key={b.id}>
                      <td className="table-cell font-medium">{b.filename}</td>
                      <td className="table-cell"><DataBadge label={b.status} /></td>
                      <td className="table-cell text-right">{b.total_rows}</td>
                      <td className="table-cell text-right">{b.skipped_duplicates}</td>
                      <td className="table-cell text-right">{b.error_rows}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === 'connectors' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {connectors.map((c) => (
            <div key={c.connector_id} className="card p-5 space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold">{c.display_name}</h3>
                <DataBadge label={c.status.replace('_', ' ')} />
              </div>
              <p className="text-xs text-slate-500">{c.description}</p>
            </div>
          ))}
        </div>
      )}

      {tab === 'users' && (
        <div className="card overflow-hidden">
          <table className="w-full text-xs">
            <thead>
              <tr>
                <th className="table-head">Name</th>
                <th className="table-head">Email</th>
                <th className="table-head">Role</th>
                <th className="table-head">Status</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="table-cell font-medium">{u.full_name}</td>
                  <td className="table-cell">{u.email}</td>
                  <td className="table-cell">
                    <select
                      aria-label={`Role for ${u.email}`}
                      value={u.role}
                      onChange={(e) => handleRoleChange(u.id, e.target.value)}
                      className="input-field py-1 px-2 text-xs w-28"
                    >
                      <option value="admin">admin</option>
                      <option value="analyst">analyst</option>
                      <option value="viewer">viewer</option>
                    </select>
                  </td>
                  <td className="table-cell"><DataBadge label={u.is_active ? 'Active' : 'Inactive'} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'activity' && (
        <div className="card overflow-hidden">
          <table className="w-full text-xs">
            <thead>
              <tr>
                <th className="table-head">Time</th>
                <th className="table-head">Action</th>
                <th className="table-head">Entity</th>
                <th className="table-head">Details</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="table-cell text-slate-500">{l.created_at.replace('T', ' ').slice(0, 19)}</td>
                  <td className="table-cell font-medium">{l.action}</td>
                  <td className="table-cell">{l.entity_type || '—'} #{l.entity_id ?? ''}</td>
                  <td className="table-cell text-slate-500">{JSON.stringify(l.details)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'ai' && (
        <div className="card overflow-hidden">
          <table className="w-full text-xs">
            <thead>
              <tr>
                <th className="table-head">Agent</th>
                <th className="table-head">Mode</th>
                <th className="table-head">Status</th>
                <th className="table-head">Summary</th>
              </tr>
            </thead>
            <tbody>
              {aiHistory.map((h) => (
                <tr key={h.id}>
                  <td className="table-cell font-medium">{h.agent_name}</td>
                  <td className="table-cell"><DataBadge label={h.execution_mode} /></td>
                  <td className="table-cell"><DataBadge label={h.status} /></td>
                  <td className="table-cell text-slate-500">{h.output_json?.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
