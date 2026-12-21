## Installation & Testing Guide — Ask My Jira

### 1. Instant Judge Access (No Local Setup Required)
Open the live Forge Webtrigger dashboard directly in your browser:
- **Live Webtrigger URL:** https://fba37816-b257-42ce-affd-2c465da4711f.webtrigger.atlassian.app/public/cY6Yhx9GVuEZ9IqYu5FBbbHLapA?q=+
- **Demo Jira Space / Project:** `ask-my-jira-space` (`GAUR2211`)[cite: 3, 4]
- **Sample Issue Keys to Test:** `GAUR2211-1` through `GAUR2211-6`[cite: 3]

### 2. Quick Verification Flow (60 Seconds)
1. Open the webtrigger URL above and wait for the initial context load.
2. Click **High-priority To Do** or enter:
   - `Summarize all To Do issues`
   - `What is the status of GAUR2211-1?`
   - `Which issues are unassigned and need triage?`
3. Verify:
   - KPI cards (`Matched`, `To Do`, `In Progress`, `High / Critical`, `Graph Edges`)[cite: 6]
   - **AI Decision Summary** panel[cite: 6]
   - **Teamwork Graph Relationships** panel and top-right **TWG Nodes / TWG Edges** counters[cite: 6]
   - Status filters (`All`, `To Do`, `In Progress`, `Done`), search box, and **Priority** column sorting[cite: 6]
4. Expand **Inspect Raw Backend Payload & Response** to confirm `POST /analyze (200)`, payload structure, and `jira_debug` logs[cite: 6].

### 3. Local Forge Deployment (Optional — For Source Verification)
Prerequisites: Node.js (`nodejs22.x`), Atlassian Forge CLI (`@forge/cli`), and an Atlassian Jira Cloud site with app install permissions.

```bash
npm install
forge register # only if deploying under a new app ID
forge deploy -e development
forge install -e development --upgrade
