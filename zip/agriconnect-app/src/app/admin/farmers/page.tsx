'use client';

import { useState, useEffect } from 'react';
import { apiRequest } from '@/lib/api';

interface Farmer {
    id: number;
    name: string;
    phone_number: string;
    district: string;
    cnic: string;
    land_holding: number;
    credit_limit: number;
    kyc_status: string;
    approved_by_admin: boolean;
    is_blacklisted: boolean;
    blacklist_category?: string;
    blacklist_reason?: string;
    blacklist_expiry_date?: string;
}

interface BlacklistAuditLog {
    id: number;
    farmer_id: number;
    action: string;
    previous_status: boolean;
    new_status: boolean;
    reason?: string;
    category?: string;
    created_at: string;
}

const BLACKLIST_CATEGORIES = [
    { value: 'PAYMENT_DEFAULT', label: 'Payment Default', icon: 'credit_card_off', description: 'Missed or defaulted payments' },
    { value: 'FRAUD', label: 'Fraud', icon: 'gpp_bad', description: 'Fraudulent activity detected' },
    { value: 'POLICY_VIOLATION', label: 'Policy Violation', icon: 'policy', description: 'Violated terms of service' },
    { value: 'KYC_FAILURE', label: 'KYC Failure', icon: 'badge', description: 'Failed identity verification' },
    { value: 'MANUAL_REVIEW', label: 'Manual Review', icon: 'rate_review', description: 'Requires administrative review' },
];

export default function AdminFarmersPage() {
    const [farmers, setFarmers] = useState<Farmer[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [selectedFarmer, setSelectedFarmer] = useState<any>(null);
    const [showAuditLogs, setShowAuditLogs] = useState(false);
    const [auditLogs, setAuditLogs] = useState<BlacklistAuditLog[]>([]);

    // Blacklist Modal State
    const [showBlacklistModal, setShowBlacklistModal] = useState(false);
    const [blacklistTarget, setBlacklistTarget] = useState<Farmer | null>(null);
    const [blacklistCategory, setBlacklistCategory] = useState('MANUAL_REVIEW');
    const [blacklistReason, setBlacklistReason] = useState('');
    const [isSubmitting, setIsSubmitting] = useState(false);

    useEffect(() => {
        fetchFarmers();
    }, []);

    const fetchFarmers = async () => {
        try {
            const data = await apiRequest<Farmer[]>('/admin/farmers');
            setFarmers(data);
        } catch (error) {
            console.error('Failed to fetch farmers:', error);
        } finally {
            setIsLoading(false);
        }
    };

    const viewFarmerDetails = async (farmerId: number) => {
        try {
            const details = await apiRequest(`/admin/farmers/${farmerId}`);
            setSelectedFarmer(details);
            setShowAuditLogs(false);

            // Fetch audit logs
            try {
                const logs = await apiRequest<BlacklistAuditLog[]>(`/admin/blacklist-audit/farmer/${farmerId}`);
                setAuditLogs(logs);
            } catch (error) {
                console.error('Failed to fetch audit logs:', error);
                setAuditLogs([]);
            }
        } catch (error: any) {
            alert(`Failed to fetch details: ${error.message}`);
        }
    };

    const updateCreditLimit = async (farmerId: number) => {
        const newLimit = prompt('Enter new credit limit (PKR):');
        if (!newLimit || isNaN(parseFloat(newLimit))) return;

        try {
            await apiRequest(`/admin/farmers/${farmerId}/credit-limit?new_limit=${parseFloat(newLimit)}`, {
                method: 'PUT'
            });
            alert('Credit limit updated successfully!');
            fetchFarmers();
        } catch (error: any) {
            alert(`Failed to update: ${error.message}`);
        }
    };

    const openBlacklistModal = (farmer: Farmer) => {
        setBlacklistTarget(farmer);
        setBlacklistCategory('MANUAL_REVIEW');
        setBlacklistReason('');
        setShowBlacklistModal(true);
    };

    const closeBlacklistModal = () => {
        setShowBlacklistModal(false);
        setBlacklistTarget(null);
        setBlacklistCategory('MANUAL_REVIEW');
        setBlacklistReason('');
    };

    const handleBlacklist = async () => {
        if (!blacklistTarget) return;

        setIsSubmitting(true);
        try {
            const url = `/admin/blacklist-farmer/${blacklistTarget.id}?category=${blacklistCategory}${blacklistReason ? `&reason=${encodeURIComponent(blacklistReason)}` : ''}`;
            await apiRequest(url, { method: 'PUT' });
            closeBlacklistModal();
            fetchFarmers();
        } catch (error: any) {
            alert(`Failed to blacklist: ${error.message}`);
        } finally {
            setIsSubmitting(false);
        }
    };

    const handleUnblacklist = async (farmerId: number) => {
        if (!confirm('Are you sure you want to remove this farmer from the blacklist?')) return;

        try {
            await apiRequest(`/admin/unblacklist-farmer/${farmerId}`, { method: 'PUT' });
            fetchFarmers();
        } catch (error: any) {
            alert(`Failed to unblacklist: ${error.message}`);
        }
    };

    if (isLoading) {
        return (
            <div className="flex justify-center items-center min-h-screen">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-trust-blue"></div>
            </div>
        );
    }

    return (
        <div className="p-6 max-w-7xl mx-auto pb-24 lg:pb-6">
            <div className="mb-6">
                <h1 className="text-3xl font-bold text-charcoal dark:text-off-white mb-2">Farmers Management</h1>
                <p className="text-gray-600 dark:text-gray-400">Manage farmer accounts and credit limits ({farmers.length} total)</p>
            </div>

            {/* Stats Summary */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
                <div className="bg-white dark:bg-charcoal/20 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
                    <div className="text-2xl font-bold text-charcoal dark:text-off-white">{farmers.length}</div>
                    <div className="text-sm text-gray-500">Total Farmers</div>
                </div>
                <div className="bg-white dark:bg-charcoal/20 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
                    <div className="text-2xl font-bold text-green-600">{farmers.filter(f => !f.is_blacklisted).length}</div>
                    <div className="text-sm text-gray-500">Active</div>
                </div>
                <div className="bg-white dark:bg-charcoal/20 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
                    <div className="text-2xl font-bold text-red-600">{farmers.filter(f => f.is_blacklisted).length}</div>
                    <div className="text-sm text-gray-500">Blacklisted</div>
                </div>
                <div className="bg-white dark:bg-charcoal/20 rounded-xl p-4 border border-gray-200 dark:border-gray-700">
                    <div className="text-2xl font-bold text-yellow-600">{farmers.filter(f => f.kyc_status === 'PENDING').length}</div>
                    <div className="text-sm text-gray-500">KYC Pending</div>
                </div>
            </div>

            {/* Farmers Table */}
            <div className="bg-white dark:bg-charcoal/20 rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead className="bg-gray-50 dark:bg-gray-800/50 border-b border-gray-200 dark:border-gray-700">
                            <tr>
                                <th className="text-left py-3 px-4 font-semibold text-sm">Name</th>
                                <th className="text-left py-3 px-4 font-semibold text-sm">District</th>
                                <th className="text-left py-3 px-4 font-semibold text-sm">Land (Acres)</th>
                                <th className="text-left py-3 px-4 font-semibold text-sm">Credit Limit</th>
                                <th className="text-center py-3 px-4 font-semibold text-sm">KYC Status</th>
                                <th className="text-center py-3 px-4 font-semibold text-sm">Status</th>
                                <th className="text-right py-3 px-4 font-semibold text-sm">Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {farmers.map((farmer) => (
                                <tr key={farmer.id} className={`border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50 ${farmer.is_blacklisted ? 'bg-red-50/50 dark:bg-red-900/10' : ''}`}>
                                    <td className="py-4 px-4">
                                        <div className="font-semibold text-charcoal dark:text-off-white">{farmer.name}</div>
                                        <div className="text-sm text-gray-500">{farmer.phone_number}</div>
                                    </td>
                                    <td className="py-4 px-4 text-sm">{farmer.district}</td>
                                    <td className="py-4 px-4 text-sm">{farmer.land_holding}</td>
                                    <td className="py-4 px-4">
                                        <div className="font-bold text-trust-blue">PKR {farmer.credit_limit.toLocaleString()}</div>
                                    </td>
                                    <td className="py-4 px-4 text-center">
                                        <span className={`px-3 py-1 rounded-full text-xs font-semibold ${farmer.kyc_status === 'APPROVED' ? 'bg-green-100 text-green-700' :
                                            farmer.kyc_status === 'REJECTED' ? 'bg-red-100 text-red-700' :
                                                'bg-yellow-100 text-yellow-700'
                                            }`}>
                                            {farmer.kyc_status}
                                        </span>
                                    </td>
                                    <td className="py-4 px-4 text-center">
                                        {farmer.is_blacklisted ? (
                                            <div className="flex flex-col items-center gap-1">
                                                <span className="px-3 py-1 rounded-full text-xs font-semibold bg-red-100 text-red-700 flex items-center gap-1">
                                                    <span className="material-symbols-outlined text-sm">block</span>
                                                    Blacklisted
                                                </span>
                                                {farmer.blacklist_category && (
                                                    <span className="text-xs text-gray-500">{farmer.blacklist_category}</span>
                                                )}
                                            </div>
                                        ) : (
                                            <span className="px-3 py-1 rounded-full text-xs font-semibold bg-green-100 text-green-700">
                                                Active
                                            </span>
                                        )}
                                    </td>
                                    <td className="py-4 px-4 text-right">
                                        <div className="flex items-center justify-end gap-2">
                                            <button
                                                onClick={() => viewFarmerDetails(farmer.id)}
                                                className="px-3 py-1.5 bg-trust-blue text-white text-xs rounded-lg hover:bg-trust-blue/90 flex items-center gap-1"
                                            >
                                                <span className="material-symbols-outlined text-sm">visibility</span>
                                                View
                                            </button>
                                            <button
                                                onClick={() => updateCreditLimit(farmer.id)}
                                                className="px-3 py-1.5 bg-indus-green text-white text-xs rounded-lg hover:bg-indus-green/90 flex items-center gap-1"
                                            >
                                                <span className="material-symbols-outlined text-sm">edit</span>
                                                Credit
                                            </button>
                                            {farmer.is_blacklisted ? (
                                                <button
                                                    onClick={() => handleUnblacklist(farmer.id)}
                                                    className="px-3 py-1.5 bg-green-600 text-white text-xs rounded-lg hover:bg-green-700 flex items-center gap-1"
                                                >
                                                    <span className="material-symbols-outlined text-sm">check_circle</span>
                                                    Unblock
                                                </button>
                                            ) : (
                                                <button
                                                    onClick={() => openBlacklistModal(farmer)}
                                                    className="px-3 py-1.5 bg-red-600 text-white text-xs rounded-lg hover:bg-red-700 flex items-center gap-1"
                                                >
                                                    <span className="material-symbols-outlined text-sm">block</span>
                                                    Block
                                                </button>
                                            )}
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>

            {/* Blacklist Modal */}
            {showBlacklistModal && blacklistTarget && (
                <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4 overflow-y-auto">
                    <div className="bg-white dark:bg-charcoal rounded-2xl max-w-lg w-full shadow-2xl my-8 max-h-[90vh] flex flex-col">
                        {/* Header */}
                        <div className="bg-gradient-to-r from-red-600 to-red-700 p-6 rounded-t-2xl flex-shrink-0">
                            <div className="flex items-center justify-between">
                                <div className="flex items-center gap-3">
                                    <div className="w-12 h-12 bg-white/20 rounded-full flex items-center justify-center">
                                        <span className="material-symbols-outlined text-white text-2xl">block</span>
                                    </div>
                                    <div>
                                        <h2 className="text-xl font-bold text-white">Blacklist Farmer</h2>
                                        <p className="text-red-100 text-sm">This will restrict account access</p>
                                    </div>
                                </div>
                                <button
                                    onClick={closeBlacklistModal}
                                    className="text-white/80 hover:text-white"
                                >
                                    <span className="material-symbols-outlined">close</span>
                                </button>
                            </div>
                        </div>

                        {/* Content */}
                        <div className="p-6 space-y-6 overflow-y-auto flex-1">
                            {/* Target Info */}
                            <div className="bg-gray-50 dark:bg-gray-800/50 rounded-xl p-4">
                                <div className="flex items-center gap-4">
                                    <div className="w-14 h-14 bg-gray-200 dark:bg-gray-700 rounded-full flex items-center justify-center">
                                        <span className="material-symbols-outlined text-2xl text-gray-500">person</span>
                                    </div>
                                    <div>
                                        <h3 className="font-bold text-charcoal dark:text-off-white text-lg">{blacklistTarget.name}</h3>
                                        <p className="text-sm text-gray-500">{blacklistTarget.phone_number}</p>
                                        <p className="text-sm text-gray-500">{blacklistTarget.district}</p>
                                    </div>
                                </div>
                            </div>

                            {/* Category Selection */}
                            <div>
                                <label className="block text-sm font-semibold text-charcoal dark:text-off-white mb-3">
                                    Blacklist Category *
                                </label>
                                <div className="grid grid-cols-1 gap-2">
                                    {BLACKLIST_CATEGORIES.map((cat) => (
                                        <button
                                            key={cat.value}
                                            type="button"
                                            onClick={() => setBlacklistCategory(cat.value)}
                                            className={`flex items-center gap-3 p-3 rounded-xl border-2 transition-all text-left ${
                                                blacklistCategory === cat.value
                                                    ? 'border-red-500 bg-red-50 dark:bg-red-900/20'
                                                    : 'border-gray-200 dark:border-gray-700 hover:border-gray-300'
                                            }`}
                                        >
                                            <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                                                blacklistCategory === cat.value
                                                    ? 'bg-red-500 text-white'
                                                    : 'bg-gray-100 dark:bg-gray-800 text-gray-500'
                                            }`}>
                                                <span className="material-symbols-outlined">{cat.icon}</span>
                                            </div>
                                            <div className="flex-1">
                                                <div className={`font-semibold ${
                                                    blacklistCategory === cat.value
                                                        ? 'text-red-700 dark:text-red-400'
                                                        : 'text-charcoal dark:text-off-white'
                                                }`}>
                                                    {cat.label}
                                                </div>
                                                <div className="text-xs text-gray-500">{cat.description}</div>
                                            </div>
                                            {blacklistCategory === cat.value && (
                                                <span className="material-symbols-outlined text-red-500">check_circle</span>
                                            )}
                                        </button>
                                    ))}
                                </div>
                            </div>

                            {/* Reason */}
                            <div>
                                <label className="block text-sm font-semibold text-charcoal dark:text-off-white mb-2">
                                    Reason (Optional)
                                </label>
                                <textarea
                                    value={blacklistReason}
                                    onChange={(e) => setBlacklistReason(e.target.value)}
                                    placeholder="Enter additional details about this action..."
                                    className="w-full px-4 py-3 rounded-xl border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-charcoal dark:text-off-white focus:ring-2 focus:ring-red-500 focus:border-transparent resize-none"
                                    rows={3}
                                />
                            </div>

                            {/* Warning */}
                            <div className="bg-yellow-50 dark:bg-yellow-900/20 rounded-xl p-4 border border-yellow-200 dark:border-yellow-800">
                                <div className="flex items-start gap-3">
                                    <span className="material-symbols-outlined text-yellow-600">warning</span>
                                    <div className="text-sm">
                                        <p className="font-semibold text-yellow-700 dark:text-yellow-400">Warning</p>
                                        <p className="text-yellow-600 dark:text-yellow-500">
                                            This action will restrict the farmer's access to the marketplace and BNPL services.
                                            The blacklist expires automatically after 3 months.
                                        </p>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Actions - Fixed at bottom */}
                        <div className="flex gap-3 p-6 border-t border-gray-200 dark:border-gray-700 bg-white dark:bg-charcoal rounded-b-2xl flex-shrink-0">
                            <button
                                onClick={closeBlacklistModal}
                                className="flex-1 py-3 px-4 bg-gray-100 dark:bg-gray-800 text-charcoal dark:text-off-white rounded-xl font-semibold hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={handleBlacklist}
                                disabled={isSubmitting}
                                className="flex-1 py-3 px-4 bg-red-600 text-white rounded-xl font-semibold hover:bg-red-700 transition-colors disabled:opacity-50 flex items-center justify-center gap-2"
                            >
                                {isSubmitting ? (
                                    <>
                                        <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                                        Processing...
                                    </>
                                ) : (
                                    <>
                                        <span className="material-symbols-outlined">block</span>
                                        Confirm Blacklist
                                    </>
                                )}
                            </button>
                        </div>
                    </div>
                </div>
            )}

            {/* Farmer Details Modal */}
            {selectedFarmer && (
                <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
                    <div className="bg-white dark:bg-charcoal rounded-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
                        <div className="p-6 border-b border-gray-200 dark:border-gray-700 flex justify-between items-center">
                            <h2 className="text-2xl font-bold text-charcoal dark:text-off-white">Farmer Details</h2>
                            <button onClick={() => setSelectedFarmer(null)} className="text-gray-500 hover:text-gray-700">
                                <span className="material-symbols-outlined">close</span>
                            </button>
                        </div>
                        <div className="p-6">
                            <div className="grid grid-cols-2 gap-4 mb-6">
                                <div>
                                    <div className="text-sm text-gray-500">Name</div>
                                    <div className="font-semibold">{selectedFarmer.farmer.name}</div>
                                </div>
                                <div>
                                    <div className="text-sm text-gray-500">Total Orders</div>
                                    <div className="font-semibold">{selectedFarmer.total_orders}</div>
                                </div>
                                <div>
                                    <div className="text-sm text-gray-500">Total Spent</div>
                                    <div className="font-semibold text-trust-blue">PKR {selectedFarmer.total_spent.toLocaleString()}</div>
                                </div>
                                <div>
                                    <div className="text-sm text-gray-500">Credit Limit</div>
                                    <div className="font-semibold text-indus-green">PKR {selectedFarmer.farmer.credit_limit.toLocaleString()}</div>
                                </div>
                            </div>

                            {selectedFarmer.risk_profile && (
                                <div className="bg-gray-50 dark:bg-gray-800/50 rounded-lg p-4 mb-4">
                                    <h3 className="font-bold mb-2">Risk Profile</h3>
                                    <div className="grid grid-cols-2 gap-2 text-sm">
                                        <div>Risk Score: <span className="font-semibold">{selectedFarmer.risk_profile.risk_score}</span></div>
                                        <div>Risk Label: <span className="font-semibold">{selectedFarmer.risk_profile.risk_label}</span></div>
                                    </div>
                                </div>
                            )}

                            {/* Blacklist Status */}
                            {selectedFarmer.farmer.is_blacklisted && (
                                <div className="bg-red-50 dark:bg-red-900/20 rounded-lg p-4 mb-4 border border-red-200 dark:border-red-800">
                                    <h3 className="font-bold mb-3 text-red-700 dark:text-red-400 flex items-center gap-2">
                                        <span className="material-symbols-outlined">block</span>
                                        Blacklist Status
                                    </h3>
                                    <div className="grid grid-cols-2 gap-4 text-sm">
                                        <div>
                                            <span className="text-gray-500">Category:</span>
                                            <span className="font-semibold ml-2 text-red-700">{selectedFarmer.farmer.blacklist_category || 'N/A'}</span>
                                        </div>
                                        <div>
                                            <span className="text-gray-500">Reason:</span>
                                            <span className="font-semibold ml-2">{selectedFarmer.farmer.blacklist_reason || 'N/A'}</span>
                                        </div>
                                        {selectedFarmer.farmer.blacklist_expiry_date && (
                                            <div className="col-span-2">
                                                <span className="text-gray-500">Expires:</span>
                                                <span className="font-semibold ml-2">{new Date(selectedFarmer.farmer.blacklist_expiry_date).toLocaleDateString()}</span>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            )}

                            {/* Audit Logs Section */}
                            <div className="border-t border-gray-200 dark:border-gray-700 pt-4">
                                <button
                                    onClick={() => setShowAuditLogs(!showAuditLogs)}
                                    className="flex items-center gap-2 text-sm font-semibold text-trust-blue hover:text-trust-blue/80 mb-2"
                                >
                                    <span className="material-symbols-outlined text-lg">
                                        {showAuditLogs ? 'expand_less' : 'expand_more'}
                                    </span>
                                    Blacklist History ({auditLogs.length})
                                </button>

                                {showAuditLogs && (
                                    <div className="mt-2 max-h-60 overflow-y-auto">
                                        {auditLogs.length === 0 ? (
                                            <p className="text-sm text-gray-500">No blacklist history</p>
                                        ) : (
                                            <div className="space-y-2">
                                                {auditLogs.map((log) => (
                                                    <div key={log.id} className="bg-gray-50 dark:bg-gray-800/50 rounded p-3 text-xs">
                                                        <div className="flex justify-between items-start mb-1">
                                                            <span className={`font-semibold ${log.action === 'BLACKLIST' ? 'text-red-600' : log.action === 'UNBLACKLIST' ? 'text-green-600' : 'text-orange-600'}`}>
                                                                {log.action}
                                                            </span>
                                                            <span className="text-gray-500">
                                                                {new Date(log.created_at).toLocaleString()}
                                                            </span>
                                                        </div>
                                                        {log.category && (
                                                            <div className="text-gray-600 dark:text-gray-400">Category: {log.category}</div>
                                                        )}
                                                        {log.reason && (
                                                            <div className="text-gray-600 dark:text-gray-400">Reason: {log.reason}</div>
                                                        )}
                                                        <div className="text-gray-500 mt-1">
                                                            Status: {log.previous_status ? 'Blacklisted' : 'Active'} → {log.new_status ? 'Blacklisted' : 'Active'}
                                                        </div>
                                                    </div>
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
