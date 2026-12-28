import React from 'react';
import { AlertTriangle, Inbox } from 'lucide-react';

export function ErrorBanner({ message, onRetry }) {
  return (
    <div role="alert" className="card p-5 border-rose-200 dark:border-rose-900/60 bg-rose-50/70 dark:bg-rose-950/30 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3 text-rose-700 dark:text-rose-300">
        <AlertTriangle className="w-5 h-5 shrink-0" />
        <p className="text-sm font-medium">{message}</p>
      </div>
      {onRetry && (
        <button onClick={onRetry} className="btn-secondary text-xs py-1.5 px-3 shrink-0">
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title = 'No data found', description = 'Try adjusting your filters or adding records.' }) {
  return (
    <div className="card p-10 flex flex-col items-center justify-center text-center">
      <div className="p-3 rounded-2xl bg-slate-100 dark:bg-slate-800 text-slate-400 mb-3">
        <Inbox className="w-6 h-6" />
      </div>
      <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">{title}</h3>
      <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 max-w-sm">{description}</p>
    </div>
  );
}
