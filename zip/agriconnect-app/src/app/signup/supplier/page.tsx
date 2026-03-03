'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { apiRequest } from '@/lib/api';
import {
    validateSupplierSignup,
    validatePassword,
    validateCNIC,
    validatePhoneNumber,
    validateUsername,
    validateEmail,
    validateBusinessName,
    FormErrors,
    PasswordStrength
} from '@/lib/validations';

const BUSINESS_TYPES = [
    { value: 'fertilizer', label: 'Fertilizer Supplier', icon: 'science' },
    { value: 'seeds', label: 'Seeds & Plants', icon: 'grass' },
    { value: 'pesticides', label: 'Pesticides & Chemicals', icon: 'pest_control' },
    { value: 'equipment', label: 'Farm Equipment', icon: 'agriculture' },
    { value: 'irrigation', label: 'Irrigation Systems', icon: 'water_drop' },
    { value: 'general', label: 'General Agricultural Supplies', icon: 'store' },
];

export default function SupplierSignup() {
    const router = useRouter();
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState('');
    const [fieldErrors, setFieldErrors] = useState<FormErrors>({});
    const [touched, setTouched] = useState<{ [key: string]: boolean }>({});
    const [passwordStrength, setPasswordStrength] = useState<PasswordStrength | null>(null);
    const [formData, setFormData] = useState({
        business_name: '',
        owner_name: '',
        email: '',
        phone_number: '',
        cnic: '',
        address: '',
        location: '',
        business_type: '',
        username: '',
        password: '',
        confirm_password: ''
    });

    // Real-time password strength check
    useEffect(() => {
        if (formData.password) {
            setPasswordStrength(validatePassword(formData.password));
        } else {
            setPasswordStrength(null);
        }
    }, [formData.password]);

    // Format CNIC as user types
    const formatCNIC = (value: string) => {
        const digits = value.replace(/\D/g, '').slice(0, 13);
        if (digits.length <= 5) return digits;
        if (digits.length <= 12) return `${digits.slice(0, 5)}-${digits.slice(5)}`;
        return `${digits.slice(0, 5)}-${digits.slice(5, 12)}-${digits.slice(12)}`;
    };

    // Format phone number as user types
    const formatPhone = (value: string) => {
        return value.replace(/\D/g, '').slice(0, 11);
    };

    const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
        const { name, value } = e.target;
        let formattedValue = value;

        // Apply formatting
        if (name === 'cnic') {
            formattedValue = formatCNIC(value);
        } else if (name === 'phone_number') {
            formattedValue = formatPhone(value);
        } else if (name === 'username') {
            formattedValue = value.toLowerCase().replace(/[^a-z0-9_]/g, '');
        } else if (name === 'email') {
            formattedValue = value.toLowerCase().trim();
        }

        setFormData(prev => ({ ...prev, [name]: formattedValue }));

        // Clear field error when user starts typing
        if (fieldErrors[name]) {
            setFieldErrors(prev => ({ ...prev, [name]: '' }));
        }
    };

    const handleBlur = (e: React.FocusEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
        const { name } = e.target;
        setTouched(prev => ({ ...prev, [name]: true }));

        // Validate single field on blur
        const errors = validateSupplierSignup(formData);
        if (errors[name]) {
            setFieldErrors(prev => ({ ...prev, [name]: errors[name] }));
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');

        // Validate all fields
        const errors = validateSupplierSignup(formData);

        if (Object.keys(errors).length > 0) {
            setFieldErrors(errors);
            setTouched(Object.keys(formData).reduce((acc, key) => ({ ...acc, [key]: true }), {}));
            setError('Please fix the errors below before submitting.');
            return;
        }

        setIsLoading(true);

        try {
            await apiRequest('/suppliers/signup', {
                method: 'POST',
                body: JSON.stringify({
                    business_name: formData.business_name.trim(),
                    owner_name: formData.owner_name.trim() || null,
                    email: formData.email.trim().toLowerCase(),
                    phone_number: formData.phone_number,
                    cnic: formData.cnic || null,
                    address: formData.address.trim() || null,
                    location: formData.location.trim() || null,
                    business_type: formData.business_type || null,
                    username: formData.username,
                    password: formData.password
                })
            });

            router.push('/login?role=supplier&registered=true');
        } catch (err: any) {
            setError(err.message || 'Registration failed. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    const getInputClassName = (fieldName: string) => {
        const baseClass = "w-full px-4 py-2 border rounded-lg focus:ring-2 focus:ring-trust-blue/50 focus:border-trust-blue outline-none bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-400 transition-colors";
        if (touched[fieldName] && fieldErrors[fieldName]) {
            return `${baseClass} border-red-500 dark:border-red-500`;
        }
        if (touched[fieldName] && !fieldErrors[fieldName] && formData[fieldName as keyof typeof formData]) {
            return `${baseClass} border-green-500 dark:border-green-500`;
        }
        return `${baseClass} border-gray-300 dark:border-gray-600`;
    };

    const getStrengthColor = (strength: string) => {
        switch (strength) {
            case 'strong': return 'bg-green-500';
            case 'medium': return 'bg-yellow-500';
            default: return 'bg-red-500';
        }
    };

    return (
        <div className="min-h-screen bg-off-white dark:bg-background-dark py-12 px-4 sm:px-6 lg:px-8 flex items-center justify-center">
            <div className="max-w-4xl w-full bg-white dark:bg-container-dark rounded-2xl shadow-xl overflow-hidden flex flex-col md:flex-row">

                {/* Visual Side */}
                <div className="md:w-5/12 bg-trust-blue p-8 flex flex-col justify-between text-white relative overflow-hidden">
                    <div className="absolute top-0 left-0 w-full h-full opacity-10 pointer-events-none">
                        <svg className="w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="none">
                            <path d="M0 100 C 20 0 50 0 100 100 Z" fill="currentColor" />
                        </svg>
                    </div>

                    <div className="relative z-10">
                        <div className="flex items-center gap-2 mb-8">
                            <span className="material-symbols-outlined text-3xl">store</span>
                            <span className="text-2xl font-bold tracking-tight">AgriConnect</span>
                        </div>
                        <h2 className="text-3xl font-bold mb-4">Become a Supplier Partner</h2>
                        <p className="text-white/80 mb-6">Join Pakistan's leading agricultural marketplace and grow your business</p>
                        <ul className="space-y-4 opacity-90">
                            <li className="flex items-center gap-3">
                                <span className="material-symbols-outlined text-yellow-300">verified</span>
                                <span>Access Thousands of Farmers</span>
                            </li>
                            <li className="flex items-center gap-3">
                                <span className="material-symbols-outlined text-yellow-300">verified</span>
                                <span>Secure Payment Processing</span>
                            </li>
                            <li className="flex items-center gap-3">
                                <span className="material-symbols-outlined text-yellow-300">verified</span>
                                <span>Real-time Order Management</span>
                            </li>
                            <li className="flex items-center gap-3">
                                <span className="material-symbols-outlined text-yellow-300">verified</span>
                                <span>Analytics & Business Insights</span>
                            </li>
                        </ul>
                    </div>

                    <div className="relative z-10 mt-12">
                        <p className="text-sm opacity-75">Already have an account?</p>
                        <Link href="/login?role=supplier" className="inline-block mt-2 px-6 py-2 border-2 border-white rounded-lg font-semibold hover:bg-white hover:text-trust-blue transition-colors">
                            Sign In
                        </Link>
                    </div>
                </div>

                {/* Form Side */}
                <div className="md:w-7/12 p-8 lg:p-12 overflow-y-auto max-h-[90vh]">
                    <h2 className="text-2xl font-bold text-gray-900 dark:text-gray-100 mb-6">Register Your Business</h2>

                    {error && (
                        <div className="mb-6 p-4 bg-red-50 dark:bg-red-900/20 border-l-4 border-red-500 text-red-700 dark:text-red-400 flex items-start gap-2 rounded">
                            <span className="material-symbols-outlined text-xl">error</span>
                            <span className="text-sm">{error}</span>
                        </div>
                    )}

                    <form onSubmit={handleSubmit} className="space-y-6">
                        {/* Business Info */}
                        <div>
                            <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-4">Business Information</h3>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {/* Business Name */}
                                <div className="col-span-2">
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                        Business Name <span className="text-red-500">*</span>
                                    </label>
                                    <input
                                        name="business_name"
                                        type="text"
                                        required
                                        value={formData.business_name}
                                        onChange={handleChange}
                                        onBlur={handleBlur}
                                        className={getInputClassName('business_name')}
                                        placeholder="Ali Fertilizers & Seeds"
                                    />
                                    {touched.business_name && fieldErrors.business_name && (
                                        <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">error</span>
                                            {fieldErrors.business_name}
                                        </p>
                                    )}
                                </div>

                                {/* Business Type */}
                                <div className="col-span-2">
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                        Business Type <span className="text-red-500">*</span>
                                    </label>
                                    <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                                        {BUSINESS_TYPES.map((type) => (
                                            <button
                                                key={type.value}
                                                type="button"
                                                onClick={() => {
                                                    setFormData(prev => ({ ...prev, business_type: type.value }));
                                                    setTouched(prev => ({ ...prev, business_type: true }));
                                                    if (fieldErrors.business_type) {
                                                        setFieldErrors(prev => ({ ...prev, business_type: '' }));
                                                    }
                                                }}
                                                className={`p-3 rounded-lg border-2 transition-all flex flex-col items-center gap-1 ${
                                                    formData.business_type === type.value
                                                        ? 'border-trust-blue bg-trust-blue/10 text-trust-blue'
                                                        : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 text-gray-600 dark:text-gray-400'
                                                }`}
                                            >
                                                <span className="material-symbols-outlined">{type.icon}</span>
                                                <span className="text-xs font-medium text-center">{type.label}</span>
                                            </button>
                                        ))}
                                    </div>
                                    {touched.business_type && fieldErrors.business_type && (
                                        <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">error</span>
                                            {fieldErrors.business_type}
                                        </p>
                                    )}
                                </div>

                                {/* Owner Name */}
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                        Owner Name
                                    </label>
                                    <input
                                        name="owner_name"
                                        type="text"
                                        value={formData.owner_name}
                                        onChange={handleChange}
                                        onBlur={handleBlur}
                                        className={getInputClassName('owner_name')}
                                        placeholder="Ali Khan"
                                    />
                                    {touched.owner_name && fieldErrors.owner_name && (
                                        <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">error</span>
                                            {fieldErrors.owner_name}
                                        </p>
                                    )}
                                </div>

                                {/* CNIC */}
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                        CNIC
                                    </label>
                                    <input
                                        name="cnic"
                                        type="text"
                                        value={formData.cnic}
                                        onChange={handleChange}
                                        onBlur={handleBlur}
                                        className={getInputClassName('cnic')}
                                        placeholder="35201-1234567-1"
                                        maxLength={15}
                                    />
                                    {touched.cnic && fieldErrors.cnic && (
                                        <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">error</span>
                                            {fieldErrors.cnic}
                                        </p>
                                    )}
                                    <p className="mt-1 text-xs text-gray-400">Format: XXXXX-XXXXXXX-X</p>
                                </div>
                            </div>
                        </div>

                        <hr className="border-gray-200 dark:border-gray-700" />

                        {/* Contact Info */}
                        <div>
                            <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-4">Contact Information</h3>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {/* Email */}
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                        Email <span className="text-red-500">*</span>
                                    </label>
                                    <input
                                        name="email"
                                        type="email"
                                        required
                                        value={formData.email}
                                        onChange={handleChange}
                                        onBlur={handleBlur}
                                        className={getInputClassName('email')}
                                        placeholder="business@example.com"
                                    />
                                    {touched.email && fieldErrors.email && (
                                        <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">error</span>
                                            {fieldErrors.email}
                                        </p>
                                    )}
                                </div>

                                {/* Phone Number */}
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                        Phone Number <span className="text-red-500">*</span>
                                    </label>
                                    <input
                                        name="phone_number"
                                        type="tel"
                                        required
                                        value={formData.phone_number}
                                        onChange={handleChange}
                                        onBlur={handleBlur}
                                        className={getInputClassName('phone_number')}
                                        placeholder="03001234567"
                                        maxLength={11}
                                    />
                                    {touched.phone_number && fieldErrors.phone_number && (
                                        <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">error</span>
                                            {fieldErrors.phone_number}
                                        </p>
                                    )}
                                    <p className="mt-1 text-xs text-gray-400">Pakistani mobile: 03XXXXXXXXX</p>
                                </div>

                                {/* Location */}
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                        City/Location
                                    </label>
                                    <input
                                        name="location"
                                        type="text"
                                        value={formData.location}
                                        onChange={handleChange}
                                        onBlur={handleBlur}
                                        className={getInputClassName('location')}
                                        placeholder="Lahore"
                                    />
                                    {touched.location && fieldErrors.location && (
                                        <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">error</span>
                                            {fieldErrors.location}
                                        </p>
                                    )}
                                </div>

                                {/* Address */}
                                <div className="md:col-span-2">
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                        Business Address
                                    </label>
                                    <textarea
                                        name="address"
                                        value={formData.address}
                                        onChange={handleChange}
                                        onBlur={handleBlur}
                                        className={getInputClassName('address')}
                                        placeholder="Shop #123, Main Bazaar, Lahore"
                                        rows={2}
                                    />
                                    {touched.address && fieldErrors.address && (
                                        <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">error</span>
                                            {fieldErrors.address}
                                        </p>
                                    )}
                                </div>
                            </div>
                        </div>

                        <hr className="border-gray-200 dark:border-gray-700" />

                        {/* Account Access */}
                        <div>
                            <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wider mb-4">Account Access</h3>
                            <div className="space-y-4">
                                {/* Username */}
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                        Username <span className="text-red-500">*</span>
                                    </label>
                                    <input
                                        name="username"
                                        type="text"
                                        required
                                        value={formData.username}
                                        onChange={handleChange}
                                        onBlur={handleBlur}
                                        className={getInputClassName('username')}
                                        placeholder="ali_fertilizers"
                                        maxLength={20}
                                    />
                                    {touched.username && fieldErrors.username && (
                                        <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">error</span>
                                            {fieldErrors.username}
                                        </p>
                                    )}
                                    <p className="mt-1 text-xs text-gray-400">4-20 characters, letters, numbers, underscore only</p>
                                </div>

                                {/* Passwords */}
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                            Password <span className="text-red-500">*</span>
                                        </label>
                                        <input
                                            name="password"
                                            type="password"
                                            required
                                            value={formData.password}
                                            onChange={handleChange}
                                            onBlur={handleBlur}
                                            className={getInputClassName('password')}
                                            placeholder="Min 8 characters"
                                        />
                                        {touched.password && fieldErrors.password && (
                                            <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                                <span className="material-symbols-outlined text-sm">error</span>
                                                {fieldErrors.password}
                                            </p>
                                        )}
                                        {/* Password Strength Indicator */}
                                        {passwordStrength && formData.password && (
                                            <div className="mt-2">
                                                <div className="flex gap-1 mb-1">
                                                    <div className={`h-1 flex-1 rounded ${passwordStrength.score >= 1 ? getStrengthColor(passwordStrength.strength) : 'bg-gray-200'}`}></div>
                                                    <div className={`h-1 flex-1 rounded ${passwordStrength.score >= 3 ? getStrengthColor(passwordStrength.strength) : 'bg-gray-200'}`}></div>
                                                    <div className={`h-1 flex-1 rounded ${passwordStrength.score >= 5 ? getStrengthColor(passwordStrength.strength) : 'bg-gray-200'}`}></div>
                                                </div>
                                                <p className={`text-xs ${passwordStrength.strength === 'strong' ? 'text-green-600' : passwordStrength.strength === 'medium' ? 'text-yellow-600' : 'text-red-600'}`}>
                                                    Password strength: {passwordStrength.strength}
                                                </p>
                                                {passwordStrength.suggestions.length > 0 && (
                                                    <p className="text-xs text-gray-400 mt-1">
                                                        Tip: {passwordStrength.suggestions[0]}
                                                    </p>
                                                )}
                                            </div>
                                        )}
                                    </div>
                                    <div>
                                        <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                                            Confirm Password <span className="text-red-500">*</span>
                                        </label>
                                        <input
                                            name="confirm_password"
                                            type="password"
                                            required
                                            value={formData.confirm_password}
                                            onChange={handleChange}
                                            onBlur={handleBlur}
                                            className={getInputClassName('confirm_password')}
                                            placeholder="Re-enter password"
                                        />
                                        {touched.confirm_password && fieldErrors.confirm_password && (
                                            <p className="mt-1 text-xs text-red-500 flex items-center gap-1">
                                                <span className="material-symbols-outlined text-sm">error</span>
                                                {fieldErrors.confirm_password}
                                            </p>
                                        )}
                                        {formData.confirm_password && formData.password === formData.confirm_password && (
                                            <p className="mt-1 text-xs text-green-600 flex items-center gap-1">
                                                <span className="material-symbols-outlined text-sm">check_circle</span>
                                                Passwords match
                                            </p>
                                        )}
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Terms Notice */}
                        <p className="text-xs text-gray-500 dark:text-gray-400">
                            By registering, you agree to our{' '}
                            <Link href="/terms" className="text-trust-blue hover:underline">Terms of Service</Link>
                            {' '}and{' '}
                            <Link href="/privacy-policy" className="text-trust-blue hover:underline">Privacy Policy</Link>
                        </p>

                        <button
                            type="submit"
                            disabled={isLoading}
                            className="w-full bg-trust-blue text-white py-3 rounded-xl font-bold text-lg hover:bg-trust-blue/90 transition-all shadow-lg shadow-trust-blue/20 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                        >
                            {isLoading ? (
                                <>
                                    <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                                    Creating Account...
                                </>
                            ) : (
                                <>
                                    <span className="material-symbols-outlined">storefront</span>
                                    Register Business
                                </>
                            )}
                        </button>
                    </form>
                </div>
            </div>
        </div>
    );
}
