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

describe('HomePage strict input scope', () => {
  it('renders ONLY the 4 allowed lookup tabs and never demo samples or ingredient textarea', () => {
    renderHome();

    expect(screen.getByRole('tab', { name: /Search Product/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Barcode Number/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Camera Scan/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Upload Photo/i })).toBeInTheDocument();

    // Verify banned surfaces are completely absent
    expect(screen.queryByRole('textbox', { name: /ingredients/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/Demo Samples/i)).not.toBeInTheDocument();
  });

  it('validates numeric barcode format in Barcode Number tab', () => {
    renderHome();

    fireEvent.click(screen.getByRole('tab', { name: /Barcode Number/i }));
    const input = screen.getByLabelText(/EAN \/ UPC Barcode Number/i);
    fireEvent.change(input, { target: { value: '123' } });
    fireEvent.click(screen.getByRole('button', { name: /Audit Barcode/i }));

    expect(screen.getByRole('alert')).toHaveTextContent(/8–14 digit/i);
  });
});
