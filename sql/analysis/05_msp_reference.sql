-- ============================================================================
-- MandiSense — Phase 2 analysis
-- 05_msp_reference.sql — official MSP reference table, marketing seasons 2025-26 and 2026-27
-- ============================================================================
-- Values verified 2026-12-02 from the Government of India (PIB / Lok
-- Sabha reply by the Minister of State for Agriculture & Farmers Welfare,
-- Annexure: "Minimum Support Price (Marketing Season-wise) (Rs/quintal)"):
--   https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2
-- Dense-window means (Jan 2025-Apr 2026) are compared with 2025-26 MSP.
-- Latest prices (2026-27 marketing season) are compared with 2026-27 MSP:
-- Soybean 5708 / Maize 2410 (KMS 2026-27, PIB PRID 2260618, 13 May 2026),
-- Wheat 2585 / Gram 5875 (RMS 2026-27, PIB, 1 Oct 2025). Comparing a
-- Dec 2026 price with 2025-26 MSP would overstate the gap.
--
-- ONION AND GARLIC HAVE NO MSP. The government fixes MSP for 22 mandated
-- crops only; onion and garlic are not among them. No MSP is invented
-- for them — they are deliberately absent from this table, and the
-- comparison query (06) excludes them.
-- ============================================================================

DROP TABLE IF EXISTS msp_reference;
CREATE TABLE msp_reference (
    crop                 TEXT NOT NULL,      -- matches prices.commodity
    season               TEXT NOT NULL,      -- KMS/RMS 2025-26 and 2026-27
    msp_inr_per_quintal  REAL NOT NULL,
    source_url           TEXT NOT NULL,
    source_note          TEXT NOT NULL,
    PRIMARY KEY (crop, season)
);


INSERT INTO msp_reference (crop, season, msp_inr_per_quintal, source_url, source_note) VALUES
('Soybean',      'KMS 2025-26', 5328, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP 2025-26: Soyabean Yellow 5328'),
('Maize',        'KMS 2025-26', 2400, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP 2025-26: Maize 2400'),
('Wheat',        'RMS 2025-26', 2425, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP 2025-26: Wheat 2425'),
('Gram (Chana)', 'RMS 2025-26', 5650, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP 2025-26: Gram 5650'),
('Soybean',      'KMS 2026-27', 5708, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2260618', 'PIB CCEA Kharif MSP 2026-27 (13 May 2026): Soybean Yellow 5708'),
('Maize',        'KMS 2026-27', 2410, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2260618', 'PIB CCEA Kharif MSP 2026-27 (13 May 2026): Maize 2410'),
('Wheat',        'RMS 2026-27', 2585, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP: Wheat RMS 2026-27 2585'),
('Gram (Chana)', 'RMS 2026-27', 5875, 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2152556&reg=48&lang=2', 'PIB / Lok Sabha reply, Annexure MSP: Gram RMS 2026-27 5875');
