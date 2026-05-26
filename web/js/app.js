/* Personal English Corpus — Main App */

let state = {
  currentTab: 'corpus',
  currentTopic: null,
  topics: [],
  generatedSentences: [],
  practiceSentences: [],
  practiceIndex: 0,
};

// ── Init ──
document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  initTopicList();
  initModals();
  loadStats();
  loadTopics();
  if (state.currentTopic) loadCorpus(state.currentTopic);
  else loadAllCorpus();
});

// ════════════════════════════════════
//  Navigation
// ════════════════════════════════════

function initNavigation() {
  document.querySelectorAll('.nav-item').forEach(el => {
    el.addEventListener('click', (e) => {
      e.preventDefault();
      switchTab(el.dataset.tab);
    });
  });
}

function switchTab(tab) {
  state.currentTab = tab;
  document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
  document.querySelector(`[data-tab="${tab}"]`).classList.add('active');
  document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
  document.getElementById(`tab-${tab}`).classList.add('active');

  if (tab === 'generate') setupGenerateTab();
  if (tab === 'practice') setupPracticeTab();
}

// ════════════════════════════════════
//  Topics
// ════════════════════════════════════

async function loadTopics() {
  try {
    state.topics = await API.topics.list();
    renderTopicList();
    updateTopicSelects();
  } catch (e) { console.error('Failed to load topics:', e); }
}

function renderTopicList() {
  const list = document.getElementById('topic-list');
  list.innerHTML = state.topics.map(t => `
    <li data-topic="${t.id}" class="${state.currentTopic === t.id ? 'active' : ''}">
      <span>🏷️ ${escHtml(t.name)}</span>
      <span class="count">${t.sentence_count}</span>
    </li>
  `).join('');

  list.querySelectorAll('li').forEach(li => {
    li.addEventListener('click', () => {
      state.currentTopic = li.dataset.topic;
      renderTopicList();
      document.getElementById('corpus-title').textContent =
        state.topics.find(t => t.id === state.currentTopic)?.name || 'All Sentences';
      loadCorpus(state.currentTopic);
      switchTab('corpus');
    });
  });
}

function updateTopicSelects() {
  const options = state.topics.map(t => `<option value="${t.id}">${t.name}</option>`).join('');
  ['add-topic', 'practice-topic'].forEach(id => {
    const sel = document.getElementById(id);
    if (sel) sel.innerHTML = options;
  });
  if (document.getElementById('practice-topic')) {
    document.getElementById('practice-topic').innerHTML = '<option value="">All Topics</option>' + options;
  }
}

// ════════════════════════════════════
//  Corpus Display
// ════════════════════════════════════

async function loadCorpus(topicId) {
  try {
    let sentences;
    if (topicId) {
      sentences = await API.sentences.list(topicId);
    } else {
      sentences = [];
      for (const t of state.topics) {
        const s = await API.sentences.list(t.id);
        sentences.push(...s);
      }
    }
    renderSentences(sentences);
  } catch (e) { console.error('Failed to load corpus:', e); }
}

async function loadAllCorpus() {
  state.currentTopic = null;
  try {
    let all = [];
    for (const t of state.topics) {
      const s = await API.sentences.list(t.id);
      all.push(...s);
    }
    all.sort((a, b) => b.created_at.localeCompare(a.created_at));
    renderSentences(all);
  } catch (e) { console.error(e); }
}

function renderSentences(sentences) {
  const container = document.getElementById('sentence-list');
  if (!sentences.length) {
    container.innerHTML = '<p style="color:var(--text-secondary);padding:40px;text-align:center">No sentences yet. Add one or generate!</p>';
    return;
  }

  container.innerHTML = sentences.map(s => {
    const masteryStars = '⭐'.repeat(s.mastery) + '☆'.repeat(4 - s.mastery);
    const topicName = state.topics.find(t => t.id === s.topic_id)?.name || s.topic_id;
    return `
    <div class="sentence-card" id="card-${s.id}">
      <div class="sentence-text">
        <div class="sentence-en">${escHtml(s.text_en)}</div>
        <div class="sentence-meta">
          <span class="tag">${s.source_type}</span>
          <span>🏷️ ${escHtml(topicName)}</span>
          <span class="mastery-stars">${masteryStars}</span>
          <span>Practiced: ${s.practice_count}x</span>
        </div>
      </div>
      <div class="sentence-actions">
        ${s.audio_path
          ? `<audio controls src="${API.tts.audioUrl(s.id)}" preload="none"></audio>`
          : `<button class="btn-sm" onclick="generateTts('${s.id}')">🔊 TTS</button>`}
        <button class="btn-sm btn-danger" onclick="deleteSentence('${s.id}')">🗑</button>
      </div>
    </div>`;
  }).join('');
}

// ── Add Sentence ──

document.getElementById('btn-add-sentence')?.addEventListener('click', () => {
  updateTopicSelects();
  document.getElementById('modal-add').style.display = 'flex';
});

document.getElementById('btn-add-confirm')?.addEventListener('click', async () => {
  const textEn = document.getElementById('add-text-en').value.trim();
  const textOrig = document.getElementById('add-text-original').value.trim();
  const topicId = document.getElementById('add-topic').value || state.currentTopic;
  if (!textEn || !topicId) return alert('Enter a sentence and select a topic.');

  try {
    await API.sentences.create({ text_en: textEn, text_original: textOrig, topic_id: topicId, source_type: 'manual' });
    document.getElementById('modal-add').style.display = 'none';
    document.getElementById('add-text-en').value = '';
    document.getElementById('add-text-original').value = '';
    loadTopics();
    loadCorpus(topicId);
    state.currentTopic = topicId;
  } catch (e) { alert('Failed: ' + e.message); }
});

document.getElementById('btn-add-cancel')?.addEventListener('click', () => {
  document.getElementById('modal-add').style.display = 'none';
});

// ── Delete Sentence ──

async function deleteSentence(id) {
  if (!confirm('Delete this sentence?')) return;
  try {
    await API.sentences.del(id);
    loadCorpus(state.currentTopic);
  } catch (e) { alert('Failed: ' + e.message); }
}

// ── TTS ──

async function generateTts(sentenceId) {
  try {
    await API.tts.generate(sentenceId);
    loadCorpus(state.currentTopic);
  } catch (e) { alert('TTS failed: ' + e.message); }
}

// ════════════════════════════════════
//  Generate
// ════════════════════════════════════

async function setupGenerateTab() {
  updateTopicSelects();
  // Load patterns
  try {
    const { patterns } = await API.generate.patterns();
    const sel = document.getElementById('gen-pattern');
    if (sel && patterns) {
      sel.innerHTML = Object.entries(patterns).map(([k, v]) =>
        `<option value="${k}">${v.name} — ${v.desc}</option>`
      ).join('');
    }
  } catch (e) {}
}

document.getElementById('gen-mode')?.addEventListener('change', (e) => {
  document.getElementById('gen-pattern-group').style.display = e.target.value === 'template' ? 'block' : 'none';
});

document.getElementById('btn-generate')?.addEventListener('click', async () => {
  const text = document.getElementById('gen-source').value.trim();
  const mode = document.getElementById('gen-mode').value;
  if (!text) return alert('Enter text to generate from.');

  document.getElementById('gen-status').textContent = 'Generating...';
  document.getElementById('btn-generate').disabled = true;

  try {
    let result;
    if (mode === 'paraphrase') {
      result = await API.generate.paraphrase(text, '');
    } else {
      const pattern = document.getElementById('gen-pattern').value;
      result = await API.generate.template(text, '', pattern);
    }
    state.generatedSentences = result.sentences;
    state.topicSuggestion = result.topic_suggestion;
    renderGenResults(result.sentences, result.topic_suggestion);
    document.getElementById('gen-status').textContent = `Done! ${result.sentences.length} sentences.`;
  } catch (e) {
    document.getElementById('gen-status').textContent = 'Failed: ' + e.message;
  }
  document.getElementById('btn-generate').disabled = false;
});

function renderGenResults(sentences, suggestion) {
  const container = document.getElementById('gen-results');
  const topicOptions = state.topics.map(t =>
    `<option value="${t.id}" ${suggestion && suggestion.matched_topic_id === t.id ? 'selected' : ''}>${t.name}</option>`
  ).join('');

  const suggestedId = suggestion?.matched_topic_id || '';
  const newTopicName = suggestion?.suggested_topic_name || 'new-topic';
  const keywords = suggestion?.keywords?.join(', ') || '';

  let suggestionHtml = '';
  if (suggestion) {
    if (suggestion.matched_topic_id && suggestion.match_confidence >= 0.3) {
      const tname = state.topics.find(t => t.id === suggestion.matched_topic_id)?.name || suggestion.matched_topic_id;
      suggestionHtml = `
        <div style="background:#eff6ff;padding:12px;border-radius:8px;margin-bottom:16px;font-size:14px">
          💡 <strong>Suggested topic:</strong> ${escHtml(tname)} (confidence: ${Math.round(suggestion.match_confidence*100)}%)
          &nbsp;| keywords: ${escHtml(keywords)}
          <button class="btn-sm" onclick="createTopicFromSuggestion('${escHtml(newTopicName)}')" style="margin-left:8px">+ Create "${escHtml(newTopicName)}"</button>
        </div>`;
    } else {
      suggestionHtml = `
        <div style="background:#fffbeb;padding:12px;border-radius:8px;margin-bottom:16px;font-size:14px">
          🆕 <strong>New topic suggested:</strong> ${escHtml(newTopicName)}
          &nbsp;| keywords: ${escHtml(keywords)}
          <button class="btn-sm btn-primary" onclick="createTopicFromSuggestion('${escHtml(newTopicName)}')">+ Create This Topic</button>
        </div>`;
    }
  }

  container.innerHTML = `
    ${suggestionHtml}
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
      <h3>Generated Sentences</h3>
      <div>
        <select id="batch-topic" style="width:auto;display:inline;margin-right:8px">
          <option value="">Batch assign topic...</option>
          ${topicOptions}
        </select>
        <button class="btn-sm" onclick="selectAllGen(true)">Select All</button>
        <button class="btn-sm" onclick="selectAllGen(false)">Deselect All</button>
        <button class="btn btn-primary btn-sm" onclick="saveGenToCorpus()">Save Selected</button>
      </div>
    </div>
  ` + sentences.map((s, i) => `
    <div class="gen-result-card selected" id="gen-${i}">
      <input type="checkbox" class="gen-result-checkbox" checked id="gen-cb-${i}" onclick="event.stopPropagation();toggleGenSelection(${i})">
      <div class="gen-result-text">
        <div style="font-size:15px">${escHtml(s.text_en)}</div>
        <div style="font-size:12px;color:var(--text-secondary);margin-top:4px">
          ${s.source_type}
        </div>
      </div>
      <select class="gen-topic-select" id="gen-topic-${i}" style="width:160px">
        ${topicOptions}
      </select>
    </div>
  `).join('');

  // Listen for batch topic change
  document.getElementById('batch-topic')?.addEventListener('change', (e) => {
    const val = e.target.value;
    if (!val) return;
    sentences.forEach((_, i) => {
      const sel = document.getElementById(`gen-topic-${i}`);
      if (sel) sel.value = val;
    });
    e.target.value = '';
  });
}

function toggleGenSelection(i) {
  const cb = document.getElementById(`gen-cb-${i}`);
  document.getElementById(`gen-${i}`).classList.toggle('selected', cb.checked);
}

function selectAllGen(val) {
  state.generatedSentences.forEach((_, i) => {
    document.getElementById(`gen-cb-${i}`).checked = val;
    document.getElementById(`gen-${i}`).classList.toggle('selected', val);
  });
}

async function createTopicFromSuggestion(name) {
  try {
    const t = await API.topics.create(name, '');
    await loadTopics();
    // Re-render with new topic selected
    if (state.generatedSentences.length) {
      renderGenResults(state.generatedSentences, {...state.topicSuggestion, matched_topic_id: t.id, match_confidence: 1.0});
    }
  } catch (e) { alert('Failed to create topic: ' + e.message); }
}

async function saveGenToCorpus() {
  const selected = [];
  state.generatedSentences.forEach((s, i) => {
    if (document.getElementById(`gen-cb-${i}`).checked) {
      const topicId = document.getElementById(`gen-topic-${i}`).value;
      if (!topicId) return alert(`Select a topic for: "${s.text_en.substring(0, 40)}..."`);
      selected.push({
        topic_id: topicId,
        text_en: s.text_en,
        text_annotated: s.text_annotated || '',
        source_type: s.source_type,
      });
    }
  });

  if (!selected.length) return alert('Select at least one sentence.');

  try {
    await API.sentences.batchCreate(selected);
    document.getElementById('gen-results').innerHTML = '<p style="color:var(--success);font-size:18px;text-align:center;padding:40px">Saved to corpus!</p>';
    loadTopics();
  } catch (e) { alert('Failed: ' + e.message); }
}

// ════════════════════════════════════
//  Practice
// ════════════════════════════════════

async function setupPracticeTab() {
  updateTopicSelects();
}

document.getElementById('btn-practice-start')?.addEventListener('click', async () => {
  const mode = document.getElementById('practice-mode').value;
  const topicId = document.getElementById('practice-topic').value || null;
  const count = parseInt(document.getElementById('practice-count').value) || 10;

  try {
    state.practiceSentences = await API.practice.start(mode, topicId, count);
    state.practiceIndex = 0;
    state.practiceMode = mode;
    if (state.practiceSentences.length === 0) {
      document.getElementById('practice-area').innerHTML =
        '<p style="text-align:center;color:var(--text-secondary);padding:40px">No sentences to practice. Add some first!</p>';
      return;
    }
    renderPracticeCard();
  } catch (e) { alert('Failed: ' + e.message); }
});

function renderPracticeCard() {
  const s = state.practiceSentences[state.practiceIndex];
  const mode = state.practiceMode;
  const area = document.getElementById('practice-area');
  const progress = `${state.practiceIndex + 1} / ${state.practiceSentences.length}`;

  const audioSrc = s.audio_path ? API.tts.audioUrl(s.id) : '';

  let html = `<div style="text-align:center;margin-bottom:16px;font-size:14px;color:var(--text-secondary)">${progress}</div>`;

  if (mode === 'read') {
    html += `
      <div class="practice-card">
        <div class="practice-sentence">${escHtml(s.text_en)}</div>
        ${audioSrc ? `<audio controls autoplay src="${audioSrc}" style="margin-bottom:16px"></audio>` : '<p style="color:var(--text-secondary)">No audio yet. Generate TTS first!</p>'}
        <div class="practice-controls">
          <button class="btn btn-primary" onclick="nextPractice()">Next →</button>
        </div>
      </div>`;
  } else if (mode === 'shadow') {
    html += `
      <div class="practice-card">
        <div class="practice-sentence" id="shadow-text" style="display:none">${escHtml(s.text_en)}</div>
        ${audioSrc ? `
          <audio id="shadow-audio" src="${audioSrc}" style="margin-bottom:16px"></audio>
          <div class="practice-controls">
            <button class="btn btn-primary" id="btn-shadow-play" onclick="playShadow()">▶ Play</button>
            <button class="btn" id="btn-shadow-show" onclick="document.getElementById('shadow-text').style.display='block'">Show Text</button>
            <button class="btn" onclick="nextPractice()">Next →</button>
          </div>
        ` : '<p style="color:var(--text-secondary)">No audio — generate TTS first.</p>'}
      </div>`;
  } else if (mode === 'dictation') {
    html += `
      <div class="practice-card">
        ${audioSrc ? `
          <audio id="dict-audio" src="${audioSrc}" style="margin-bottom:16px"></audio>
          <div class="practice-controls" style="margin-bottom:16px">
            <button class="btn btn-primary" onclick="document.getElementById('dict-audio').play()">🔊 Play</button>
            <button class="btn" onclick="document.getElementById('dict-audio').playbackRate = 0.75">Slower</button>
          </div>
        ` : ''}
        <input type="text" class="practice-input" id="dict-input" placeholder="Type what you hear..." onkeydown="if(event.key==='Enter')checkDictation()">
        <div class="practice-controls" style="margin-top:12px">
          <button class="btn btn-primary" onclick="checkDictation()">Check</button>
          <button class="btn" onclick="document.getElementById('dict-answer').style.display='block'">Show Answer</button>
          <button class="btn" onclick="nextPractice()">Skip →</button>
        </div>
        <div id="dict-answer" style="display:none;margin-top:12px;font-size:18px;color:var(--accent)">${escHtml(s.text_en)}</div>
        <div id="dict-feedback"></div>
      </div>`;
  } else if (mode === 'flashcard') {
    html += `
      <div class="practice-card">
        <div class="practice-sentence" id="flash-hint">💡 Topic: ${state.topics.find(t => t.id === s.topic_id)?.name || 'Unknown'}</div>
        ${s.text_original ? `<div class="practice-original">${escHtml(s.text_original)}</div>` : ''}
        <div class="flashcard-answer" id="flash-answer">${escHtml(s.text_en)}</div>
        <div class="practice-controls" style="margin-top:16px">
          <button class="btn btn-primary" onclick="document.getElementById('flash-answer').style.display='block'">Flip</button>
        </div>
        <div class="practice-controls" style="margin-top:12px" id="flash-mastery" hidden>
          <span style="margin-right:8px">How well?</span>
          <button class="btn-sm" onclick="rateMastery(1)">1😰</button>
          <button class="btn-sm" onclick="rateMastery(2)">2🤔</button>
          <button class="btn-sm" onclick="rateMastery(3)">3👍</button>
          <button class="btn-sm" onclick="rateMastery(4)">4💪</button>
        </div>
      </div>`;
  }

  area.innerHTML = html;
}

function playShadow() {
  const audio = document.getElementById('shadow-audio');
  if (audio) {
    audio.play();
    document.getElementById('btn-shadow-play').textContent = 'Playing...';
    audio.onended = () => {
      document.getElementById('btn-shadow-play').textContent = '▶ Play Again';
    };
  }
}

function checkDictation() {
  const input = document.getElementById('dict-input').value.trim().toLowerCase();
  const answer = state.practiceSentences[state.practiceIndex].text_en.toLowerCase();
  const feedback = document.getElementById('dict-feedback');

  // Simple similarity
  const wordsInput = new Set(input.split(/\s+/).filter(w => w.length > 2));
  const wordsAnswer = new Set(answer.split(/\s+/).filter(w => w.length > 2));
  const overlap = [...wordsInput].filter(w => wordsAnswer.has(w)).length;
  const score = wordsAnswer.size > 0 ? overlap / wordsAnswer.size : 0;

  feedback.innerHTML = score >= 0.7
    ? `<div class="practice-feedback correct">✅ Good! ${Math.round(score * 100)}% match</div>`
    : `<div class="practice-feedback wrong">❌ Keep practicing. ${Math.round(score * 100)}% match. <br>Answer: ${escHtml(state.practiceSentences[state.practiceIndex].text_en)}</div>`;

  API.practice.log(state.practiceSentences[state.practiceIndex].id, 'dictation', score);
}

async function rateMastery(m) {
  const s = state.practiceSentences[state.practiceIndex];
  await API.sentences.create({ ...s, mastery: 0 }); // dummy — just to log
  // Use update endpoint
  await fetch(`/api/sentences/${s.id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mastery: m }),
  });
  await API.practice.log(s.id, 'flashcard');
  nextPractice();
}

async function nextPractice() {
  if (state.practiceSentences.length > 0 && state.practiceIndex < state.practiceSentences.length) {
    const s = state.practiceSentences[state.practiceIndex];
    await API.practice.log(s.id, state.practiceMode);
  }
  state.practiceIndex++;
  if (state.practiceIndex >= state.practiceSentences.length) {
    document.getElementById('practice-area').innerHTML =
      '<div class="practice-card"><h3>🎉 Practice Complete!</h3><p>Great job! Keep it up.</p></div>';
    loadTopics();
  } else {
    renderPracticeCard();
  }
}

// ════════════════════════════════════
//  Search
// ════════════════════════════════════

document.getElementById('btn-search')?.addEventListener('click', async () => {
  const q = document.getElementById('search-input').value.trim();
  if (!q) return;
  try {
    const result = await API.search(q, state.currentTopic);
    renderSearchResults(result.sentences);
  } catch (e) { alert('Search failed: ' + e.message); }
});

function renderSearchResults(sentences) {
  const container = document.getElementById('search-results');
  if (!sentences.length) {
    container.innerHTML = '<p style="color:var(--text-secondary);text-align:center;padding:40px">No results.</p>';
    return;
  }
  container.innerHTML = sentences.map(s => {
    const topicName = state.topics.find(t => t.id === s.topic_id)?.name || '';
    return `
    <div class="sentence-card">
      <div class="sentence-text">
        <div class="sentence-en">${escHtml(s.text_en)}</div>
        <div class="sentence-meta">
          <span class="tag">${s.source_type}</span>
          <span>🏷️ ${escHtml(topicName)}</span>
        </div>
      </div>
      <div class="sentence-actions">
        ${s.audio_path
          ? `<audio controls src="${API.tts.audioUrl(s.id)}" preload="none"></audio>`
          : `<button class="btn-sm" onclick="generateTts('${s.id}')">🔊 TTS</button>`}
      </div>
    </div>`;
  }).join('');
}

// ════════════════════════════════════
//  Modals
// ════════════════════════════════════

function initModals() {
  // Close modals on outside click
  document.querySelectorAll('.modal').forEach(m => {
    m.addEventListener('click', (e) => {
      if (e.target === m) m.style.display = 'none';
    });
  });

  // New Topic
  document.getElementById('btn-new-topic')?.addEventListener('click', () => {
    document.getElementById('modal-topic').style.display = 'flex';
  });
  document.getElementById('btn-topic-confirm')?.addEventListener('click', async () => {
    const name = document.getElementById('topic-name').value.trim();
    const desc = document.getElementById('topic-desc').value.trim();
    if (!name) return;
    try {
      await API.topics.create(name, desc);
      document.getElementById('modal-topic').style.display = 'none';
      document.getElementById('topic-name').value = '';
      document.getElementById('topic-desc').value = '';
      loadTopics();
    } catch (e) { alert('Failed: ' + e.message); }
  });
  document.getElementById('btn-topic-cancel')?.addEventListener('click', () => {
    document.getElementById('modal-topic').style.display = 'none';
  });
}

// ════════════════════════════════════
//  Stats
// ════════════════════════════════════

async function loadStats() {
  try {
    const stats = await API.stats();
    document.getElementById('stats-bar').innerHTML = `
      ${stats.total_sentences} sentences &middot; ${stats.total_practiced} practiced &middot; avg mastery ${stats.avg_mastery}/4
    `;
  } catch (e) {}
}

// ════════════════════════════════════
//  Helpers
// ════════════════════════════════════

function escHtml(s) {
  if (!s) return '';
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
