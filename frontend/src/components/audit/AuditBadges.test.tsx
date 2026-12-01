import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';

import { AdditivesCard } from '@/components/audit/AdditivesCard';
import { ClaimFlag } from '@/components/audit/ClaimFlag';
import { NOVABadge } from '@/components/audit/NOVABadge';
import { NutritionProfileCard } from '@/components/audit/NutritionProfileCard';
import { RealitySummaryCard } from '@/components/audit/RealitySummaryCard';
import { SugarAliasAlert } from '@/components/audit/SugarAliasAlert';
import { GlossaryTooltip } from '@/components/ui/GlossaryTooltip';
import * as api from '@/lib/api';
import { AuditPage } from '@/pages/AuditPage';
import type { AuditResult } from '@/types/audit';

describe('NOVABadge', () => {
  it('renders NOVA 4 alert styling, friendly confidence pill, and aria label', () => {
    render(
      <NOVABadge
        nova={{
          group: 4,
          label: 'Ultra-processed',
          evidence: ['E471', 'Maltodextrin'],
          confidence: 1.0,
        }}
        confidenceTier="high"
      />,
    );

    expect(screen.getByRole('status')).toHaveAttribute(
      'aria-label',
      'NOVA Group 4: Ultra-processed',
    );
    expect(screen.getByText('E471')).toBeInTheDocument();
    expect(screen.getByText('Maltodextrin')).toBeInTheDocument();
    expect(screen.getByText('High data confidence')).toBeInTheDocument();
  });
});

describe('GlossaryTooltip', () => {
  it('opens plain-English definition dialog on click and closes on Escape', () => {
    render(<GlossaryTooltip termKey="nova" />);

    const btn = screen.getByRole('button', { name: /What is NOVA Processing Level/i });
    fireEvent.click(btn);
    expect(screen.getByRole('dialog')).toHaveTextContent(/Monteiro et al/i);

    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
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
  it('displays verdict, plain summary, breakdown drawer, and tri-state dietary mark', () => {
    render(
      <RealitySummaryCard
        reality={{
          verdict: 'limit',
          verdict_label: 'Moderate Concern — Enjoy in Moderation',
          verdict_reason: 'Ultra-processed (NOVA 4)',
          plain_summary: 'Mostly noodles and palm oil. Main watch-outs: high sodium.',
          is_beverage: false,
          unit_basis: '100g',
          sugar_teaspoons: 0.5,
          sugar_severity: 'none',
          fat_severity: 'medium',
          sat_fat_severity: 'high',
          sodium_severity: 'high',
          top_ingredients: ['Wheat flour', 'Palm oil', 'Salt'],
          veg_status: 'ambiguous',
          veg_note: 'Check green/brown dot on pack (E635 can come from plant or animal sources).',
          verdict_breakdown: [
            {
              label: 'Sodium',
              observed: '1000mg / 100g',
              threshold: 'High > 600mg / 100g',
              severity: 'high',
              impact: 'Frequent high-sodium intake strains blood pressure over time.',
              source: 'WHO / FSSAI',
            },
          ],
        }}
      />,
    );

    expect(screen.getByText(/Mostly noodles and palm oil/i)).toBeInTheDocument();
    expect(screen.getByText('Check pack symbol')).toBeInTheDocument();
    expect(screen.getByText(/Check green\/brown dot on pack/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Why this rating\?/i }));
    expect(screen.getByText('1000mg / 100g')).toBeInTheDocument();
  });
});

describe('SugarAliasAlert', () => {
  it('renders plain and alias sugars in ingredient order alongside teaspoon conversion', () => {
    render(
      <SugarAliasAlert
        sugars={{
          total_g: 25.5,
          aliases_found: ['invert sugar syrup'],
          plain_sugars: ['sugar'],
          sources_found: [
            { term: 'sugar', kind: 'plain' },
            { term: 'invert sugar syrup', kind: 'alias' },
          ],
        }}
        unitBasis="100g"
        sugarSeverity="high"
      />,
    );

    expect(screen.getByText('25.5 g / 100g')).toBeInTheDocument();
    expect(screen.getByText(/6.4 teaspoons/i)).toBeInTheDocument();
    expect(screen.getByText('Plain sugar')).toBeInTheDocument();
    expect(screen.getByText('Other sugar name')).toBeInTheDocument();
  });
});

describe('NutritionProfileCard', () => {
  it('switches between per 100g and per serving, and flags estimated sodium only when derived', () => {
    render(
      <NutritionProfileCard
        macros={{
          energy_kcal: 400,
          fat_g: 10,
          saturated_fat_g: 5,
          carbs_g: 70,
          sugars_g: 20,
          fiber_g: 5,
          proteins_g: 8,
          salt_g: 1.5,
          sodium_mg: 600,
          sodium_is_estimated: true,
        }}
        reality={{
          verdict: 'limit',
          verdict_label: 'Moderate Concern',
          verdict_reason: 'Moderate sugar',
          is_beverage: false,
          unit_basis: '100g',
          sugar_teaspoons: 5,
          sugar_severity: 'medium',
          fat_severity: 'medium',
          sat_fat_severity: 'medium',
          sodium_severity: 'medium',
          top_ingredients: [],
          veg_status: 'veg',
          veg_note: null,
        }}
        portions={{
          per_100: {
            label: 'Per 100g',
            amount_g_or_ml: 100,
            energy_kcal: 400,
            fat_g: 10,
            saturated_fat_g: 5,
            carbs_g: 70,
            sugars_g: 20,
            fiber_g: 5,
            proteins_g: 8,
            salt_g: 1.5,
            sodium_mg: 600,
            sugar_teaspoons: 5,
            estimated_from_100g: false,
          },
          per_serving: {
            label: 'Per serving (25g)',
            amount_g_or_ml: 25,
            energy_kcal: 100,
            fat_g: 2.5,
            saturated_fat_g: 1.3,
            carbs_g: 17.5,
            sugars_g: 5,
            fiber_g: 1.3,
            proteins_g: 2,
            salt_g: 0.38,
            sodium_mg: 150,
            sugar_teaspoons: 1.3,
            estimated_from_100g: true,
          },
          per_pack: null,
          serving_size_label: '25g',
          serving_source: 'calculated_from_100g',
          package_size_label: null,
        }}
      />,
    );

    expect(screen.getByText('Estimated from salt')).toBeInTheDocument();
    expect(screen.getByText('400 kcal')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Per serving \(25g\)/i }));
    expect(screen.getByText('100 kcal')).toBeInTheDocument();
  });
});

describe('AdditivesCard', () => {
  it('groups alternative additives, shows unknown additives, and expands Why details', () => {
    render(
      <AdditivesCard
        additives={[
          {
            ins: 'E471',
            name: 'Mono- and diglycerides',
            function: 'Emulsifier',
            concern: 'medium',
            note: null,
            why: 'Industrial fat-based emulsifier.',
            typical_uses: 'Biscuits, ice cream',
            source: 'EFSA / FSSAI',
            presence: 'alternative',
            alternative_group: 'alt-1',
          },
          {
            ins: 'E472',
            name: 'Esters of mono- and diglycerides',
            function: 'Emulsifier',
            concern: 'medium',
            note: null,
            presence: 'alternative',
            alternative_group: 'alt-1',
          },
          {
            ins: 'INS 999',
            name: 'Unlisted additive (INS 999)',
            function: 'Declared food additive',
            concern: 'unknown',
            note: 'Unknown additive: no data yet.',
            presence: 'confirmed',
          },
        ]}
        summary={{
          declared_count: 2,
          detected_count: 3,
          known_count: 2,
          unknown_codes: ['INS 999'],
          has_alternatives: true,
          reconciliation_note: 'Includes alternative and unmapped additive codes.',
        }}
      />,
    );

    expect(screen.getByText(/One of these \(pack does not specify which\)/i)).toBeInTheDocument();
    expect(screen.getByText('Unknown: no data yet')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /Why E471\?/i }));
    expect(screen.getByText(/Biscuits, ice cream/i)).toBeInTheDocument();
  });
});

describe('AuditPage full feature rendering', () => {
  it('always displays Front-of-Pack Claim Audit card even when no claims detected', async () => {
    const frootiAudit: AuditResult = {
      schema_version: 5,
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
        verdict_label: 'High Concern — Limit & Keep Occasional',
        verdict_reason: 'Ultra-processed (NOVA 4) · High liquid sugar',
        plain_summary: 'Mostly water, mango pulp, and sugar. Main watch-outs: very high sugar.',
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
      nova: { group: 4, label: 'Ultra-processed', evidence: ['Added flavouring'], confidence: 1 },
      sugars: {
        total_g: 15.5,
        aliases_found: [],
        plain_sugars: ['sugar'],
        sources_found: [{ term: 'sugar', kind: 'plain' }],
      },
      additives: [],
      allergens: [],
      may_contain_allergens: ['nuts'],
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
        sodium_is_estimated: false,
      },
      claims: [],
      claim_audit_status: 'none_detected',
      data_quality: {
        confidence_tier: 'high',
        confidence_score: 0.9,
        reason: 'Complete ingredients and nutrition facts.',
        has_ingredients: true,
        has_nutrition: true,
        warnings: [],
        is_partial: false,
      },
      audit_confidence: 0.9,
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
    expect(screen.getByText(/Front-of-Pack Claim Audit/i)).toBeInTheDocument();
    expect(screen.getByText(/No marketing health claims/i)).toBeInTheDocument();
    expect(screen.getByText(/May contain traces/i)).toBeInTheDocument();
    expect(screen.getByText('Serving size unknown')).toBeInTheDocument();
  });
});
