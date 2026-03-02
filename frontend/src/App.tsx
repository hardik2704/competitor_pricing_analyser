/** PriceWatch AI v2.0 — App Router */

import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import CompetitorsPage from './pages/Competitors';
import PricesPage from './pages/Prices';
import ComparePage from './pages/Compare';
import CartComparePage from './pages/CartCompare';
import { AnalyticsPage, AlertsPage, SettingsPage } from './pages/Placeholder';

import './index.css';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="competitors" element={<CompetitorsPage />} />
          <Route path="prices" element={<PricesPage />} />
          <Route path="compare" element={<ComparePage />} />
          <Route path="cart-compare" element={<CartComparePage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
          <Route path="alerts" element={<AlertsPage />} />
          <Route path="settings" element={<SettingsPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;

