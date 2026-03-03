# Complete Tree Structure - "zip 5" Folder
## Full Directory Hierarchy with All Files

```
zip 5/
│
├── __MACOSX/                              # macOS metadata (auto-generated, can be ignored)
│   └── zip/
│       ├── agriconnect-app/
│       │   ├── public/
│       │   └── src/
│       └── newfyp/
│           ├── app/
│           └── newfyp/
│
└── zip/                                   # MAIN PROJECT DIRECTORY
    │
    ├── README.md                          # Project overview
    ├── DOCKER_SETUP.md                    # Docker setup guide
    ├── docker-compose.yml                 # Multi-container orchestration
    ├── init-db.sql                        # Database initialization script
    │
    ├── agriconnect-app/                   # NEXT.JS FRONTEND (Port 3000)
    │   ├── Dockerfile                     # Docker configuration for frontend
    │   ├── package.json                   # NPM dependencies
    │   ├── package-lock.json              # Locked dependency versions
    │   ├── tsconfig.json                  # TypeScript configuration
    │   ├── next.config.ts                 # Next.js framework config
    │   ├── eslint.config.mjs              # ESLint rules
    │   ├── tailwind.config.ts             # Tailwind CSS configuration
    │   ├── postcss.config.mjs             # PostCSS configuration
    │   ├── next-env.d.ts                  # Next.js type definitions
    │   ├── README.md                      # Frontend documentation
    │   │
    │   ├── public/                        # Static assets (images, icons)
    │   │   ├── favicon.ico
    │   │   └── [SVG files & images]
    │   │
    │   └── src/                           # Source code
    │       ├── app/                       # Next.js App Router pages (110+ routes)
    │       │   ├── layout.tsx             # Root layout
    │       │   ├── page.tsx               # Home page
    │       │   ├── globals.css            # Global styles
    │       │   │
    │       │   ├── admin/                 # Admin pages
    │       │   ├── admin_command_center/
    │       │   ├── admin_document_verification/
    │       │   ├── admin_login_-_secure/
    │       │   ├── audit_trail_viewer/
    │       │   ├── blacklist_management/
    │       │   ├── business_analytics_dashboard/
    │       │   ├── system_health_-_overview___real-time/
    │       │   ├── system_health_-_alerts___incidents/
    │       │   ├── system_health_-_backup___security/
    │       │   ├── system_health_-_capacity___alerts/
    │       │   ├── system_health_-_maintenance___deployment/
    │       │   ├── system_health_-_performance___logs/
    │       │   ├── risk_scoring_management/
    │       │   └── system_configuration_panel/
    │       │
    │       ├── farmer/                    # Farmer pages
    │       │   ├── farmer/
    │       │   ├── farmer_dashboard/
    │       │   ├── farmer_dashboard_-_variant/
    │       │   ├── farmer_management/
    │       │   ├── farm_profile_setup/
    │       │   ├── financial_wellness_dashboard_-_farmer/
    │       │   ├── tutorial_sequence_-_farmer/
    │       │   ├── cnic_scanning/
    │       │   ├── cnic_data_verification/
    │       │   ├── kyc_approval_queue/
    │       │   └── user_document_upload___manage/
    │       │
    │       ├── supplier/                  # Supplier pages
    │       │   ├── supplier/
    │       │   ├── supplier_dashboard/
    │       │   ├── supplier_login/
    │       │   ├── supplier_registration_form/
    │       │   ├── supplier_management/
    │       │   ├── supplier_profile___settings/
    │       │   ├── supplier_order_detail/
    │       │   ├── supplier_settlement_ledger/
    │       │   ├── supplier_business_intelligence_dashboard/
    │       │   ├── supplier_eval_-_overview_scorecard/
    │       │   ├── supplier_eval_-_detailed_metrics___growth/
    │       │   ├── supplier_eval_-_alerts___actions/
    │       │   └── supplier_eval_-_history___admin_tools/
    │       │
    │       ├── marketplace/               # Marketplace pages
    │       │   ├── marketplace_browsing/
    │       │   ├── product_catalog_manager/
    │       │   ├── product_detail_view/
    │       │   ├── order_history___tracking/
    │       │   ├── order_fulfillment_workflow/
    │       │   ├── order_confirmation_-_success/
    │       │   ├── payment_processing/
    │       │   ├── installment_planner/
    │       │   └── repayment_schedule/
    │       │
    │       ├── financial/                 # Financial pages
    │       │   ├── wallet_dashboard/
    │       │   ├── credit_limit_management/
    │       │   └── master_ledger_-_financial_transparency/
    │       │
    │       ├── insurance/                 # Insurance pages
    │       │   ├── crop_insurance___enrollment/
    │       │   └── insurance_management/
    │       │
    │       ├── community/                 # Community pages
    │       │   ├── community_home_feed/
    │       │   ├── community_-_create_post/
    │       │   └── community_-_q_a___expert_corner/
    │       │
    │       ├── weather/                   # Weather & analytics
    │       │   ├── agricultural_weather_dashboard/
    │       │   ├── agricultural_weather_intelligence_dashboard/
    │       │   └── report___analytics_center/
    │       │
    │       ├── help_support/              # Help & support pages
    │       │   ├── help_center_-_home_screen/
    │       │   ├── help_center_-_faq_article_view/
    │       │   ├── help_center_-_search___support/
    │       │   ├── feedback/
    │       │   ├── feedback_-_nps_survey/
    │       │   ├── feedback_-_order_rating/
    │       │   ├── feedback_-_supplier_rating/
    │       │   ├── feedback_-_feature_request/
    │       │   ├── feedback_-_in-app_experience/
    │       │   ├── feedback_-_admin_tools_dashboard/
    │       │   ├── notifications_center/
    │       │   └── urdu_chatbot_support/
    │       │
    │       ├── empty_states/              # Empty state pages
    │       │   ├── empty_state_-_notifications/
    │       │   ├── empty_state_-_orders/
    │       │   ├── empty_state_-_search_results/
    │       │   ├── empty_state_-_supplier_catalog/
    │       │   └── empty_state_-_wallet/
    │       │
    │       ├── loading_states/            # Loading indicator pages
    │       │   ├── loading_-_dashboard_skeleton/
    │       │   ├── loading_-_data_sync_banner/
    │       │   ├── loading_-_image_progressive/
    │       │   └── loading_-_processing_actions/
    │       │
    │       ├── overlays/                  # Overlay/modal pages
    │       │   ├── overlay_-_kyc_approved_success/
    │       │   ├── overlay_-_order_placed_success/
    │       │   ├── overlay_-_payment_success/
    │       │   └── tutorial_system_-_overlay_pattern/
    │       │
    │       ├── onboarding/                # Onboarding pages
    │       │   ├── onboarding/
    │       │   ├── splash_screen_-_welcome/
    │       │   └── language_selection/
    │       │
    │       ├── auth/                      # Authentication pages
    │       │   ├── login/
    │       │   ├── signup/
    │       │   ├── forgot-password/
    │       │   ├── otp_verification/
    │       │   └── otp-verification/
    │       │
    │       ├── legal/                     # Legal & policy pages
    │       │   ├── privacy-policy/
    │       │   ├── privacy_policy__legal_document/
    │       │   ├── terms/
    │       │   ├── sharait_aur_ahkam__terms___conditions_-_legal_document/
    │       │   ├── profile___settings/
    │       │   └── offline_mode_-_reassuring/
    │       │
    │       ├── error/                     # Error pages
    │       │   └── error_encountered_-_friendly/
    │       │
    │       ├── lib/                       # Utility & helper code
    │       │   ├── api.ts                 # HTTP client
    │       │   ├── validations.ts        # Form validation
    │       │   ├── contexts/             # React Context
    │       │   │   ├── AuthContext.tsx   # Auth state
    │       │   │   └── CartContext.tsx   # Cart state
    │       │   ├── mock-data/            # Test data
    │       │   ├── hooks/                # Custom React hooks
    │       │   ├── utils/                # Utility functions
    │       │   └── types/                # Type definitions
    │       │
    │       └── types/                    # TypeScript types
    │           └── index.ts              # Shared types
    │
    ├── newfyp/                            # FASTAPI BACKEND (Port 8000)
    │   ├── Dockerfile                     # Docker configuration
    │   ├── requirements.txt               # Python dependencies
    │   ├── pyvenv.cfg                     # Virtual environment config
    │   │
    │   ├── test.db                        # SQLite database
    │   │
    │   ├── SEED & MIGRATION SCRIPTS
    │   │   ├── seed_data.py               # Basic test data
    │   │   ├── seed_admin_test_data.py    # Admin user data
    │   │   ├── seed_comprehensive_data.py # Full test dataset
    │   │   ├── seed_insurance.py          # Insurance data
    │   │   ├── seed_supplier_data.py      # Supplier catalog
    │   │   ├── seed_log.txt               # Seed log
    │   │   ├── seed_log_2.txt
    │   │   ├── seed_log_3.txt
    │   │   ├── add_address_column.py      # Schema migration
    │   │   ├── fix_schema.py              # Schema fix
    │   │   ├── migrate_risk_audit.py      # Risk audit migration
    │   │   ├── update_db_schema.py        # Schema update
    │   │   ├── check_admin.py             # Admin check
    │   │   ├── check_farmer.py            # Farmer check
    │   │   ├── create_admin.py            # Create admin
    │   │   ├── debug_user.py              # Debug user
    │   │   └── simple_check.py            # Simple check
    │   │
    │   ├── TESTING
    │   │   ├── test_admin_login.js        # Admin login test
    │   │   └── test_output.txt            # Test output
    │   │
    │   ├── app/                           # APPLICATION CODE
    │   │   ├── __init__.py                # Package init
    │   │   ├── main.py                    # FastAPI app entry point
    │   │   ├── auth.py                    # JWT authentication
    │   │   ├── database.py                # SQLAlchemy config
    │   │   ├── models.py                  # ORM models
    │   │   ├── schemas.py                 # Pydantic schemas
    │   │   ├── schemas_dashboard.py       # Dashboard schemas
    │   │   ├── validators.py              # Validation logic
    │   │   │
    │   │   └── routes/                    # API ENDPOINTS
    │   │       ├── __init__.py
    │   │       ├── admin.py               # Admin endpoints
    │   │       ├── admin_temp.py          # Temp admin endpoints
    │   │       ├── documents.py           # Document upload & verification
    │   │       ├── farmers.py             # Farmer endpoints
    │   │       ├── finance.py             # Finance & payment endpoints
    │   │       ├── insurance.py           # Insurance endpoints
    │   │       ├── kyc.py                 # KYC endpoints
    │   │       ├── orders.py              # Order endpoints
    │   │       ├── products.py            # Product endpoints
    │   │       └── supplier.py            # Supplier endpoints
    │   │
    │   ├── newfyp/                        # PACKAGED PYTHON ENVIRONMENT
    │   │   ├── pyvenv.cfg
    │   │   ├── Include/                   # Header files
    │   │   ├── Lib/                       # Installed packages
    │   │   │   └── site-packages/         # Dependencies (FastAPI, SQLAlchemy, etc.)
    │   │   └── Scripts/                   # Executable scripts
    │   │
    │   ├── scripts/                       # UTILITY SCRIPTS
    │   │   ├── init_db.py                 # DB initialization
    │   │   └── start.sh                   # Start script
    │   │
    │   ├── tests/                         # TEST SUITE
    │   │   └── test_integration.py        # Integration tests
    │   │
    │   └── uploads/                       # FILE UPLOADS
    │       └── kyc/                       # KYC documents by user_id
    │           ├── user_123/
    │           ├── user_456/
    │           └── [... other user folders ...]
    │
    └── COMPLETE_FILE_STRUCTURE.md         # Detailed file structure (just created)
```

---

## SUMMARY

| Item | Count | Location |
|------|-------|----------|
| **Frontend Pages** | 110+ | `agriconnect-app/src/app/` |
| **Backend Modules** | 10 | `newfyp/app/routes/` |
| **Seed Scripts** | 7 | `newfyp/` |
| **Migration Scripts** | 4 | `newfyp/` |
| **Configuration Files** | 8 | Project root & subfolders |

### **Folder Size (Estimated)**
- `__MACOSX/` — ~500MB (macOS metadata, can delete)
- `agriconnect-app/node_modules/` — ~800MB (dependencies)
- `newfyp/newfyp/` — ~1.5GB (Python venv)
- Core project code — ~200MB

---

## KEY COMPONENTS

### Frontend (`agriconnect-app/`)
- **Framework**: Next.js 14+ with TypeScript
- **Styling**: Tailwind CSS + PostCSS
- **State Management**: React Context (Auth, Cart)
- **Pages**: 110+ organized by feature

### Backend (`newfyp/`)
- **Framework**: FastAPI (Python)
- **Database**: SQLite with SQLAlchemy ORM
- **API Routes**: 10 modules (Admin, Farmer, Supplier, Orders, etc.)
- **Authentication**: JWT tokens

### Docker
- **Containerization**: docker-compose.yml orchestrates 2 services
- **Ports**: Frontend on 3000, Backend on 8000
- **Database**: SQLite file-based

---

**Note**: The `__MACOSX/` folder is safe to delete—it's just metadata from macOS zipping.
