/* Personal English Corpus — Vue 3 App */

const { createApp, ref, computed, watch, onMounted, nextTick } = Vue;

const app = createApp({
  setup() {
    // ── State ──
    const tabs = [
      { id: 'corpus', icon: '📖', label: 'Corpus' },
      { id: 'generate', icon: '✨', label: 'Generate' },
      { id: 'practice', icon: '🎧', label: 'Practice' },
      { id: 'search', icon: '🔍', label: 'Search' },
    ];
    const currentTab = ref('generate');
    const topics = ref([]);
    const selectedTopic = ref(null);
    const sentences = ref([]);
    const stats = ref(null);

    // TTS voice
    const voices = [
      { id: 'Chloe', name: 'Chloe (美式女)' },
      { id: 'Mia', name: 'Mia (美式女)' },
      { id: 'Milo', name: 'Milo (美式男)' },
      { id: 'Dean', name: 'Dean (美式男)' },
    ];
    const ttsVoice = ref('Chloe');

    // Generate
    const genSource = ref('');
    const genMode = ref('paraphrase');
    const genPattern = ref('question');
    const genLoading = ref(false);
    const genStatus = ref('');
    const genResults = ref([]);
    const genSelected = ref([]);
    const topicSuggestion = ref(null);
    const selectedGenTopics = ref([]);
    const patterns = ref({});

    // Practice
    const practiceMode = ref('read');
    const practiceTopic = ref('');
    const practiceCount = ref(10);
    const practiceSession = ref(false);
    const practiceSentences = ref([]);
    const practiceIndex = ref(0);
    const shadowReveal = ref(false);
    const dictInput = ref('');
    const dictResult = ref(null);
    const flashReveal = ref(false);

    // Search
    const searchQuery = ref('');
    const searchResults = ref([]);

    // Modals
    const showAddModal = ref(false);
    const showTopicModal = ref(false);
    const addTextEn = ref('');
    const addTextOrig = ref('');
    const addTopic = ref('');
    const newTopicName = ref('');
    const newTopicDesc = ref('');

    // ── Computed ──
    const selectedTopicName = computed(() => {
      if (!selectedTopic.value) return 'All Sentences';
      return topics.value.find(t => t.id === selectedTopic.value)?.name || '';
    });

    const currentPractice = computed(() => {
      return practiceSentences.value[practiceIndex.value] || {};
    });

    // ── API ──
    async function api(method, url, body) {
      const opts = { method, headers: { 'Content-Type': 'application/json' } };
      if (body) opts.body = JSON.stringify(body);
      const r = await fetch(url, opts);
      if (!r.ok) throw new Error(await r.text());
      return r.headers.get('content-type')?.includes('json') ? r.json() : r.text();
    }

    // ── Data Loading ──
    async function loadTopics() {
      topics.value = await api('GET', '/api/topics');
    }
    async function loadSentences() {
      if (!selectedTopic.value) {
        let all = [];
        for (const t of topics.value) {
          const s = await api('GET', `/api/topics/${t.id}/sentences`);
          all.push(...s);
        }
        all.sort((a, b) => b.created_at.localeCompare(a.created_at));
        sentences.value = all;
      } else {
        sentences.value = await api('GET', `/api/topics/${selectedTopic.value}/sentences`);
      }
    }
    async function loadStats() {
      stats.value = await api('GET', '/api/stats');
    }
    async function loadPatterns() {
      const r = await api('GET', '/api/generate/patterns');
      patterns.value = r.patterns || {};
    }

    function selectTopic(id) {
      selectedTopic.value = id;
      currentTab.value = 'corpus';
      loadSentences();
    }
    function getTopicName(id) {
      return topics.value.find(t => t.id === id)?.name || id;
    }

    // ── Generate ──
    async function doGenerate() {
      if (!genSource.value.trim()) return;
      genLoading.value = true;
      genStatus.value = 'Generating...';
      try {
        let result;
        if (genMode.value === 'paraphrase') {
          result = await api('POST', '/api/generate/paraphrase', { text: genSource.value, source_text: genSource.value });
        } else {
          result = await api('POST', '/api/generate/template', {
            text: genSource.value, pattern: genPattern.value, source_text: genSource.value
          });
        }
        genResults.value = result.sentences;
        genSelected.value = result.sentences.map(() => true);
        topicSuggestion.value = result.topic_suggestion || null;

        // Pre-select matched topics
        selectedGenTopics.value = [];
        if (result.topic_suggestion?.matched_topics) {
          for (const mt of result.topic_suggestion.matched_topics) {
            if (mt.score >= 0.3) selectedGenTopics.value.push(mt.id);
          }
        }

        genStatus.value = `Done! ${result.sentences.length} sentences.`;
      } catch (e) {
        genStatus.value = 'Failed: ' + e.message;
      }
      genLoading.value = false;
    }

    function toggleAllGen(val) {
      genSelected.value = genResults.value.map(() => val);
    }

    async function saveGenToCorpus() {
      const toSave = [];
      genResults.value.forEach((s, i) => {
        if (!genSelected.value[i]) return;
        toSave.push({
          topic_id: 'temp',
          text_en: s.text_en,
          text_annotated: s.text_annotated || '',
          source_type: s.source_type,
        });
      });
      if (!toSave.length) return alert('Select at least one sentence.');

      // Collect selected topics: existing IDs + create new ones
      let topicIds = selectedGenTopics.value.filter(t => !t.startsWith('__new__'));

      // Create new topics if selected
      for (const nt of selectedGenTopics.value) {
        if (nt.startsWith('__new__')) {
          const name = nt.replace('__new__', '');
          const t = await api('POST', '/api/topics', { name, description: '' });
          topicIds.push(t.id);
        }
      }

      await loadTopics();

      if (!topicIds.length && topics.value.length > 0) {
        topicIds = [topics.value[0].id];
      } else if (!topicIds.length) {
        const name = topicSuggestion.value?.suggested_new?.[0] || 'generated';
        const t = await api('POST', '/api/topics', { name, description: '' });
        topicIds = [t.id];
        await loadTopics();
      }

      // Assign all sentences to first selected topic
      const finalData = toSave.map(s => ({ ...s, topic_id: topicIds[0] }));
      await api('POST', '/api/sentences/batch', { sentences: finalData });

      genStatus.value = 'Saved!';
      genResults.value = [];
      await loadTopics();
      selectedTopic.value = topicIds[0];
      await loadSentences();
    }

    // ── TTS ──
    async function generateTts(sid) {
      await api('POST', '/api/tts/generate', { sentence_id: sid, voice: ttsVoice.value });
      await loadSentences();
    }

    // ── Sentence CRUD ──
    async function addSentence() {
      if (!addTextEn.value.trim() || !addTopic.value) return;
      await api('POST', '/api/sentences', {
        topic_id: addTopic.value,
        text_en: addTextEn.value,
        text_original: addTextOrig.value,
        source_type: 'manual',
      });
      showAddModal.value = false;
      addTextEn.value = ''; addTextOrig.value = '';
      loadTopics();
      loadSentences();
    }
    async function deleteSentence(id) {
      if (!confirm('Delete?')) return;
      await api('DELETE', `/api/sentences/${id}`);
      loadTopics();
      loadSentences();
    }

    // ── Topic CRUD ──
    async function createTopic() {
      if (!newTopicName.value.trim()) return;
      await api('POST', '/api/topics', { name: newTopicName.value, description: newTopicDesc.value });
      showTopicModal.value = false;
      newTopicName.value = ''; newTopicDesc.value = '';
      loadTopics();
    }

    // ── Practice ──
    async function startPractice() {
      try {
        const data = await api('POST', '/api/practice/start', {
          mode: practiceMode.value,
          topic_id: practiceTopic.value || null,
          count: practiceCount.value,
        });
        practiceSentences.value = data;
        practiceIndex.value = 0;
        practiceSession.value = true;
        shadowReveal.value = false;
        flashReveal.value = false;
        dictInput.value = '';
        dictResult.value = null;
      } catch (e) { alert('Failed: ' + e.message); }
    }

    async function nextPractice() {
      if (practiceSentences.value.length > 0) {
        await api('POST', '/api/practice/log', {
          sentence_id: currentPractice.value.id,
          mode: practiceMode.value,
        });
      }
      practiceIndex.value++;
      if (practiceIndex.value >= practiceSentences.value.length) {
        practiceSession.value = false;
        alert('Practice complete! 🎉');
        loadTopics();
      } else {
        shadowReveal.value = false;
        flashReveal.value = false;
        dictInput.value = '';
        dictResult.value = null;
      }
    }

    function checkDictation() {
      const input = dictInput.value.trim().toLowerCase();
      const ans = currentPractice.value.text_en.toLowerCase();
      const wi = new Set(input.split(/\s+/).filter(w => w.length > 2));
      const wa = new Set(ans.split(/\s+/).filter(w => w.length > 2));
      const overlap = [...wi].filter(w => wa.has(w)).length;
      const score = wa.size > 0 ? overlap / wa.size : 0;
      dictResult.value = {
        ok: score >= 0.7,
        text: score >= 0.7
          ? `Good! ${Math.round(score * 100)}% match`
          : `Keep going. ${Math.round(score * 100)}%. Answer: ${currentPractice.value.text_en}`,
      };
    }

    async function rateFlashcard(rating) {
      await api('PUT', `/api/sentences/${currentPractice.value.id}`, { mastery: rating });
      flashReveal.value = false;
      nextPractice();
    }

    // ── Search ──
    async function doSearch() {
      if (!searchQuery.value.trim()) return;
      const r = await api('GET', `/api/search?q=${encodeURIComponent(searchQuery.value)}`);
      searchResults.value = r.sentences || [];
    }

    function renderSentence(text) {
      if (!text) return '';
      return text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    }

    const playingAudio = ref(null);

    function playAudio(sid) {
      if (playingAudio.value) {
        playingAudio.value.pause();
        if (playingAudio.value.dataset.sid === sid) {
          playingAudio.value = null;
          return;
        }
      }
      const audio = new Audio(`/api/tts/audio/${sid}`);
      audio.dataset.sid = sid;
      audio.onended = () => { playingAudio.value = null; };
      audio.play();
      playingAudio.value = audio;
    }

    // ── Init ──
    onMounted(async () => {
      await loadTopics();
      await loadStats();
      await loadPatterns();
    });

    // Watch topic changes in sidebar
    watch(selectedTopic, () => {
      if (selectedTopic.value) loadSentences();
    });

    return {
      tabs, currentTab, topics, selectedTopic, sentences, stats,
      voices, ttsVoice,
      genSource, genMode, genPattern, genLoading, genStatus, genResults, genSelected,
      topicSuggestion, selectedGenTopics, patterns,
      practiceMode, practiceTopic, practiceCount, practiceSession, practiceSentences,
      practiceIndex, currentPractice, shadowReveal, dictInput, dictResult, flashReveal,
      searchQuery, searchResults,
      showAddModal, showTopicModal, addTextEn, addTextOrig, addTopic,
      newTopicName, newTopicDesc,
      selectedTopicName, getTopicName,
      selectTopic, loadSentences,
      doGenerate, toggleAllGen, saveGenToCorpus,
      generateTts, addSentence, deleteSentence, createTopic,
      startPractice, nextPractice, checkDictation, rateFlashcard,
      doSearch,
      playAudio, playingAudio,
      renderSentence,
    };
  },
});

app.mount('#app');
