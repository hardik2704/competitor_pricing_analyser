/** PriceWatch AI — API service layer */

const API_BASE = 'http://localhost:8000/api';

async function fetchJSON<T>(path: string, options?: RequestInit): Promise<T> {
    const res = await fetch(`${API_BASE}${path}`, {
        headers: { 'Content-Type': 'application/json' },
        ...options,
    });
    if (!res.ok) throw new Error(`API error: ${res.status} ${res.statusText}`);
    return res.json();
}

// ── Types ────────────────────────────────────────────────────

export interface Competitor {
    id: number;
    name: string;
    url: string;
    platform: string;
    frequency_mins: number;
    duration_plans: number[];
    checkout_start_url: string | null;
    active: boolean;
    created_at: string;
    updated_at: string;
}

export interface SurfacePrice {
    id: number;
    competitor_id: number;
    product_name: string;
    product_url: string | null;
    category: string | null;
    listed_price: number;
    rental_duration_months: number | null;
    city: string;
    scraped_at: string;
    scrape_status: string;
}

export interface CompetitorCard {
    competitor: Competitor;
    product_count: number;
    avg_surface_price: number | null;
    min_surface_price: number | null;
    max_surface_price: number | null;
    avg_checkout_price: number | null;
    checkout_gap_pct: number | null;
    last_scraped: string | null;
    latest_prices: SurfacePrice[];
}

export interface DashboardKPIs {
    total_competitors: number;
    total_products_tracked: number;
    cheapest_surface_price: number | null;
    cheapest_competitor: string | null;
    avg_price_across_market: number | null;
    total_price_changes_today: number;
    active_alerts: number;
}

export interface PriceChange {
    id: number;
    competitor_id: number;
    product_name: string;
    rental_duration_months: number | null;
    change_type: string;
    old_value: number;
    new_value: number;
    delta_pct: number;
    detected_at: string;
}

// ── Compare Types ────────────────────────────────────────────

export interface CompareProductOption {
    id: number;
    label: string;
    category: string;
    trackable: boolean;
    rentbasket_prices: Record<number, number>;
}

export interface DurationOption {
    value: number;
    label: string;
}

export interface CompareDropdownData {
    products: CompareProductOption[];
    durations: DurationOption[];
}

export interface CompetitorPriceData {
    competitor_slug: string;
    competitor_name: string;
    duration_months: number;
    surface_price: number | null;
    surface_price_label: string | null;
    base_monthly_rent: number | null;
    gst_amount: number | null;
    gst_pct: number | null;
    insurance_fee: number | null;
    security_deposit: number | null;
    delivery_fee: number | null;
    other_fees: Array<{ label: string; amount: number }>;
    total_first_month: number | null;
    total_monthly_ongoing: number | null;
    total_contract_value: number | null;
    matched_product_name: string | null;
    match_confidence: number;
    is_exact_match: boolean;
    match_notes: string | null;
    source_url: string | null;
    is_checkout_verified: boolean;
    is_product_available: boolean;
    error: string | null;
}

export interface RentBasketPriceData {
    product_id: number;
    product_name: string;
    duration_months: number;
    monthly_price: number;
    estimated_total: number;
}

export interface CompareResult {
    comparison_id: string;
    product_id: number;
    product_name: string;
    duration_months: number;
    rentbasket: RentBasketPriceData;
    competitors: CompetitorPriceData[];
    ai_analysis: Record<string, any> | null;
    created_at: string;
}
// ── Checkout / Cart Compare Types ────────────────────────────

export interface BillingBreakdown {
    competitor_slug: string;
    competitor_name: string;
    product_name: string;
    matched_product_name: string | null;
    duration_months: number;
    base_monthly_rent: number | null;
    gst_pct: number;
    gst_amount: number | null;
    insurance_fee: number | null;
    security_deposit: number | null;
    refundable_deposit: number | null;
    delivery_fee: number | null;
    installation_fee: number | null;
    platform_fee: number | null;
    other_fees: Array<{ label: string; amount: number }>;
    first_month_total: number | null;
    monthly_ongoing: number | null;
    total_contract_value: number | null;
    source_url: string | null;
    checkout_url: string | null;
    is_checkout_verified: boolean;
    cart_cleared: boolean;
    match_confidence: number;
    error: string | null;
}

export interface CheckoutResult {
    comparison_id: string;
    product_id: number;
    product_name: string;
    duration_months: number;
    rentbasket_monthly: number;
    rentbasket_rank: number;
    cheapest_competitor: string | null;
    breakdowns: Record<string, BillingBreakdown>;
    competitor_totals: Record<string, number>;
}

export interface CartCompareResult {
    comparison_id: string;
    items: Array<{ product_id: number; product_name: string; duration_months: number }>;
    rentbasket_total: number;
    competitor_carts: Record<string, BillingBreakdown[]>;
    competitor_totals: Record<string, number>;
    cheapest_competitor: string | null;
    rentbasket_rank: number;
    ai_analysis: string | null;
}

// ── API Calls ────────────────────────────────────────────────

export const api = {
    // Competitors
    getCompetitors: () => fetchJSON<Competitor[]>('/competitors/'),
    createCompetitor: (data: Partial<Competitor>) =>
        fetchJSON<Competitor>('/competitors/', { method: 'POST', body: JSON.stringify(data) }),
    updateCompetitor: (id: number, data: Partial<Competitor>) =>
        fetchJSON<Competitor>(`/competitors/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    deleteCompetitor: (id: number) =>
        fetchJSON<{ message: string }>(`/competitors/${id}`, { method: 'DELETE' }),

    // Dashboard
    getKPIs: () => fetchJSON<DashboardKPIs>('/dashboard/kpis'),
    getCompetitorCards: () => fetchJSON<CompetitorCard[]>('/dashboard/competitor-cards'),
    getQdrantStatus: () => fetchJSON<Record<string, any>>('/dashboard/qdrant-status'),

    // Prices
    getSurfacePrices: (competitorId?: number) => {
        const params = competitorId ? `?competitor_id=${competitorId}` : '';
        return fetchJSON<SurfacePrice[]>(`/prices/surface${params}`);
    },
    getLatestPrices: (competitorId?: number) => {
        const params = competitorId ? `?competitor_id=${competitorId}` : '';
        return fetchJSON<SurfacePrice[]>(`/prices/surface/latest${params}`);
    },
    getPriceChanges: (days = 7) =>
        fetchJSON<PriceChange[]>(`/prices/changes?days=${days}`),

    // Scraper
    triggerScrape: (competitorId?: number) => {
        const params = competitorId ? `?competitor_id=${competitorId}` : '';
        return fetchJSON<{ message: string }>(`/scraper/run${params}`, { method: 'POST' });
    },
    getScraperStatus: () => fetchJSON<Record<string, any>>('/scraper/status'),

    // Compare (Surface Price)
    getCompareProducts: () => fetchJSON<CompareDropdownData>('/compare/products'),
    runComparison: (productId: number, durationMonths: number, city = 'Delhi') =>
        fetchJSON<CompareResult>('/compare/run', {
            method: 'POST',
            body: JSON.stringify({
                product_id: productId,
                duration_months: durationMonths,
                city,
            }),
        }),

    // Checkout-Verified (Billing Breakdown)
    runCheckout: (productId: number, durationMonths: number, city = 'Delhi') =>
        fetchJSON<CheckoutResult>('/compare/checkout/run', {
            method: 'POST',
            body: JSON.stringify({
                product_id: productId,
                duration_months: durationMonths,
                city,
            }),
        }),

    // Cart Compare (Multi-Product Checkout)
    runCartCompare: (items: Array<{ product_id: number; duration_months: number }>, city = 'Delhi') =>
        fetchJSON<CartCompareResult>('/compare/checkout/cart', {
            method: 'POST',
            body: JSON.stringify({ items, city }),
        }),
};
