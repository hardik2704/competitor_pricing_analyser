/** PriceWatch AI — Compare Page: product comparison with competitor scraping + AI analysis */

import { useEffect, useState, useMemo } from 'react';
import {
    GitCompareArrows,
    Search,
    Clock,
    Loader2,
    AlertTriangle,
    CheckCircle2,
    XCircle,
    IndianRupee,
    TrendingUp,
    TrendingDown,
    Shield,
    Sparkles,
    ExternalLink,
    ChevronDown,
} from 'lucide-react';
import {
    api,
    CompareProductOption,
    DurationOption,
    CompareResult,
    CompetitorPriceData,
} from '../services/api';

export default function ComparePage() {
    // Dropdown state
    const [products, setProducts] = useState<CompareProductOption[]>([]);
    const [durations, setDurations] = useState<DurationOption[]>([]);
    const [selectedProduct, setSelectedProduct] = useState<number | null>(null);
    const [selectedDuration, setSelectedDuration] = useState<number>(12);
    const [searchTerm, setSearchTerm] = useState('');
    const [dropdownOpen, setDropdownOpen] = useState(false);

    // Comparison state
    const [loading, setLoading] = useState(false);
    const [loadingDropdown, setLoadingDropdown] = useState(true);
    const [result, setResult] = useState<CompareResult | null>(null);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        loadDropdownData();
    }, []);

    async function loadDropdownData() {
        setLoadingDropdown(true);
        try {
            const data = await api.getCompareProducts();
            setProducts(data.products);
            setDurations(data.durations);
        } catch (err) {
            console.error('Failed to load products:', err);
            setError('Failed to load product list');
        } finally {
            setLoadingDropdown(false);
        }
    }

    // Group products by category
    const groupedProducts = useMemo(() => {
        const filtered = products.filter(
            (p) =>
                p.label.toLowerCase().includes(searchTerm.toLowerCase()) ||
                p.category.toLowerCase().includes(searchTerm.toLowerCase())
        );
        const groups: Record<string, CompareProductOption[]> = {};
        for (const p of filtered) {
            if (!groups[p.category]) groups[p.category] = [];
            groups[p.category].push(p);
        }
        return groups;
    }, [products, searchTerm]);

    const selectedProductData = products.find((p) => p.id === selectedProduct);

    async function handleCompare() {
        if (!selectedProduct) return;
        setLoading(true);
        setError(null);
        setResult(null);
        try {
            const res = await api.runComparison(selectedProduct, selectedDuration);
            setResult(res);
        } catch (err: any) {
            setError(err.message || 'Comparison failed');
        } finally {
            setLoading(false);
        }
    }

    function formatPrice(n: number | null | undefined): string {
        if (n == null) return '—';
        return `₹${n.toLocaleString('en-IN')}`;
    }

    function getCompetitorColor(slug: string): string {
        const colors: Record<string, string> = {
            rentomojo: '#ff6b35',
            furlenco: '#8b5cf6',
            rentickle: '#06b6d4',
            cityfurnish: '#10b981',
        };
        return colors[slug] || '#94a3b8';
    }

    if (loadingDropdown) {
        return (
            <div className="loading-spinner">
                <div className="spinner" />
            </div>
        );
    }

    return (
        <>
            <div className="page-header">
                <div>
                    <h2>
                        <GitCompareArrows style={{ verticalAlign: 'middle', marginRight: 8 }} />
                        Compare This Product
                    </h2>
                    <p>
                        Select a RentBasket product to compare against RentoMojo, Furlenco,
                        Rentickle & CityFurnish with checkout-verified pricing.
                    </p>
                </div>
            </div>

            {/* ── Selection Controls ─────────────────────────── */}
            <div className="card" style={{ marginBottom: 24 }}>
                <div
                    style={{
                        display: 'grid',
                        gridTemplateColumns: '1fr auto auto',
                        gap: 16,
                        alignItems: 'end',
                    }}
                >
                    {/* Product Dropdown */}
                    <div style={{ position: 'relative' }}>
                        <label className="compare-label">Product</label>
                        <div
                            className="compare-select"
                            onClick={() => setDropdownOpen(!dropdownOpen)}
                        >
                            <Search size={14} style={{ opacity: 0.5 }} />
                            {dropdownOpen ? (
                                <input
                                    autoFocus
                                    className="compare-search-input"
                                    placeholder="Search products..."
                                    value={searchTerm}
                                    onChange={(e) => setSearchTerm(e.target.value)}
                                    onClick={(e) => e.stopPropagation()}
                                />
                            ) : (
                                <span style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                    {selectedProductData?.label || 'Select a product...'}
                                </span>
                            )}
                            <ChevronDown
                                size={14}
                                style={{
                                    transition: 'transform 0.2s',
                                    transform: dropdownOpen ? 'rotate(180deg)' : 'none',
                                }}
                            />
                        </div>

                        {dropdownOpen && (
                            <div className="compare-dropdown">
                                {Object.entries(groupedProducts).length === 0 && (
                                    <div className="compare-dropdown-empty">No products found</div>
                                )}
                                {Object.entries(groupedProducts)
                                    .sort(([a], [b]) => a.localeCompare(b))
                                    .map(([category, items]) => (
                                        <div key={category}>
                                            <div className="compare-dropdown-category">{category}</div>
                                            {items.map((p) => (
                                                <div
                                                    key={p.id}
                                                    className={`compare-dropdown-item ${p.id === selectedProduct ? 'selected' : ''
                                                        } ${!p.trackable ? 'disabled' : ''}`}
                                                    onClick={() => {
                                                        if (!p.trackable) return;
                                                        setSelectedProduct(p.id);
                                                        setDropdownOpen(false);
                                                        setSearchTerm('');
                                                    }}
                                                >
                                                    <span>{p.label}</span>
                                                    {!p.trackable && (
                                                        <span className="compare-badge-disabled">
                                                            No mapping
                                                        </span>
                                                    )}
                                                </div>
                                            ))}
                                        </div>
                                    ))}
                            </div>
                        )}
                    </div>

                    {/* Duration Selector */}
                    <div>
                        <label className="compare-label">Duration</label>
                        <div className="compare-duration-group">
                            {durations.map((d) => (
                                <button
                                    key={d.value}
                                    className={`compare-duration-btn ${selectedDuration === d.value ? 'active' : ''
                                        }`}
                                    onClick={() => setSelectedDuration(d.value)}
                                >
                                    <Clock size={12} />
                                    {d.label}
                                </button>
                            ))}
                        </div>
                    </div>

                    {/* Compare Button */}
                    <button
                        className="btn btn-primary"
                        onClick={handleCompare}
                        disabled={!selectedProduct || loading}
                        style={{ height: 42 }}
                    >
                        {loading ? (
                            <>
                                <Loader2 size={14} className="spinning" />
                                Comparing...
                            </>
                        ) : (
                            <>
                                <GitCompareArrows size={14} />
                                Compare Now
                            </>
                        )}
                    </button>
                </div>

                {/* RentBasket Preview */}
                {selectedProductData && (
                    <div className="compare-rb-preview">
                        <span className="compare-rb-label">
                            <IndianRupee size={12} /> RentBasket Price:
                        </span>
                        {[3, 6, 9, 12].map((dur) => (
                            <span
                                key={dur}
                                className={`compare-rb-price ${dur === selectedDuration ? 'active' : ''}`}
                            >
                                {dur}mo: {formatPrice(selectedProductData.rentbasket_prices[dur])}
                            </span>
                        ))}
                    </div>
                )}
            </div>

            {/* ── Loading State ──────────────────────────────── */}
            {loading && (
                <div className="card" style={{ textAlign: 'center', padding: '48px 24px' }}>
                    <Loader2 size={48} className="spinning" style={{ color: 'var(--accent)', marginBottom: 16 }} />
                    <h3 style={{ marginBottom: 8 }}>Scraping Competitor Prices...</h3>
                    <p style={{ opacity: 0.6 }}>
                        Navigating competitor sites, extracting checkout-verified prices, and running
                        AI analysis. This may take 1–3 minutes.
                    </p>
                </div>
            )}

            {/* ── Error State ───────────────────────────────── */}
            {error && (
                <div className="card" style={{ borderLeft: '3px solid var(--danger)' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: 'var(--danger)' }}>
                        <AlertTriangle size={16} />
                        <strong>Comparison Failed</strong>
                    </div>
                    <p style={{ marginTop: 8, opacity: 0.7 }}>{error}</p>
                </div>
            )}

            {/* ── Results ────────────────────────────────────── */}
            {result && (
                <>
                    {/* Summary Bar */}
                    <div className="compare-summary-bar">
                        <div className="compare-summary-item">
                            <span className="compare-summary-label">Product</span>
                            <span className="compare-summary-value">{result.product_name}</span>
                        </div>
                        <div className="compare-summary-item">
                            <span className="compare-summary-label">Duration</span>
                            <span className="compare-summary-value">{result.duration_months} months</span>
                        </div>
                        <div className="compare-summary-item">
                            <span className="compare-summary-label">RentBasket Price</span>
                            <span className="compare-summary-value emerald">
                                {formatPrice(result.rentbasket.monthly_price)}/mo
                            </span>
                        </div>
                        <div className="compare-summary-item">
                            <span className="compare-summary-label">Total ({result.duration_months}mo)</span>
                            <span className="compare-summary-value">
                                {formatPrice(result.rentbasket.estimated_total)}
                            </span>
                        </div>
                    </div>

                    {/* Competitor Cards */}
                    <div className="section-header" style={{ marginTop: 24 }}>
                        <h3>Competitor Breakdown</h3>
                    </div>
                    <div
                        style={{
                            display: 'grid',
                            gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
                            gap: 16,
                            marginBottom: 24,
                        }}
                    >
                        {result.competitors.map((comp) => (
                            <CompetitorResultCard
                                key={comp.competitor_slug}
                                comp={comp}
                                rbPrice={result.rentbasket.monthly_price}
                                formatPrice={formatPrice}
                                color={getCompetitorColor(comp.competitor_slug)}
                            />
                        ))}
                    </div>

                    {/* AI Analysis */}
                    {result.ai_analysis && (
                        <AIAnalysisPanel analysis={result.ai_analysis} />
                    )}
                </>
            )}

            <style>{`
                .spinning { animation: spin 1s linear infinite; }
                .compare-label {
                    display: block; font-size: 0.75rem; font-weight: 600;
                    text-transform: uppercase; letter-spacing: 0.05em;
                    color: var(--text-secondary); margin-bottom: 6px;
                }
                .compare-select {
                    display: flex; align-items: center; gap: 8px;
                    padding: 10px 14px; border-radius: 10px;
                    background: var(--bg-secondary); border: 1px solid var(--border);
                    cursor: pointer; min-width: 300px; font-size: 0.9rem;
                    transition: border-color 0.2s;
                }
                .compare-select:hover { border-color: var(--accent); }
                .compare-search-input {
                    flex: 1; background: transparent; border: none; outline: none;
                    color: var(--text-primary); font-size: 0.9rem;
                }
                .compare-dropdown {
                    position: absolute; top: calc(100% + 4px); left: 0; right: 0;
                    background: var(--bg-card); border: 1px solid var(--border);
                    border-radius: 10px; max-height: 320px; overflow-y: auto;
                    z-index: 50; box-shadow: 0 12px 40px rgba(0,0,0,0.3);
                }
                .compare-dropdown-category {
                    font-size: 0.7rem; font-weight: 700; text-transform: uppercase;
                    letter-spacing: 0.08em; color: var(--accent);
                    padding: 10px 14px 4px; position: sticky; top: 0;
                    background: var(--bg-card);
                }
                .compare-dropdown-item {
                    padding: 8px 14px; cursor: pointer; font-size: 0.85rem;
                    display: flex; justify-content: space-between; align-items: center;
                    transition: background 0.15s;
                }
                .compare-dropdown-item:hover { background: var(--bg-secondary); }
                .compare-dropdown-item.selected { background: rgba(99,102,241,0.15); color: var(--accent); }
                .compare-dropdown-item.disabled { opacity: 0.4; cursor: not-allowed; }
                .compare-dropdown-empty { padding: 16px; text-align: center; opacity: 0.5; }
                .compare-badge-disabled {
                    font-size: 0.65rem; padding: 2px 6px; border-radius: 4px;
                    background: var(--bg-secondary); color: var(--text-secondary);
                }
                .compare-duration-group { display: flex; gap: 4px; }
                .compare-duration-btn {
                    display: flex; align-items: center; gap: 4px;
                    padding: 10px 14px; border-radius: 8px; font-size: 0.8rem;
                    font-weight: 500; border: 1px solid var(--border);
                    background: var(--bg-secondary); color: var(--text-secondary);
                    cursor: pointer; transition: all 0.2s;
                }
                .compare-duration-btn:hover { border-color: var(--accent); }
                .compare-duration-btn.active {
                    background: var(--accent); color: white; border-color: var(--accent);
                }
                .compare-rb-preview {
                    display: flex; align-items: center; gap: 12px;
                    margin-top: 12px; padding: 10px 14px;
                    background: rgba(16,185,129,0.08); border-radius: 8px;
                    font-size: 0.82rem;
                }
                .compare-rb-label { font-weight: 600; color: var(--emerald); display: flex; align-items: center; gap: 4px; }
                .compare-rb-price { color: var(--text-secondary); }
                .compare-rb-price.active { color: var(--emerald); font-weight: 700; }
                .compare-summary-bar {
                    display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px;
                    padding: 20px; background: var(--bg-card); border-radius: 12px;
                    border: 1px solid var(--border);
                }
                .compare-summary-item { text-align: center; }
                .compare-summary-label {
                    display: block; font-size: 0.7rem; text-transform: uppercase;
                    letter-spacing: 0.05em; color: var(--text-secondary); margin-bottom: 4px;
                }
                .compare-summary-value { font-size: 1.1rem; font-weight: 700; color: var(--text-primary); }
                .compare-summary-value.emerald { color: var(--emerald); }
                .compare-comp-card {
                    background: var(--bg-card); border: 1px solid var(--border);
                    border-radius: 12px; padding: 20px; transition: transform 0.2s, box-shadow 0.2s;
                }
                .compare-comp-card:hover { transform: translateY(-2px); box-shadow: 0 8px 32px rgba(0,0,0,0.2); }
                .compare-comp-header {
                    display: flex; justify-content: space-between; align-items: center;
                    margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px solid var(--border);
                }
                .compare-comp-name { font-weight: 700; font-size: 1rem; }
                .compare-comp-badge {
                    font-size: 0.65rem; padding: 2px 8px; border-radius: 4px;
                    font-weight: 600;
                }
                .compare-price-row {
                    display: flex; justify-content: space-between; padding: 4px 0;
                    font-size: 0.82rem;
                }
                .compare-price-label { color: var(--text-secondary); }
                .compare-price-value { font-weight: 600; }
                .compare-price-value.highlight { color: var(--accent); font-size: 1rem; }
                .compare-diff {
                    display: flex; align-items: center; gap: 4px;
                    padding: 8px 12px; border-radius: 8px; margin-top: 12px;
                    font-size: 0.82rem; font-weight: 600;
                }
                .compare-diff.cheaper { background: rgba(16,185,129,0.1); color: var(--emerald); }
                .compare-diff.expensive { background: rgba(239,68,68,0.1); color: var(--danger); }
                .compare-ai-panel {
                    background: var(--bg-card); border: 1px solid var(--border);
                    border-radius: 12px; padding: 24px; margin-top: 0;
                }
                .compare-ai-header {
                    display: flex; align-items: center; gap: 8px;
                    font-size: 1.1rem; font-weight: 700; margin-bottom: 16px;
                    color: var(--accent);
                }
                .compare-ai-grid {
                    display: grid; grid-template-columns: 1fr 1fr; gap: 16px;
                }
                .compare-ai-section {
                    padding: 16px; background: var(--bg-secondary);
                    border-radius: 8px;
                }
                .compare-ai-section h4 {
                    font-size: 0.75rem; text-transform: uppercase;
                    letter-spacing: 0.05em; color: var(--accent);
                    margin-bottom: 8px;
                }
                .compare-ai-section p, .compare-ai-section li {
                    font-size: 0.85rem; color: var(--text-secondary);
                    line-height: 1.5;
                }
                .compare-ai-section ul { padding-left: 16px; margin: 0; }
                .compare-match-bar {
                    height: 4px; border-radius: 2px; background: var(--bg-secondary);
                    margin-top: 8px; overflow: hidden;
                }
                .compare-match-fill { height: 100%; border-radius: 2px; transition: width 0.6s ease; }
            `}</style>
        </>
    );
}


/* ── Competitor Result Card ──────────────────────────── */

function CompetitorResultCard({
    comp,
    rbPrice,
    formatPrice,
    color,
}: {
    comp: CompetitorPriceData;
    rbPrice: number;
    formatPrice: (n: number | null | undefined) => string;
    color: string;
}) {
    const monthly = comp.total_monthly_ongoing;
    const diff = monthly != null ? monthly - rbPrice : null;
    const diffPct = diff != null && rbPrice > 0 ? ((diff / rbPrice) * 100).toFixed(1) : null;

    return (
        <div className="compare-comp-card" style={{ borderTop: `3px solid ${color}` }}>
            <div className="compare-comp-header">
                <span className="compare-comp-name" style={{ color }}>
                    {comp.competitor_name}
                </span>
                {comp.is_product_available ? (
                    comp.is_checkout_verified ? (
                        <span
                            className="compare-comp-badge"
                            style={{ background: 'rgba(16,185,129,0.15)', color: 'var(--emerald)' }}
                        >
                            <CheckCircle2 size={10} style={{ verticalAlign: 'middle' }} /> Verified
                        </span>
                    ) : (
                        <span
                            className="compare-comp-badge"
                            style={{ background: 'rgba(245,158,11,0.15)', color: 'var(--amber)' }}
                        >
                            Estimate
                        </span>
                    )
                ) : (
                    <span
                        className="compare-comp-badge"
                        style={{ background: 'rgba(239,68,68,0.15)', color: 'var(--danger)' }}
                    >
                        <XCircle size={10} style={{ verticalAlign: 'middle' }} /> Unavailable
                    </span>
                )}
            </div>

            {comp.error || !comp.is_product_available ? (
                <div style={{ opacity: 0.5, fontSize: '0.85rem', textAlign: 'center', padding: 16 }}>
                    {comp.error || 'Product not available'}
                </div>
            ) : (
                <>
                    {comp.matched_product_name && (
                        <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: 8 }}>
                            Matched: <em>{comp.matched_product_name}</em>
                        </div>
                    )}

                    <div className="compare-price-row">
                        <span className="compare-price-label">Listed Price</span>
                        <span className="compare-price-value">{formatPrice(comp.surface_price)}/mo</span>
                    </div>
                    <div className="compare-price-row">
                        <span className="compare-price-label">Base Rent</span>
                        <span className="compare-price-value">{formatPrice(comp.base_monthly_rent)}/mo</span>
                    </div>
                    <div className="compare-price-row">
                        <span className="compare-price-label">GST ({comp.gst_pct ?? 18}%)</span>
                        <span className="compare-price-value">{formatPrice(comp.gst_amount)}</span>
                    </div>
                    {(comp.insurance_fee ?? 0) > 0 && (
                        <div className="compare-price-row">
                            <span className="compare-price-label">Insurance</span>
                            <span className="compare-price-value">{formatPrice(comp.insurance_fee)}/mo</span>
                        </div>
                    )}
                    <div className="compare-price-row">
                        <span className="compare-price-label">
                            <Shield size={10} /> Security Deposit
                        </span>
                        <span className="compare-price-value">{formatPrice(comp.security_deposit)}</span>
                    </div>
                    {(comp.delivery_fee ?? 0) > 0 && (
                        <div className="compare-price-row">
                            <span className="compare-price-label">Delivery Fee</span>
                            <span className="compare-price-value">{formatPrice(comp.delivery_fee)}</span>
                        </div>
                    )}

                    <div
                        className="compare-price-row"
                        style={{ marginTop: 8, paddingTop: 8, borderTop: '1px solid var(--border)' }}
                    >
                        <span className="compare-price-label" style={{ fontWeight: 700 }}>
                            TRUE Monthly
                        </span>
                        <span className="compare-price-value highlight">{formatPrice(monthly)}/mo</span>
                    </div>

                    {diff != null && (
                        <div className={`compare-diff ${diff > 0 ? 'expensive' : 'cheaper'}`}>
                            {diff > 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
                            {diff > 0
                                ? `₹${diff.toFixed(0)} more than RentBasket (+${diffPct}%)`
                                : `₹${Math.abs(diff).toFixed(0)} cheaper than RentBasket (${diffPct}%)`}
                        </div>
                    )}

                    {/* Match confidence bar */}
                    <div style={{ marginTop: 12 }}>
                        <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>
                            Match Confidence: {(comp.match_confidence * 100).toFixed(0)}%
                        </div>
                        <div className="compare-match-bar">
                            <div
                                className="compare-match-fill"
                                style={{
                                    width: `${comp.match_confidence * 100}%`,
                                    background: color,
                                }}
                            />
                        </div>
                    </div>

                    {comp.source_url && (
                        <a
                            href={comp.source_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: 4,
                                fontSize: '0.75rem',
                                color: 'var(--accent)',
                                marginTop: 8,
                                textDecoration: 'none',
                            }}
                        >
                            <ExternalLink size={10} /> View on site
                        </a>
                    )}
                </>
            )}
        </div>
    );
}


/* ── AI Analysis Panel ───────────────────────────────── */

function AIAnalysisPanel({ analysis }: { analysis: Record<string, any> }) {
    return (
        <div className="compare-ai-panel">
            <div className="compare-ai-header">
                <Sparkles size={20} />
                AI Pricing Analysis
            </div>

            {analysis.action_summary && (
                <div
                    style={{
                        padding: '12px 16px',
                        background: analysis.immediate_action_needed
                            ? 'rgba(239,68,68,0.1)'
                            : 'rgba(16,185,129,0.1)',
                        borderRadius: 8,
                        marginBottom: 16,
                        fontSize: '0.9rem',
                        fontWeight: 600,
                        color: analysis.immediate_action_needed ? 'var(--danger)' : 'var(--emerald)',
                    }}
                >
                    {analysis.immediate_action_needed && (
                        <AlertTriangle size={14} style={{ verticalAlign: 'middle', marginRight: 6 }} />
                    )}
                    {analysis.action_summary}
                </div>
            )}

            <div className="compare-ai-grid">
                {analysis.rentbasket_position && (
                    <div className="compare-ai-section">
                        <h4>RentBasket Position</h4>
                        <p>
                            <strong>Rank:</strong>{' '}
                            {analysis.rentbasket_position.rank_label || `#${analysis.rentbasket_position.rank}`}
                        </p>
                        {analysis.rentbasket_position.hidden_fee_advantage && (
                            <p>{analysis.rentbasket_position.hidden_fee_advantage}</p>
                        )}
                    </div>
                )}

                {analysis.rentbasket_recommendations && analysis.rentbasket_recommendations.length > 0 && (
                    <div className="compare-ai-section">
                        <h4>Recommendations</h4>
                        <ul>
                            {analysis.rentbasket_recommendations.map((rec: any, i: number) => (
                                <li key={i}>
                                    <strong>[{rec.priority}]</strong> {rec.action}
                                </li>
                            ))}
                        </ul>
                    </div>
                )}

                {analysis.marketing_angles && analysis.marketing_angles.length > 0 && (
                    <div className="compare-ai-section">
                        <h4>Marketing Angles</h4>
                        <ul>
                            {analysis.marketing_angles.map((angle: string, i: number) => (
                                <li key={i}>{angle}</li>
                            ))}
                        </ul>
                    </div>
                )}

                {analysis.duration_insight && (
                    <div className="compare-ai-section">
                        <h4>Duration Insight</h4>
                        <p>{analysis.duration_insight}</p>
                    </div>
                )}

                {analysis.data_quality_note && (
                    <div className="compare-ai-section" style={{ gridColumn: '1 / -1' }}>
                        <h4>Data Quality</h4>
                        <p>{analysis.data_quality_note}</p>
                    </div>
                )}
            </div>
        </div>
    );
}
