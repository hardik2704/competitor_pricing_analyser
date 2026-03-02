/** PriceWatch AI — Competitor Card Component */

import { ExternalLink, Clock } from 'lucide-react';
import { CompetitorCard } from '../services/api';

interface Props {
    data: CompetitorCard;
}

export default function CompetitorCardComponent({ data }: Props) {
    const { competitor, product_count, avg_surface_price, min_surface_price, max_surface_price, avg_checkout_price, checkout_gap_pct, last_scraped, latest_prices } = data;

    const formatPrice = (price: number | null) => {
        if (price === null || price === undefined) return '—';
        return `₹${Math.round(price).toLocaleString('en-IN')}`;
    };

    const formatTime = (iso: string | null) => {
        if (!iso) return 'Never';
        const d = new Date(iso);
        const now = new Date();
        const diffMs = now.getTime() - d.getTime();
        const diffMins = Math.floor(diffMs / 60000);
        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        const diffHrs = Math.floor(diffMins / 60);
        if (diffHrs < 24) return `${diffHrs}h ago`;
        return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
    };

    const getGapClass = (gap: number | null) => {
        if (gap === null) return '';
        if (gap > 30) return 'high';
        if (gap > 15) return 'medium';
        return 'low';
    };

    return (
        <div className="competitor-card">
            {/* Header */}
            <div className="card-header">
                <div>
                    <div className="card-name">{competitor.name}</div>
                    <div className="card-platform">{competitor.platform}</div>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                    {checkout_gap_pct !== null && (
                        <span className={`gap-badge ${getGapClass(checkout_gap_pct)}`}>
                            +{checkout_gap_pct}% gap
                        </span>
                    )}
                    <span className={`card-status ${competitor.active ? 'active' : 'inactive'}`}>
                        {competitor.active ? 'Active' : 'Inactive'}
                    </span>
                </div>
            </div>

            {/* Stats */}
            <div className="card-stats">
                <div className="card-stat">
                    <div className="stat-label">Products</div>
                    <div className="stat-value" style={{ color: 'var(--accent-blue)' }}>
                        {product_count}
                    </div>
                </div>
                <div className="card-stat">
                    <div className="stat-label">Avg Price</div>
                    <div className="stat-value" style={{ color: 'var(--accent-emerald)' }}>
                        {formatPrice(avg_surface_price)}<span style={{ fontSize: '12px', fontWeight: 400 }}>/mo</span>
                    </div>
                </div>
                <div className="card-stat">
                    <div className="stat-label">Min Price</div>
                    <div className="stat-value" style={{ color: 'var(--text-secondary)', fontSize: '16px' }}>
                        {formatPrice(min_surface_price)}/mo
                    </div>
                </div>
                <div className="card-stat">
                    <div className="stat-label">Max Price</div>
                    <div className="stat-value" style={{ color: 'var(--text-secondary)', fontSize: '16px' }}>
                        {formatPrice(max_surface_price)}/mo
                    </div>
                </div>
            </div>

            {/* Duration Plans */}
            <div style={{ marginBottom: '16px' }}>
                <div className="stat-label" style={{ marginBottom: '6px' }}>Duration Plans</div>
                <div className="duration-tags">
                    {competitor.duration_plans.map((d) => (
                        <span key={d} className="duration-tag">{d}mo</span>
                    ))}
                </div>
            </div>

            {/* Latest Prices */}
            {latest_prices.length > 0 && (
                <div className="card-prices">
                    <h4>Latest Prices</h4>
                    {latest_prices.slice(0, 4).map((p) => (
                        <div key={p.id} className="price-row">
                            <span className="price-product">{p.product_name}</span>
                            <span className="price-amount">{formatPrice(p.listed_price)}/mo</span>
                        </div>
                    ))}
                    {latest_prices.length > 4 && (
                        <div style={{ textAlign: 'center', paddingTop: '8px' }}>
                            <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                                +{latest_prices.length - 4} more products
                            </span>
                        </div>
                    )}
                </div>
            )}

            {/* Footer */}
            <div className="card-footer">
                <span className="card-scraped">
                    <Clock size={11} style={{ verticalAlign: 'middle' }} />{' '}
                    {formatTime(last_scraped)}
                </span>
                <a
                    href={competitor.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-ghost btn-sm"
                >
                    <ExternalLink size={11} /> Visit
                </a>
            </div>
        </div>
    );
}
