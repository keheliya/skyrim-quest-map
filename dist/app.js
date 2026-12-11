/* Read-only, buildless renderer. data.js is generated from the local save. */
(() => {
  'use strict';
  const data = window.SKYRIM_DATA;
  const $ = (id) => document.getElementById(id);
  const escape = (value) => String(value ?? '').replace(/[&<>"']/g, (char) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  const stateLabels = {completed:'Completed',active:'In progress',available:'Next on route',unseen:'No saved progress',excluded:'Other branch',failed:'Failed',unknown:'Unresolved'};
  const riskLabels = {blocked:'Confirmed lockout',risk:'Choice to protect',clear:'No detected issue',unknown:'Needs verification'};
  const symbols = {completed:'✓',active:'◉',available:'◇',unseen:'○',excluded:'⑂',failed:'×',unknown:'?'};
  const validState = (state) => Object.hasOwn(stateLabels, state) ? state : 'unknown';
  const validRisk = (state) => Object.hasOwn(riskLabels, state) ? state : 'unknown';
  const dateLabel = (value) => {
    if (!value) return 'Not recorded';
    const date = new Date(value);
    return Number.isNaN(date.valueOf()) ? String(value) : date.toLocaleString(undefined, {year:'numeric',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});
  };
  const sourcesHTML = (sources) => {
    const items = (Array.isArray(sources) ? sources : []).map(source => {
      const url = typeof source === 'string' ? source : source.url;
      const title = typeof source === 'string' ? source : source.title || source.url;
      try {
        const checked = new URL(url);
        if (!['https:', 'http:'].includes(checked.protocol)) return '';
        return `<li><a href="${escape(checked.href)}" target="_blank" rel="noopener noreferrer">${escape(title)}</a></li>`;
      } catch { return ''; }
    }).filter(Boolean);
    return items.length ? `<ul class="source-links">${items.join('')}</ul>` : '';
  };

  if (!data || !Array.isArray(data.tracks)) {
    $('load-error').hidden = false;
    $('load-error').textContent = 'No analyzed save data is available. Run the local analyzer to generate data.js, then reopen this page.';
    $('character-card').textContent = 'No snapshot loaded';
    $('verdict').textContent = 'Achievement status is unavailable until a save has been analyzed.';
    return;
  }

  const meta = data.meta || {};
  const tracks = data.tracks;
  const risks = Array.isArray(data.risks) ? data.risks : [];
  const allNodes = tracks.flatMap(track => (track.nodes || []).map(node => ({...node, trackId:track.id, trackTitle:track.title})));
  const nodeByKey = new Map(allNodes.map(node => [`${node.trackId}::${node.id}`, node]));
  let selectedKey = null;
  const openTracks = new Map(tracks.map(track => [track.id, true]));

  $('character-card').innerHTML = `<strong>${escape(meta.player || 'Unknown character')}</strong><div class="character-line">Level ${escape(meta.level ?? '?')} · ${escape(meta.race || 'Race unknown')}</div><div class="character-line">${escape(meta.location || 'Location unknown')}</div><span class="snapshot-date">Save ${escape(meta.saveNumber ?? '?')} · ${escape(dateLabel(meta.savedAt))}</span>`;
  $('warnings').innerHTML = (meta.warnings || []).map(text => `<div class="notice">${escape(text)}</div>`).join('');
  const completed = allNodes.filter(node => node.status === 'completed').length;
  const active = allNodes.filter(node => node.status === 'active').length;
  const blocked = risks.filter(risk => risk.status === 'blocked').length;
  const attention = risks.filter(risk => risk.status === 'risk' || risk.status === 'unknown').length;
  const summary = data.summary || {};
  const metrics = [
    {value:tracks.length,label:'Questlines mapped'},
    {value:summary.completed ?? completed,label:'Tracked quests completed'},
    {value:summary.active ?? active,label:'Tracked quests in progress'},
    {value:blocked,label:'Confirmed lockout checks',attention:blocked>0},
    {value:attention,label:'Protect or verify',attention:attention>0},
  ];
  $('metrics').innerHTML = metrics.map(metric => `<div class="metric ${metric.attention ? 'attention' : ''}"><span class="metric-value">${escape(metric.value)}</span><span class="metric-label">${escape(metric.label)}</span></div>`).join('');
  $('verdict').textContent = summary.verdict || 'Review the evidence below before deciding whether to continue this character or return to an earlier save.';
  $('verdict').classList.toggle('blocked', blocked > 0);
  $('verdict').classList.toggle('uncertain', blocked === 0 && risks.some(risk => risk.status === 'unknown'));

  function renderRisks() {
    const filter = $('risk-filter').value;
    const visible = risks.filter(risk => filter === 'all' || (filter === 'attention' ? risk.status !== 'clear' : risk.status === filter));
    $('risk-count').textContent = `${visible.length} of ${risks.length} checks`;
    $('risks').innerHTML = visible.length ? visible.map(risk => {
      const status = validRisk(risk.status);
      return `<details class="risk-card ${status}" ${status === 'blocked' ? 'open' : ''}><summary><span class="pill ${status}">${escape(riskLabels[status])}</span><span class="risk-heading">${escape(risk.title)}</span><span class="risk-achievement">${escape(risk.achievement || 'Playthrough review')}</span></summary><div class="risk-body"><p>${escape(risk.reason)}</p>${risk.action ? `<div class="action"><strong>What to do</strong>${escape(risk.action)}</div>` : ''}${risk.evidence?.length ? `<ul>${risk.evidence.map(item => `<li>${escape(item)}</li>`).join('')}</ul>` : ''}${sourcesHTML(risk.sources)}</div></details>`;
    }).join('') : '<p class="empty-state">No checks in this category. This is not a guarantee about conditions outside the analyzer’s scope.</p>';
  }
  $('risk-filter').addEventListener('change', renderRisks);
  renderRisks();

  for (const track of tracks) {
    const option = document.createElement('option');
    option.value = track.id;
    option.textContent = track.title;
    $('track-filter').append(option);
  }

  function matches(node, query, status) {
    const haystack = [node.title,node.id,node.achievement,node.note,node.evidence?.editorId].filter(Boolean).join(' ').toLocaleLowerCase();
    return (!query || haystack.includes(query)) && (status === 'all' || node.status === status);
  }

  function columnsFor(nodes) {
    const byId = new Map(nodes.map(node => [node.id,node]));
    const levels = new Map();
    const visiting = new Set();
    function level(node) {
      if (levels.has(node.id)) return levels.get(node.id);
      if (visiting.has(node.id)) return 0;
      visiting.add(node.id);
      const parents = (node.parents || []).filter(parent => byId.has(parent) && !visiting.has(parent));
      const value = parents.length ? 1 + Math.max(...parents.map(parent => level(byId.get(parent)))) : 0;
      visiting.delete(node.id);
      levels.set(node.id,value);
      return value;
    }
    const columns = [];
    for (const node of nodes) (columns[level(node)] ||= []).push(node);
    return columns.filter(Boolean);
  }

  function nodeHTML(node, track, match) {
    const status = validState(node.status);
    const key = `${track.id}::${node.id}`;
    const stages = node.evidence?.reachedStages || [];
    const latest = stages.length ? Math.max(...stages) : null;
    return `<button class="quest-node ${status}${match ? '' : ' dimmed'}${selectedKey === key ? ' selected' : ''}" type="button" data-key="${escape(key)}" data-node-id="${escape(node.id)}" aria-pressed="${selectedKey === key}" aria-label="${escape(node.title)}. ${escape(stateLabels[status])}${match ? '' : '. Context outside the current filter'}"><span class="node-top status-${status}"><span class="state-symbol" aria-hidden="true">${symbols[status]}</span>${escape(stateLabels[status])}</span><span class="node-title">${escape(node.title)}</span>${node.achievement ? `<span class="node-achievement"><span aria-hidden="true">◇</span>${escape(node.achievement)}</span>` : `<span class="node-evidence-line">${latest !== null ? `Recorded stage ${escape(latest)}` : 'Inspect saved evidence'}</span>`}</button>`;
  }

  function renderForest() {
    const query = $('search').value.trim().toLocaleLowerCase();
    const trackFilter = $('track-filter').value;
    const status = $('status-filter').value;
    const filtering = Boolean(query) || status !== 'all';
    let matchCount = 0;
    const visibleTracks = tracks.filter(track => {
      if (trackFilter !== 'all' && track.id !== trackFilter) return false;
      const count = (track.nodes || []).filter(node => matches(node,query,status)).length;
      matchCount += count;
      return count > 0;
    });
    $('match-count').textContent = `${matchCount} matching quests · ${visibleTracks.length} paths${filtering ? ' · Other nodes remain as context' : ''}`;
    $('forest').innerHTML = visibleTracks.length ? visibleTracks.map(track => {
      const nodes = track.nodes || [];
      const done = nodes.filter(node => node.status === 'completed').length;
      const columns = columnsFor(nodes);
      const opened = filtering || openTracks.get(track.id);
      return `<details class="track" data-track-id="${escape(track.id)}" ${opened ? 'open' : ''}><summary><span class="track-title">${escape(track.title)}</span><span class="track-count"><strong>${done}</strong> / ${nodes.length} completed</span><span class="mini-progress" aria-hidden="true"><span style="width:${nodes.length ? done/nodes.length*100 : 0}%"></span></span></summary><p class="track-description">${escape(track.description || '')}</p><div class="graph-scroll" tabindex="0" role="region" aria-label="${escape(track.title)} quest tree; scroll horizontally to follow the path"><div class="graph"><svg class="connectors" aria-hidden="true"></svg>${columns.map(column => `<div class="graph-column">${column.map(node => nodeHTML(node,track,matches(node,query,status))).join('')}</div>`).join('')}</div></div></details>`;
    }).join('') : '<div class="empty-state">No quests match these filters. Try another term or reset the filters.</div>';
    for (const detail of $('forest').querySelectorAll('.track')) {
      detail.addEventListener('toggle', () => {
        openTracks.set(detail.dataset.trackId,detail.open);
        if (detail.open) requestAnimationFrame(drawConnections);
        updateExpandLabel();
      });
    }
    requestAnimationFrame(drawConnections);
    updateExpandLabel();
  }

  function drawConnections() {
    for (const detail of $('forest').querySelectorAll('.track[open]')) {
      const track = tracks.find(track => track.id === detail.dataset.trackId);
      const graph = detail.querySelector('.graph');
      const svg = graph.querySelector('svg');
      const rect = graph.getBoundingClientRect();
      svg.setAttribute('width',String(graph.scrollWidth));
      svg.setAttribute('height',String(graph.scrollHeight));
      svg.setAttribute('viewBox',`0 0 ${graph.scrollWidth} ${graph.scrollHeight}`);
      const elements = new Map([...graph.querySelectorAll('[data-node-id]')].map(element => [element.dataset.nodeId,element]));
      const byId = new Map((track.nodes || []).map(node => [node.id,node]));
      const paths = [];
      for (const node of track.nodes || []) {
        const target = elements.get(node.id);
        if (!target) continue;
        const to = target.getBoundingClientRect();
        for (const parent of node.parents || []) {
          const source = elements.get(parent);
          if (!source) continue;
          const from = source.getBoundingClientRect();
          const x1=from.right-rect.left, y1=from.top+from.height/2-rect.top, x2=to.left-rect.left, y2=to.top+to.height/2-rect.top;
          if (x2 <= x1) continue;
          const mid=(x1+x2)/2;
          const done = node.status === 'completed' && byId.get(parent)?.status === 'completed';
          paths.push(`<path class="connector${done?' done':''}${node.status==='excluded'?' branch':''}" d="M${x1},${y1} C${mid},${y1} ${mid},${y2} ${x2},${y2}"/>`);
        }
      }
      svg.innerHTML = paths.join('');
    }
  }

  function selectNode(key) {
    const node = nodeByKey.get(key);
    if (!node) return;
    selectedKey = key;
    for (const button of $('forest').querySelectorAll('[data-key]')) {
      const selected = button.dataset.key === key;
      button.classList.toggle('selected',selected);
      button.setAttribute('aria-pressed',String(selected));
    }
    const evidence = node.evidence || {};
    const status = validState(node.status);
    const objectiveStates = {0:'Dormant',1:'Displayed',2:'Completed',3:'Completed and displayed',4:'Failed',5:'Failed and displayed'};
    const objectives = Array.isArray(evidence.objectives) ? evidence.objectives : [];
    const flagValue = typeof evidence.questFlags === 'number' ? `0x${evidence.questFlags.toString(16).toUpperCase()}` : evidence.questFlags ?? 'Not stored';
    const panel = $('evidence-panel');
    panel.classList.add('has-selection');
    panel.innerHTML = `<p class="eyebrow">${escape(node.trackTitle)}</p><span class="pill status-${status}">${escape(stateLabels[status])}</span><h2 id="evidence-title">${escape(node.title)}</h2>${node.achievement ? `<div class="achievement-link">Achievement connection<br><strong>${escape(node.achievement)}</strong></div>` : ''}${node.note ? `<div class="detail-section"><h3>Route notes</h3><p>${escape(node.note)}</p></div>` : ''}<div class="detail-section"><h3>What the save shows</h3><p>${escape(evidence.reason || 'No additional interpretation was supplied for this record.')}</p><dl class="meta-list"><dt>Quest ID</dt><dd><code>${escape(evidence.editorId || node.id)}</code></dd><dt>Form ID</dt><dd><code>${escape(evidence.formId || 'Not mapped')}</code></dd><dt>Quest flags</dt><dd><code>${escape(flagValue)}</code></dd></dl></div><div class="detail-section"><h3>Reached stages</h3><div class="stage-list">${evidence.reachedStages?.length ? escape(evidence.reachedStages.join(' · ')) : 'No reached stages recorded'}</div></div>${objectives.length ? `<div class="detail-section"><h3>Saved objectives</h3><ol class="objective-list">${objectives.map(objective => `<li>${escape(objective.text || `Objective ${objective.id}`)}<span class="objective-state">#${escape(objective.id)} · ${escape(objectiveStates[objective.state] || objective.state || 'Unresolved state')}</span></li>`).join('')}</ol></div>` : ''}${node.sources?.length ? `<div class="detail-section"><h3>References</h3>${sourcesHTML(node.sources)}</div>` : ''}<p class="evidence-hint">This is a read-only interpretation of Save ${escape(meta.saveNumber ?? '?')}. Quest completion is save evidence, not confirmation of a Steam achievement unlock.</p>`;
    if (window.matchMedia('(max-width:760px)').matches) {
      panel.scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth',block:'start'});
      panel.focus({preventScroll:true});
    }
  }

  $('forest').addEventListener('click', event => {
    const button = event.target.closest('[data-key]');
    if (button) selectNode(button.dataset.key);
  });
  $('filters').addEventListener('submit',event => event.preventDefault());
  $('search').addEventListener('input',renderForest);
  $('track-filter').addEventListener('change',renderForest);
  $('status-filter').addEventListener('change',renderForest);
  $('reset-filters').addEventListener('click',() => {
    $('search').value='';$('track-filter').value='all';$('status-filter').value='all';renderForest();
  });
  function updateExpandLabel() {
    const details = [...$('forest').querySelectorAll('.track')];
    $('expand-all').textContent = details.length && details.every(detail => detail.open) ? 'Collapse all paths' : 'Expand all paths';
  }
  $('expand-all').addEventListener('click',() => {
    const details = [...$('forest').querySelectorAll('.track')];
    const shouldOpen = !details.every(detail => detail.open);
    for (const detail of details) {detail.open=shouldOpen;openTracks.set(detail.dataset.trackId,shouldOpen);}
    updateExpandLabel();requestAnimationFrame(drawConnections);
  });
  window.addEventListener('resize',() => requestAnimationFrame(drawConnections));
  if (window.ResizeObserver) new ResizeObserver(() => requestAnimationFrame(drawConnections)).observe($('forest'));

  const metaRows = [
    ['File',meta.sourceName],['Saved',dateLabel(meta.savedAt)],['Analyzed',dateLabel(meta.analyzedAt)],
    ['Recorded playtime',meta.playtime],['SHA-256',meta.sha256],
  ];
  $('source-meta').innerHTML = metaRows.map(([label,value]) => `<dt>${escape(label)}</dt><dd>${label==='SHA-256' || label==='File' ? `<code>${escape(value || 'Not recorded')}</code>` : escape(value || 'Not recorded')}</dd>`).join('');
  $('plugins').innerHTML = (meta.plugins || []).map(plugin => `<li>${escape(typeof plugin === 'string' ? plugin : plugin.name || JSON.stringify(plugin))}</li>`).join('');
  $('limitations').innerHTML = (data.limitations || []).map(text => `<li>${escape(text)}</li>`).join('');
  if (Array.isArray(data.stats) && data.stats.length) {
    const extra = document.createElement('details');
    extra.className='plugins';
    extra.innerHTML=`<summary>Other recorded statistics</summary><dl class="meta-list">${data.stats.map(stat => `<dt>${escape(stat.name)}</dt><dd>${escape(stat.value)}</dd>`).join('')}</dl>`;
    $('source-meta').parentElement.append(extra);
  }
  renderForest();
})();
