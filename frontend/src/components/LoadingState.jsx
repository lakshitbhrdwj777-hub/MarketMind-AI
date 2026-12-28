import React from 'react';
import { Loader2 } from 'lucide-react';

export function LoadingState({ message = 'Loading market intelligence...' }) {
  return (
    <div className="card p-12 flex flex-col items-center justify-center text-slate-500 dark:text-slate-400">
      <Loader2 className="w-7 h-7 animate-spin text-indigo-600 mb-3" />
      <p className="text-sm font-medium">{message}</p>
    </div>
  );
}
