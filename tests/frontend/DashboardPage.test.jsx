import React from 'react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { DashboardPage } from '../../frontend/src/pages/DashboardPage';
import { api } from '../../frontend/src/services/api';

vi.mock('../../frontend/src/services/api', () => ({
  api: {
    getDashboard: vi.fn(),
    getCategories: vi.fn(),
  },
}));

describe('DashboardPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('displays KPIs, demo badge, and top product gaps', async () => {
    api.getCategories.mockResolvedValue([{ id: 1, name: 'Smartphones' }]);
    api.getDashboard.mockResolvedValue({
      kpis: {
        total_products: 8,
        total_brands: 6,
        total_competitors: 6,
        average_price: 345.5,
        min_price: 39,
        max_price: 949,
        identified_gaps: 2,
        total_gap_signals: 5,
        total_reviews: 12,
        demo_products: 8,
        is_gemini_configured: false,
      },
      category_distribution: [{ category_name: 'Smartphones', product_count: 3 }],
      price_timeline: [{ date: '2026-12-01', average_price: 345.5 }],
      top_opportunities: [
        {
          feature_key: 'removable battery',
          feature_name: 'Removable Battery',
          classification: 'high_opportunity',
          evidence_score: 82.5,
          evidence_summary: '3 requests, 0% competitor coverage.',
        },
      ],
      insights: ['Top gap identified in demo dataset.'],
      recent_analyses: [],
    });

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByText('Products Analysed')).toBeInTheDocument());
    expect(screen.getByText('8')).toBeInTheDocument();
    expect(screen.getByText('$345.50')).toBeInTheDocument();
    expect(screen.getByText('Removable Battery')).toBeInTheDocument();
    expect(screen.getByText(/Includes 8 Demo Record/i)).toBeInTheDocument();
  });

  it('shows error banner when dashboard API fails', async () => {
    api.getCategories.mockResolvedValue([]);
    api.getDashboard.mockRejectedValue(new Error('Backend unreachable'));

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Backend unreachable'));
  });
});
