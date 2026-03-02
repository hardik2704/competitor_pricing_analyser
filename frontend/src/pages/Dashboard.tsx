/** PriceWatch AI — Main Dashboard Page */

import { useEffect, useState } from 'react';
import {
    Building2,
    Package,
    TrendingDown,
    AlertTriangle,
    RefreshCw,
    Zap,
    IndianRupee,
} from 'lucide-react';
import { api, DashboardKPIs, CompetitorCard } from '../services/api';
import CompetitorCardComponent from '../components/CompetitorCard';

export default function Dashboard() {
    const [kpis, setKpis] = useState<DashboardKPIs | null>(null);
    const [cards, setCards] = useState<CompetitorCard[]>([]);
    const [loading, setLoading] = useState(true);
    const [scraping, setScraping] = useState(false);
    const [toast, setToast] = useState<{ message: string; type: string } | null>(null);

    useEffect(() => {
        loadDashboard();
    }, []);

    async function loadDashboard() {
        setLoading(true);
        try {
            const [kpiData, cardData] = await Promise.all([
                api.getKPIs(),
                api.getCompetitorCards(),
            ]);
            setKpis(kpiData);
            setCards(cardData);
        } catch (err) {
            console.error('Dashboard load error:', err);
        } finally {
            setLoading(false);
        }
    }

    async function handleScrapeAll() {
        setScraping(true);
        try {
            const result = await api.triggerScrape();
            setToast({ message: result.message, type: 'success' });
            // Reload data after a short delay
            setTimeout(loadDashboard, 3000);
        } catch (err) {
            setToast({ message: 'Scrape failed. Check console.', type: 'error' });
        } finally {
            setScraping(false);
        }
    }

    if (loading) {
        return (
            <div className="loading-spinner">
                <div className="spinner" />
            </div>
        );
    }

    return (
        <>
            <div className="page-header">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                        <h2>Dashboard</h2>
                        <p>Checkout-verified competitive intelligence for RentBasket.com</p>
                    </div>
                    <button
                        className="btn btn-primary"
                        onClick={handleScrapeAll}
                        disabled={scraping}
                    >
                        {scraping ? <RefreshCw size={14} className="spinning" /> : <Zap size={14} />}
                        {scraping ? 'Scraping...' : 'Scrape All Competitors'}
                    </button>
                </div>
            </div>

            {/* KPI Bar */}
            {kpis && (
                <div className="kpi-bar">
                    <div className="kpi-card">
                        <div className="kpi-label">Competitors Tracked</div>
                        <div className="kpi-value blue">{kpis.total_competitors}</div>
                        <div className="kpi-sub">
                            <Building2 size={12} style={{ verticalAlign: 'middle' }} /> Active competitors
                        </div>
                    </div>

                    <div className="kpi-card">
                        <div className="kpi-label">Products Monitored</div>
                        <div className="kpi-value purple">{kpis.total_products_tracked}</div>
                        <div className="kpi-sub">
                            <Package size={12} style={{ verticalAlign: 'middle' }} /> Across all competitors
                        </div>
                    </div>

                    <div className="kpi-card">
                        <div className="kpi-label">Cheapest Surface Price</div>
                        <div className="kpi-value emerald">
                            {kpis.cheapest_surface_price
                                ? `₹${kpis.cheapest_surface_price.toLocaleString('en-IN')}/mo`
                                : '—'
                            }
                        </div>
                        <div className="kpi-sub">
                            {kpis.cheapest_competitor || 'No data yet'}
                        </div>
                    </div>

                    <div className="kpi-card">
                        <div className="kpi-label">Market Avg Price</div>
                        <div className="kpi-value amber">
                            {kpis.avg_price_across_market
                                ? `₹${kpis.avg_price_across_market.toLocaleString('en-IN')}/mo`
                                : '—'
                            }
                        </div>
                        <div className="kpi-sub">
                            <IndianRupee size={12} style={{ verticalAlign: 'middle' }} /> All products average
                        </div>
                    </div>

                    <div className="kpi-card">
                        <div className="kpi-label">Price Changes Today</div>
                        <div className="kpi-value rose">{kpis.total_price_changes_today}</div>
                        <div className="kpi-sub">
                            <TrendingDown size={12} style={{ verticalAlign: 'middle' }} /> Detected movements
                        </div>
                    </div>

                    <div className="kpi-card">
                        <div className="kpi-label">Active Alerts</div>
                        <div className="kpi-value rose">{kpis.active_alerts}</div>
                        <div className="kpi-sub">
                            <AlertTriangle size={12} style={{ verticalAlign: 'middle' }} /> Undismissed alerts
                        </div>
                    </div>
                </div>
            )}

            {/* Competitor Cards */}
            <div className="section-header">
                <h3>Competitor Overview</h3>
                <button className="btn btn-ghost btn-sm" onClick={loadDashboard}>
                    <RefreshCw size={12} /> Refresh
                </button>
            </div>

            {cards.length > 0 ? (
                <div className="cards-grid">
                    {cards.map((card) => (
                        <CompetitorCardComponent key={card.competitor.id} data={card} />
                    ))}
                </div>
            ) : (
                <div className="empty-state">
                    <Building2 size={48} />
                    <h4>No competitor data yet</h4>
                    <p>
                        Click "Scrape All Competitors" to fetch current prices from
                        Rentomojo, Furlenco, Rentickle, and CityFurnish.
                    </p>
                </div>
            )}

            {/* Toast */}
            {toast && (
                <div className={`toast ${toast.type}`} onClick={() => setToast(null)}>
                    {toast.message}
                </div>
            )}

            <style>{`
        .spinning {
          animation: spin 1s linear infinite;
        }
      `}</style>
        </>
    );
}
