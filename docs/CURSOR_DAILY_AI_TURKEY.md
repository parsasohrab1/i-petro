# Daily AI in Turkey market scan

## Scope
Maintain the dedicated **AI in Turkey** dashboard for Parsa International Group / PetroPalaToos. Cover events, investors/VCs/CVCs/accelerators, public funding calls, and industrial AI opportunities across oil & gas, petrochemicals, manufacturing, energy, mining/metals, water, healthcare/pharma, agriculture/food, banking/insurance, logistics/aviation, smart cities/buildings, telecom, cybersecurity and education.

## Files
- Data: `data/turkey_ai_market.json`
- Dashboard: `docs/ai-in-turkey.html`
- Main navigation: `docs/index.html` and source template `agent/dashboard.py`

## Daily procedure
1. Search Turkish and English sources; prioritize official organizers, TÜBİTAK, Invest in Türkiye, ministries, municipalities, public utilities, corporate procurement portals and investor websites.
2. Add only source-backed entries. Distinguish confirmed tenders/contracts from market opportunities/use cases; do not describe an industry use case as an awarded or open project.
3. For each event record official name, start/end dates, city, organizer URL, date-confirmation source, status, relevance and participation route. Keep past events as history; verify deadlines before marking open.
4. For investors record stage, sector thesis, official website and evidence. Do not invent ticket sizes, emails or active investment appetite.
5. For projects record buyer candidates, AI use case, product fit, priority, procurement/source URL if an actual tender exists, and evidence status.
6. Deduplicate by stable ID/name + date. Preserve manually updated status and notes.
7. Refresh the dashboard and run repository tests. Commit and push only after validation.

## First-party / discovery sources
- https://www.invest.gov.tr/en/Sectors/Pages/financial-investments-startups.aspx
- https://tubitak.gov.tr/en/funds/industrial/national-support-programs/1711-artificial-intelligence-ecosystem-call
- https://www.gitexturkiye.com/
- https://aitomorrowsummit.com/en
- https://aipaturkey.org/en
- https://turkiye.ai/
- https://www.startups.watch/events

## Quality gates
- All dates ISO-8601; uncertain dates marked `to_verify`.
- Include direct source URL for every record.
- No fabricated open tenders, investor commitments, funding amounts or contact details.
- Flag regulatory issues: KVKK, sectoral data rules, medical device/MDR, financial regulation, export controls and cross-border data transfer as applicable.
- Keep this market separate from Iran and generic global records.
