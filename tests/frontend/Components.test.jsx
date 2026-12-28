import React from 'react';
import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StatCard } from '../../frontend/src/components/StatCard';
import { DataBadge } from '../../frontend/src/components/DataBadge';
import { EmptyState, ErrorBanner } from '../../frontend/src/components/EmptyErrorState';

describe('Core UI Components', () => {
  it('renders StatCard with title, value, and subtitle', () => {
    render(<StatCard title="Average Price" value="$399.00" subtitle="Min $199 · Max $599" />);
    expect(screen.getByText('Average Price')).toBeInTheDocument();
    expect(screen.getByText('$399.00')).toBeInTheDocument();
    expect(screen.getByText('Min $199 · Max $599')).toBeInTheDocument();
  });

  it('renders DataBadge accurately for demo, uploaded, and custom labels', () => {
    const { rerender } = render(<DataBadge isDemo />);
    expect(screen.getByText('Demo Data')).toBeInTheDocument();
    rerender(<DataBadge sourceType="manual_upload" />);
    expect(screen.getByText('Uploaded')).toBeInTheDocument();
    rerender(<DataBadge label="high opportunity" />);
    expect(screen.getByText('high opportunity')).toBeInTheDocument();
  });

  it('renders ErrorBanner and EmptyState', () => {
    render(<ErrorBanner message="Database unavailable" />);
    expect(screen.getByRole('alert')).toHaveTextContent('Database unavailable');
    render(<EmptyState title="Nothing here" description="Try another filter." />);
    expect(screen.getByText('Nothing here')).toBeInTheDocument();
  });
});
