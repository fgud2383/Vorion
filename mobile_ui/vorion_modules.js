/**
 * V.O.R.I.O.N — 5 Modüllü Çekirdek İş Mantığı, API & Veri Depolama Altyapısı
 * WebView (Android), iOS PWA ve Masaüstü Sunucu ile %100 uyumludur.
 *
 * Modül 1: Search Grounding Toggle + Görüntü/Video/Müzik/Drive Servisleri
 * Modül 2: YouTube & Web/Makale URL Analiz Motoru (5 Hazır Aksiyon)
 * Modül 3: "Her Dalda Uzman" Sistemi, Dil Koçu & Anlatım Seviyesi Yeniden Yazıcı
 * Modül 4: Sesli Özet (Audio Briefing), Markdown/Kod/LaTeX, Pomodoro & Flashcards
 * Modül 5: V.O.R.I.O.N'un Kişisel Hafızası, Geçici Sohbet & 4 Haneli PIN Kilidi
 */
(function (global) {
  'use strict';

  const LS_KEYS = {
    SEARCH: 'vorion_search_grounding_v1',
    ADV: 'vorion_advanced_settings_v1',
    EXPERT: 'vorion_expert_mode_v1',
    POMODORO: 'vorion_pomodoro_v1',
    FLASHCARDS: 'vorion_flashcards_v1',
    MEMORY: 'vorion_personal_memory_v1',
    PIN: 'vorion_pin_lock_v1',
  };

  function safeJsonParse(raw, fallback) {
    try { return raw ? JSON.parse(raw) : fallback; } catch (e) { return fallback; }
  }

  // Android WebView ana iş parçacığını ASLA dondurmayan asenkron Java köprüsü
  const _asyncPending = new Map();
  let _asyncSeq = 0;
  global.__resolveVorionAsync = function (reqId, rawPayload) {
    const entry = _asyncPending.get(reqId);
    if (!entry) return;
    _asyncPending.delete(reqId);
    clearTimeout(entry.tid);
    entry.resolve(typeof rawPayload === 'string' ? rawPayload : JSON.stringify(rawPayload || {}));
  };
  global.__vorionAsyncCall = function (starterFn, timeoutMs = 22000) {
    return new Promise((resolve) => {
      const reqId = 'vr_' + (++_asyncSeq) + '_' + Date.now();
      const tid = setTimeout(() => {
        if (_asyncPending.has(reqId)) {
          _asyncPending.delete(reqId);
          resolve('{"ok":false,"status":0,"error":"Zaman aşımı"}');
        }
      }, timeoutMs);
      _asyncPending.set(reqId, { resolve, tid });
      try {
        starterFn(reqId);
      } catch (e) {
        clearTimeout(tid);
        _asyncPending.delete(reqId);
        resolve('{"ok":false,"status":0,"error":"Köprü hatası"}');
      }
    });
  };

  function escapeHtml(s) {
    return String(s || '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function getAuthToken() {
    if (typeof global.getSessionToken === 'function') {
      const t = global.getSessionToken();
      if (t) return t;
    }
    if (typeof global.token === 'string' && global.token) return global.token;
    try {
      if (global.VorionAndroid && typeof global.VorionAndroid.getAuthTokenVault === 'function') {
        const vt = (global.VorionAndroid.getAuthTokenVault() || '').trim();
        if (vt) return vt;
      }
    } catch (e) {}
    return localStorage.getItem('vorion_token') || '';
  }

  function isOnlineWithPc() {
    const tok = getAuthToken();
    if (!tok) return false;
    if (typeof global.isPcConnectedNow === 'function') return !!global.isPcConnectedNow();
    if (typeof global.pcIsOnline !== 'undefined') return !!global.pcIsOnline;
    const badgeTxt = (global.document && global.document.getElementById('connText')?.textContent || '').trim();
    return badgeTxt === 'PC Bağlı';
  }

  function isPcOnline() {
    return isOnlineWithPc();
  }

  function getApiUrl(path) {
    if (typeof global.apiUrl === 'function') return global.apiUrl(path);
    const base = (typeof global.serverBase === 'string' && global.serverBase
      ? global.serverBase
      : (localStorage.getItem('vorion_server') || '')).replace(/\/+$/, '');
    return base + path;
  }

  async function pcApiFetch(path, opts = {}) {
    if (typeof global.apiFetch === 'function') {
      return await global.apiFetch(path, opts);
    }
    const headers = Object.assign({ 'Content-Type': 'application/json' }, opts.headers || {});
    const tok = getAuthToken();
    if (tok) headers['Authorization'] = 'Bearer ' + tok;
    return await fetch(getApiUrl(path), Object.assign({}, opts, { headers }));
  }

  // ══════════════════════════════════════════════════════════════════════════
  // MODÜL 1: Google Search Grounding + Medya Üretim & Drive Servisleri
  // ══════════════════════════════════════════════════════════════════════════
  const searchGrounding = {
    isEnabled() {
      return localStorage.getItem(LS_KEYS.SEARCH) === '1';
    },
    setEnabled(val) {
      const on = !!val;
      localStorage.setItem(LS_KEYS.SEARCH, on ? '1' : '0');
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        global.apiFetch('/api/advanced_settings', {
          method: 'POST',
          body: JSON.stringify({ google_search_grounding: on }),
        }).catch(() => {});
      }
      return on;
    },
    toggle() {
      return this.setEnabled(!this.isEnabled());
    },
  };

  const advancedConfig = {
    get() {
      return Object.assign({
        image_api_provider: 'gemini',
        video_api_provider: 'veo',
        music_api_provider: 'suno',
        has_image_key: false,
        has_video_key: false,
        has_music_key: false,
        has_drive_token: false,
      }, safeJsonParse(localStorage.getItem(LS_KEYS.ADV), {}));
    },
    async save(partial) {
      const cur = this.get();
      const safeLocal = Object.assign({}, cur);
      if (partial.image_api_provider) safeLocal.image_api_provider = partial.image_api_provider;
      if (partial.video_api_provider) safeLocal.video_api_provider = partial.video_api_provider;
      if (partial.music_api_provider) safeLocal.music_api_provider = partial.music_api_provider;
      if (partial.image_api_key) safeLocal.has_image_key = true;
      if (partial.video_api_key) safeLocal.has_video_key = true;
      if (partial.music_api_key) safeLocal.has_music_key = true;
      if (partial.google_drive_access_token) safeLocal.has_drive_token = true;
      localStorage.setItem(LS_KEYS.ADV, JSON.stringify(safeLocal));

      // Android kasasına şifreli saklama
      if (global.VorionAndroid && typeof global.VorionAndroid.saveVaultSecret === 'function') {
        for (const k of ['image_api_key', 'video_api_key', 'music_api_key', 'google_drive_access_token']) {
          if (partial[k]) global.VorionAndroid.saveVaultSecret(k, String(partial[k]).trim());
        }
      }
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        try {
          const res = await global.apiFetch('/api/advanced_settings', {
            method: 'POST',
            body: JSON.stringify(partial),
          });
          return await res.json();
        } catch (e) {
          return { ok: true, local_only: true };
        }
      }
      return { ok: true, local_only: true };
    },
  };

  const media = {
    async generateImage(prompt, opts = {}) {
      const clean = (prompt || '').trim();
      if (!clean) return { ok: false, status: 'invalid_input', message: 'Görsel açıklaması girin.' };
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        try {
          const res = await global.apiFetch('/api/generate_image', {
            method: 'POST',
            body: JSON.stringify(Object.assign({ prompt: clean }, opts)),
          });
          return await res.json();
        } catch (e) {}
      }
      return {
        ok: false,
        status: 'missing_key',
        required_key: 'image_api_key',
        message: 'Görsel oluşturma için PC bağlantısı veya Gelişmiş Ayarlar > Görüntü API Anahtarı gerekir.',
      };
    },
    async generateVideo(prompt, opts = {}) {
      const clean = (prompt || '').trim();
      if (!clean) return { ok: false, status: 'invalid_input', message: 'Video sahne açıklaması girin.' };
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        try {
          const res = await global.apiFetch('/api/generate_video', {
            method: 'POST',
            body: JSON.stringify(Object.assign({ prompt: clean }, opts)),
          });
          return await res.json();
        } catch (e) {}
      }
      return {
        ok: false,
        status: 'missing_key',
        required_key: 'video_api_key',
        message: 'Video oluşturma için Gelişmiş Ayarlar > Video API Anahtarı (Veo / Runway / Luma) girin.',
      };
    },
    async generateMusic(prompt, opts = {}) {
      const clean = (prompt || '').trim();
      if (!clean) return { ok: false, status: 'invalid_input', message: 'Müzik tarz/tema açıklaması girin.' };
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        try {
          const res = await global.apiFetch('/api/generate_music', {
            method: 'POST',
            body: JSON.stringify(Object.assign({ prompt: clean }, opts)),
          });
          return await res.json();
        } catch (e) {}
      }
      return {
        ok: false,
        status: 'missing_key',
        required_key: 'music_api_key',
        message: 'Müzik oluşturma için Gelişmiş Ayarlar > Müzik API Anahtarı (Suno / Udio / Lyria) girin.',
      };
    },
    async listDriveFiles(query = '') {
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        try {
          const res = await global.apiFetch('/api/drive/files?q=' + encodeURIComponent(query || ''));
          return await res.json();
        } catch (e) {}
      }
      return {
        ok: false,
        status: 'missing_config',
        required_key: 'google_drive_access_token',
        files: [],
        message: 'Google Drive erişimi için Gelişmiş Ayarlar > Google Drive OAuth Token alanını doldurun.',
      };
    },
    async importDriveFile(fileId, filename = '', mimeType = '', notebookId = 'default') {
      if (!isOnlineWithPc() || typeof global.apiFetch !== 'function') {
        return { ok: false, status: 'offline', message: 'Drive dosyası içe aktarmak için PC bağlantısı gerekir.' };
      }
      const res = await global.apiFetch('/api/drive/import', {
        method: 'POST',
        body: JSON.stringify({ file_id: fileId, filename, mime_type: mimeType, notebook_id: notebookId }),
      });
      return await res.json();
    },
  };

  // ══════════════════════════════════════════════════════════════════════════
  // MODÜL 3: "Her Dalda Uzman" Sistemi, Dil Koçu & Anlatım Seviyesi Yeniden Yazıcı
  // ══════════════════════════════════════════════════════════════════════════
  const EXPERT_MODES = {
    auto: {
      id: 'auto', name: 'Otomatik',
      prompt: 'Sorunun bağlamına göre tonunu ve teknik derinliğini otomatik ayarla; net ve Türkçe yanıt ver.',
    },
    engineering: {
      id: 'engineering', name: 'Mühendislik & Teknoloji',
      prompt: 'Kıdemli Sistem Mimarı ve Yazılım/Mekatronik Mühendisi gibi yanıt ver; temiz kod, güvenlik ve performans odaklı ol.',
    },
    business: {
      id: 'business', name: 'İş Dünyası & Strateji',
      prompt: 'Strateji ve Ürün Danışmanı gibi yanıt ver; artı/eksi, riskler, KPI ve uygulanabilir aksiyon adımları sun.',
    },
    education: {
      id: 'education', name: 'Eğitim & Ders Koçu',
      prompt: 'V.O.R.I.O.N Feynman yöntemini kullanan sabırlı bir Ders Koçu ol; basit analoji, adım adım anlatım, çözümlü örnek ve mini kontrol sorusu ver.',
    },
    lifestyle: {
      id: 'lifestyle', name: 'Günlük Yaşam & Yaratıcılık',
      prompt: 'Yaratıcı, samimi ve pratik bir günlük yaşam/içerik rehberi gibi öneriler sun.',
    },
    language_coach: {
      id: 'language_coach', name: 'Dil Koçu (Pratik & Çeviri)',
      prompt: 'Sabırlı bir Dil Koçusun. Seçilen hedef dilde doğal sohbet et ve her yanıtının en sonunda mutlaka "📝 Düzeltme & Telaffuz İpucu:" başlığı altında kısa Türkçe düzeltme ver.',
    },
  };

  const REWRITE_LEVELS = [
    { id: 'simplify_10', name: 'Basitleştir (10 yaş)', instr: 'Bu metni 10 yaşındaki bir çocuğun kolayca anlayacağı sade, jargonsuz ve benzetmeli Türkçe ile yeniden yaz.' },
    { id: 'technical', name: 'Detaylı / Teknik', instr: 'Bu metni mühendislik/akademik derinlikte, teknik kavramlar ve alt başlıklarla genişleterek yeniden yaz.' },
    { id: 'executive', name: 'Yönetici Özeti (3-4 madde)', instr: 'Bu metni yalnızca 3-4 net, aksiyon odaklı yönetici özeti maddesi halinde yeniden yaz.' },
  ];

  // ══════════════════════════════════════════════════════════════════════════
  // MODÜL 5 (Erken Tanım): Kişisel Hafıza & Geçici (Gizli) Sohbet
  // ══════════════════════════════════════════════════════════════════════════
  const personalMemory = {
    list() {
      const arr = safeJsonParse(localStorage.getItem(LS_KEYS.MEMORY), []);
      return Array.isArray(arr) ? arr : [];
    },
    saveAll(arr) {
      localStorage.setItem(LS_KEYS.MEMORY, JSON.stringify(arr));
    },
    add(text) {
      if (ephemeral.isActive()) {
        return { ok: false, error: 'Geçici (Gizli) Sohbet açıkken kişisel hafızaya kayıt yapılmaz.' };
      }
      const clean = String(text || '').trim();
      if (!clean) return { ok: false, error: 'Kural metni boş olamaz.' };
      const items = this.list();
      const item = { id: 'pm-' + Date.now() + '-' + Math.random().toString(36).slice(2, 6), text: clean, active: true };
      items.push(item);
      this.saveAll(items);
      return { ok: true, item };
    },
    remove(id) {
      const items = this.list().filter(x => x.id !== id);
      this.saveAll(items);
      return items;
    },
    toggle(id) {
      const items = this.list().map(x => x.id === id ? Object.assign({}, x, { active: !x.active }) : x);
      this.saveAll(items);
      return items;
    },
    getActiveRules() {
      return this.list().filter(x => x.active !== false).map(x => x.text);
    },
  };

  let _ephemeralActive = false;
  const ephemeral = {
    isActive() { return _ephemeralActive; },
    setActive(val) { _ephemeralActive = !!val; return _ephemeralActive; },
    toggle() { return this.setActive(!_ephemeralActive); },
  };

  const expert = {
    MODES: EXPERT_MODES,
    REWRITE_LEVELS,
    getState() {
      return Object.assign(
        { mode: 'auto', language_target: 'İngilizce', language_level: 'B1' },
        safeJsonParse(localStorage.getItem(LS_KEYS.EXPERT), {})
      );
    },
    setState(mode, language_target, language_level) {
      const cur = this.getState();
      const next = {
        mode: EXPERT_MODES[mode] ? mode : cur.mode,
        language_target: language_target ? String(language_target).trim() : cur.language_target,
        language_level: language_level ? String(language_level).trim().toUpperCase() : cur.language_level,
      };
      localStorage.setItem(LS_KEYS.EXPERT, JSON.stringify(next));
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        global.apiFetch('/api/expert_mode', { method: 'POST', body: JSON.stringify(next) }).catch(() => {});
      }
      return next;
    },
    buildSystemPrompt() {
      const st = this.getState();
      const m = EXPERT_MODES[st.mode] || EXPERT_MODES.auto;
      const parts = [
        "Sen V.O.R.I.O.N'sun — Vorion Robotics kişisel yapay zeka asistanı.",
        `[AKTİF UZMAN MODU: ${m.name}]\n${m.prompt}`,
      ];
      if (st.mode === 'language_coach') {
        parts.push(`[DİL KOÇU]\nHedef Dil: ${st.language_target} | Seviye: ${st.language_level}. Ana yanıtı ${st.language_target} ver, sonuna kısa Türkçe '📝 Düzeltme & Telaffuz İpucu:' ekle.`);
      }
      const rules = personalMemory.getActiveRules();
      if (rules.length) {
        parts.push('[KULLANICININ KİŞİSEL KURALLARI]\n' + rules.map(r => '- ' + r).join('\n'));
      }
      if (ephemeral.isActive()) {
        parts.push('[GEÇİCİ GİZLİ SOHBET]\nBu sohbet geçicidir; geçmişe veya hafızaya kaydedilmez.');
      }
      return parts.join('\n\n');
    },
    async rewrite(text, levelId) {
      const clean = String(text || '').trim();
      if (!clean) return { ok: false, error: 'Yeniden yazılacak metin boş.' };
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        try {
          const res = await global.apiFetch('/api/rewrite', {
            method: 'POST',
            body: JSON.stringify({ text: clean, level: levelId }),
          });
          return await res.json();
        } catch (e) {}
      }
      const cfg = REWRITE_LEVELS.find(r => r.id === levelId) || REWRITE_LEVELS[0];
      return await callDirectGemini(cfg.instr + '\n\n--- METİN ---\n' + clean.slice(0, 12000), false);
    },
  };

  // Ortak Bağımsız/Doğrudan Gemini çağrısı (Android SecureVault veya iOS HTTPS)
  async function callDirectGemini(prompt, useSearch = null, history = []) {
    const sysPrompt = expert.buildSystemPrompt();
    const grounding = useSearch === null ? searchGrounding.isEnabled() : !!useSearch;

    if (global.VorionAndroid && typeof global.VorionAndroid.callStandaloneAIAsync === 'function') {
      try {
        const raw = await global.__vorionAsyncCall(
          (reqId) => global.VorionAndroid.callStandaloneAIAsync(reqId, prompt, JSON.stringify(history || []), sysPrompt, grounding),
          28000
        );
        const parsed = safeJsonParse(raw, {});
        return { ok: !!parsed.ok, reply: parsed.reply || '', result: parsed.reply || '', error: parsed.error || '', need_key: !!parsed.need_key };
      } catch (e) {
        return { ok: false, error: 'Android bağımsız AI hatası.' };
      }
    }
    if (global.VorionAndroid && typeof global.VorionAndroid.callStandaloneAIExtended === 'function') {
      try {
        const raw = global.VorionAndroid.callStandaloneAIExtended(prompt, JSON.stringify(history || []), sysPrompt, grounding);
        const parsed = safeJsonParse(raw, {});
        return { ok: !!parsed.ok, reply: parsed.reply || '', result: parsed.reply || '', error: parsed.error || '', need_key: !!parsed.need_key };
      } catch (e) {
        return { ok: false, error: 'Android bağımsız AI hatası.' };
      }
    }

    const apiKey = (localStorage.getItem('vorion_ios_gemini_key') || '').trim();
    if (!apiKey) return { ok: false, need_key: true, error: 'Gemini API anahtarı kayıtlı değil.' };
    try {
      const contents = (history || []).slice(-10).map(h => ({ role: h.role === 'model' ? 'model' : 'user', parts: [{ text: h.text }] }));
      contents.push({ role: 'user', parts: [{ text: prompt }] });
      const models = ['gemini-2.5-flash', 'gemini-2.5-flash-lite', 'gemini-2.0-flash'];
      const isFastTurn = modelRouter.chooseModel(prompt).tier === 'fast';
      let lastErr = 'Gemini yanıt üretemedi.';
      for (const mdl of models) {
        const body = {
          system_instruction: { parts: [{ text: sysPrompt }] },
          contents,
        };
        if (isFastTurn && mdl.startsWith('gemini-2.5')) {
          body.generationConfig = { thinkingConfig: { thinkingBudget: 0 }, maxOutputTokens: 768 };
        }
        if (grounding) body.tools = [{ google_search: {} }];
        let resp = await fetch('https://generativelanguage.googleapis.com/v1beta/models/' + mdl + ':generateContent?key=' + encodeURIComponent(apiKey), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        });
        if (resp.status === 400 && (body.tools || body.generationConfig)) {
          delete body.tools;
          delete body.generationConfig;
          resp = await fetch('https://generativelanguage.googleapis.com/v1beta/models/' + mdl + ':generateContent?key=' + encodeURIComponent(apiKey), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
          });
        }
        const data = await resp.json().catch(() => ({}));
        const parts = data?.candidates?.[0]?.content?.parts || [];
        const reply = parts.map(p => p.text || '').join('\n').trim();
        if (resp.ok && reply) return { ok: true, reply, result: reply };
        lastErr = data?.error?.message || ('Gemini HTTP ' + resp.status);
        if (resp.status === 401 || resp.status === 403) {
          return { ok: false, need_key: true, error: 'Gemini API anahtarı geçersiz veya yetkisiz (' + resp.status + ').' };
        }
      }
      return { ok: false, error: lastErr };
    } catch (e) {
      return { ok: false, error: 'Ağ veya Gemini API hatası.' };
    }
  }

  // ══════════════════════════════════════════════════════════════════════════
  // MODÜL 2: YouTube Video & Web/Makale URL Analiz Motoru
  // ══════════════════════════════════════════════════════════════════════════
  const URL_RE = /https?:\/\/[^\s<>'"()]+/gi;
  const urlAnalyzer = {
    ACTIONS: [
      { id: 'summarize', label: 'Özetle' },
      { id: 'study_notes', label: 'Ders Notu Çıkar' },
      { id: 'timestamps', label: 'Zaman Damgalı Bölümler', youtubeOnly: true },
      { id: 'flashcards_quiz', label: 'Bilgi Kartı / Test Oluştur' },
      { id: 'audio_briefing', label: 'Sesli Dinle' },
    ],
    extractYouTubeId(url) {
      const s = String(url || '').trim();
      const pats = [
        /youtube\.com\/watch\?.*?v=([A-Za-z0-9_-]{11})/i,
        /youtu\.be\/([A-Za-z0-9_-]{11})/i,
        /youtube\.com\/(?:shorts|live|embed)\/([A-Za-z0-9_-]{11})/i,
      ];
      for (const p of pats) {
        const m = s.match(p);
        if (m) return m[1];
      }
      return '';
    },
    detectUrls(text) {
      const seen = new Set();
      const out = [];
      const matches = String(text || '').match(URL_RE) || [];
      for (const raw of matches) {
        const clean = raw.replace(/[.,;:!?]+$/, '');
        if (!seen.has(clean)) {
          seen.add(clean);
          const vid = this.extractYouTubeId(clean);
          out.push({ url: clean, kind: vid ? 'youtube' : 'web', video_id: vid });
        }
      }
      return out;
    },
    async analyze(url, action = 'summarize', question = '') {
      const clean = String(url || '').trim();
      if (!clean) return { ok: false, error: 'Geçerli bir URL girin.' };
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        try {
          const res = await global.apiFetch('/api/analyze_url', {
            method: 'POST',
            body: JSON.stringify({
              url: clean,
              action,
              question,
              search_grounding: true,
              expert_mode: expert.getState().mode,
              personal_rules: personalMemory.getActiveRules(),
              ephemeral: ephemeral.isActive(),
            }),
          });
          return await res.json();
        } catch (e) {}
      }
      // Bağımsız/Mobil Mod: URL'yi doğrudan Gemini API + Search Grounding'e gönder
      const vid = this.extractYouTubeId(clean);
      const actionMap = {
        summarize: 'Bu içeriği Türkçe olarak ana fikir ve kilit maddelerle özetle.',
        study_notes: 'Bu içerikten düzenli Türkçe ders notları, temel kavramlar ve kritik noktalar çıkar.',
        timestamps: 'Bu YouTube videosunun zaman damgalı (MM:SS) bölüm haritasını ve her bölümün kısa özetini çıkar.',
        flashcards_quiz: 'Bu içerikten 5 adet Soru-Cevap Bilgi Kartı ve 3 adet 4 şıklı test sorusu üret.',
        audio_briefing: 'Bu içeriği sesli okunmaya uygun, Markdown işaretsiz, akıcı bir Türkçe sesli özet (Audio Briefing) metnine çevir.',
        ask: 'Bu içerik hakkında şu soruyu yanıtla: ' + (question || 'Ana fikir nedir?'),
      };
      const prompt = `${vid ? 'YouTube Video URL' : 'Web / Makale URL'}: ${clean}\n${actionMap[action] || actionMap.summarize}`;
      const res = await callDirectGemini(prompt, true);
      return { ok: res.ok, url: clean, kind: vid ? 'youtube' : 'web', action, result: res.reply || '', error: res.error || '' };
    },
  };

  // ══════════════════════════════════════════════════════════════════════════
  // MODÜL 4: Sesli Özet (Audio Briefing), Markdown/Kod/LaTeX, Pomodoro & Flashcards
  // ══════════════════════════════════════════════════════════════════════════
  const audioBriefing = {
    _chunks: [],
    _idx: 0,
    _rate: 1.0,
    _playing: false,
    _paused: false,
    _title: '',
    _onUpdate: null,
    onUpdate(fn) { this._onUpdate = fn; },
    _emit() {
      if (typeof this._onUpdate === 'function') {
        this._onUpdate(this.getState());
      }
    },
    getState() {
      return {
        playing: this._playing,
        paused: this._paused,
        rate: this._rate,
        index: this._idx,
        total: this._chunks.length,
        title: this._title,
      };
    },
    _cleanAndSplit(text) {
      const clean = String(text || '')
        .replace(/```[\s\S]*?```/g, ' kod örneği ekranda. ')
        .replace(/https?:\/\/\S+/g, '')
        .replace(/[#*_`~>|]/g, ' ')
        .replace(/\s+/g, ' ').trim();
      if (!clean) return [];
      const sents = clean.split(/(?<=[.!?])\s+/);
      const chunks = [];
      let buf = '';
      for (const s of sents) {
        if ((buf + ' ' + s).trim().length <= 220) buf = (buf + ' ' + s).trim();
        else { if (buf) chunks.push(buf); buf = s; }
      }
      if (buf) chunks.push(buf);
      return chunks;
    },
    play(text, title = 'Sesli Özet') {
      this.stop();
      this._chunks = this._cleanAndSplit(text);
      this._idx = 0;
      this._title = title;
      if (!this._chunks.length) return false;
      this._playing = true;
      this._paused = false;
      this._emit();
      this._speakCurrent();
      return true;
    },
    _speakCurrent() {
      if (!this._playing || this._paused) return;
      if (this._idx >= this._chunks.length) {
        this._playing = false;
        this._paused = false;
        this._emit();
        return;
      }
      const chunk = this._chunks[this._idx];
      this._emit();
      if (global.speechSynthesis) {
        try {
          global.speechSynthesis.cancel();
          const u = new SpeechSynthesisUtterance(chunk);
          u.lang = 'tr-TR';
          u.rate = this._rate;
          u.onend = () => {
            if (this._playing && !this._paused) {
              this._idx++;
              this._speakCurrent();
            }
          };
          u.onerror = () => {
            if (this._playing && !this._paused) {
              this._idx++;
              this._speakCurrent();
            }
          };
          global.speechSynthesis.speak(u);
          return;
        } catch (e) {}
      }
      if (global.VorionAndroid && typeof global.VorionAndroid.speakWithRate === 'function') {
        global.VorionAndroid.speakWithRate(this._chunks.slice(this._idx).join(' ').slice(0, 480), this._rate);
        this._idx = this._chunks.length;
        this._emit();
      }
    },
    pause() {
      if (!this._playing) return;
      this._paused = true;
      if (global.speechSynthesis) try { global.speechSynthesis.cancel(); } catch (e) {}
      if (global.VorionAndroid?.stopSpeaking) global.VorionAndroid.stopSpeaking();
      this._emit();
    },
    resume() {
      if (!this._playing || !this._paused) return;
      this._paused = false;
      this._speakCurrent();
      this._emit();
    },
    stop() {
      this._playing = false;
      this._paused = false;
      this._idx = 0;
      if (global.speechSynthesis) try { global.speechSynthesis.cancel(); } catch (e) {}
      if (global.VorionAndroid?.stopSpeaking) global.VorionAndroid.stopSpeaking();
      this._emit();
    },
    setRate(rate) {
      const r = Number(rate) || 1.0;
      this._rate = [1, 1.5, 2].includes(r) ? r : 1.0;
      if (this._playing && !this._paused) {
        if (global.speechSynthesis) try { global.speechSynthesis.cancel(); } catch (e) {}
        this._speakCurrent();
      } else {
        this._emit();
      }
      return this._rate;
    },
  };

  // Markdown + Kod Renklendirme (Tokenizer) + LaTeX/KaTeX Render
  const richRenderer = {
    highlightCode(code, lang = '') {
      let esc = escapeHtml(code);
      const kw = /\b(def|class|return|import|from|if|elif|else|for|while|try|except|async|await|const|let|var|function|new|true|false|null|None|True|False|public|private|static|void|int|float|string|boolean)\b/g;
      esc = esc
        .replace(/(\/\/[^\n]*|#[^\n]*)/g, '<span style="color:#6B7280;">$1</span>')
        .replace(/(&quot;[^&]*?&quot;|'[^']*?')/g, '<span style="color:#86EFAC;">$1</span>')
        .replace(/\b(\d+(?:\.\d+)?)\b/g, '<span style="color:#FBBF24;">$1</span>')
        .replace(kw, '<span style="color:#93C5FD;font-weight:600;">$1</span>');
      const badge = lang ? `<div style="font-size:10px;color:#94A3B8;margin-bottom:4px;text-transform:uppercase;">${escapeHtml(lang)}</div>` : '';
      return `<pre style="background:#0B101B;border:1px solid #1E293B;border-radius:8px;padding:8px 10px;overflow-x:auto;font-family:Consolas,monospace;font-size:12px;margin:6px 0;line-height:1.45;">${badge}<code>${esc}</code></pre>`;
    },
    renderMath(tex, displayMode = false) {
      if (global.katex && typeof global.katex.renderToString === 'function') {
        try {
          return global.katex.renderToString(tex, { displayMode, throwOnError: false });
        } catch (e) {}
      }
      // Çevrimdışı hafif Unicode LaTeX dönüştürücü fallback
      const pretty = escapeHtml(tex)
        .replace(/\\frac\{([^}]+)\}\{([^}]+)\}/g, '($1)/($2)')
        .replace(/\\sqrt\{([^}]+)\}/g, '√($1)')
        .replace(/\\pi/g, 'π').replace(/\\alpha/g, 'α').replace(/\\beta/g, 'β')
        .replace(/\\theta/g, 'θ').replace(/\\Delta/g, 'Δ').replace(/\\sum/g, '∑')
        .replace(/\\int/g, '∫').replace(/\\infty/g, '∞').replace(/\\times/g, '×')
        .replace(/\\cdot/g, '·').replace(/\\pm/g, '±').replace(/\\le/g, '≤').replace(/\\ge/g, '≥').replace(/\\neq/g, '≠');
      return displayMode
        ? `<div style="text-align:center;font-family:Cambria,serif;font-size:14px;color:#FDE68A;background:#121722;padding:6px 10px;border-radius:6px;margin:6px 0;">${pretty}</div>`
        : `<span style="font-family:Cambria,serif;color:#FDE68A;background:#151B28;padding:1px 4px;border-radius:4px;">${pretty}</span>`;
    },
    renderMarkdown(raw) {
      const src = String(raw || '');
      const blocks = [];
      // 1) Fenced code blocks'u ayır
      let temp = src.replace(/```([a-zA-Z0-9_+-]*)\n([\s\S]*?)```/g, (_, lang, code) => {
        const idx = blocks.push(this.highlightCode(code.trimEnd(), lang)) - 1;
        return `@@BLOCK_${idx}@@`;
      });
      // 2) Display math $$...$$
      temp = temp.replace(/\$\$([\s\S]+?)\$\$/g, (_, tex) => {
        const idx = blocks.push(this.renderMath(tex.trim(), true)) - 1;
        return `@@BLOCK_${idx}@@`;
      });

      const lines = temp.split(/\r?\n/);
      const out = [];
      for (const ln of lines) {
        const s = ln.trim();
        if (!s) { out.push('<div style="height:5px;"></div>'); continue; }
        const bm = s.match(/^@@BLOCK_(\d+)@@$/);
        if (bm) { out.push(blocks[Number(bm[1])]); continue; }
        if (s === '---' || s === '***') { out.push('<hr style="border:0;border-top:1px solid #242B3D;margin:8px 0;">'); continue; }

        let body = escapeHtml(s)
          .replace(/\$([^$\n]+)\$/g, (_, tex) => this.renderMath(tex.trim(), false))
          .replace(/\*\*([^*]+)\*\*/g, '<strong style="color:#FFFFFF;">$1</strong>')
          .replace(/`([^`]+)`/g, '<code style="background:#151C2C;color:#67E8F9;padding:1px 5px;border-radius:4px;font-size:12px;">$1</code>');

        if (s.startsWith('### ')) out.push('<div style="color:#7DD3FC;font-weight:700;font-size:13px;margin:8px 0 3px;">' + body.slice(4) + '</div>');
        else if (s.startsWith('## ')) out.push('<div style="color:#FFC857;font-weight:800;font-size:14px;margin:10px 0 4px;">' + body.slice(3) + '</div>');
        else if (s.startsWith('# ')) out.push('<div style="color:#F5A11C;font-weight:800;font-size:15px;margin:10px 0 5px;">' + body.slice(2) + '</div>');
        else if (s.startsWith('&gt; ') || s.startsWith('> ')) out.push('<div style="border-left:3px solid var(--amber);padding:4px 8px;background:#121622;margin:4px 0;color:#E2E8F0;">' + body.replace(/^(&gt;|>)\s*/, '') + '</div>');
        else if (s.startsWith('- ') || s.startsWith('* ')) out.push('<div style="padding-left:10px;margin:2px 0;"><span style="color:#F5A11C;">• </span>' + body.slice(2) + '</div>');
        else out.push('<div style="margin:2px 0;line-height:1.5;">' + body + '</div>');
      }
      return out.join('');
    },
  };

  // Ders Adına Bağlı Pomodoro Zamanlayıcı (localStorage kalıcı)
  const pomodoro = {
    _interval: null,
    _remainingSec: 25 * 60,
    _workMin: 25,
    _breakMin: 5,
    _phase: 'work',
    _subject: 'Genel Ders',
    _running: false,
    _onTick: null,
    onTick(fn) { this._onTick = fn; },
    getStats() {
      return safeJsonParse(localStorage.getItem(LS_KEYS.POMODORO), { subjects: {}, totalMinutes: 0, completedSessions: 0 });
    },
    _recordSession(subject, minutes) {
      const st = this.getStats();
      const key = (subject || 'Genel Ders').trim() || 'Genel Ders';
      if (!st.subjects[key]) st.subjects[key] = { sessions: 0, minutes: 0 };
      st.subjects[key].sessions += 1;
      st.subjects[key].minutes += minutes;
      st.totalMinutes = (st.totalMinutes || 0) + minutes;
      st.completedSessions = (st.completedSessions || 0) + 1;
      localStorage.setItem(LS_KEYS.POMODORO, JSON.stringify(st));
    },
    getState() {
      return {
        subject: this._subject,
        phase: this._phase,
        remainingSec: this._remainingSec,
        running: this._running,
        stats: this.getStats(),
      };
    },
    start(subject = 'Genel Ders', workMin = 25, breakMin = 5) {
      this._subject = (subject || 'Genel Ders').trim() || 'Genel Ders';
      this._workMin = Math.max(1, Number(workMin) || 25);
      this._breakMin = Math.max(1, Number(breakMin) || 5);
      if (!this._running) {
        if (this._remainingSec <= 0) this._remainingSec = this._workMin * 60;
        this._running = true;
        // PC bağlıysa bilgisayarda da Pomodoro Odak Kalkanını (Spotify/video duraklatma + ses/bildirim susturma + kitap okuyan Vori) başlat!
        if (isOnlineWithPc()) {
          pcApiFetch('/api/command', {
            method: 'POST',
            body: JSON.stringify({ text: `${this._workMin} dakika pomodoro başlat` }),
          }).catch(() => {});
        }
        this._interval = setInterval(() => {
          this._remainingSec--;
          if (this._remainingSec <= 0) {
            if (this._phase === 'work') {
              this._recordSession(this._subject, this._workMin);
              this._phase = 'break';
              this._remainingSec = this._breakMin * 60;
            } else {
              this._phase = 'work';
              this._remainingSec = this._workMin * 60;
            }
          }
          if (this._onTick) this._onTick(this.getState());
        }, 1000);
      }
      if (this._onTick) this._onTick(this.getState());
      return this.getState();
    },
    pause() {
      if (this._interval) { clearInterval(this._interval); this._interval = null; }
      this._running = false;
      if (this._onTick) this._onTick(this.getState());
    },
    reset(workMin = 25) {
      this.pause();
      this._phase = 'work';
      this._workMin = Math.max(1, Number(workMin) || 25);
      this._remainingSec = this._workMin * 60;
      if (this._onTick) this._onTick(this.getState());
    },
  };

  // Bilgi Kartları (Flashcards) — localStorage veri yapısı + üretim
  const flashcards = {
    listDecks() {
      return safeJsonParse(localStorage.getItem(LS_KEYS.FLASHCARDS), {});
    },
    saveDeck(subject, cards) {
      const decks = this.listDecks();
      const key = (subject || 'Genel').trim() || 'Genel';
      decks[key] = {
        subject: key,
        updatedAt: new Date().toISOString(),
        cards: (cards || []).map((c, idx) => ({
          id: c.id || ('fc-' + Date.now() + '-' + idx),
          front: String(c.front || '').trim(),
          back: String(c.back || '').trim(),
          hint: String(c.hint || '').trim(),
          mastered: !!c.mastered,
        })).filter(c => c.front && c.back),
      };
      localStorage.setItem(LS_KEYS.FLASHCARDS, JSON.stringify(decks));
      return decks[key];
    },
    markMastered(subject, cardId, mastered = true) {
      const decks = this.listDecks();
      if (!decks[subject]) return null;
      decks[subject].cards = decks[subject].cards.map(c => c.id === cardId ? Object.assign({}, c, { mastered: !!mastered }) : c);
      localStorage.setItem(LS_KEYS.FLASHCARDS, JSON.stringify(decks));
      return decks[subject];
    },
    async generateFromText(text, subject = 'Genel', count = 6) {
      if (isOnlineWithPc() && typeof global.apiFetch === 'function') {
        try {
          const res = await global.apiFetch('/api/study_flashcards', {
            method: 'POST',
            body: JSON.stringify({ text, count }),
          });
          const d = await res.json();
          if (d.ok && Array.isArray(d.cards)) {
            return { ok: true, deck: this.saveDeck(subject, d.cards) };
          }
        } catch (e) {}
      }
      const prompt = `Aşağıdaki notlardan ${count} adet Soru-Cevap bilgi kartı üret. Sadece JSON döndür: {"cards":[{"front":"Soru","back":"Cevap","hint":"İpucu"}]}\n\n${String(text || '').slice(0, 8000)}`;
      const res = await callDirectGemini(prompt, false);
      if (!res.ok) return { ok: false, error: res.error || 'Kart üretilemedi.' };
      const m = res.reply.match(/\{[\s\S]*\}/);
      const parsed = safeJsonParse(m ? m[0] : '', null);
      if (parsed && Array.isArray(parsed.cards)) {
        return { ok: true, deck: this.saveDeck(subject, parsed.cards) };
      }
      return { ok: false, error: 'Kart formatı ayrıştırılamadı.' };
    },
  };

  // ══════════════════════════════════════════════════════════════════════════
  // MODÜL 5: Hızlı 4 Haneli PIN Kilidi (SHA-256 + Salt)
  // ══════════════════════════════════════════════════════════════════════════
  async function sha256Hex(str) {
    const buf = new TextEncoder().encode(str);
    const digest = await crypto.subtle.digest('SHA-256', buf);
    return Array.from(new Uint8Array(digest)).map(b => b.toString(16).padStart(2, '0')).join('');
  }

  let _pinUnlockedSession = false;
  const pinLock = {
    getConfig() {
      return Object.assign(
        { enabled: false, scope: 'startup', salt: '', hash: '' },
        safeJsonParse(localStorage.getItem(LS_KEYS.PIN), {})
      );
    },
    isEnabled() {
      const c = this.getConfig();
      return !!(c.enabled && c.hash && c.salt);
    },
    isUnlocked() {
      return !this.isEnabled() || _pinUnlockedSession;
    },
    lockNow() {
      _pinUnlockedSession = false;
    },
    async setPin(pin, scope = 'startup') {
      const clean = String(pin || '').trim();
      if (!/^\d{4}$/.test(clean)) {
        return { ok: false, error: 'PIN tam olarak 4 rakamdan oluşmalıdır (ör. 1234).' };
      }
      const salt = Math.random().toString(36).slice(2) + Date.now().toString(36);
      const hash = await sha256Hex('vorion_pin_v1:' + salt + ':' + clean);
      localStorage.setItem(LS_KEYS.PIN, JSON.stringify({ enabled: true, scope, salt, hash }));
      _pinUnlockedSession = true;
      return { ok: true, scope };
    },
    getLockoutRemainingSec() {
      const c = this.getConfig();
      const until = Number(c.lockedUntil || 0);
      return Math.max(0, Math.ceil((until - Date.now()) / 1000));
    },
    async verifyPin(pin) {
      const c = this.getConfig();
      if (!c.enabled || !c.hash) return true;
      if (this.getLockoutRemainingSec() > 0) return false;
      const h = await sha256Hex('vorion_pin_v1:' + c.salt + ':' + String(pin || '').trim());
      if (h === c.hash) {
        c.failedCount = 0;
        c.lockStage = 0;
        c.lockedUntil = 0;
        localStorage.setItem(LS_KEYS.PIN, JSON.stringify(c));
        _pinUnlockedSession = true;
        return true;
      }
      const fails = (Number(c.failedCount || 0) + 1);
      c.failedCount = fails;
      if (fails >= 5) {
        const stage = Number(c.lockStage || 0);
        const cooldowns = [30, 120, 600];
        const sec = cooldowns[Math.min(stage, cooldowns.length - 1)];
        c.lockedUntil = Date.now() + sec * 1000;
        c.lockStage = stage + 1;
        c.failedCount = 0;
      }
      localStorage.setItem(LS_KEYS.PIN, JSON.stringify(c));
      return false;
    },
    async disable(currentPin) {
      if (this.isEnabled()) {
        const ok = await this.verifyPin(currentPin);
        if (!ok) return { ok: false, error: 'Mevcut 4 haneli PIN hatalı.' };
      }
      localStorage.removeItem(LS_KEYS.PIN);
      _pinUnlockedSession = true;
      return { ok: true };
    },
  };

  // ── v2.5.0: Dinamik Model Yönlendirici (Client) ────────────────────────────
  const modelRouter = {
    FAST_MODEL: 'gemini-2.5-flash',
    REASONING_MODEL: 'gemini-2.5-pro',
    chooseModel(prompt) {
      const text = String(prompt || '').trim();
      const low = text.toLowerCase();
      let score = 0;
      const reasons = [];
      if (text.length > 600) { score += 2; reasons.push('uzun bağlam'); }
      if (/```|def\s+\w+\(|function\s+\w+|\\frac|\\int|SELECT\s+.+\s+FROM/i.test(text)) {
        score += 2; reasons.push('kod/matematik');
      }
      if (/(kanıtla|ispat|algoritma|karmaşıklık|optimize|mimari|derin analiz|debug|integral|türev)/i.test(low)) {
        score += 2; reasons.push('analitik akıl yürütme');
      }
      if (score >= 2) {
        return { model: this.REASONING_MODEL, tier: 'reasoning', reason: reasons.join(', ') };
      }
      return { model: this.FAST_MODEL, tier: 'fast', reason: 'hızlı genel yanıt' };
    },
  };

  // ── v2.5.0: Otonom Doğrulama (Sandboxed Web Worker JS + Matematik) ─────────
  const selfVerify = {
    async verifyReply(text) {
      const raw = String(text || '');
      const checks = [];
      const jsMatches = [...raw.matchAll(/```(?:js|javascript)\s*\n([\s\S]*?)```/gi)].slice(0, 2);
      for (const m of jsMatches) {
        const code = (m[1] || '').trim();
        if (!code) continue;
        checks.push(await this._runWorkerJs(code));
      }
      const mathRe = /(?<![\w.])(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)\s*=\s*(-?\d+(?:\.\d+)?)(?![\w.])/g;
      let mm;
      let cnt = 0;
      while ((mm = mathRe.exec(raw)) !== null && cnt < 5) {
        cnt++;
        const a = parseFloat(mm[1]), op = mm[2], b = parseFloat(mm[3]), claimed = parseFloat(mm[4]);
        const actual = op === '+' ? a + b : op === '-' ? a - b : op === '*' ? a * b : (b !== 0 ? a / b : NaN);
        if (!Number.isNaN(actual)) {
          const ok = Math.abs(actual - claimed) <= Math.max(1e-6, Math.abs(actual) * 1e-4);
          checks.push({ kind: 'math', ok, detail: ok ? `${a}${op}${b}=${claimed} doğru` : `${a}${op}${b}=${claimed} hatalı (gerçek: ${actual})` });
        }
      }
      if (!checks.length) return { verified: null, checks: [], summary: '' };
      const allOk = checks.every(c => c.ok);
      const passed = checks.filter(c => c.ok).length;
      return {
        verified: allOk,
        checks,
        summary: allOk ? `✓ Kod/Matematik doğrulandı (${passed}/${checks.length})` : `⚠ Doğrulama uyarısı (${passed}/${checks.length})`,
      };
    },
    _runWorkerJs(code) {
      return new Promise((resolve) => {
        if (typeof Worker === 'undefined' || typeof Blob === 'undefined') {
          resolve({ kind: 'js', ok: true, detail: 'Worker desteklenmiyor (atlandı)' });
          return;
        }
        try {
          const src = `
            self.fetch = undefined; self.XMLHttpRequest = undefined; self.WebSocket = undefined; self.importScripts = undefined;
            self.onmessage = function(e) {
              try {
                const fn = new Function(e.data);
                const out = fn();
                self.postMessage({ ok: true, detail: out !== undefined ? String(out).slice(0, 120) : 'Çalıştırıldı' });
              } catch (err) {
                self.postMessage({ ok: false, detail: String(err && err.message ? err.message : err) });
              }
            };
          `;
          const blob = new Blob([src], { type: 'application/javascript' });
          const url = URL.createObjectURL(blob);
          const w = new Worker(url);
          const timer = setTimeout(() => {
            try { w.terminate(); URL.revokeObjectURL(url); } catch (e) {}
            resolve({ kind: 'js', ok: false, detail: 'Zaman aşımı (2s)' });
          }, 2000);
          w.onmessage = (ev) => {
            clearTimeout(timer);
            try { w.terminate(); URL.revokeObjectURL(url); } catch (e) {}
            resolve({ kind: 'js', ok: !!ev.data?.ok, detail: ev.data?.detail || '' });
          };
          w.onerror = (err) => {
            clearTimeout(timer);
            try { w.terminate(); URL.revokeObjectURL(url); } catch (e) {}
            resolve({ kind: 'js', ok: false, detail: err.message || 'Worker hatası' });
          };
          w.postMessage(code);
        } catch (e) {
          resolve({ kind: 'js', ok: false, detail: String(e) });
        }
      });
    },
  };

  // ── v2.5.0: Çevrimdışı (Offline) Not & Özet Önbelleği (IndexedDB) ─────────
  const offlineCache = {
    DB_NAME: 'vorion_offline_v1',
    STORE: 'items',
    _open() {
      return new Promise((resolve, reject) => {
        if (typeof indexedDB === 'undefined') return reject(new Error('IndexedDB yok'));
        const req = indexedDB.open(this.DB_NAME, 1);
        req.onupgradeneeded = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(this.STORE)) {
            db.createObjectStore(this.STORE, { keyPath: 'id' });
          }
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
      });
    },
    async put(item) {
      const rec = Object.assign({
        id: 'off_' + Date.now() + '_' + Math.random().toString(36).slice(2, 6),
        kind: 'note',
        title: 'Not',
        content: '',
        updatedAt: Date.now(),
        pendingSync: false,
      }, item || {});
      try {
        const db = await this._open();
        await new Promise((res, rej) => {
          const tx = db.transaction(this.STORE, 'readwrite');
          tx.objectStore(this.STORE).put(rec);
          tx.oncomplete = () => res();
          tx.onerror = () => rej(tx.error);
        });
      } catch (e) {
        const all = this._lsList();
        const i = all.findIndex(x => x.id === rec.id);
        if (i >= 0) all[i] = rec; else all.unshift(rec);
        try { localStorage.setItem('vorion_offline_fallback_v1', JSON.stringify(all.slice(0, 60))); } catch (_) {}
      }
      return rec;
    },
    _lsList() {
      try { return JSON.parse(localStorage.getItem('vorion_offline_fallback_v1') || '[]'); } catch (e) { return []; }
    },
    async list() {
      try {
        const db = await this._open();
        return await new Promise((res, rej) => {
          const tx = db.transaction(this.STORE, 'readonly');
          const req = tx.objectStore(this.STORE).getAll();
          req.onsuccess = () => res((req.result || []).sort((a, b) => (b.updatedAt || 0) - (a.updatedAt || 0)));
          req.onerror = () => rej(req.error);
        });
      } catch (e) {
        return this._lsList();
      }
    },
    async syncPendingToPc() {
      if (!isPcOnline()) return 0;
      const items = await this.list();
      let synced = 0;
      for (const it of items) {
        if (!it.pendingSync) continue;
        try {
          const res = await fetch(getApiUrl('/api/notes'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + getAuthToken() },
            body: JSON.stringify({ text: it.content || it.title }),
          });
          if (res.ok) {
            it.pendingSync = false;
            await this.put(it);
            synced++;
          }
        } catch (e) {}
      }
      return synced;
    },
  };

  // ── v2.5.0: Arka Plan Görev Kuyruğu & Derin Araştırma (Client/Server) ─────
  const taskQueue = {
    _tasks: {},
    _listeners: [],
    onChange(fn) { if (typeof fn === 'function') this._listeners.push(fn); },
    _emit(t) {
      const active = Object.values(this._tasks).filter(x => x.status === 'running' || x.status === 'queued');
      for (const fn of this._listeners) { try { fn(t, active); } catch (e) {} }
    },
    async submitDeepResearch(topic) {
      const clean = String(topic || '').trim();
      if (!clean) return { ok: false, error: 'Konu boş.' };
      if (isPcOnline()) {
        try {
          const r = await fetch(getApiUrl('/api/tasks/submit'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + getAuthToken() },
            body: JSON.stringify({ kind: 'deep_research', topic: clean }),
          });
          const d = await r.json();
          if (d.ok && d.task_id) {
            this._pollServerTask(d.task_id, 'Derin Araştırma: ' + clean.slice(0, 32));
            return { ok: true, task_id: d.task_id, mode: 'server' };
          }
        } catch (e) {}
      }
      // Bağımsız mod: istemci içi çok adımlı derin araştırma
      const tid = 'local_' + Date.now();
      const rec = { id: tid, kind: 'deep_research', title: 'Derin Araştırma: ' + clean.slice(0, 32), status: 'running', progress: 15, message: 'Alt sorular planlanıyor...' };
      this._tasks[tid] = rec;
      this._emit(rec);
      (async () => {
        try {
          const prevSearch = searchGrounding.isEnabled();
          searchGrounding.setEnabled(true);
          const qRes = await callDirectGemini(`"${clean}" konusunda derin araştırma için 3 alt soru üret. Sadece madde listesi yaz.`);
          rec.progress = 45; rec.message = 'Web kaynakları taranıyor...'; this._emit(rec);
          const r1 = await callDirectGemini(`"${clean}" konusunu şu alt başlıklara göre kaynakçalı, en az 1 Markdown karşılaştırma tablosu ve sonunda Kaynakça olacak şekilde Türkçe derin araştırma raporu olarak yaz:\n${qRes.reply || clean}`);
          searchGrounding.setEnabled(prevSearch);
          if (r1.ok && r1.reply) {
            rec.status = 'done'; rec.progress = 100; rec.result = { ok: true, report_markdown: r1.reply };
            await offlineCache.put({ kind: 'report', title: 'Derin Araştırma: ' + clean.slice(0, 40), content: r1.reply });
          } else {
            rec.status = 'error'; rec.error = r1.error || 'Rapor üretilemedi.';
          }
          this._emit(rec);
        } catch (e) {
          rec.status = 'error'; rec.error = String(e); this._emit(rec);
        }
      })();
      return { ok: true, task_id: tid, mode: 'local' };
    },
    _pollServerTask(taskId, title) {
      const rec = { id: taskId, kind: 'server', title, status: 'running', progress: 10, message: 'PC çalışıyor...' };
      this._tasks[taskId] = rec;
      this._emit(rec);
      const tick = async () => {
        try {
          const r = await fetch(getApiUrl('/api/task?id=' + encodeURIComponent(taskId)), {
            headers: { 'Authorization': 'Bearer ' + getAuthToken() },
          });
          const d = await r.json();
          Object.assign(rec, d);
          this._emit(rec);
          if (rec.status === 'done') {
            const md = rec.result?.report_markdown || rec.result?.result || '';
            if (md) await offlineCache.put({ kind: 'report', title: rec.title || title, content: md });
            return;
          }
          if (rec.status === 'error' || rec.status === 'not_found') return;
        } catch (e) {}
        setTimeout(tick, 1800);
      };
      setTimeout(tick, 1200);
    },
  };

  // ── v4.4: Otomatik Güncelleme Kontrolcüsü (API + Limitsiz Atom XML Yedeği + APK Varlık Koruması) ──
  const updateChecker = {
    APP_VERSION: '4.4',
    _parse(v) { return String(v || '0.0.0').replace(/^v/i, '').split('.').map(x => parseInt(x, 10) || 0); },
    _isNewer(latest, cur) {
      const a = this._parse(latest), b = this._parse(cur);
      for (let i = 0; i < Math.max(a.length, b.length); i++) {
        if ((a[i] || 0) > (b[i] || 0)) return true;
        if ((a[i] || 0) < (b[i] || 0)) return false;
      }
      return false;
    },
    async _checkViaAtom() {
      try {
        const r = await fetch('https://github.com/fgud2383/Vorion/releases.atom', { cache: 'no-store' });
        if (!r.ok) return null;
        const xmlTxt = await r.text();
        const doc = new DOMParser().parseFromString(xmlTxt, 'application/xml');
        const entries = Array.from(doc.getElementsByTagName('entry'));
        const parsed = [];
        for (const ent of entries) {
          const linkEl = ent.getElementsByTagName('link')[0];
          const href = (linkEl && linkEl.getAttribute('href')) || '';
          const m = href.match(/\/releases\/tag\/([^/?#]+)/);
          if (!m) continue;
          const tag = m[1];
          const ver = tag.replace(/^v/i, '');
          const title = (ent.getElementsByTagName('title')[0]?.textContent || ('V.O.R.I.O.N ' + tag)).trim();
          const htmlBody = ent.getElementsByTagName('content')[0]?.textContent || '';
          const notes = htmlBody.replace(/<li[^>]*>/gi, '- ').replace(/<[^>]+>/g, '').trim();
          parsed.push({ tag, ver, title, href, notes });
        }
        if (!parsed.length) return null;
        parsed.sort((a, b) => this._isNewer(a.tag, b.tag) ? -1 : (this._isNewer(b.tag, a.tag) ? 1 : 0));
        const top = parsed[0];
        const apkUrl = `https://github.com/fgud2383/Vorion/releases/download/${top.tag}/VORION-${top.ver}-Android.apk`;
        return {
          ok: true,
          update_available: this._isNewer(top.ver, this.APP_VERSION),
          latest: top.ver,
          title: top.title,
          notes: top.notes,
          apk_url: apkUrl,
          url: apkUrl,
        };
      } catch (_) {
        return null;
      }
    },
    async check(force = false) {
      const last = Number(localStorage.getItem('vorion_upd_checked_at') || 0);
      if (!force && Date.now() - last < 30 * 60 * 1000) return { ok: true, update_available: false, cached: true };
      try {
        const res = await fetch('https://api.github.com/repos/fgud2383/Vorion/releases?per_page=10', {
          headers: { 'Accept': 'application/vnd.github+json' },
          cache: 'no-store',
        });
        if (res.ok) {
          const list = await res.json();
          const cands = (Array.isArray(list) ? list : []).filter(r => r && !r.draft);
          if (cands.length) {
            cands.sort((a, b) => this._isNewer(a.tag_name, b.tag_name) ? -1 : (this._isNewer(b.tag_name, a.tag_name) ? 1 : 0));
            const data = cands[0];
            localStorage.setItem('vorion_upd_checked_at', String(Date.now()));
            const latest = String(data.tag_name || '').replace(/^v/i, '');
            const apk = (data.assets || []).find(a => String(a.name || '').toLowerCase().endsWith('.apk'));
            const apkUrl = (apk && apk.browser_download_url) || '';
            return {
              ok: true,
              update_available: Boolean(apkUrl) && this._isNewer(latest, this.APP_VERSION),
              latest,
              title: String(data.name || ('V.O.R.I.O.N v' + latest)),
              notes: String(data.body || ''),
              apk_url: apkUrl,
              url: apkUrl || data.html_url || 'https://github.com/fgud2383/Vorion/releases',
            };
          }
        }
      } catch (e) {}
      // API hız sınırı (HTTP 403) veya ağ hatası durumunda limitsiz Atom yedeği
      const atomRes = await this._checkViaAtom();
      if (atomRes) {
        localStorage.setItem('vorion_upd_checked_at', String(Date.now()));
        return atomRes;
      }
      return { ok: false, update_available: false };
    },
  };

  // ── v2.5.0: Proaktif Günlük Özet (Morning Brief) ───────────────────────────
  const morningBrief = {
    async loadIfFirstToday() {
      const today = new Date().toISOString().slice(0, 10);
      if (localStorage.getItem('vorion_brief_shown_date') === today) return null;
      localStorage.setItem('vorion_brief_shown_date', today);
      if (isPcOnline()) {
        try {
          const r = await fetch(getApiUrl('/api/morning_brief'), { headers: { 'Authorization': 'Bearer ' + getAuthToken() } });
          if (r.ok) { const d = await r.json(); if (d && d.ok) return d; }
        } catch (e) {}
      }
      const items = [];
      let exams = [];
      try { exams = JSON.parse(localStorage.getItem('vorion_exam_dates') || '[]'); } catch (e) {}
      const nowD = new Date(today);
      for (const ex of exams) {
        if (!ex?.name || !ex?.date) continue;
        const diff = Math.round((new Date(ex.date) - nowD) / 86400000);
        if (diff >= 0) items.push(`📅 ${ex.name} sınavına ${diff === 0 ? 'BUGÜN!' : diff + ' gün kaldı.'}`);
      }
      const pom = pomodoro.getState();
      if (pom?.stats?.completedSessions) {
        items.push(`🍅 Toplam ${pom.stats.completedSessions} Pomodoro (${pom.stats.totalMinutes || 0} dk) tamamlandı.`);
      }
      const off = await offlineCache.list();
      if (off.length) items.push(`📚 Çevrimdışı önbellekte ${off.length} not/özet hazır.`);
      if (!items.length) items.push('✨ Bugün için kayıtlı acil görev yok. Yeni bir konu veya hedefle başlayabilirsin.');
      return {
        ok: true,
        title: `☀️ Günlük Özet (${today})`,
        text: items.join(' '),
        items,
      };
    },
  };

  // ── v2.5.0: Mobil → PC Uzaktan İşlemler (Kapatma, Link Aç, Live Vision, RAG, QR) ─
  const pcRemote = {
    async shutdown(action, minutes = null) {
      if (!isPcOnline() && !getAuthToken()) return { ok: false, message: 'PC bağlı değil.' };
      const payload = { action };
      if (minutes !== null && minutes !== undefined && String(minutes).trim() !== '') {
        payload.minutes = Number(minutes);
      }
      try {
        const r = await pcApiFetch('/api/pc_shutdown', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        return await r.json();
      } catch (e) {
        return { ok: false, message: 'PC sunucusuna ulaşılamadı. Bilgisayarın açık ve bağlı olduğundan emin olun.' };
      }
    },
    async shutdownStatus() {
      if (!isPcOnline() && !getAuthToken()) return { ok: false, active: false };
      try {
        const r = await pcApiFetch('/api/pc_shutdown');
        return await r.json();
      } catch (e) { return { ok: false, active: false }; }
    },
    async openUrlOnPc(url) {
      if (!isPcOnline()) return { ok: false, error: 'Bilgisayar bağlı değil.' };
      const r = await pcApiFetch('/api/open_url', {
        method: 'POST',
        body: JSON.stringify({ url }),
      });
      return await r.json();
    },
    async liveVisionFrame(image_b64, question = '', opts = {}) {
      const mode = (opts && opts.mode) || 'chat';
      const history = Array.isArray(opts && opts.history) ? opts.history : [];
      if (isPcOnline()) {
        try {
          const r = await pcApiFetch('/api/live_vision', {
            method: 'POST',
            body: JSON.stringify({ image_b64, question, mime: 'image/jpeg', mode, history }),
          });
          const d = await r.json();
          if (d && d.ok) return d;
        } catch (e) {}
      }
      // Android donanım kasası üzerinden bağımsız canlı kamera vizyonu (asenkron — arayüzü dondurmaz!)
      if (global.VorionAndroid && typeof global.VorionAndroid.callStandaloneVisionAsync === 'function') {
        try {
          const raw = await global.__vorionAsyncCall(
            (reqId) => global.VorionAndroid.callStandaloneVisionAsync(
              reqId,
              question || '',
              image_b64 || '',
              'image/jpeg',
              JSON.stringify(history.slice(-6)),
              mode
            ),
            28000
          );
          const parsed = safeJsonParse(raw, {});
          if (parsed && (parsed.guidance || parsed.reply || parsed.error)) {
            return {
              ok: !!parsed.ok,
              guidance: parsed.guidance || parsed.reply || '',
              error: parsed.error || '',
              need_key: !!parsed.need_key,
            };
          }
        } catch (e) {}
      }
      if (global.VorionAndroid && typeof global.VorionAndroid.callStandaloneVision === 'function') {
        try {
          const raw = global.VorionAndroid.callStandaloneVision(
            question || '',
            image_b64 || '',
            'image/jpeg',
            JSON.stringify(history.slice(-6)),
            mode
          );
          const parsed = safeJsonParse(raw, {});
          if (parsed && (parsed.guidance || parsed.reply || parsed.error)) {
            return {
              ok: !!parsed.ok,
              guidance: parsed.guidance || parsed.reply || '',
              error: parsed.error || '',
              need_key: !!parsed.need_key,
            };
          }
        } catch (e) {}
      }
      // iOS / Tarayıcı Bağımsız mod: Gemini Vision doğrudan
      const apiKey = (
        localStorage.getItem('vorion_ios_gemini_key') ||
        localStorage.getItem('vorion_gemini_key') ||
        localStorage.getItem('vorion_offline_gemini_key') ||
        ''
      ).trim();
      if (!apiKey) return { ok: false, need_key: true, error: 'Canlı Kamera için PC bağlantısı veya ücretsiz Gemini API anahtarı gerekli (⚙ Ayarlar).' };
      try {
        const sysTxt = (mode === 'translate' || mode === 'detect')
          ? 'Sen V.O.R.I.O.N Canlı Kamera asistanısın. Kameradaki ana nesneleri 1-2 kısa, doğal Türkçe cümleyle anlat. SADECE gerçekten okunabilir yabancı bir yazı varsa çevir; yazı yoksa "çevrilecek yazı bulunmuyor" gibi gereksiz cümleler ASLA kurma.'
          : 'Sen V.O.R.I.O.N Canlı Görüntülü Sohbet asistanısın. Kullanıcıyla kamera üzerinden canlı sohbet ediyorsun. Kamerada gördüklerine göre doğal ve kısa Türkçe yanıt ver (en fazla 3-4 cümle).';
        const contents = history.slice(-6).map(h => ({
          role: h.role === 'model' ? 'model' : 'user',
          parts: [{ text: String(h.text || '') }],
        }));
        const userPrompt = (question || '').trim() || (
          (mode === 'translate' || mode === 'detect')
            ? 'Kamerada gördüğün şeyi kısaca anlat (yalnızca gerçekten yabancı yazı varsa çevir).'
            : 'Şu an kamerada ne görüyorsun? Kısaca anlat.'
        );
        contents.push({
          role: 'user',
          parts: [
            { text: userPrompt },
            { inline_data: { mime_type: 'image/jpeg', data: image_b64 } },
          ],
        });
        const resp = await fetch('https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=' + encodeURIComponent(apiKey), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            system_instruction: { parts: [{ text: sysTxt }] },
            contents,
          }),
        });
        const d = await resp.json();
        const parts = d?.candidates?.[0]?.content?.parts || [];
        const g = parts.map(p => p.text || '').join('\n').trim();
        return g ? { ok: true, guidance: g } : { ok: false, error: d?.error?.message || 'Analiz başarısız.' };
      } catch (e) { return { ok: false, error: String(e) }; }
    },
    async ragQuery(question) {
      if (!isPcOnline()) return { ok: false, error: 'Yerel Bilgi Bankası (RAG) PC bağlıyken sorgulanabilir.' };
      const r = await pcApiFetch('/api/rag_query', {
        method: 'POST',
        body: JSON.stringify({ question }),
      });
      return await r.json();
    },
    parsePairUri(raw) {
      const txt = String(raw || '').trim();
      const m = txt.match(/vorion:\/\/pair\?d=([A-Za-z0-9_-]+)/i);
      if (!m) return null;
      let b64 = m[1].replace(/-/g, '+').replace(/_/g, '/');
      while (b64.length % 4) b64 += '=';
      try {
        const obj = JSON.parse(atob(b64));
        if (obj && obj.server && obj.code) return obj;
      } catch (e) {}
      return null;
    },
  };

  global.VorionModules = {
    searchGrounding,
    advancedConfig,
    media,
    urlAnalyzer,
    expert,
    audioBriefing,
    richRenderer,
    pomodoro,
    flashcards,
    personalMemory,
    ephemeral,
    pinLock,
    callDirectGemini,
    modelRouter,
    selfVerify,
    offlineCache,
    taskQueue,
    updateChecker,
    morningBrief,
    pcRemote,
  };
})(window);
