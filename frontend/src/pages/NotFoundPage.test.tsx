import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';

import { NotFoundPage } from '@/pages/NotFoundPage';

describe('NotFoundPage', () => {
  it('renders plain-English 404 guidance and back link', () => {
    render(
      <MemoryRouter>
        <NotFoundPage />
      </MemoryRouter>,
    );

    expect(screen.getByText(/Page Not Found/i)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /We Could Not Find That Page/i })).toBeInTheDocument();
    expect(screen.getByText(/8–14 digit barcode/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Back to Barcode Lookup/i })).toHaveAttribute(
      'href',
      '/',
    );
  });
});
