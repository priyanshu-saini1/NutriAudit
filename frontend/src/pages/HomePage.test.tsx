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
  it('renders ONLY Barcode Number and Camera Scan tabs with removed modes absent', () => {
    renderHome();

    expect(screen.getByRole('tab', { name: /Barcode Number/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /Camera Scan/i })).toBeInTheDocument();

    // Verify removed/banned surfaces are completely absent
    expect(screen.queryByRole('tab', { name: /Search Product/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('tab', { name: /Upload Photo/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('textbox', { name: /ingredients/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/Demo Samples/i)).not.toBeInTheDocument();
    expect(screen.getByText(/Five Forensic Label Checks/i)).toBeInTheDocument();
  });

  it('validates numeric barcode format in Barcode Number tab', () => {
    renderHome();

    const input = screen.getByLabelText(/EAN \/ UPC Barcode Number/i);
    fireEvent.change(input, { target: { value: '123' } });
    fireEvent.click(screen.getByRole('button', { name: /Audit Barcode/i }));

    expect(screen.getByRole('alert')).toHaveTextContent(/8–14 digit/i);
  });
});
