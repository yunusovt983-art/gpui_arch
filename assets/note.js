(() => {
  const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const DATA = window.GPUI_NOTES;
  const body = document.getElementById('noteBody');
  const id = window.GPUI_NOTE_ID || new URLSearchParams(location.search).get('id');
  const n = DATA && id ? DATA[id] : null;
  if (!n) {
    document.getElementById('noteTitle').textContent = 'Заметка не найдена';
    document.getElementById('noteKicker').textContent = 'GPUI ARCH';
    body.innerHTML = '<p>Проверьте ссылку или вернитесь в <a href="atlas.html">атлас заметок</a>.</p>';
    return;
  }
  document.title = n.title + ' — Архитектура GPUI';
  document.getElementById('noteKicker').textContent = n.groupLabel + ' · ' + n.rel;
  document.getElementById('noteTitle').textContent = n.title;
  document.getElementById('noteInfo').innerHTML = [n.groupLabel, `${n.degree} связей`, n.rel].map(x => `<span>${x}</span>`).join('');

  const links = document.createElement('details');
  links.className = 'note-links';
  links.innerHTML = '<summary>Связи заметки · ' + (n.out.length + n.inn.length) + '</summary>' +
    (n.out.length ? '<p><b>Ссылается на</b>: ' + n.out.map(x => `<a href="note-${encodeURIComponent(x.id)}.html">${esc(x.title)}</a>`).join(' · ') + '</p>' : '') +
    (n.inn.length ? '<p><b>Ссылаются сюда</b>: ' + n.inn.map(x => `<a href="note-${encodeURIComponent(x.id)}.html">${esc(x.title)}</a>`).join(' · ') + '</p>' : '');
  document.getElementById('noteInfo').after(links);

  const script = src => new Promise((ok, no) => {
    const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error('script load')); document.head.appendChild(s);
  });
  let markedP = null, mermaidP = null;
  function loadMarked() { return markedP || (markedP = script('https://cdn.jsdelivr.net/npm/marked@12.0.2/marked.min.js')); }
  function loadMermaid() {
    return mermaidP || (mermaidP = script('https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js').then(() => {
      window.mermaid.initialize({
        startOnLoad: false, securityLevel: 'strict', theme: 'base',
        themeVariables: {primaryColor: '#e5f5f8', primaryTextColor: '#16313a', primaryBorderColor: '#087b96', lineColor: '#4c7481', secondaryColor: '#fcead9', tertiaryColor: '#f1f6f1', clusterBkg: '#f5fbfa', clusterBorder: '#a9c9d0', noteBkgColor: '#fff5e5', noteTextColor: '#4f3520', noteBorderColor: '#d3b587', fontFamily: 'system-ui, sans-serif', fontSize: '14px'},
        flowchart: {curve: 'basis', htmlLabels: true}
      });
    }));
  }
  (async () => {
    try {
      await loadMarked();
      body.innerHTML = window.marked.parse(n.md, {gfm: true, headerIds: false, mangle: false});
      body.querySelectorAll('a[href^="http"]').forEach(a => { a.target = '_blank'; a.rel = 'noopener noreferrer'; });
      const blocks = [...body.querySelectorAll('pre > code.language-mermaid')];
      if (blocks.length) {
        const holders = blocks.map(code => {
          const d = document.createElement('div'); d.className = 'mmd wait'; d.textContent = 'Рисую диаграмму…';
          d.dataset.src = code.textContent; code.parentElement.replaceWith(d); return d;
        });
        loadMermaid().then(async () => {
          let k = 0;
          for (const d of holders) {
            try { const {svg} = await window.mermaid.render('mmd' + (++k), d.dataset.src); d.classList.remove('wait'); d.innerHTML = svg; }
            catch (e) { d.className = 'mmd err'; d.textContent = 'Не удалось нарисовать диаграмму'; }
          }
        }).catch(() => holders.forEach(d => { d.className = 'mmd err'; d.textContent = d.dataset.src; }));
      }
      const h = new URLSearchParams(location.search).get('h');
      if (h) { const el = [...body.querySelectorAll('h2,h3')].find(x => x.textContent.toLowerCase().includes(h.toLowerCase())); if (el) el.scrollIntoView(); }
    } catch (e) {
      body.innerHTML = '<p class="note-loading">Не удалось загрузить Markdown-движок (CDN). Исходная заметка доступна в <a href="atlas.html">атласе</a>.</p>';
    }
  })();
})();
