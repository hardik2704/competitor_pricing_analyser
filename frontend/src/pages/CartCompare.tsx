/** PriceWatch AI — Cart Compare Page: Multi-product checkout-verified billing comparison */

import { useEffect, useState, useMemo } from 'react';
import {
    ShoppingCart,
    Plus,
    Trash2,
    Search,
    Loader2,
    AlertTriangle,
    XCircle,
    IndianRupee,
    Shield,
    Sparkles,
    ChevronDown,
    Receipt,
    Truck,
    Lock,
    CreditCard,
    Trophy,
    Package,
    AlertCircle,
} from 'lucide-react';
import {
    api,
    CompareProductOption,
    DurationOption,
    CartCompareResult,
    BillingBreakdown,
} from '../services/api';

/* ─── Cart Item Type ──────────────────────────────────────── */
interface CartItem {
    id: string;
    product_id: number;
    product_name: string;
    duration_months: number;
    rentbasket_price: number;
}

/* ─── Competitor Colors ───────────────────────────────────── */
const COMP_COLORS: Record<string, { bg: string; text: string; border: string; glow: string }> = {
    rentbasket: { bg: 'rgba(34, 197, 94, 0.12)', text: '#22c55e', border: 'rgba(34, 197, 94, 0.3)', glow: '0 0 20px rgba(34,197,94,0.2)' },
    rentomojo: { bg: 'rgba(59, 130, 246, 0.12)', text: '#3b82f6', border: 'rgba(59, 130, 246, 0.3)', glow: '0 0 20px rgba(59,130,246,0.2)' },
    furlenco: { bg: 'rgba(168, 85, 247, 0.12)', text: '#a855f7', border: 'rgba(168, 85, 247, 0.3)', glow: '0 0 20px rgba(168,85,247,0.2)' },
    rentickle: { bg: 'rgba(249, 115, 22, 0.12)', text: '#f97316', border: 'rgba(249, 115, 22, 0.3)', glow: '0 0 20px rgba(249,115,22,0.2)' },
    cityfurnish: { bg: 'rgba(236, 72, 153, 0.12)', text: '#ec4899', border: 'rgba(236, 72, 153, 0.3)', glow: '0 0 20px rgba(236,72,153,0.2)' },
};

const COMP_NAMES: Record<string, string> = {
    rentbasket: 'RentBasket',
    rentomojo: 'RentoMojo',
    furlenco: 'Furlenco',
    rentickle: 'Rentickle',
    cityfurnish: 'CityFurnish',
};

export default function CartComparePage() {
    // Product dropdown state
    const [products, setProducts] = useState<CompareProductOption[]>([]);
    const [durations, setDurations] = useState<DurationOption[]>([]);
    const [loadingDropdown, setLoadingDropdown] = useState(true);
    const [searchTerm, setSearchTerm] = useState('');
    const [dropdownOpen, setDropdownOpen] = useState(false);

    // Cart state
    const [cart, setCart] = useState<CartItem[]>([]);
    const [pendingProduct, setPendingProduct] = useState<number | null>(null);
    const [pendingDuration, setPendingDuration] = useState<number>(12);

    // Comparison state
    const [loading, setLoading] = useState(false);
    const [progress, setProgress] = useState('');
    const [result, setResult] = useState<CartCompareResult | null>(null);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => { loadDropdownData(); }, []);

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

    // Group products by category with search filter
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

    const pendingProductData = products.find((p) => p.id === pendingProduct);

    function addToCart() {
        if (!pendingProduct || !pendingProductData) return;
        const rbPrice = pendingProductData.rentbasket_prices[pendingDuration] || 0;
        setCart(prev => [
            ...prev,
            {
                id: `${pendingProduct}-${pendingDuration}-${Date.now()}`,
                product_id: pendingProduct,
                product_name: pendingProductData.label,
                duration_months: pendingDuration,
                rentbasket_price: rbPrice,
            },
        ]);
        setPendingProduct(null);
        setSearchTerm('');
    }

    function removeFromCart(itemId: string) {
        setCart(prev => prev.filter(i => i.id !== itemId));
    }

    const cartRbTotal = cart.reduce((sum, i) => sum + i.rentbasket_price, 0);

    async function handleCompare() {
        if (cart.length === 0) return;
        setLoading(true);
        setError(null);
        setResult(null);
        setProgress('Logging into competitor accounts...');

        try {
            const items = cart.map(i => ({
                product_id: i.product_id,
                duration_months: i.duration_months,
            }));

            setProgress('Adding products to carts & navigating to checkout...');
            const data = await api.runCartCompare(items);
            setResult(data);
        } catch (err: any) {
            setError(err.message || 'Comparison failed');
        } finally {
            setLoading(false);
            setProgress('');
        }
    }

    /* ─── Styles ──────────────────────────────────────── */

    const pageStyle: React.CSSProperties = {
        padding: '2rem', maxWidth: 1400, margin: '0 auto',
        fontFamily: "'Inter', -apple-system, sans-serif",
    };

    const glassCard: React.CSSProperties = {
        background: 'rgba(20, 20, 35, 0.7)',
        backdropFilter: 'blur(20px)',
        border: '1px solid rgba(255, 255, 255, 0.08)',
        borderRadius: 16,
        padding: '1.5rem',
    };

    const btnPrimary: React.CSSProperties = {
        background: 'linear-gradient(135deg, #6366f1, #8b5cf6)',
        color: '#fff',
        border: 'none',
        borderRadius: 12,
        padding: '0.75rem 1.5rem',
        cursor: 'pointer',
        fontWeight: 600,
        fontSize: '0.9rem',
        display: 'flex', alignItems: 'center', gap: 8,
        transition: 'all 0.2s',
    };

    const btnDanger: React.CSSProperties = {
        background: 'rgba(239, 68, 68, 0.15)',
        color: '#ef4444',
        border: '1px solid rgba(239, 68, 68, 0.3)',
        borderRadius: 8,
        padding: '0.4rem 0.6rem',
        cursor: 'pointer',
        fontSize: '0.8rem',
        transition: 'all 0.2s',
    };

    const btnAdd: React.CSSProperties = {
        background: 'linear-gradient(135deg, #22c55e, #16a34a)',
        color: '#fff',
        border: 'none',
        borderRadius: 10,
        padding: '0.6rem 1.2rem',
        cursor: 'pointer',
        fontWeight: 600,
        fontSize: '0.85rem',
        display: 'flex', alignItems: 'center', gap: 6,
        transition: 'all 0.2s',
    };

    const selectStyle: React.CSSProperties = {
        background: 'rgba(255, 255, 255, 0.06)',
        color: '#e2e8f0',
        border: '1px solid rgba(255, 255, 255, 0.1)',
        borderRadius: 10,
        padding: '0.6rem 1rem',
        fontSize: '0.9rem',
        cursor: 'pointer',
        outline: 'none',
    };

    return (
        <div style={pageStyle}>
            {/* Page Header */}
            <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: '2rem' }}>
                <div style={{
                    width: 48, height: 48, borderRadius: 14,
                    background: 'linear-gradient(135deg, #f97316, #ef4444)',
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                }}>
                    <ShoppingCart size={24} color="#fff" />
                </div>
                <div>
                    <h1 style={{ margin: 0, fontSize: '1.6rem', color: '#f1f5f9', fontWeight: 700 }}>
                        Cart Compare
                    </h1>
                    <p style={{ margin: 0, color: '#94a3b8', fontSize: '0.9rem' }}>
                        Build a multi-product cart • Checkout-verified billing across all competitors
                    </p>
                </div>
            </div>

            {/* Cart Builder */}
            <div style={{ ...glassCard, marginBottom: '1.5rem' }}>
                <h2 style={{ color: '#e2e8f0', fontSize: '1.1rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: 8 }}>
                    <Package size={18} style={{ color: '#6366f1' }} />
                    Build Your Cart
                </h2>

                {/* Product selector row */}
                <div style={{ display: 'flex', gap: 12, alignItems: 'flex-end', flexWrap: 'wrap', marginBottom: '1rem' }}>
                    {/* Product dropdown */}
                    <div style={{ flex: 1, minWidth: 300, position: 'relative' }}>
                        <label style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', marginBottom: 4 }}>
                            Product
                        </label>
                        <button
                            onClick={() => setDropdownOpen(!dropdownOpen)}
                            style={{
                                ...selectStyle,
                                width: '100%',
                                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                                textAlign: 'left',
                            }}
                        >
                            <span>{pendingProductData?.label || 'Select a product...'}</span>
                            <ChevronDown size={16} style={{ color: '#64748b' }} />
                        </button>

                        {dropdownOpen && (
                            <div style={{
                                position: 'absolute', top: '100%', left: 0, right: 0, zIndex: 50,
                                background: 'rgba(15, 15, 30, 0.98)',
                                border: '1px solid rgba(255,255,255,0.1)',
                                borderRadius: 12, marginTop: 4, maxHeight: 320, overflow: 'auto',
                                boxShadow: '0 20px 40px rgba(0,0,0,0.5)',
                            }}>
                                <div style={{ padding: 8 }}>
                                    <div style={{
                                        display: 'flex', alignItems: 'center', gap: 8,
                                        background: 'rgba(255,255,255,0.05)', borderRadius: 8, padding: '0.5rem',
                                    }}>
                                        <Search size={14} style={{ color: '#64748b' }} />
                                        <input
                                            type="text" placeholder="Search products..."
                                            value={searchTerm}
                                            onChange={(e) => setSearchTerm(e.target.value)}
                                            autoFocus
                                            style={{
                                                background: 'transparent', border: 'none', outline: 'none',
                                                color: '#e2e8f0', fontSize: '0.85rem', width: '100%',
                                            }}
                                        />
                                    </div>
                                </div>
                                {Object.entries(groupedProducts).map(([category, items]) => (
                                    <div key={category}>
                                        <div style={{
                                            padding: '0.4rem 0.8rem', fontSize: '0.7rem',
                                            color: '#6366f1', fontWeight: 700, textTransform: 'uppercase',
                                            letterSpacing: '0.05em',
                                        }}>
                                            {category}
                                        </div>
                                        {items.map((p) => (
                                            <button
                                                key={p.id}
                                                onClick={() => { setPendingProduct(p.id); setDropdownOpen(false); setSearchTerm(''); }}
                                                style={{
                                                    display: 'block', width: '100%', textAlign: 'left',
                                                    padding: '0.5rem 0.8rem', background: 'transparent',
                                                    color: '#e2e8f0', border: 'none', cursor: 'pointer',
                                                    fontSize: '0.85rem', transition: 'background 0.15s',
                                                }}
                                                onMouseEnter={(e) => (e.currentTarget.style.background = 'rgba(99,102,241,0.15)')}
                                                onMouseLeave={(e) => (e.currentTarget.style.background = 'transparent')}
                                            >
                                                {p.label}
                                                <span style={{ color: '#64748b', fontSize: '0.75rem', marginLeft: 8 }}>
                                                    ₹{p.rentbasket_prices[pendingDuration] || '—'}/mo
                                                </span>
                                            </button>
                                        ))}
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Duration selector */}
                    <div style={{ minWidth: 140 }}>
                        <label style={{ display: 'block', color: '#94a3b8', fontSize: '0.8rem', marginBottom: 4 }}>
                            Duration
                        </label>
                        <select
                            value={pendingDuration}
                            onChange={(e) => setPendingDuration(Number(e.target.value))}
                            style={selectStyle}
                        >
                            {durations.map((d) => (
                                <option key={d.value} value={d.value}>{d.label}</option>
                            ))}
                        </select>
                    </div>

                    {/* Add button */}
                    <button
                        onClick={addToCart}
                        disabled={!pendingProduct}
                        style={{
                            ...btnAdd,
                            opacity: pendingProduct ? 1 : 0.4,
                        }}
                    >
                        <Plus size={16} /> Add to Cart
                    </button>
                </div>

                {/* Cart items */}
                {cart.length > 0 && (
                    <div style={{ marginTop: '1rem' }}>
                        <div style={{
                            display: 'grid',
                            gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
                            gap: 12,
                        }}>
                            {cart.map((item) => (
                                <div key={item.id} style={{
                                    background: 'rgba(99, 102, 241, 0.08)',
                                    border: '1px solid rgba(99, 102, 241, 0.2)',
                                    borderRadius: 12,
                                    padding: '0.8rem 1rem',
                                    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                                }}>
                                    <div>
                                        <div style={{ color: '#e2e8f0', fontSize: '0.9rem', fontWeight: 600 }}>
                                            {item.product_name}
                                        </div>
                                        <div style={{ color: '#94a3b8', fontSize: '0.75rem', marginTop: 2 }}>
                                            {item.duration_months}mo • RentBasket: ₹{item.rentbasket_price}/mo
                                        </div>
                                    </div>
                                    <button onClick={() => removeFromCart(item.id)} style={btnDanger}>
                                        <Trash2 size={14} />
                                    </button>
                                </div>
                            ))}
                        </div>

                        {/* Cart summary */}
                        <div style={{
                            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                            marginTop: '1rem',
                            padding: '0.8rem 1.2rem',
                            background: 'rgba(34, 197, 94, 0.08)',
                            border: '1px solid rgba(34, 197, 94, 0.2)',
                            borderRadius: 12,
                        }}>
                            <div>
                                <div style={{ color: '#94a3b8', fontSize: '0.75rem' }}>RentBasket Monthly Total</div>
                                <div style={{ color: '#22c55e', fontSize: '1.3rem', fontWeight: 700 }}>
                                    ₹{cartRbTotal.toLocaleString()}/mo
                                </div>
                                <div style={{ color: '#64748b', fontSize: '0.75rem' }}>{cart.length} item{cart.length > 1 ? 's' : ''}</div>
                            </div>
                            <button
                                onClick={handleCompare}
                                disabled={loading || cart.length === 0}
                                style={{
                                    ...btnPrimary,
                                    opacity: loading || cart.length === 0 ? 0.5 : 1,
                                    padding: '0.8rem 2rem',
                                    fontSize: '1rem',
                                }}
                            >
                                {loading ? (
                                    <><Loader2 size={18} className="spin" /> Comparing...</>
                                ) : (
                                    <><CreditCard size={18} /> Compare Checkout Prices</>
                                )}
                            </button>
                        </div>
                    </div>
                )}

                {/* Empty state */}
                {cart.length === 0 && (
                    <div style={{ textAlign: 'center', padding: '2rem', color: '#64748b' }}>
                        <ShoppingCart size={40} style={{ marginBottom: 12, opacity: 0.3 }} />
                        <p>Add products to your cart to compare checkout-verified prices</p>
                        <p style={{ fontSize: '0.8rem' }}>
                            We'll log into each competitor, add products to cart, and give you the <strong style={{ color: '#f97316' }}>REAL billing total</strong> with all hidden charges
                        </p>
                    </div>
                )}
            </div>

            {/* Loading state */}
            {loading && (
                <div style={{ ...glassCard, textAlign: 'center', padding: '3rem' }}>
                    <div style={{
                        width: 60, height: 60, margin: '0 auto 1rem',
                        borderRadius: '50%',
                        background: 'rgba(99, 102, 241, 0.15)',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        animation: 'pulse 2s infinite',
                    }}>
                        <Loader2 size={28} style={{ color: '#6366f1', animation: 'spin 1s linear infinite' }} />
                    </div>
                    <h3 style={{ color: '#e2e8f0', marginBottom: 8 }}>
                        Running Checkout Verification...
                    </h3>
                    <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>{progress}</p>
                    <div style={{
                        display: 'flex', gap: 20, justifyContent: 'center', marginTop: '1.5rem', flexWrap: 'wrap',
                    }}>
                        {['RentoMojo', 'Furlenco', 'Rentickle', 'CityFurnish'].map((name) => (
                            <div key={name} style={{
                                padding: '0.5rem 1rem',
                                background: 'rgba(255,255,255,0.05)',
                                borderRadius: 8,
                                color: '#94a3b8',
                                fontSize: '0.8rem',
                                display: 'flex', alignItems: 'center', gap: 6,
                            }}>
                                <Loader2 size={14} style={{ animation: 'spin 1s linear infinite' }} />
                                {name}
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Error */}
            {error && (
                <div style={{
                    ...glassCard,
                    borderColor: 'rgba(239, 68, 68, 0.3)',
                    marginBottom: '1rem',
                    display: 'flex', alignItems: 'center', gap: 12,
                }}>
                    <AlertTriangle size={20} style={{ color: '#ef4444' }} />
                    <span style={{ color: '#fca5a5' }}>{error}</span>
                </div>
            )}

            {/* Results */}
            {result && !loading && (
                <div>
                    {/* Overall Summary */}
                    <div style={{ ...glassCard, marginBottom: '1.5rem' }}>
                        <h2 style={{ color: '#e2e8f0', fontSize: '1.1rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: 8 }}>
                            <Trophy size={18} style={{ color: '#f59e0b' }} />
                            Cart Comparison Summary
                        </h2>

                        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 16 }}>
                            {/* RentBasket card */}
                            <CompetitorSummaryCard
                                slug="rentbasket"
                                name="RentBasket"
                                monthlyTotal={result.rentbasket_total}
                                rank={result.rentbasket_rank}
                                isRentBasket
                                itemCount={result.items.length}
                            />

                            {/* Competitor cards */}
                            {Object.entries(result.competitor_totals)
                                .sort(([, a], [, b]) => a - b)
                                .map(([slug, total]) => {
                                    const allTotals = [
                                        { s: 'rentbasket', t: result.rentbasket_total },
                                        ...Object.entries(result.competitor_totals).map(
                                            ([s, t]) => ({ s, t })
                                        ),
                                    ].sort((a, b) => a.t - b.t);
                                    const rank = allTotals.findIndex((x) => x.s === slug) + 1;

                                    return (
                                        <CompetitorSummaryCard
                                            key={slug}
                                            slug={slug}
                                            name={COMP_NAMES[slug] || slug}
                                            monthlyTotal={total}
                                            rank={rank}
                                            itemCount={result.items.length}
                                        />
                                    );
                                })}

                            {/* Competitors with no prices */}
                            {['rentomojo', 'furlenco', 'rentickle', 'cityfurnish']
                                .filter((s) => !result.competitor_totals[s])
                                .map((slug) => (
                                    <CompetitorSummaryCard
                                        key={slug}
                                        slug={slug}
                                        name={COMP_NAMES[slug] || slug}
                                        monthlyTotal={null}
                                        rank={null}
                                        itemCount={result.items.length}
                                        error="No credentials or product not found"
                                    />
                                ))}
                        </div>
                    </div>

                    {/* Detailed Billing per Competitor */}
                    <div style={{ ...glassCard }}>
                        <h2 style={{ color: '#e2e8f0', fontSize: '1.1rem', marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: 8 }}>
                            <Receipt size={18} style={{ color: '#6366f1' }} />
                            Detailed Billing Breakdown
                        </h2>

                        {result.items.map((item, idx) => (
                            <div key={idx} style={{ marginBottom: '1.5rem' }}>
                                <h3 style={{
                                    color: '#c4b5fd', fontSize: '0.95rem', fontWeight: 600,
                                    marginBottom: '0.8rem',
                                    display: 'flex', alignItems: 'center', gap: 8,
                                }}>
                                    <Package size={16} />
                                    {item.product_name}
                                    <span style={{ color: '#64748b', fontWeight: 400, fontSize: '0.8rem' }}>
                                        ({item.duration_months} months)
                                    </span>
                                </h3>

                                <div style={{
                                    overflowX: 'auto',
                                }}>
                                    <table style={{
                                        width: '100%', borderCollapse: 'collapse',
                                        fontSize: '0.85rem', minWidth: 700,
                                    }}>
                                        <thead>
                                            <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.08)' }}>
                                                <th style={thStyle}>Fee</th>
                                                <th style={{ ...thStyle, color: '#22c55e' }}>RentBasket</th>
                                                {['rentomojo', 'furlenco', 'rentickle', 'cityfurnish'].map(
                                                    (slug) => (
                                                        <th
                                                            key={slug}
                                                            style={{
                                                                ...thStyle,
                                                                color: COMP_COLORS[slug]?.text || '#94a3b8',
                                                            }}
                                                        >
                                                            {COMP_NAMES[slug]}
                                                        </th>
                                                    )
                                                )}
                                            </tr>
                                        </thead>
                                        <tbody>
                                            <BillingRow
                                                label="Base Monthly Rent"
                                                icon={<IndianRupee size={14} />}
                                                rbValue={result.items[idx] ?
                                                    cart.find(c => c.product_id === item.product_id && c.duration_months === item.duration_months)?.rentbasket_price || null
                                                    : null}
                                                breakdowns={getBreakdownsForItem(result, idx)}
                                                field="base_monthly_rent"
                                            />
                                            <BillingRow
                                                label="GST (18%)"
                                                icon={<Receipt size={14} />}
                                                rbValue={null}
                                                breakdowns={getBreakdownsForItem(result, idx)}
                                                field="gst_amount"
                                            />
                                            <BillingRow
                                                label="Insurance"
                                                icon={<Shield size={14} />}
                                                rbValue={null}
                                                breakdowns={getBreakdownsForItem(result, idx)}
                                                field="insurance_fee"
                                            />
                                            <BillingRow
                                                label="Security Deposit"
                                                icon={<Lock size={14} />}
                                                rbValue={null}
                                                breakdowns={getBreakdownsForItem(result, idx)}
                                                field="security_deposit"
                                                isOneTime
                                            />
                                            <BillingRow
                                                label="Delivery Fee"
                                                icon={<Truck size={14} />}
                                                rbValue={null}
                                                breakdowns={getBreakdownsForItem(result, idx)}
                                                field="delivery_fee"
                                                isOneTime
                                            />
                                            <BillingRow
                                                label="Platform Fee"
                                                icon={<CreditCard size={14} />}
                                                rbValue={null}
                                                breakdowns={getBreakdownsForItem(result, idx)}
                                                field="platform_fee"
                                            />
                                            {/* Total row */}
                                            <tr style={{
                                                borderTop: '2px solid rgba(99, 102, 241, 0.3)',
                                                fontWeight: 700,
                                            }}>
                                                <td style={{ ...tdStyle, color: '#e2e8f0' }}>
                                                    <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                                                        <Sparkles size={14} style={{ color: '#f59e0b' }} />
                                                        Monthly Total
                                                    </span>
                                                </td>
                                                <td style={{ ...tdStyle, color: '#22c55e', fontSize: '1rem' }}>
                                                    {cart.find(c => c.product_id === item.product_id && c.duration_months === item.duration_months)?.rentbasket_price
                                                        ? `₹${cart.find(c => c.product_id === item.product_id && c.duration_months === item.duration_months)!.rentbasket_price.toLocaleString()}`
                                                        : '—'}
                                                </td>
                                                {['rentomojo', 'furlenco', 'rentickle', 'cityfurnish'].map(
                                                    (slug) => {
                                                        const bd = getBreakdownsForItem(result, idx)[slug];
                                                        const val = bd?.monthly_ongoing || bd?.first_month_total;
                                                        return (
                                                            <td
                                                                key={slug}
                                                                style={{
                                                                    ...tdStyle,
                                                                    color: val ? COMP_COLORS[slug]?.text : '#475569',
                                                                    fontSize: val ? '1rem' : '0.85rem',
                                                                }}
                                                            >
                                                                {val ? `₹${val.toLocaleString()}` : bd?.error ? '❌' : '—'}
                                                            </td>
                                                        );
                                                    }
                                                )}
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>

                                {/* Error messages for this item */}
                                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 8 }}>
                                    {['rentomojo', 'furlenco', 'rentickle', 'cityfurnish'].map((slug) => {
                                        const bd = getBreakdownsForItem(result, idx)[slug];
                                        if (!bd?.error) return null;
                                        return (
                                            <div key={slug} style={{
                                                padding: '0.3rem 0.6rem',
                                                background: 'rgba(239, 68, 68, 0.1)',
                                                borderRadius: 6,
                                                fontSize: '0.7rem',
                                                color: '#fca5a5',
                                                display: 'flex', alignItems: 'center', gap: 4,
                                            }}>
                                                <AlertCircle size={12} />
                                                {COMP_NAMES[slug]}: {bd.error}
                                            </div>
                                        );
                                    })}
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Inline styles for animations */}
            <style>{`
                @keyframes spin { to { transform: rotate(360deg) } }
                @keyframes pulse { 0%, 100% { opacity: 1 } 50% { opacity: 0.6 } }
                .spin { animation: spin 1s linear infinite; }
            `}</style>
        </div>
    );
}


/* ─── Helper: get breakdowns for a specific cart item ─── */

function getBreakdownsForItem(
    result: CartCompareResult,
    itemIndex: number
): Record<string, BillingBreakdown | null> {
    const out: Record<string, BillingBreakdown | null> = {};
    for (const slug of ['rentomojo', 'furlenco', 'rentickle', 'cityfurnish']) {
        const carts = result.competitor_carts[slug];
        out[slug] = carts && carts[itemIndex] ? carts[itemIndex] : null;
    }
    return out;
}


/* ─── Sub-component: Competitor Summary Card ─── */

function CompetitorSummaryCard({
    slug, name, monthlyTotal, rank, isRentBasket, itemCount, error,
}: {
    slug: string; name: string; monthlyTotal: number | null; rank: number | null;
    isRentBasket?: boolean; itemCount: number; error?: string;
}) {
    const colors = COMP_COLORS[slug] || COMP_COLORS.rentbasket;
    const isWinner = rank === 1;

    return (
        <div style={{
            background: colors.bg,
            border: `1px solid ${colors.border}`,
            borderRadius: 14,
            padding: '1rem 1.2rem',
            position: 'relative',
            boxShadow: isWinner ? colors.glow : 'none',
            transition: 'all 0.3s',
        }}>
            {isWinner && (
                <div style={{
                    position: 'absolute', top: -10, right: 12,
                    background: 'linear-gradient(135deg, #f59e0b, #f97316)',
                    color: '#fff', fontSize: '0.65rem', fontWeight: 700,
                    padding: '2px 10px', borderRadius: 8,
                    boxShadow: '0 2px 8px rgba(245, 158, 11, 0.4)',
                }}>
                    🏆 CHEAPEST
                </div>
            )}

            <div style={{ fontSize: '0.8rem', color: colors.text, fontWeight: 600, marginBottom: 4 }}>
                {name} {isRentBasket && '(You)'}
            </div>

            {monthlyTotal !== null ? (
                <>
                    <div style={{ fontSize: '1.5rem', fontWeight: 800, color: '#f1f5f9', marginBottom: 2 }}>
                        ₹{monthlyTotal.toLocaleString()}
                        <span style={{ fontSize: '0.8rem', fontWeight: 400, color: '#94a3b8' }}>/mo</span>
                    </div>
                    {rank && (
                        <div style={{ fontSize: '0.75rem', color: '#64748b' }}>
                            Rank #{rank} • {itemCount} item{itemCount > 1 ? 's' : ''}
                        </div>
                    )}
                </>
            ) : (
                <div style={{ color: '#64748b', fontSize: '0.85rem', marginTop: 4 }}>
                    <XCircle size={14} style={{ verticalAlign: 'middle', marginRight: 4 }} />
                    {error || 'Not available'}
                </div>
            )}
        </div>
    );
}


/* ─── Sub-component: Billing breakdown row ─── */

function BillingRow({
    label, icon, rbValue, breakdowns, field, isOneTime,
}: {
    label: string;
    icon: React.ReactNode;
    rbValue: number | null;
    breakdowns: Record<string, BillingBreakdown | null>;
    field: keyof BillingBreakdown;
    isOneTime?: boolean;
}) {
    return (
        <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
            <td style={tdStyle}>
                <span style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#94a3b8' }}>
                    {icon} {label}
                    {isOneTime && (
                        <span style={{
                            fontSize: '0.6rem', background: 'rgba(249, 115, 22, 0.2)',
                            color: '#fb923c', padding: '1px 5px', borderRadius: 4,
                        }}>
                            one-time
                        </span>
                    )}
                </span>
            </td>
            <td style={{ ...tdStyle, color: '#22c55e' }}>
                {rbValue !== null ? `₹${rbValue.toLocaleString()}` : '—'}
            </td>
            {['rentomojo', 'furlenco', 'rentickle', 'cityfurnish'].map((slug) => {
                const bd = breakdowns[slug];
                const val = bd ? (bd[field] as number | null) : null;
                return (
                    <td key={slug} style={{
                        ...tdStyle,
                        color: val ? COMP_COLORS[slug]?.text || '#e2e8f0' : '#475569',
                    }}>
                        {val !== null && val !== undefined ? `₹${val.toLocaleString()}` : '—'}
                    </td>
                );
            })}
        </tr>
    );
}


/* ─── Table Styles ─── */

const thStyle: React.CSSProperties = {
    padding: '0.6rem 0.8rem',
    textAlign: 'left',
    fontSize: '0.8rem',
    fontWeight: 600,
    color: '#94a3b8',
    whiteSpace: 'nowrap',
};

const tdStyle: React.CSSProperties = {
    padding: '0.5rem 0.8rem',
    color: '#e2e8f0',
    fontSize: '0.85rem',
    whiteSpace: 'nowrap',
};
