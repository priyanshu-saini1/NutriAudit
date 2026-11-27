import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';

import { ClaimFlag } from '@/components/audit/ClaimFlag';
import { NOVABadge } from '@/components/audit/NOVABadge';
import { RealitySummaryCard } from '@/components/audit/RealitySummaryCard';
import { SugarAliasAlert } from '@/components/audit/SugarAliasAlert';
import * as api from '@/lib/api';
import { AuditPage } from '@/pages/AuditPage';
import type { AuditResult } from '@/types/audit';

describe('NOVABadge', () => {
  it('renders NOVA 4 alert styling, evidence chips, and aria label', () => {
    render(
      <NOVABadge
        nova={{
          group: 4,
          label: 'Ultra-processed',
          evidence: ['E471', 'maltodextrin'],
          confidence: 1.0,
        }}
      />,
    );

    expect(screen.getByRole('status')).toHaveAttribute(
      'aria-label',
      'NOVA Group 4: Ultra-processed',
    );
    expect(screen.getByText('E471')).toBeInTheDocument();
    expect(screen.getByText('maltodextrin')).toBeInTheDocument();
    expect(screen.getByText('100% conf')).toBeInTheDocument();
  });
});

describe('ClaimFlag', () => {
  it('renders MISLEADING badge for FALSE claim verdict', () => {
    render(
      <ClaimFlag
        item={{
          claim: 'No Added Sugar',
          verdict: 'FALSE',
          reason: 'Hidden sweetening agents found in ingredients: maltodextrin.',
        }}
      />,
    );

    expect(screen.getByText('MISLEADING')).toBeInTheDocument();
    expect(screen.getByText(/maltodextrin/i)).toBeInTheDocument();
  });
});

describe('RealitySummaryCard', () => {
  it('displays verdict badge, teaspoons per 100ml, top 3 ingredients, and veg mark', () => {
    render(
      <RealitySummaryCard
        reality={{
          verdict: 'avoid',
          verdict_label: 'High Concern — Avoid Daily Use',
          verdict_reason: 'Ultra-processed (NOVA 4) · 2 high-concern additives · High liquid sugar',
          is_beverage: true,
          unit_basis: '100ml',
          sugar_teaspoons: 3.9,
          sugar_severity: 'high',
          fat_severity: 'none',
          sat_fat_severity: 'none',
          sodium_severity: 'none',
          top_ingredients: ['water', 'mango pulp (19.5%)', 'sugar'],
          veg_status: 'veg',
          veg_note: null,
        }}
      />,
    );

    expect(screen.getByText('High Concern — Avoid Daily Use')).toBeInTheDocument();
    expect(screen.getByText('3.9')).toBeInTheDocument();
    expect(screen.getByText(/Sugar \/ 100ml/i)).toBeInTheDocument();
    expect(screen.getByText('mango pulp (19.5%)')).toBeInTheDocument();
    expect(screen.getByLabelText('Vegetarian')).toBeInTheDocument();
  });
});

describe('SugarAliasAlert severity icons', () => {
  it('shows red threshold alert instead of green checkmark when liquid sugar is >11.25g/100ml', () => {
    render(
      <SugarAliasAlert
        sugars={{ total_g: 15.5, aliases_found: [] }}
        unitBasis="100ml"
        sugarSeverity="high"
      />,
    );

    expect(screen.getByText('15.5 g / 100ml')).toBeInTheDocument();
    expect(screen.getByText(/exceeds the 11.25g red threshold/i)).toBeInTheDocument();
    expect(screen.queryByText(/Low sugar/i)).not.toBeInTheDocument();
  });
});

describe('AuditPage compact layout & zero dead space', () => {
  it('hides claim audit when empty, removes MacroChart, and collapses 0 allergens to one line', async () => {
    const frootiAudit: AuditResult = {
      schema_version: 2,
      product: {
        barcode: '8902579103057',
        product_name: 'Frooti',
        brands: 'Parle',
        ingredients_text: 'water, mango pulp (19.5%), sugar',
        category_tag: 'en:beverages',
        image_url: null,
        nova_group: 4,
        source: 'off_in',
        nutriments: { 'energy-kcal_100g': 65, sugars_100g: 15.5 },
        allergens_tags: [],
        labels_tags: [],
      },
      reality: {
        verdict: 'avoid',
        verdict_label: 'High Concern — Avoid Daily Use',
        verdict_reason: 'Ultra-processed (NOVA 4) · High liquid sugar',
        is_beverage: true,
        unit_basis: '100ml',
        sugar_teaspoons: 3.9,
        sugar_severity: 'high',
        fat_severity: 'none',
        sat_fat_severity: 'none',
        sodium_severity: 'none',
        top_ingredients: ['water', 'mango pulp (19.5%)', 'sugar'],
        veg_status: 'veg',
        veg_note: null,
      },
      nova: { group: 4, label: 'Ultra-processed', evidence: ['E110'], confidence: 1 },
      sugars: { total_g: 15.5, aliases_found: [] },
      additives: [],
      allergens: [],
      macros: {
        energy_kcal: 65,
        fat_g: 0,
        saturated_fat_g: null,
        carbs_g: null,
        sugars_g: 15.5,
        fiber_g: null,
        proteins_g: 0,
        salt_g: null,
        sodium_mg: 21,
      },
      claims: [],
      audit_confidence: 1,
    };

    vi.spyOn(api, 'runProductAudit').mockResolvedValueOnce(frootiAudit);

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={['/audit/8902579103057']}>
          <Routes>
            <Route path="/audit/:barcode" element={<AuditPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(await screen.findByText('Frooti')).toBeInTheDocument();
    expect(screen.queryByText(/Open Food Facts India/i)).not.toBeInTheDocument();
    expect(screen.getByText(/Nutrition Profile \(per 100ml\)/i)).toBeInTheDocument();
    expect(screen.queryByText(/Macro Weight Distribution/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Front-of-Pack Claim Audit/i)).not.toBeInTheDocument();
    expect(screen.getByText(/None flagged/i)).toBeInTheDocument();
    expect(screen.queryByText(/Gluten \/ Wheat/i)).not.toBeInTheDocument();
  });
});
