/** PriceWatch AI — Price Data Page */

import { useEffect, useState } from 'react';
import { RefreshCw, Filter, TrendingUp, TrendingDown } from 'lucide-react';
import { api, SurfacePrice, PriceChange, Competitor } from '../services/api';

export default function PricesPage() {
    const [prices, setPrices] = useState<SurfacePrice[]>([]);
    const [changes, setChanges] = useState<PriceChange[]>([]);
    const [competitors, setCompetitors] = useState<Competitor[]>([]);
    const [loading, setLoading] = useState(true);
    const [selectedCompetitor, setSelectedCompetitor] = useState<number | undefined>();
    const [tab, setTab] = useState<'prices' | 'changes'>('prices');

    useEffect(() => {
        loadData();
    }, [selectedCompetitor]);

    async function loadData() {
        setLoading(true);
        try {
            const [priceData, changeData, compData] = await Promise.all([
                api.getSurfacePrices(selectedCompetitor),
                api.getPriceChanges(),
                api.getCompetitors(),
            ]);
            setPrices(priceData);
            setChanges(changeData);
            setCompetitors(compData);
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    }

    const getCompetitorName = (id: number) =>
        competitors.find(c => c.id === id)?.name || `#${id}`;

    const formatDate = (iso: string) =>
        new Date(iso).toLocaleDateString('en-IN', {
            day: 'numeric',
            month: 'short',
            hour: '2-digit',
            minute: '2-digit',
        });

    if (loading) {
        return <div className="loading-spinner"><div className="spinner" /></div>;
    }

    return (
        <>
            <div className="page-header">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                        <h2>Price Data</h2>
                        <p>Surface and checkout-verified pricing across all competitors</p>
                    </div>
                    <button className="btn btn-ghost" onClick={loadData}>
                        <RefreshCw size={14} /> Refresh
                    </button>
                </div>
            </div>

            {/* Filters */}
            <div style={{ display: 'flex', gap: '12px', marginBottom: '24px', alignItems: 'center' }}>
                <div style={{ display: 'flex', gap: '4px' }}>
                    <button
                        className={`btn ${tab === 'prices' ? 'btn-primary' : 'btn-ghost'} btn-sm`}
                        onClick={() => setTab('prices')}
                    >
                        Surface Prices
                    </button>
                    <button
                        className={`btn ${tab === 'changes' ? 'btn-primary' : 'btn-ghost'} btn-sm`}
                        onClick={() => setTab('changes')}
                    >
                        Price Changes
                    </button>
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginLeft: 'auto' }}>
                    <Filter size={14} style={{ color: 'var(--text-muted)' }} />
                    <select
                        className="form-input"
                        style={{ width: 'auto', padding: '6px 32px 6px 10px', fontSize: '13px' }}
                        value={selectedCompetitor || ''}
                        onChange={e => setSelectedCompetitor(e.target.value ? Number(e.target.value) : undefined)}
                    >
                        <option value="">All Competitors</option>
                        {competitors.map(c => (
                            <option key={c.id} value={c.id}>{c.name}</option>
                        ))}
                    </select>
                </div>
            </div>

            {/* Surface Prices Table */}
            {tab === 'prices' && (
                <div className="competitors-list">
                    <table>
                        <thead>
                            <tr>
                                <th>Competitor</th>
                                <th>Product</th>
                                <th>Category</th>
                                <th>Listed Price</th>
                                <th>City</th>
                                <th>Scraped At</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            {prices.length > 0 ? prices.map(p => (
                                <tr key={p.id}>
                                    <td style={{ fontWeight: 600 }}>{getCompetitorName(p.competitor_id)}</td>
                                    <td>{p.product_name}</td>
                                    <td>
                                        <span style={{ color: 'var(--accent-purple)', fontSize: '12px' }}>
                                            {p.category || '—'}
                                        </span>
                                    </td>
                                    <td>
                                        <span style={{ fontWeight: 700, color: 'var(--accent-emerald)' }}>
                                            ₹{p.listed_price.toLocaleString('en-IN')}/mo
                                        </span>
                                    </td>
                                    <td>{p.city}</td>
                                    <td style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                                        {formatDate(p.scraped_at)}
                                    </td>
                                    <td>
                                        <span className={`card-status ${p.scrape_status === 'success' || p.scrape_status === 'mock' ? 'active' : 'inactive'}`}>
                                            {p.scrape_status}
                                        </span>
                                    </td>
                                </tr>
                            )) : (
                                <tr>
                                    <td colSpan={7} style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                                        No price data yet. Run a scrape from the Dashboard.
                                    </td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            )}

            {/* Price Changes Table */}
            {tab === 'changes' && (
                <div className="competitors-list">
                    <table>
                        <thead>
                            <tr>
                                <th>Competitor</th>
                                <th>Product</th>
                                <th>Type</th>
                                <th>Old Price</th>
                                <th>New Price</th>
                                <th>Change</th>
                                <th>Detected</th>
                            </tr>
                        </thead>
                        <tbody>
                            {changes.length > 0 ? changes.map(c => (
                                <tr key={c.id}>
                                    <td style={{ fontWeight: 600 }}>{getCompetitorName(c.competitor_id)}</td>
                                    <td>{c.product_name}</td>
                                    <td>
                                        <span className={`card-status ${c.change_type === 'checkout' ? 'active' : 'inactive'}`}
                                            style={{ background: c.change_type === 'checkout' ? 'var(--accent-purple-glow)' : undefined, color: c.change_type === 'checkout' ? 'var(--accent-purple)' : undefined }}>
                                            {c.change_type}
                                        </span>
                                    </td>
                                    <td>₹{c.old_value.toLocaleString('en-IN')}</td>
                                    <td>₹{c.new_value.toLocaleString('en-IN')}</td>
                                    <td>
                                        <span style={{
                                            display: 'flex', alignItems: 'center', gap: '4px',
                                            color: c.delta_pct > 0 ? 'var(--accent-rose)' : 'var(--accent-emerald)',
                                            fontWeight: 700,
                                        }}>
                                            {c.delta_pct > 0 ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
                                            {c.delta_pct > 0 ? '+' : ''}{c.delta_pct}%
                                        </span>
                                    </td>
                                    <td style={{ fontSize: '12px', color: 'var(--text-muted)' }}>
                                        {formatDate(c.detected_at)}
                                    </td>
                                </tr>
                            )) : (
                                <tr>
                                    <td colSpan={7} style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                                        No price changes detected yet. Scrape data first, then scrape again to detect changes.
                                    </td>
                                </tr>
                            )}
                        </tbody>
                    </table>
                </div>
            )}
        </>
    );
}
