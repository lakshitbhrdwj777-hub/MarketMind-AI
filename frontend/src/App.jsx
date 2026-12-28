import React from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import { Layout } from './components/Layout';
import { LoadingState } from './components/LoadingState';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { ProductExplorerPage } from './pages/ProductExplorerPage';
import { CompetitorAnalysisPage } from './pages/CompetitorAnalysisPage';
import { PricingIntelligencePage } from './pages/PricingIntelligencePage';
import { ProductGapPage } from './pages/ProductGapPage';
import { AdvisorPage } from './pages/AdvisorPage';
import { ReportsPage } from './pages/ReportsPage';
import { AdminPage } from './pages/AdminPage';

function ProtectedRoute({ children, adminOnly = false }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10"><LoadingState message="Checking session..." /></div>;
  if (!user) return <Navigate to="/login" replace />;
  if (adminOnly && user.role !== 'admin') return <Navigate to="/" replace />;
  return <Layout>{children}</Layout>;
}

export default function App() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6">
        <LoadingState message="Starting MarketMind AI..." />
      </div>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route path="/" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
      <Route path="/products" element={<ProtectedRoute><ProductExplorerPage /></ProtectedRoute>} />
      <Route path="/competitors" element={<ProtectedRoute><CompetitorAnalysisPage /></ProtectedRoute>} />
      <Route path="/pricing" element={<ProtectedRoute><PricingIntelligencePage /></ProtectedRoute>} />
      <Route path="/product-gaps" element={<ProtectedRoute><ProductGapPage /></ProtectedRoute>} />
      <Route path="/advisor" element={<ProtectedRoute><AdvisorPage /></ProtectedRoute>} />
      <Route path="/reports" element={<ProtectedRoute><ReportsPage /></ProtectedRoute>} />
      <Route path="/admin" element={<ProtectedRoute adminOnly><AdminPage /></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
