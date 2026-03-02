/** PriceWatch AI — Competitors Management Page (F1) */

import { useEffect, useState } from 'react';
import { Plus, Trash2, RefreshCw, Building2, Zap } from 'lucide-react';
import { api, Competitor } from '../services/api';

export default function CompetitorsPage() {
    const [competitors, setCompetitors] = useState<Competitor[]>([]);
    const [loading, setLoading] = useState(true);
    const [showForm, setShowForm] = useState(false);
    const [toast, setToast] = useState<{ message: string; type: string } | null>(null);

    // Form state
    const [formName, setFormName] = useState('');
    const [formUrl, setFormUrl] = useState('');
    const [formPlatform, setFormPlatform] = useState('web');
    const [formFrequency, setFormFrequency] = useState(60);
    const [formDurations, setFormDurations] = useState<number[]>([3, 6, 12, 24]);
    const [formCheckoutUrl, setFormCheckoutUrl] = useState('');

    useEffect(() => {
        loadCompetitors();
    }, []);

    async function loadCompetitors() {
        setLoading(true);
        try {
            const data = await api.getCompetitors();
            setCompetitors(data);
        } catch (err) {
            console.error('Load error:', err);
        } finally {
            setLoading(false);
        }
    }

    async function handleSubmit(e: React.FormEvent) {
        e.preventDefault();
        try {
            await api.createCompetitor({
                name: formName,
                url: formUrl,
                platform: formPlatform,
                frequency_mins: formFrequency,
                duration_plans: formDurations,
                checkout_start_url: formCheckoutUrl || null,
            });
            setToast({ message: `${formName} added successfully!`, type: 'success' });
            resetForm();
            loadCompetitors();
        } catch (err) {
            setToast({ message: 'Failed to create competitor', type: 'error' });
        }
    }

    async function handleDelete(id: number, name: string) {
        if (!confirm(`Deactivate ${name}?`)) return;
        try {
            await api.deleteCompetitor(id);
            setToast({ message: `${name} deactivated`, type: 'success' });
            loadCompetitors();
        } catch (err) {
            setToast({ message: 'Failed to deactivate', type: 'error' });
        }
    }

    async function handleScrape(id: number, name: string) {
        try {
            const result = await api.triggerScrape(id);
            setToast({ message: result.message, type: 'success' });
        } catch (err) {
            setToast({ message: `Scrape failed for ${name}`, type: 'error' });
        }
    }

    function toggleDuration(d: number) {
        setFormDurations(prev =>
            prev.includes(d) ? prev.filter(x => x !== d) : [...prev, d].sort((a, b) => a - b)
        );
    }

    function resetForm() {
        setFormName('');
        setFormUrl('');
        setFormPlatform('web');
        setFormFrequency(60);
        setFormDurations([3, 6, 12, 24]);
        setFormCheckoutUrl('');
        setShowForm(false);
    }

    if (loading) {
        return <div className="loading-spinner"><div className="spinner" /></div>;
    }

    return (
        <>
            <div className="page-header">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                        <h2>Competitors</h2>
                        <p>Register and manage competitor URLs for price tracking</p>
                    </div>
                    <button className="btn btn-primary" onClick={() => setShowForm(!showForm)}>
                        <Plus size={14} />
                        Add Competitor
                    </button>
                </div>
            </div>

            {/* Registration Form */}
            {showForm && (
                <div className="form-card" style={{ marginBottom: '32px' }}>
                    <h3>Register New Competitor</h3>
                    <form onSubmit={handleSubmit}>
                        <div className="form-row">
                            <div className="form-group">
                                <label>Competitor Name *</label>
                                <input
                                    className="form-input"
                                    value={formName}
                                    onChange={e => setFormName(e.target.value)}
                                    placeholder="e.g., Rentomojo"
                                    required
                                />
                            </div>
                            <div className="form-group">
                                <label>Platform</label>
                                <select
                                    className="form-input"
                                    value={formPlatform}
                                    onChange={e => setFormPlatform(e.target.value)}
                                >
                                    <option value="web">Web</option>
                                    <option value="app">App</option>
                                    <option value="both">Both</option>
                                </select>
                            </div>
                        </div>

                        <div className="form-group">
                            <label>Product Listing URL *</label>
                            <input
                                className="form-input"
                                type="url"
                                value={formUrl}
                                onChange={e => setFormUrl(e.target.value)}
                                placeholder="https://www.rentomojo.com/furniture"
                                required
                            />
                        </div>

                        <div className="form-group">
                            <label>Checkout Start URL (Optional)</label>
                            <input
                                className="form-input"
                                type="url"
                                value={formCheckoutUrl}
                                onChange={e => setFormCheckoutUrl(e.target.value)}
                                placeholder="Override URL for checkout agent"
                            />
                        </div>

                        <div className="form-row">
                            <div className="form-group">
                                <label>Scrape Frequency (minutes)</label>
                                <input
                                    className="form-input"
                                    type="number"
                                    value={formFrequency}
                                    onChange={e => setFormFrequency(Number(e.target.value))}
                                    min={15}
                                    max={1440}
                                />
                            </div>
                            <div className="form-group">
                                <label>Duration Plans to Track</label>
                                <div className="checkbox-group">
                                    {[3, 6, 12, 24].map(d => (
                                        <label key={d} className="checkbox-label">
                                            <input
                                                type="checkbox"
                                                checked={formDurations.includes(d)}
                                                onChange={() => toggleDuration(d)}
                                            />
                                            {d} months
                                        </label>
                                    ))}
                                </div>
                            </div>
                        </div>

                        <div style={{ display: 'flex', gap: '12px', marginTop: '8px' }}>
                            <button type="submit" className="btn btn-primary">
                                <Plus size={14} /> Register Competitor
                            </button>
                            <button type="button" className="btn btn-ghost" onClick={resetForm}>
                                Cancel
                            </button>
                        </div>
                    </form>
                </div>
            )}

            {/* Competitors Table */}
            {competitors.length > 0 ? (
                <div className="competitors-list">
                    <table>
                        <thead>
                            <tr>
                                <th>Name</th>
                                <th>URL</th>
                                <th>Platform</th>
                                <th>Frequency</th>
                                <th>Durations</th>
                                <th>Status</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {competitors.map(comp => (
                                <tr key={comp.id}>
                                    <td style={{ fontWeight: 600 }}>{comp.name}</td>
                                    <td>
                                        <a
                                            href={comp.url}
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            style={{ color: 'var(--accent-blue)', textDecoration: 'none', fontSize: '13px' }}
                                        >
                                            {new URL(comp.url).hostname}
                                        </a>
                                    </td>
                                    <td>{comp.platform}</td>
                                    <td>{comp.frequency_mins}m</td>
                                    <td>
                                        <div className="duration-tags">
                                            {comp.duration_plans.map(d => (
                                                <span key={d} className="duration-tag">{d}mo</span>
                                            ))}
                                        </div>
                                    </td>
                                    <td>
                                        <span className={`card-status ${comp.active ? 'active' : 'inactive'}`}>
                                            {comp.active ? 'Active' : 'Inactive'}
                                        </span>
                                    </td>
                                    <td>
                                        <div className="card-actions">
                                            <button
                                                className="btn btn-ghost btn-sm"
                                                onClick={() => handleScrape(comp.id, comp.name)}
                                                title="Scrape now"
                                            >
                                                <Zap size={12} />
                                            </button>
                                            <button
                                                className="btn btn-danger btn-sm"
                                                onClick={() => handleDelete(comp.id, comp.name)}
                                                title="Deactivate"
                                            >
                                                <Trash2 size={12} />
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            ) : (
                <div className="empty-state">
                    <Building2 size={48} />
                    <h4>No competitors registered</h4>
                    <p>Click "Add Competitor" to start tracking competitor prices.</p>
                </div>
            )}

            {/* Toast */}
            {toast && (
                <div className={`toast ${toast.type}`} onClick={() => setToast(null)}>
                    {toast.message}
                </div>
            )}
        </>
    );
}
