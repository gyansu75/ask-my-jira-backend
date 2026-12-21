import api, { route } from '@forge/api';

const BACKEND_URL = 'https://ask-my-jira-backend.onrender.com';

const escapeHtml = (str) =>
  String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');

const formatBody = (rawText) => {
  try {
    return JSON.stringify(JSON.parse(rawText), null, 2);
  } catch {
    return rawText;
  }
};

const statusBadgeClass = (status) => {
  const s = String(status || '').toLowerCase();
  if (s.includes('done') || s.includes('closed') || s.includes('resolved')) return 'badge-done';
  if (s.includes('progress') || s.includes('review') || s.includes('active')) return 'badge-progress';
  if (s.includes('block') || s.includes('impediment')) return 'badge-blocked';
  return 'badge-todo';
};

const priorityRank = (priority) => {
  const p = String(priority || '').toLowerCase();
  if (p.includes('highest') || p.includes('critical') || p.includes('blocker')) return 4;
  if (p.includes('high')) return 3;
  if (p.includes('medium')) return 2;
  return 1;
};

const buildMetrics = (issues) => {
  const total = issues.length;
  let todo = 0;
  let inProgress = 0;
  let done = 0;
  let highRisk = 0;
  let unassigned = 0;

  for (const item of issues) {
    const status = String(item.status || '').toLowerCase();
    const priority = String(item.priority || '').toLowerCase();
    const assignee = String(item.assignee || '').toLowerCase();

    if (status.includes('done') || status.includes('closed') || status.includes('resolved')) {
      done += 1;
    } else if (status.includes('progress') || status.includes('review')) {
      inProgress += 1;
    } else {
      todo += 1;
    }

    if (priority.includes('high') || priority.includes('critical') || priority.includes('blocker')) {
      highRisk += 1;
    }
    if (!assignee || assignee === 'unassigned') {
      unassigned += 1;
    }
  }

  return { total, todo, inProgress, done, highRisk, unassigned };
};

const buildTeamworkGraphContext = (rawIssues) => {
  const nodes = [];
  const edges = [];
  const nodeIds = new Set();

  const addNode = (id, type, label) => {
    if (!id || nodeIds.has(id)) return;
    nodeIds.add(id);
    nodes.push({ id, type, label });
  };

  for (const item of rawIssues || []) {
    const key = item.key || '';
    if (!key) continue;
    const fields = item.fields || {};
    const projectKey = key.split('-')[0] || 'PROJECT';
    const projectName = fields.project?.name || projectKey;
    const statusName = item.status || fields.status?.name || 'Unknown';
    const assigneeName = item.assignee || fields.assignee?.displayName || 'Unassigned';
    const summary = item.summary || fields.summary || key;

    const issueNodeId = `jira:issue:${key}`;
    const projectNodeId = `twg:project:${projectKey}`;
    const statusNodeId = `twg:status:${statusName.toLowerCase().replace(/\s+/g, '-')}`;
    const assigneeNodeId = `twg:person:${assigneeName.toLowerCase().replace(/\s+/g, '-')}`;

    addNode(issueNodeId, 'Issue', `${key}: ${summary}`);
    addNode(projectNodeId, 'Project', projectName);
    addNode(statusNodeId, 'Status', statusName);
    addNode(assigneeNodeId, 'Person', assigneeName);

    edges.push({ from: issueNodeId, to: projectNodeId, relation: 'BELONGS_TO_PROJECT' });
    edges.push({ from: issueNodeId, to: statusNodeId, relation: 'HAS_STATUS' });
    edges.push({ from: issueNodeId, to: assigneeNodeId, relation: 'ASSIGNED_TO' });

    for (const link of fields.issuelinks || []) {
      const target = link.outwardIssue || link.inwardIssue;
      if (target?.key) {
        const targetId = `jira:issue:${target.key}`;
        addNode(targetId, 'Issue', target.key);
        edges.push({
          from: issueNodeId,
          to: targetId,
          relation: link.type?.name || 'LINKS_TO',
        });
      }
    }
  }

  return {
    provider: 'teamwork-graph-context',
    nodeCount: nodes.length,
    edgeCount: edges.length,
    nodes: nodes.slice(0, 40),
    edges: edges.slice(0, 60),
  };
};

const renderRows = (issues) => {
  if (!issues.length) {
    return `
      <tr>
        <td colspan="5" class="empty-cell">
          No matching Jira issues returned for this query. Try a broader prompt or click a quick prompt above.
        </td>
      </tr>`;
  }

  return issues
    .map((issue) => {
      const key = escapeHtml(issue.key || 'N/A');
      const summary = escapeHtml(issue.summary || 'Untitled issue');
      const status = escapeHtml(issue.status || 'Unknown');
      const priority = escapeHtml(issue.priority || 'Medium');
      const assignee = escapeHtml(issue.assignee || 'Unassigned');
      const badge = statusBadgeClass(issue.status);
      const pRank = priorityRank(issue.priority);

      return `
        <tr data-status="${status.toLowerCase()}" data-priority="${pRank}" data-search="${escapeHtml(
        `${key} ${summary} ${status} ${priority} ${assignee}`.toLowerCase()
      )}">
          <td class="key-cell"><span class="issue-key">${key}</span></td>
          <td class="summary-cell">${summary}</td>
          <td><span class="badge ${badge}">${status}</span></td>
          <td><span class="priority-pill p-${pRank}">${priority}</span></td>
          <td class="assignee-cell">${assignee}</td>
        </tr>`;
    })
    .join('');
};

const renderGraphEdges = (graph) => {
  const edges = graph?.edges || [];
  if (!edges.length) {
    return '<li class="signal-item"><span>No graph edges yet</span><strong>0</strong></li>';
  }
  return edges
    .slice(0, 6)
    .map(
      (e) =>
        `<li class="signal-item"><span>${escapeHtml(e.from.replace('jira:issue:', ''))} → ${escapeHtml(
          e.relation
        )}</span><strong>${escapeHtml(e.to.split(':').pop())}</strong></li>`
    )
    .join('');
};

const renderDashboardHtml = ({
  query = '',
  summary = '',
  issues = [],
  graph = { nodeCount: 0, edgeCount: 0, edges: [] },
  rawOutput = '',
  isError = false,
  meta = '',
  fetchedCount = 0,
}) => {
  const m = buildMetrics(issues);
  const safeQuery = escapeHtml(query);
  const safeSummary = escapeHtml(
    summary ||
      (query
        ? 'Analysis completed.'
        : 'Ask a natural-language question to combine live Jira context with Teamwork Graph relationships and AI triage.')
  );

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Ask My Jira — Teamwork Context Dashboard</title>
  <style>
    :root {
      --bg: #f4f5f7;
      --surface: #ffffff;
      --surface-subtle: #fafbfc;
      --text: #172b4d;
      --muted: #5e6c84;
      --border: #dfe1e6;
      --brand: #0052cc;
      --brand-dark: #0747a6;
      --brand-soft: #deebff;
      --ok-bg: #e3fcef;
      --ok-text: #006644;
      --warn-bg: #fffae6;
      --warn-text: #974f0c;
      --err-bg: #ffebe6;
      --err-text: #bf2600;
      --shadow: 0 1px 3px rgba(9, 30, 66, 0.12), 0 8px 24px rgba(9, 30, 66, 0.06);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top right, #e9f2ff 0%, var(--bg) 45%);
      color: var(--text);
      line-height: 1.45;
    }
    .shell { max-width: 1120px; margin: 28px auto 56px; padding: 0 20px; }
    .topbar {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
      background: linear-gradient(135deg, #0747a6 0%, #0052cc 55%, #2684ff 100%);
      color: #fff; padding: 22px 24px; border-radius: 14px; box-shadow: var(--shadow);
    }
    .brand-title { font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }
    .brand-sub { margin-top: 4px; font-size: 13px; opacity: 0.9; }
    .pill-row { display: flex; flex-wrap: wrap; gap: 8px; }
    .status-chip {
      font-size: 12px; font-weight: 600; padding: 6px 10px; border-radius: 999px;
      background: rgba(255, 255, 255, 0.16); border: 1px solid rgba(255, 255, 255, 0.28);
    }
    .query-card {
      margin-top: 16px; background: var(--surface); border: 1px solid var(--border);
      border-radius: 14px; padding: 18px 20px; box-shadow: var(--shadow);
    }
    .query-form { display: flex; gap: 10px; }
    .query-input {
      flex: 1; padding: 12px 14px; font-size: 15px; border: 1.5px solid var(--border);
      border-radius: 10px; color: var(--text); outline: none;
    }
    .query-input:focus { border-color: var(--brand); box-shadow: 0 0 0 3px rgba(0, 82, 204, 0.16); }
    .btn-primary {
      padding: 12px 22px; font-size: 15px; font-weight: 600; border: none; border-radius: 10px;
      background: var(--brand); color: #fff; cursor: pointer; white-space: nowrap;
    }
    .presets { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; align-items: center; }
    .presets-label { font-size: 12px; font-weight: 600; color: var(--muted); }
    .preset-btn {
      font-size: 12px; padding: 5px 10px; border-radius: 8px; border: 1px solid var(--border);
      background: var(--surface-subtle); color: var(--text); cursor: pointer;
    }
    .meta-line {
      margin-top: 10px; font-size: 12px; color: var(--muted);
      display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px;
    }
    .kpis {
      margin-top: 16px; display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px;
    }
    .kpi {
      background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px;
    }
    .kpi-label { font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--muted); }
    .kpi-val { margin-top: 4px; font-size: 26px; font-weight: 700; }
    .kpi-sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
    .grid-2 { margin-top: 16px; display: grid; grid-template-columns: 1.4fr 1fr; gap: 16px; }
    @media (max-width: 860px) { .grid-2 { grid-template-columns: 1fr; } .query-form { flex-direction: column; } }
    .panel {
      background: var(--surface); border: 1px solid var(--border); border-radius: 14px;
      padding: 18px 20px; box-shadow: var(--shadow);
    }
    .panel-title {
      margin: 0 0 10px; font-size: 15px; font-weight: 700;
      display: flex; justify-content: space-between; align-items: center;
    }
    .summary-box {
      padding: 14px 16px; border-radius: 10px;
      background: ${isError ? 'var(--err-bg)' : 'var(--brand-soft)'};
      color: ${isError ? 'var(--err-text)' : 'var(--text)'};
      border-left: 4px solid ${isError ? 'var(--err-text)' : 'var(--brand)'};
      font-size: 14px; font-weight: 500;
    }
    .signal-list { list-style: none; padding: 0; margin: 0; display: grid; gap: 8px; font-size: 12px; }
    .signal-item {
      padding: 9px 12px; border-radius: 10px; background: var(--surface-subtle);
      border: 1px solid var(--border); display: flex; justify-content: space-between; gap: 8px;
    }
    .toolbar {
      margin-top: 16px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    }
    .filters { display: flex; flex-wrap: wrap; gap: 6px; }
    .filter-btn {
      padding: 6px 12px; border-radius: 999px; border: 1px solid var(--border);
      background: var(--surface); color: var(--muted); font-size: 12px; font-weight: 600; cursor: pointer;
    }
    .filter-btn.active { background: var(--brand); color: #fff; border-color: var(--brand); }
    .search-mini { padding: 7px 12px; border-radius: 8px; border: 1px solid var(--border); font-size: 13px; min-width: 220px; }
    .table-wrap {
      margin-top: 12px; overflow-x: auto; border: 1px solid var(--border);
      border-radius: 12px; background: var(--surface); box-shadow: var(--shadow);
    }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th {
      text-align: left; padding: 11px 14px; background: var(--surface-subtle); color: var(--muted);
      font-size: 11px; text-transform: uppercase; border-bottom: 1px solid var(--border); cursor: pointer;
    }
    td { padding: 12px 14px; border-bottom: 1px solid #ebecf0; }
    .issue-key {
      font-family: ui-monospace, Menlo, monospace; font-weight: 700; color: var(--brand-dark);
      background: var(--brand-soft); padding: 3px 7px; border-radius: 6px; font-size: 12px;
    }
    .badge { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .badge-todo { background: #ebecf0; color: #42526e; }
    .badge-progress { background: var(--brand-soft); color: var(--brand-dark); }
    .badge-done { background: var(--ok-bg); color: var(--ok-text); }
    .badge-blocked { background: var(--err-bg); color: var(--err-text); }
    .priority-pill { font-weight: 600; font-size: 12px; }
    .p-4, .p-3 { color: var(--err-text); }
    .p-2 { color: var(--warn-text); }
    .p-1 { color: var(--muted); }
    .empty-cell { text-align: center; padding: 28px 16px; color: var(--muted); }
    details {
      margin-top: 16px; background: var(--surface); border: 1px solid var(--border);
      border-radius: 12px; padding: 12px 16px;
    }
    summary { cursor: pointer; font-size: 13px; font-weight: 600; color: var(--muted); }
    pre {
      margin: 10px 0 0; padding: 12px; background: #091e42; color: #e6fcff;
      border-radius: 8px; font-size: 12px; overflow-x: auto; white-space: pre-wrap; word-break: break-word;
    }
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div>
        <div class="brand-title">Ask My Jira · Teamwork Context Command Center</div>
        <div class="brand-sub">Forge Webtrigger × Teamwork Graph Context × FastAPI + Groq Triage</div>
      </div>
      <div class="pill-row">
        <span class="status-chip">TWG Nodes: ${graph.nodeCount}</span>
        <span class="status-chip">TWG Edges: ${graph.edgeCount}</span>
        <span class="status-chip">${isError ? 'Degraded' : 'Live'}</span>
      </div>
    </header>

    <section class="query-card">
      <form class="query-form" method="GET" id="queryForm">
        <input
          class="query-input" id="queryInput" name="q" type="text"
          placeholder="Ask about blockers, status, priorities, or owners (e.g. What is the status of GAUR2211-1?)..."
          value="${safeQuery}" autofocus required
        />
        <button class="btn-primary" type="submit">Analyze Context</button>
      </form>

      <div class="presets">
        <span class="presets-label">Quick prompts:</span>
        <button type="button" class="preset-btn" data-q="What is the status of GAUR2211-1?">Status of GAUR2211-1</button>
        <button type="button" class="preset-btn" data-q="Summarize all To Do and high priority issues">High-priority To Do</button>
        <button type="button" class="preset-btn" data-q="Which issues are unassigned and need triage?">Unassigned triage</button>
      </div>

      <div class="meta-line">
        <span>${meta ? escapeHtml(meta) : 'Ready for live Teamwork Graph + Jira query'}</span>
        <span id="visibleCount">Showing ${issues.length} issue(s)</span>
      </div>
    </section>

    <section class="kpis">
      <div class="kpi"><div class="kpi-label">Matched</div><div class="kpi-val">${m.total}</div><div class="kpi-sub">Fetched: ${fetchedCount}</div></div>
      <div class="kpi"><div class="kpi-label">To Do</div><div class="kpi-val">${m.todo}</div><div class="kpi-sub">Queued</div></div>
      <div class="kpi"><div class="kpi-label">In Progress</div><div class="kpi-val">${m.inProgress}</div><div class="kpi-sub">Active</div></div>
      <div class="kpi"><div class="kpi-label">High / Critical</div><div class="kpi-val">${m.highRisk}</div><div class="kpi-sub">Risk</div></div>
      <div class="kpi"><div class="kpi-label">Graph Edges</div><div class="kpi-val">${graph.edgeCount}</div><div class="kpi-sub">Nodes: ${graph.nodeCount}</div></div>
    </section>

    <section class="grid-2">
      <div class="panel">
        <h2 class="panel-title">
          <span>AI Decision Summary</span>
          <button type="button" class="preset-btn" id="copySummaryBtn">Copy Summary</button>
        </h2>
        <div class="summary-box" id="summaryText">${safeSummary}</div>
      </div>

      <div class="panel">
        <h2 class="panel-title"><span>Teamwork Graph Relationships</span></h2>
        <ul class="signal-list">${renderGraphEdges(graph)}</ul>
      </div>
    </section>

    <section class="toolbar">
      <div class="filters" id="statusFilters">
        <button type="button" class="filter-btn active" data-filter="all">All</button>
        <button type="button" class="filter-btn" data-filter="todo">To Do</button>
        <button type="button" class="filter-btn" data-filter="progress">In Progress</button>
        <button type="button" class="filter-btn" data-filter="done">Done</button>
      </div>
      <input class="search-mini" id="tableSearch" type="search" placeholder="Filter key, summary, assignee..." />
    </section>

    <div class="table-wrap">
      <table id="issuesTable">
        <thead>
          <tr>
            <th data-col="0">Key</th>
            <th data-col="1">Summary</th>
            <th data-col="2">Status</th>
            <th data-col="3" data-sort="priority">Priority</th>
            <th data-col="4">Assignee</th>
          </tr>
        </thead>
        <tbody id="issuesBody">${renderRows(issues)}</tbody>
      </table>
    </div>

    <details>
      <summary>Inspect Raw Backend Payload &amp; Response</summary>
      <pre>${escapeHtml(rawOutput || '{}')}</pre>
    </details>
  </div>

  <script>
    (function () {
      const form = document.getElementById('queryForm');
      const input = document.getElementById('queryInput');
      const copyBtn = document.getElementById('copySummaryBtn');
      const summaryEl = document.getElementById('summaryText');
      const filterButtons = Array.from(document.querySelectorAll('.filter-btn'));
      const searchInput = document.getElementById('tableSearch');
      const rows = Array.from(document.querySelectorAll('#issuesBody tr[data-status]'));
      const tbody = document.getElementById('issuesBody');
      const visibleCount = document.getElementById('visibleCount');
      let activeFilter = 'all';
      let sortAsc = false;

      document.querySelectorAll('.preset-btn[data-q]').forEach((btn) => {
        btn.addEventListener('click', () => {
          input.value = btn.getAttribute('data-q') || '';
          form.submit();
        });
      });

      copyBtn?.addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(summaryEl.textContent || '');
          const prev = copyBtn.textContent;
          copyBtn.textContent = 'Copied';
          setTimeout(() => { copyBtn.textContent = prev; }, 1400);
        } catch {}
      });

      function applyFilters() {
        const term = (searchInput?.value || '').trim().toLowerCase();
        let shown = 0;
        for (const row of rows) {
          const st = row.getAttribute('data-status') || '';
          const searchBlob = row.getAttribute('data-search') || '';
          const matchesFilter =
            activeFilter === 'all' ||
            (activeFilter === 'progress' && (st.includes('progress') || st.includes('review'))) ||
            (activeFilter === 'done' && (st.includes('done') || st.includes('closed') || st.includes('resolved'))) ||
            (activeFilter === 'todo' && !st.includes('progress') && !st.includes('review') && !st.includes('done') && !st.includes('closed') && !st.includes('resolved'));
          const visible = matchesFilter && (!term || searchBlob.includes(term));
          row.style.display = visible ? '' : 'none';
          if (visible) shown += 1;
        }
        if (visibleCount) visibleCount.textContent = 'Showing ' + shown + ' of ' + rows.length + ' issue(s)';
      }

      filterButtons.forEach((btn) => {
        btn.addEventListener('click', () => {
          filterButtons.forEach((b) => b.classList.remove('active'));
          btn.classList.add('active');
          activeFilter = btn.getAttribute('data-filter') || 'all';
          applyFilters();
        });
      });

      searchInput?.addEventListener('input', applyFilters);

      document.querySelector('th[data-sort="priority"]')?.addEventListener('click', () => {
        sortAsc = !sortAsc;
        const sorted = [...rows].sort((a, b) => {
          const pa = Number(a.getAttribute('data-priority') || 0);
          const pb = Number(b.getAttribute('data-priority') || 0);
          return sortAsc ? pa - pb : pb - pa;
        });
        sorted.forEach((r) => tbody.appendChild(r));
      });
    })();
  </script>
</body>
</html>`;
};

async function fetchJiraIssues(query) {
  const issues = [];
  const seenKeys = new Set();
  const debug = [];

  const addIssue = (item) => {
    if (item && item.key && !seenKeys.has(item.key)) {
      seenKeys.add(item.key);
      issues.push(item);
    }
  };

  const keyMatches = query.toUpperCase().match(/\b[A-Z][A-Z0-9]+-\d+\b/g) || [];
  for (const key of keyMatches) {
    try {
      const res = await api.asApp().requestJira(
        route`/rest/api/3/issue/${key}?fields=summary,status,priority,assignee,project,issuelinks`
      );
      if (res.ok) {
        addIssue(await res.json());
      } else {
        debug.push(`issue ${key}: HTTP ${res.status}`);
      }
    } catch (e) {
      debug.push(`issue ${key}: ${e.message}`);
    }
  }

  const jqlCandidates = [
    'project = GAUR2211 ORDER BY updated DESC',
    'ORDER BY updated DESC',
  ];

  for (const jql of jqlCandidates) {
    try {
      const res = await api.asApp().requestJira(
        route`/rest/api/3/search/jql?jql=${jql}&maxResults=30&fields=summary,status,priority,assignee,project,issuelinks`
      );
      if (res.ok) {
        const data = await res.json();
        for (const item of data.issues || []) addIssue(item);
        if (issues.length > 0) break;
      } else {
        const errBody = await res.text();
        debug.push(`jql (${jql}): HTTP ${res.status} ${errBody.slice(0, 120)}`);
      }
    } catch (e) {
      debug.push(`jql (${jql}): ${e.message}`);
    }
  }

  return { issues, debug };
}

export const trigger = async (req) => {
  const query = (req?.queryParameters?.q?.[0] || '').trim();
  const { issues: rawIssues, debug: jiraDebug } = await fetchJiraIssues(query);
  const graph = buildTeamworkGraphContext(rawIssues);

  const mappedInitialIssues = rawIssues.map((item) => ({
    key: item.key || '',
    summary: item.fields?.summary || '',
    status: item.fields?.status?.name || 'Unknown',
    priority: item.fields?.priority?.name || 'Medium',
    assignee: item.fields?.assignee?.displayName || 'Unassigned',
  }));

  if (!query) {
    return {
      statusCode: 200,
      headers: { 'Content-Type': ['text/html; charset=utf-8'] },
      body: renderDashboardHtml({
        issues: mappedInitialIssues,
        graph,
        fetchedCount: rawIssues.length,
        summary: 'Teamwork Graph context loaded. Select a quick prompt or ask a question to run AI triage.',
        rawOutput: JSON.stringify(
          { graph_nodes: graph.nodeCount, graph_edges: graph.edgeCount, jira_debug: jiraDebug },
          null,
          2
        ),
      }),
    };
  }

  try {
    const res = await fetch(`${BACKEND_URL}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prompt: query,
        raw_issues: rawIssues,
        teamwork_graph: graph,
      }),
    });

    const rawText = await res.text();
    let parsed = null;
    try {
      parsed = JSON.parse(rawText);
    } catch {
      parsed = null;
    }

    const summary =
      parsed && typeof parsed.summary === 'string'
        ? parsed.summary
        : !res.ok
          ? `Backend returned HTTP ${res.status}.`
          : 'Response received.';

    const issues =
      parsed && Array.isArray(parsed.issues) && parsed.issues.length > 0
        ? parsed.issues
        : mappedInitialIssues;

    const inspectorPayload = JSON.stringify(
      {
        backend_response: parsed ?? rawText,
        jira_debug: jiraDebug,
      },
      null,
      2
    );

    return {
      statusCode: 200,
      headers: { 'Content-Type': ['text/html; charset=utf-8'] },
      body: renderDashboardHtml({
        query,
        summary,
        issues,
        graph,
        rawOutput: formatBody(inspectorPayload),
        isError: !res.ok,
        meta: `POST /analyze (${res.status}) · Issues: ${rawIssues.length} · Graph edges: ${graph.edgeCount}`,
        fetchedCount: rawIssues.length,
      }),
    };
  } catch (err) {
    return {
      statusCode: 200,
      headers: { 'Content-Type': ['text/html; charset=utf-8'] },
      body: renderDashboardHtml({
        query,
        summary: `Request failed: ${err.message}`,
        issues: [],
        graph,
        rawOutput: JSON.stringify({ error: err.stack || err.message, jira_debug: jiraDebug }, null, 2),
        isError: true,
        meta: 'Error during Forge -> Render execution',
        fetchedCount: rawIssues.length,
      }),
    };
  }
};
