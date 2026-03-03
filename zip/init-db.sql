-- ============================================
-- AgriConnect Database Initialization Script
-- Runs automatically when Docker container starts
-- ============================================

-- ============================================
-- ADMIN ACCOUNTS
-- ============================================
INSERT INTO admins (username, password, email) VALUES
('admin', 'admin123', 'admin@agriconnect.pk'),
('supervisor', 'super123', 'supervisor@agriconnect.pk')
ON CONFLICT (username) DO NOTHING;

-- ============================================
-- FARMERS (5 farmers - 4 approved, 1 pending)
-- ============================================
INSERT INTO farmers (name, phone_number, district, tehsil, village, cnic, land_holding, username, password, kyc_status, approved_by_admin, is_blacklisted, credit_limit, original_credit_limit) VALUES
('Ahmed Khan', '03001234567', 'Lahore', 'Model Town', 'Green Valley', '35201-1234567-1', 5.5, 'ahmed_farmer', 'farmer123', 'VERIFIED', true, false, 50000.00, 50000.00),
('Fatima Bibi', '03012345678', 'Faisalabad', 'Jaranwala', 'Chak 45', '33100-7654321-2', 8.0, 'fatima_zara', 'farmer123', 'VERIFIED', true, false, 75000.00, 75000.00),
('Bilal Ahmad', '03023456789', 'Multan', 'Shujabad', 'Basti Malook', '36302-1122334-3', 12.0, 'bilal_khan', 'farmer123', 'VERIFIED', true, false, 100000.00, 100000.00),
('Ayesha Siddiqui', '03034567890', 'Sahiwal', 'Chichawatni', 'Harappa Road', '57201-9988776-4', 3.0, 'ayesha_farm', 'farmer123', 'VERIFIED', true, false, 30000.00, 30000.00),
('Usman Ghani', '03045678901', 'Rawalpindi', 'Gujar Khan', 'Dina Village', '37201-5566778-5', 6.5, 'usman_crops', 'farmer123', 'PENDING', false, false, 0.00, 0.00)
ON CONFLICT (username) DO NOTHING;

-- ============================================
-- SUPPLIERS (4 suppliers - 3 approved, 1 pending)
-- ============================================
INSERT INTO suppliers (name, phone_number, business_name, business_type, business_address, district, username, password, is_verified, is_approved, rating, cnic, email) VALUES
('Ali Hassan', '03111234567', 'Ali Seeds & Fertilizers', 'RETAILER', 'Shop 12, Grain Market, Lahore', 'Lahore', 'ali_seeds', 'supplier123', true, true, 4.5, '35202-1111111-1', 'ali@seeds.pk'),
('Sara Malik', '03122345678', 'Green Agro Supplies', 'WHOLESALER', '45-B Industrial Area, Faisalabad', 'Faisalabad', 'green_agro', 'supplier123', true, true, 4.8, '33101-2222222-2', 'sara@greenagro.pk'),
('Kamran Sheikh', '03133456789', 'Kamran Pesticides', 'DISTRIBUTOR', 'Plot 78, Chemical Zone, Multan', 'Multan', 'kamran_pest', 'supplier123', true, true, 4.2, '36303-3333333-3', 'kamran@pesticides.pk'),
('Nadia Akram', '03144567890', 'Nadia Farm Equipment', 'RETAILER', '23 Machinery Market, Sahiwal', 'Sahiwal', 'nadia_equip', 'supplier123', false, false, 0.0, '57202-4444444-4', 'nadia@equipment.pk')
ON CONFLICT (username) DO NOTHING;

-- ============================================
-- PRODUCTS (12 products across categories)
-- ============================================
INSERT INTO products (name, category, description, price, stock, unit, supplier_id, rating, image_url) VALUES
-- Seeds
('Premium Wheat Seeds', 'SEEDS', 'High-yield certified wheat seeds for Rabi season', 1800.00, 500, 'kg', 1, 4.8, 'https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?w=400'),
('Hybrid Cotton Seeds', 'SEEDS', 'BT Cotton hybrid seeds with pest resistance', 2500.00, 300, 'kg', 1, 4.5, 'https://images.unsplash.com/photo-1599488615731-7e5c2823ff28?w=400'),
('Rice Seeds (Basmati)', 'SEEDS', 'Super Basmati rice seeds for Punjab region', 3200.00, 400, 'kg', 2, 4.9, 'https://images.unsplash.com/photo-1536304993881-ff6e9eefa2a6?w=400'),

-- Fertilizers
('Urea Fertilizer', 'FERTILIZER', 'High nitrogen content urea for crop growth', 2800.00, 1000, 'bag', 1, 4.6, 'https://images.unsplash.com/photo-1416879595882-3373a0480b5b?w=400'),
('DAP Fertilizer', 'FERTILIZER', 'Di-ammonium phosphate for soil nutrition', 6500.00, 800, 'bag', 2, 4.7, 'https://images.unsplash.com/photo-1464226184884-fa280b87c399?w=400'),
('Potash Fertilizer', 'FERTILIZER', 'Potassium-rich fertilizer for root development', 4200.00, 600, 'bag', 2, 4.4, 'https://images.unsplash.com/photo-1592982537447-7440770cbfc9?w=400'),

-- Pesticides
('Insecticide Spray', 'PESTICIDE', 'Broad-spectrum insecticide for cotton and vegetables', 950.00, 400, 'liter', 3, 4.3, 'https://images.unsplash.com/photo-1563514227147-6d2ff665a6a0?w=400'),
('Herbicide Weedkiller', 'PESTICIDE', 'Selective herbicide for wheat and rice fields', 1200.00, 350, 'liter', 3, 4.1, 'https://images.unsplash.com/photo-1625246333195-78d9c38ad449?w=400'),
('Fungicide Treatment', 'PESTICIDE', 'Fungal disease control for crops', 1500.00, 250, 'liter', 3, 4.5, 'https://images.unsplash.com/photo-1530836369250-ef72a3f5cda8?w=400'),

-- Equipment
('Manual Seed Drill', 'EQUIPMENT', 'Hand-operated seed planting machine', 8500.00, 50, 'piece', 4, 4.6, 'https://images.unsplash.com/photo-1593113598332-cd288d649433?w=400'),
('Irrigation Sprinkler Set', 'EQUIPMENT', 'Complete sprinkler system for 1 acre', 15000.00, 30, 'set', 4, 4.7, 'https://images.unsplash.com/photo-1563514227147-6d2ff665a6a0?w=400'),
('Soil Testing Kit', 'EQUIPMENT', 'NPK and pH testing kit for farmers', 2200.00, 100, 'kit', 4, 4.4, 'https://images.unsplash.com/photo-1416879595882-3373a0480b5b?w=400')
ON CONFLICT DO NOTHING;

-- ============================================
-- ORDERS (8 orders - various statuses)
-- ============================================
INSERT INTO orders (farmer_id, supplier_id, total_amount, status, payment_method, payment_status, delivery_address, notes, created_at) VALUES
(1, 1, 14000.00, 'DELIVERED', 'BNPL', 'PARTIAL', 'Green Valley, Model Town, Lahore', 'Urgent delivery needed', NOW() - INTERVAL '30 days'),
(1, 2, 9700.00, 'DELIVERED', 'BNPL', 'PENDING', 'Green Valley, Model Town, Lahore', NULL, NOW() - INTERVAL '20 days'),
(2, 1, 16800.00, 'SHIPPED', 'BNPL', 'PENDING', 'Chak 45, Jaranwala, Faisalabad', 'Call before delivery', NOW() - INTERVAL '10 days'),
(2, 3, 4750.00, 'CONFIRMED', 'CASH', 'PAID', 'Chak 45, Jaranwala, Faisalabad', NULL, NOW() - INTERVAL '5 days'),
(3, 2, 22900.00, 'DELIVERED', 'BNPL', 'PENDING', 'Basti Malook, Shujabad, Multan', 'Large order for season', NOW() - INTERVAL '25 days'),
(3, 1, 5600.00, 'PENDING', 'BNPL', 'PENDING', 'Basti Malook, Shujabad, Multan', NULL, NOW() - INTERVAL '2 days'),
(4, 3, 3150.00, 'DELIVERED', 'CASH', 'PAID', 'Harappa Road, Chichawatni, Sahiwal', NULL, NOW() - INTERVAL '15 days'),
(4, 4, 8500.00, 'SHIPPED', 'BNPL', 'PENDING', 'Harappa Road, Chichawatni, Sahiwal', 'Handle with care - equipment', NOW() - INTERVAL '7 days')
ON CONFLICT DO NOTHING;

-- ============================================
-- ORDER ITEMS
-- ============================================
INSERT INTO order_items (order_id, product_id, quantity, price, unit) VALUES
(1, 1, 5, 1800.00, 'kg'),
(1, 4, 2, 2800.00, 'bag'),
(2, 5, 1, 6500.00, 'bag'),
(2, 6, 1, 4200.00, 'bag'),
(3, 1, 8, 1800.00, 'kg'),
(3, 4, 1, 2800.00, 'bag'),
(4, 7, 5, 950.00, 'liter'),
(5, 3, 5, 3200.00, 'kg'),
(5, 5, 1, 6500.00, 'bag'),
(6, 4, 2, 2800.00, 'bag'),
(7, 8, 2, 1200.00, 'liter'),
(7, 9, 1, 1500.00, 'liter'),
(8, 10, 1, 8500.00, 'piece')
ON CONFLICT DO NOTHING;

-- ============================================
-- INSTALLMENTS (for BNPL orders)
-- ============================================
INSERT INTO installments (farmer_id, order_id, amount_due, due_date, status, paid_date) VALUES
-- Order 1 installments (partially paid)
(1, 1, 3500.00, NOW() - INTERVAL '20 days', 'PAID', NOW() - INTERVAL '18 days'),
(1, 1, 3500.00, NOW() + INTERVAL '10 days', 'PENDING', NULL),
(1, 1, 3500.00, NOW() + INTERVAL '40 days', 'PENDING', NULL),
(1, 1, 3500.00, NOW() + INTERVAL '70 days', 'PENDING', NULL),
-- Order 2 installments
(1, 2, 2425.00, NOW() + INTERVAL '10 days', 'PENDING', NULL),
(1, 2, 2425.00, NOW() + INTERVAL '40 days', 'PENDING', NULL),
(1, 2, 2425.00, NOW() + INTERVAL '70 days', 'PENDING', NULL),
(1, 2, 2425.00, NOW() + INTERVAL '100 days', 'PENDING', NULL),
-- Order 3 installments
(2, 3, 4200.00, NOW() + INTERVAL '20 days', 'PENDING', NULL),
(2, 3, 4200.00, NOW() + INTERVAL '50 days', 'PENDING', NULL),
(2, 3, 4200.00, NOW() + INTERVAL '80 days', 'PENDING', NULL),
(2, 3, 4200.00, NOW() + INTERVAL '110 days', 'PENDING', NULL),
-- Order 5 installments
(3, 5, 5725.00, NOW() - INTERVAL '5 days', 'OVERDUE', NULL),
(3, 5, 5725.00, NOW() + INTERVAL '25 days', 'PENDING', NULL),
(3, 5, 5725.00, NOW() + INTERVAL '55 days', 'PENDING', NULL),
(3, 5, 5725.00, NOW() + INTERVAL '85 days', 'PENDING', NULL),
-- Order 6 installments
(3, 6, 1400.00, NOW() + INTERVAL '28 days', 'PENDING', NULL),
(3, 6, 1400.00, NOW() + INTERVAL '58 days', 'PENDING', NULL),
(3, 6, 1400.00, NOW() + INTERVAL '88 days', 'PENDING', NULL),
(3, 6, 1400.00, NOW() + INTERVAL '118 days', 'PENDING', NULL),
-- Order 8 installments
(4, 8, 2125.00, NOW() + INTERVAL '23 days', 'PENDING', NULL),
(4, 8, 2125.00, NOW() + INTERVAL '53 days', 'PENDING', NULL),
(4, 8, 2125.00, NOW() + INTERVAL '83 days', 'PENDING', NULL),
(4, 8, 2125.00, NOW() + INTERVAL '113 days', 'PENDING', NULL)
ON CONFLICT DO NOTHING;

-- ============================================
-- INSURANCE PLANS
-- ============================================
INSERT INTO insurance_plans (name, description, premium_rate, coverage_amount, coverage_type, duration_months, is_active) VALUES
('Basic Crop Protection', 'Coverage against natural disasters including floods, droughts, and hailstorms', 2.5, 100000.00, 'CROP', 12, true),
('Premium Crop Shield', 'Comprehensive coverage including pests, diseases, and weather damage', 4.0, 250000.00, 'CROP', 12, true),
('Livestock Guard', 'Protection for cattle, goats, and poultry against disease and accidents', 3.5, 150000.00, 'LIVESTOCK', 12, true),
('Farm Equipment Cover', 'Insurance for tractors, harvesters, and farm machinery', 5.0, 500000.00, 'EQUIPMENT', 12, true)
ON CONFLICT DO NOTHING;

-- ============================================
-- INSURANCE POLICIES
-- ============================================
INSERT INTO insurance_policies (farmer_id, plan_id, start_date, end_date, premium_paid, status, claim_amount, claim_status) VALUES
(1, 1, NOW() - INTERVAL '6 months', NOW() + INTERVAL '6 months', 2500.00, 'ACTIVE', NULL, NULL),
(1, 3, NOW() - INTERVAL '3 months', NOW() + INTERVAL '9 months', 5250.00, 'ACTIVE', NULL, NULL),
(2, 2, NOW() - INTERVAL '8 months', NOW() + INTERVAL '4 months', 10000.00, 'ACTIVE', 50000.00, 'APPROVED'),
(3, 1, NOW() - INTERVAL '10 months', NOW() + INTERVAL '2 months', 2500.00, 'ACTIVE', NULL, NULL),
(3, 4, NOW() - INTERVAL '2 months', NOW() + INTERVAL '10 months', 25000.00, 'ACTIVE', NULL, NULL),
(4, 2, NOW() - INTERVAL '1 month', NOW() + INTERVAL '11 months', 10000.00, 'ACTIVE', 25000.00, 'PENDING')
ON CONFLICT DO NOTHING;

-- ============================================
-- TRANSACTIONS (Payment history)
-- ============================================
INSERT INTO transactions (farmer_id, installment_id, type, amount, notes, timestamp) VALUES
(1, 1, 'PAYMENT', 3500.00, 'First installment paid via JazzCash', NOW() - INTERVAL '18 days'),
(1, NULL, 'DEPOSIT', 5000.00, 'Wallet top-up', NOW() - INTERVAL '25 days'),
(2, NULL, 'DEPOSIT', 10000.00, 'Initial wallet funding', NOW() - INTERVAL '15 days'),
(2, NULL, 'INSURANCE_CLAIM', 50000.00, 'Flood damage claim approved', NOW() - INTERVAL '5 days'),
(3, NULL, 'DEPOSIT', 15000.00, 'Seasonal deposit', NOW() - INTERVAL '20 days'),
(3, NULL, 'PURCHASE', 22900.00, 'Order #5 - BNPL purchase', NOW() - INTERVAL '25 days'),
(4, NULL, 'DEPOSIT', 3000.00, 'Wallet funding', NOW() - INTERVAL '10 days'),
(4, NULL, 'PURCHASE', 3150.00, 'Order #7 - Cash purchase', NOW() - INTERVAL '15 days')
ON CONFLICT DO NOTHING;

-- ============================================
-- FARMER RISK PROFILES
-- ============================================
INSERT INTO farmer_risk_profiles (farmer_id, risk_score, risk_label, payment_history_score, land_value_score, credit_utilization_score, loan_to_income_ratio, is_risk_scored, last_calculated) VALUES
(1, 72.5, 'LOW', 85.0, 70.0, 65.0, 0.28, true, NOW() - INTERVAL '7 days'),
(2, 68.0, 'LOW', 90.0, 75.0, 60.0, 0.22, true, NOW() - INTERVAL '7 days'),
(3, 55.0, 'MEDIUM', 60.0, 80.0, 50.0, 0.45, true, NOW() - INTERVAL '7 days'),
(4, 78.0, 'LOW', 95.0, 55.0, 70.0, 0.18, true, NOW() - INTERVAL '7 days')
ON CONFLICT DO NOTHING;

-- ============================================
-- End of initialization
-- ============================================
