import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';

import { NotFoundPage } from '@/pages/NotFoundPage';

describe('NotFoundPage', () => {
  it('renders 404 guidance with accepted barcode formats and lookup link', () => {
    render(
      <MemoryRouter>
        <NotFoundPage />
      </MemoryRouter>,
    );

    expect(screen.getByText(/404 · Route Not Found/i)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /No Audit Report at This Address/i })).toBeInTheDocument();
    expect(screen.getByText(/EAN-13/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Return to Barcode Lookup/i })).toHaveAttribute('href', '/');
  });
});
