-- ============================================================
-- PRICEWATCH COMPETITOR COMPARISON — DATABASE SCHEMA
-- PostgreSQL 15+
-- 
-- This schema supports ONLY the new "Compare This Product"
-- feature. It sits alongside Phase 1's existing tables and
-- does NOT modify any existing schema.
-- 
-- Naming convention: all new tables prefixed `pc_`
--   (price comparison)
-- ============================================================

-- ────────────────────────────────────────────────────────────
-- EXTENSION
-- ────────────────────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";


-- ────────────────────────────────────────────────────────────
-- 1. pc_products
--    Master list of RentBasket products eligible for
--    competitor comparison. Seeded from products.py
--    id_to_name. Not all products will be trackable (see
--    is_trackable flag).
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS pc_products (
    id                  INTEGER         PRIMARY KEY,         -- RentBasket product id (matches id_to_name)
    name                TEXT            NOT NULL,        -- e.g. "Fridge 190 Ltr"
    category            TEXT            NOT NULL,        -- e.g. "fridge"
    is_trackable        BOOLEAN         NOT NULL DEFAULT TRUE, -- FALSE if no competitor mapping exists
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE pc_products IS
    'RentBasket product master list for competitor comparison. '
    'Seeded from products.py id_to_name. is_trackable=FALSE means '
    'no competitor synonym mapping exists yet.';


-- ────────────────────────────────────────────────────────────
-- 2. pc_competitors
--    The four competitors we track.
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS pc_competitors (
    id          SERIAL PRIMARY KEY,
    slug        TEXT        NOT NULL UNIQUE,   -- "rentomojo", "furlenco", etc.
    display_name TEXT       NOT NULL,
    base_url    TEXT        NOT NULL,
    is_active   BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO pc_competitors (slug, display_name, base_url) VALUES
    ('rentomojo',   'RentoMojo',   'https://www.rentomojo.com'),
    ('furlenco',    'Furlenco',    'https://www.furlenco.com'),
    ('rentickle',   'Rentickle',   'https://www.rentickle.com'),
    ('cityfurnish', 'CityFurnish', 'https://www.cityfurnish.com')
ON CONFLICT (slug) DO NOTHING;

COMMENT ON TABLE pc_competitors IS
    'Static list of the four tracked competitors. '
    'Extend by inserting new rows; code picks up is_active=TRUE entries.';


-- ────────────────────────────────────────────────────────────
-- 3. pc_scrape_jobs
--    One row per (product, competitor, duration, initiated_by)
--    scrape request. Tracks lifecycle of each browser-use run.
-- ────────────────────────────────────────────────────────────
CREATE TYPE pc_job_status AS ENUM (
    'queued',       -- waiting for a worker
    'running',      -- browser-use agent is active
    'done',         -- price extracted successfully
    'failed',       -- all retries exhausted
    'skipped'       -- competitor has no mapping for this product
);

CREATE TABLE IF NOT EXISTS pc_scrape_jobs (
    id              UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id      INTEGER     NOT NULL REFERENCES pc_products(id),
    competitor_slug TEXT        NOT NULL REFERENCES pc_competitors(slug),
    duration_months INTEGER     NOT NULL CHECK (duration_months IN (3, 6, 9, 12)),
    status          pc_job_status NOT NULL DEFAULT 'queued',
    triggered_by    TEXT        NOT NULL DEFAULT 'user',  -- 'user' | 'scheduler' | 'api'
    worker_id       TEXT,                   -- which Celery worker picked it up
    attempt_count   INTEGER     NOT NULL DEFAULT 0,
    last_error      TEXT,                   -- last exception message on failure
    queued_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    result_id       UUID        REFERENCES pc_price_results(id)  -- set on success
);

CREATE INDEX idx_pc_jobs_product     ON pc_scrape_jobs(product_id);
CREATE INDEX idx_pc_jobs_status      ON pc_scrape_jobs(status);
CREATE INDEX idx_pc_jobs_competitor  ON pc_scrape_jobs(competitor_slug);
CREATE INDEX idx_pc_jobs_queued_at   ON pc_scrape_jobs(queued_at DESC);

COMMENT ON TABLE pc_scrape_jobs IS
    'Lifecycle tracker for each browser-use / Playwright scrape run. '
    'One row per (product × competitor × duration) per triggered comparison.';


-- ────────────────────────────────────────────────────────────
-- 4. pc_price_results
--    The canonical price record extracted by the scraper.
--    One row per successful scrape. Historical — never deleted.
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS pc_price_results (
    id                      UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id                  UUID        NOT NULL REFERENCES pc_scrape_jobs(id),
    product_id              INTEGER     NOT NULL REFERENCES pc_products(id),
    competitor_slug         TEXT        NOT NULL REFERENCES pc_competitors(slug),
    duration_months         INTEGER     NOT NULL,

    -- ── Surface (listed) price ──────────────────────────────
    surface_price           NUMERIC(10,2),      -- price shown on product page (pre-checkout)
    surface_price_label     TEXT,               -- raw text: "₹1,299/month"

    -- ── Checkout breakdown ──────────────────────────────────
    base_monthly_rent       NUMERIC(10,2),      -- rent without any add-ons
    gst_amount              NUMERIC(10,2),       -- GST charged (typically 18%)
    gst_pct                 NUMERIC(5,2),        -- actual % confirmed at checkout
    insurance_fee           NUMERIC(10,2),       -- damage protection / insurance /mo
    security_deposit        NUMERIC(10,2),       -- upfront refundable deposit (lump sum)
    delivery_fee            NUMERIC(10,2),       -- one-time delivery/setup charge
    other_fees_json         JSONB,               -- [{label: "Hygiene Kit", amount: 99}]

    -- ── Derived totals ──────────────────────────────────────
    total_first_month       NUMERIC(10,2),       -- rent+deposit+fees+GST in month 1
    total_monthly_ongoing   NUMERIC(10,2),       -- recurring monthly (rent+insurance+GST)
    total_contract_value    NUMERIC(10,2),       -- full obligation over duration

    -- ── Match quality ────────────────────────────────────────
    matched_product_name    TEXT,                -- competitor's actual product title found
    match_confidence        NUMERIC(4,3),        -- 0.000–1.000, from LLM self-assessment
    is_exact_match          BOOLEAN DEFAULT FALSE, -- TRUE only when product is 1:1 equivalent
    match_notes             TEXT,                -- e.g. "Closest is 5-seater; RentBasket = 4-seater"

    -- ── Source & evidence ────────────────────────────────────
    source_url              TEXT,                -- competitor product URL scraped
    checkout_url            TEXT,                -- URL of billing screen
    screenshot_s3_key       TEXT,                -- S3 key for billing screen screenshot
    raw_extraction_json     JSONB,               -- full raw JSON from browser-use agent

    -- ── Flags ────────────────────────────────────────────────
    is_checkout_verified    BOOLEAN NOT NULL DEFAULT FALSE,  -- reached checkout, not just product page
    is_product_available    BOOLEAN NOT NULL DEFAULT TRUE,   -- FALSE if product out of stock/unlisted
    extraction_confidence   NUMERIC(4,3),        -- overall confidence in extraction

    scraped_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for fast dashboard queries
CREATE INDEX idx_pc_results_product     ON pc_price_results(product_id);
CREATE INDEX idx_pc_results_competitor  ON pc_price_results(competitor_slug);
CREATE INDEX idx_pc_results_duration    ON pc_price_results(duration_months);
CREATE INDEX idx_pc_results_scraped_at  ON pc_price_results(scraped_at DESC);
CREATE INDEX idx_pc_results_product_dur ON pc_price_results(product_id, duration_months, scraped_at DESC);

COMMENT ON TABLE pc_price_results IS
    'Immutable price records. One row per successful scrape. '
    'Both surface_price (listed) and checkout_* fields (after GST/insurance/fees) stored. '
    'Query latest record per (product_id, competitor_slug, duration_months) for live dashboard.';


-- ────────────────────────────────────────────────────────────
-- 5. pc_comparison_snapshots
--    One row per user-triggered "Compare" action. Groups the
--    4 competitor results + RentBasket price into a single
--    comparison event. Used to power the dashboard display
--    and for audit / history.
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS pc_comparison_snapshots (
    id                  UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id          INTEGER     NOT NULL REFERENCES pc_products(id),
    duration_months     INTEGER     NOT NULL CHECK (duration_months IN (3, 6, 9, 12)),

    -- RentBasket's own price at time of comparison (from id_to_price)
    rentbasket_surface_price    NUMERIC(10,2) NOT NULL,
    rentbasket_monthly_total    NUMERIC(10,2),   -- if RentBasket also has known add-ons

    -- GPT-4 analysis of this snapshot
    ai_analysis_json    JSONB,          -- full structured output from GPT-4
    ai_immediate_action BOOLEAN DEFAULT FALSE,
    ai_action_text      TEXT,
    ai_recommendation   TEXT,           -- e.g. "Lower price by ₹200 to match CityFurnish checkout"
    ai_winner           TEXT,           -- which competitor has true lowest total cost
    ai_rentbasket_rank  INTEGER,        -- 1=cheapest, 5=most expensive

    triggered_by        TEXT    NOT NULL DEFAULT 'user',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Link table: which pc_price_results rows compose this snapshot
CREATE TABLE IF NOT EXISTS pc_snapshot_results (
    snapshot_id     UUID    NOT NULL REFERENCES pc_comparison_snapshots(id) ON DELETE CASCADE,
    result_id       UUID    NOT NULL REFERENCES pc_price_results(id),
    PRIMARY KEY (snapshot_id, result_id)
);

CREATE INDEX idx_pc_snapshots_product    ON pc_comparison_snapshots(product_id);
CREATE INDEX idx_pc_snapshots_created_at ON pc_comparison_snapshots(created_at DESC);

COMMENT ON TABLE pc_comparison_snapshots IS
    'Audit record of each user-triggered comparison. '
    'Groups competitor price results with RentBasket own price and GPT-4 analysis.';


-- ────────────────────────────────────────────────────────────
-- 6. pc_price_history (materialised view refresh)
--    Keeps latest verified price per (product × competitor × duration).
--    Refreshed after every successful scrape cycle.
-- ────────────────────────────────────────────────────────────
CREATE MATERIALIZED VIEW IF NOT EXISTS pc_latest_prices AS
SELECT DISTINCT ON (product_id, competitor_slug, duration_months)
    product_id,
    competitor_slug,
    duration_months,
    surface_price,
    total_monthly_ongoing,
    total_contract_value,
    total_first_month,
    security_deposit,
    is_checkout_verified,
    match_confidence,
    matched_product_name,
    scraped_at,
    id AS result_id
FROM pc_price_results
WHERE is_product_available = TRUE
ORDER BY product_id, competitor_slug, duration_months, scraped_at DESC;

CREATE UNIQUE INDEX idx_pc_latest_unique
    ON pc_latest_prices(product_id, competitor_slug, duration_months);

COMMENT ON MATERIALIZED VIEW pc_latest_prices IS
    'Fast lookup for dashboard: latest verified price per (product × competitor × duration). '
    'REFRESH MATERIALIZED VIEW CONCURRENTLY pc_latest_prices after each scrape batch.';


-- ────────────────────────────────────────────────────────────
-- 7. pc_scrape_errors
--    Detailed error log for failed scrapes. Separate from
--    pc_scrape_jobs.last_error so we keep full stack traces
--    without bloating the jobs table.
-- ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS pc_scrape_errors (
    id              UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    job_id          UUID        NOT NULL REFERENCES pc_scrape_jobs(id),
    attempt_number  INTEGER     NOT NULL,
    error_type      TEXT,       -- "timeout" | "captcha" | "product_not_found" | "parse_error" | etc.
    error_message   TEXT,
    stack_trace     TEXT,
    page_url        TEXT,       -- URL at point of failure
    screenshot_s3_key TEXT,     -- screenshot of failed state (debugging)
    occurred_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_pc_errors_job ON pc_scrape_errors(job_id);

COMMENT ON TABLE pc_scrape_errors IS
    'Full error log per scrape attempt. Supports debugging, retry tuning, and anti-bot analysis.';


-- ────────────────────────────────────────────────────────────
-- 8. HELPER VIEWS
-- ────────────────────────────────────────────────────────────

-- Dashboard view: all latest prices for a given product_id
-- Usage: SELECT * FROM pc_comparison_view WHERE product_id = 1042 AND duration_months = 12;
CREATE VIEW pc_comparison_view AS
SELECT
    p.id                        AS product_id,
    p.name                      AS rentbasket_product_name,
    p.category,
    lp.competitor_slug,
    c.display_name              AS competitor_name,
    lp.duration_months,
    lp.surface_price,
    lp.total_monthly_ongoing    AS checkout_monthly,
    lp.total_contract_value,
    lp.total_first_month,
    lp.security_deposit,
    lp.is_checkout_verified,
    lp.match_confidence,
    lp.matched_product_name     AS competitor_product_name,
    lp.scraped_at
FROM pc_latest_prices lp
JOIN pc_products p     ON lp.product_id = p.id
JOIN pc_competitors c  ON lp.competitor_slug = c.slug
WHERE c.is_active = TRUE;

COMMENT ON VIEW pc_comparison_view IS
    'Ready-to-use view for the comparison dashboard. '
    'One row per (RentBasket product × competitor × duration). '
    'Filter on product_id and duration_months for a specific comparison.';


-- Summary view: cheapest competitor per product per duration
CREATE VIEW pc_cheapest_per_duration AS
SELECT
    product_id,
    duration_months,
    competitor_slug,
    surface_price,
    checkout_monthly,
    total_contract_value,
    match_confidence
FROM (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY product_id, duration_months
            ORDER BY checkout_monthly ASC NULLS LAST
        ) AS rn
    FROM pc_comparison_view
) ranked
WHERE rn = 1;

COMMENT ON VIEW pc_cheapest_per_duration IS
    'For each (product, duration): which competitor has the lowest checkout-verified monthly total?';


-- ────────────────────────────────────────────────────────────
-- 9. SEED DATA — pc_products
--    Run this once. Keeps product list in sync with products.py.
-- ────────────────────────────────────────────────────────────
INSERT INTO pc_products (id, name, category, is_trackable) VALUES
    (10,   'Geyser 20Ltr',                                   'geyser',          TRUE),
    (11,   'Fridge 190 Ltr',                                  'fridge',          TRUE),
    (12,   'SMART LED 32"',                                   'tv',              TRUE),
    (13,   'Fully Automatic Washing M/c',                     'washing machine', TRUE),
    (14,   'Window AC',                                       'ac',              TRUE),
    (15,   'Water Purifier',                                  'water purifier',  TRUE),
    (16,   'Microwave Solo 20Ltr',                            'microwave',       TRUE),
    (17,   'Double Bed King Non-Storage Basic',               'bed',             TRUE),
    (18,   '5 Seater Fabric Sofa with Center table',          'sofa',            TRUE),
    (21,   'Mattress Pair 4 Inches',                          'mattress',        TRUE),
    (24,   'Inverter, Single Battery',                        'inverter',        TRUE),
    (28,   'Wooden Single Bed 6x3 Basic',                     'bed',             TRUE),
    (29,   'Center Table',                                    'table',           TRUE),
    (34,   'Gas Stove 2 Burner',                              'gas stove',       TRUE),
    (36,   'Double Door Fridge',                              'fridge',          TRUE),
    (37,   'Semi Automatic Washing M/c',                      'washing machine', TRUE),
    (40,   'Study Table',                                     'study',           TRUE),
    (41,   'Study Chair Premium',                             'study',           TRUE),
    (42,   'Book Shelf',                                      'storage',         TRUE),
    (44,   'Mattress Pair 5 Inches',                          'mattress',        TRUE),
    (45,   'Inverter Double Battery',                         'inverter',        TRUE),
    (49,   'Gas Stove 3 Burner',                              'gas stove',       TRUE),
    (50,   'SMART LED 40',                                    'tv',              TRUE),
    (51,   'Side Table Glass Top',                            'table',           TRUE),
    (53,   'Coffee Table',                                    'table',           TRUE),
    (56,   'Inverter Battery',                                'inverter',        TRUE),
    (60,   'Split AC 1.5 Ton',                                'ac',              TRUE),
    (1005, 'Upholstered Double Bed King Storage',             'bed',             TRUE),
    (1008, 'SMART LED 43"',                                   'tv',              TRUE),
    (1010, 'Geyser 6 Ltr',                                    'geyser',          TRUE),
    (1011, 'SMART LED 48"',                                   'tv',              TRUE),
    (1015, 'Chimney',                                         'chimney',         TRUE),
    (1017, 'Double Bed Queen Non-Storage Basic',              'bed',             TRUE),
    (1018, 'QS Mattress Pair 6X5X6',                          'mattress',        TRUE),
    (1019, 'Mattress Pair 6 Inches ( 6X6X6 )',                'mattress',        TRUE),
    (1020, '4 Seater Canwood Sofa',                           'sofa',            TRUE),
    (1023, 'Std Double Bed  Kings 6X6 Storage',               'bed',             TRUE),
    (1024, 'Upholstered Double Bed King Non-Storage',         'bed',             TRUE),
    (1025, 'Upholstered Double Bed Queen Storage',            'bed',             TRUE),
    (1026, 'Upholstered Double Bed Queen Non Storage',        'bed',             TRUE),
    (1027, 'Std Queens Double Bed 6X5 storage',               'bed',             TRUE),
    (1031, 'Upholstered Single Bed Non-Storage 6X3',          'bed',             TRUE),
    (1033, '6 Seater Dining Table Sheesham Wood',             'dining table',    TRUE),
    (1034, '4 Seater Dining Table Sheesham Wood',             'dining table',    TRUE),
    (1035, '6 Seater Dining Table Glass Top',                 'dining table',    TRUE),
    (1036, '6 Seater Dining Table Sheesham Wood Cushion',     'dining table',    TRUE),
    (1037, '4 Seater Dining Table Sheesham Wood Cushion',     'dining table',    TRUE),
    (1039, '3+1+1 Fabric Sofa',                               'sofa',            TRUE),
    (1041, 'Fabric Green Sofa Set with 2 Puffies & CT',       'sofa',            TRUE),
    (1042, '3 Seater Fabric Sofa',                            'sofa',            TRUE),
    (1043, '2 Seater Fabric Sofa',                            'sofa',            TRUE),
    (1044, 'Std Dressing Table',                              'furniture',       TRUE),
    (1046, 'Water Purifier UTC',                              'water purifier',  TRUE),
    (1047, 'Sofa Chair P',                                    'sofa',            TRUE),
    (1048, 'Fabric Grey Sofa Set with 2 Puffies & CT',        'sofa',            TRUE),
    (1049, 'Fabric Beige Sofa Set with 2 Puffies & CT',       'sofa',            TRUE),
    (1050, 'QS Mattress One Piece 6 Inches ( 6X5X6 )',         'mattress',        TRUE),
    (1051, 'QS Mattress One Piece 5 Inches ( 6X5X5 )',         'mattress',        TRUE),
    (1052, 'QS Mattress Pair 6 Inches ( 6X5X6 )',              'mattress',        TRUE),
    (1053, 'Premium Upholstered Double Bed King Storage',     'bed',             TRUE),
    (1054, 'Premium Upholstered Double Bed Queen Storage',    'bed',             TRUE),
    (1055, 'Side Table',                                      'table',           TRUE),
    (1057, 'Mattress Single 4 Inches',                        'mattress',        TRUE),
    (1058, 'Study Chair',                                     'study',           TRUE)
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, updated_at = NOW();
