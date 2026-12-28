import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { ProductExplorerPage } from '../../frontend/src/pages/ProductExplorerPage';
import { api } from '../../frontend/src/services/api';

vi.mock('../../frontend/src/services/api', () => ({
  api: {
    getProducts: vi.fn(),
    getCategories: vi.fn(),
    getBrands: vi.fn(),
    getProduct: vi.fn(),
  },
}));

describe('ProductExplorerPage', () => {
  it('renders products table with demo badges and prices', async () => {
    api.getCategories.mockResolvedValue([{ id: 1, name: 'Smartphones' }]);
    api.getBrands.mockResolvedValue([{ id: 1, name: 'NovaTech (Demo)' }]);
    api.getProducts.mockResolvedValue([
      {
        id: 1,
        name: 'NovaPhone X1 (Demo)',
        category_name: 'Smartphones',
        brand_name: 'NovaTech (Demo)',
        latest_price: 499,
        avg_rating: 4.5,
        review_count: 2,
        is_demo: true,
        source_type: 'demo_sample',
      },
    ]);

    render(<ProductExplorerPage />);
    await waitFor(() => expect(screen.getByText('NovaPhone X1 (Demo)')).toBeInTheDocument());
    expect(screen.getByText('$499.00')).toBeInTheDocument();
    expect(screen.getByText('Demo Data')).toBeInTheDocument();
  });
});
