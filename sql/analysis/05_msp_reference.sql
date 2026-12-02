-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 05_msp_reference.sql — official MSP reference table, marketing season 2025-26
-- ============================================================================
-- Values verified 2026-12-02 from the Government of India (PIB / Lok
-- Sabha reply by the Minister of State for Agriculture & Farmers Welfare,
-- Annexure: "Minimum Support Price (Marketing Season-wise) (Rs/quintal)"):
--   https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2
-- Kharif crops use KMS 2025-26, Rabi crops use RMS 2025-26. The same
-- annexure lists RMS 2026-27 values (Wheat 2585, Gram 5875) — those are
-- NOT used here; this table is strictly the 2025-26 season.
--
-- ONION AND GARLIC HAVE NO MSP. The government fixes MSP for 22 mandated
-- crops only; onion and garlic are not among them. No MSP is invented
-- for them — they are deliberately absent from this table, and the
-- comparison query (06) excludes them.
-- ============================================================================

CREATE TABLE IF NOT EXISTS msp_reference (
    crop                 TEXT PRIMARY KEY,   -- matches prices.commodity
    season               TEXT NOT NULL,      -- KMS 2025-26 / RMS 2025-26
    msp_inr_per_quintal  REAL NOT NULL,
    source_url           TEXT NOT NULL,
    source_note          TEXT NOT NULL
);

DELETE FROM msp_reference;

INSERT INTO msp_reference (crop, season, msp_inr_per_quintal, source_url, source_note) VALUES
('Soybean',      'KMS 2025-26', 5328, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP 2025-26: Soyabean Yellow 5328'),
('Maize',        'KMS 2025-26', 2400, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP 2025-26: Maize 2400'),
('Wheat',        'RMS 2025-26', 2425, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP 2025-26: Wheat 2425'),
('Gram (Chana)', 'RMS 2025-26', 5650, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP 2025-26: Gram 5650');
