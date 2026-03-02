/** PriceWatch AI — Placeholder pages for upcoming features */

import { BarChart3, Bell, Settings, Construction } from 'lucide-react';

function ComingSoon({ icon: Icon, title, description }: { icon: any; title: string; description: string }) {
    return (
        <>
            <div className="page-header">
                <h2>{title}</h2>
                <p>{description}</p>
            </div>
            <div className="empty-state" style={{ marginTop: '60px' }}>
                <Construction size={48} />
                <h4>Coming in Phase 2+</h4>
                <p>
                    This feature is part of the PriceWatch AI v2.0 roadmap. The foundation
                    is already in place — this will be built on top of the current
                    infrastructure.
                </p>
            </div>
        </>
    );
}

export function AnalyticsPage() {
    return (
        <ComingSoon
            icon={BarChart3}
            title="Analytics"
            description="AI-powered pricing analysis, duration comparisons, and market insights"
        />
    );
}

export function AlertsPage() {
    return (
        <ComingSoon
            icon={Bell}
            title="Alerts"
            description="Price change notifications, checkout gap alerts, and duration trap warnings"
        />
    );
}

export function SettingsPage() {
    return (
        <ComingSoon
            icon={Settings}
            title="Settings"
            description="API keys, scraper configuration, notification channels, and system health"
        />
    );
}
