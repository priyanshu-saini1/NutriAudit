import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';

import { HomePage } from '@/pages/HomePage';

function renderHome() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('HomePage UX and input methods', () => {
  it('renders Enter Code and Scan Camera tabs, example chips, manual entry, and 5 checks', () => {
    renderHome();

    expect(screen.getByRole('tab', { name: /Enter Code/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Scan Camera/i })).toBeInTheDocument();
    expect(screen.getByText(/5 Quick Checks on Every Food Pack/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /No barcode\? Enter ingredients manually/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Glucose Biscuits/i })).toBeInTheDocument();
  });

  it('validates numeric barcode format and warns on mistyped GTIN check digit', () => {
    renderHome();

    const input = screen.getByLabelText(/Barcode Number on Pack/i);
    fireEvent.change(input, { target: { value: '123' } });
    fireEvent.click(screen.getByRole('button', { name: /Check Product/i }));

    expect(screen.getByRole('alert')).toHaveTextContent(/8 to 14 numbers/i);

    // Valid EAN-13 length with wrong check digit triggers non-blocking advisory warning
    fireEvent.change(input, { target: { value: '8901058000291' } });
    expect(screen.getByText(/check digit looks unusual/i)).toBeInTheDocument();
  });

  it('opens manual ingredient form and validates empty submission', () => {
    renderHome();

    fireEvent.click(
      screen.getByRole('button', { name: /No barcode\? Enter ingredients manually/i }),
    );
    expect(screen.getByRole('dialog', { name: /Check Ingredients Manually/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Analyze Ingredients/i }));
    expect(screen.getByRole('alert')).toHaveTextContent(/copy in the ingredients list/i);
  });
});
