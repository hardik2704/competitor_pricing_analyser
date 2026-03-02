/** PriceWatch AI — Layout with sidebar navigation */

import { NavLink, Outlet } from 'react-router-dom';
import {
    LayoutDashboard,
    Building2,
    ShoppingCart,
    GitCompareArrows,
    CreditCard,
    BarChart3,
    Bell,
    Settings,
    Database,
} from 'lucide-react';

export default function Layout() {
    return (
        <div className="app-layout">
            {/* Sidebar */}
            <aside className="sidebar">
                <div className="sidebar-logo">
                    <h1>PriceWatch AI</h1>
                    <span>v2.0 · Checkout-Verified Intel</span>
                </div>

                <nav className="sidebar-nav">
                    <NavLink to="/" end className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                        <LayoutDashboard />
                        Dashboard
                    </NavLink>
                    <NavLink to="/competitors" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                        <Building2 />
                        Competitors
                    </NavLink>
                    <NavLink to="/prices" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                        <ShoppingCart />
                        Price Data
                    </NavLink>
                    <NavLink to="/compare" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                        <GitCompareArrows />
                        Compare
                    </NavLink>
                    <NavLink to="/cart-compare" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                        <CreditCard />
                        Cart Compare
                    </NavLink>
                    <NavLink to="/analytics" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                        <BarChart3 />
                        Analytics
                    </NavLink>
                    <NavLink to="/alerts" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                        <Bell />
                        Alerts
                    </NavLink>
                    <NavLink to="/settings" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                        <Settings />
                        Settings
                    </NavLink>
                </nav>

                <div className="sidebar-footer">
                    <div className="sidebar-badge">
                        <Database size={12} />
                        Qdrant In-Memory
                    </div>
                </div>
            </aside>

            {/* Main Content */}
            <main className="main-content">
                <Outlet />
            </main>
        </div>
    );
}
