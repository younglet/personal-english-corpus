/* API client for Personal English Corpus */

const API = {
  async get(url) {
    const r = await fetch(url);
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },
  async post(url, data) {
    const r = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },
  async put(url, data) {
    const r = await fetch(url, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },
  async del(url) {
    const r = await fetch(url, { method: 'DELETE' });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },

  // Topics
  topics: {
    list: () => API.get('/api/topics'),
    create: (name, desc) => API.post('/api/topics', { name, description: desc }),
    get: (id) => API.get(`/api/topics/${id}`),
    del: (id) => API.del(`/api/topics/${id}`),
    analyze: (text) => API.post('/api/topics/analyze', { text }),
  },

  // Sentences
  sentences: {
    list: (topicId) => API.get(`/api/topics/${topicId}/sentences`),
    create: (data) => API.post('/api/sentences', data),
    batchCreate: (sentences) => API.post('/api/sentences/batch', { sentences }),
    toggle: (id) => API.put(`/api/sentences/${id}/toggle`),
    del: (id) => API.del(`/api/sentences/${id}`),
  },

  // Generate
  generate: {
    paraphrase: (text, topicId) => API.post('/api/generate/paraphrase', { text, topic_id: topicId || null, source_text: text }),
    template: (text, topicId, pattern) => API.post('/api/generate/template', { text, topic_id: topicId || null, pattern, source_text: text }),
    patterns: () => API.get('/api/generate/patterns'),
  },

  // TTS
  tts: {
    generate: (sentenceId, voice = 'Chloe') => API.post('/api/tts/generate', { sentence_id: sentenceId, voice }),
    batch: (topicId, voice = 'Chloe') => API.post('/api/tts/batch', { topic_id: topicId, voice }),
    audioUrl: (sentenceId) => `/api/tts/audio/${sentenceId}`,
  },

  // Practice
  practice: {
    start: (mode, topicId, count) => API.post('/api/practice/start', { mode, topic_id: topicId || null, count }),
    log: (sentenceId, mode, score) => API.post('/api/practice/log', { sentence_id: sentenceId, mode, score }),
  },

  // Search
  search: (q, topicId) => {
    let url = `/api/search?q=${encodeURIComponent(q)}`;
    if (topicId) url += `&topic_id=${topicId}`;
    return API.get(url);
  },

  stats: () => API.get('/api/stats'),
};
