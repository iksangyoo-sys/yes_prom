// 통합 검색: 기업용·공공용 프롬프트를 한 번에 찾는다. 색인은 search-index.js(tools/build_search.py).
(function () {
  const IDX = window.SEARCH_INDEX || [];
  const NAMES = { corp: '기업용', public: '공공용' };
  const ORDER = ['corp', 'public'];
  const KEY = 'yes_prom_search_q';
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const low = IDX.map(e => ({ e, t: e.t.toLowerCase(), c: e.c.toLowerCase(), x: e.x.toLowerCase() }));

  const css = document.createElement('style');
  css.textContent = `
  .sres-sec { padding: 12px 18px 6px; font-size: 12px; font-weight: 800; letter-spacing: 1px; color: var(--accent, #1ea7e1); border-top: 1px solid rgba(255,255,255,.08); }
  .sres-sec:first-child { border-top: 0; }
  .sres-sec.cur::after { content: ' · 지금 보는 곳'; color: var(--muted, #9aa8b6); font-weight: 600; letter-spacing: 0; }
  .sres { list-style: none; margin: 0; padding: 0 0 6px; }
  .sres a { display: block; padding: 7px 16px 7px 22px; color: #d3dce6; text-decoration: none; font-size: 14px; line-height: 1.45; }
  .sres a:hover { background: rgba(255,255,255,.06); }
  .sres a.active { background: #3a3f44; color: #fff; font-weight: 700; }
  .sres a small { display: block; color: var(--muted, #9aa8b6); font-size: 12px; }
  .sres-none { padding: 12px 18px; color: var(--muted, #9aa8b6); font-size: 14px; }`;
  document.head.appendChild(css);

  function search(q) {
    const toks = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!toks.length) return [];
    return low.filter(r => toks.every(k => r.x.includes(k) || r.t.includes(k) || r.c.includes(k)))
      .map(r => ({ e: r.e, s: toks.reduce((n, k) => n + (r.t.includes(k) ? 3 : 0) + (r.c.includes(k) ? 1 : 0), 0) }))
      .sort((a, b) => b.s - a.s).map(r => r.e);
  }

  // base: 현재 페이지에서 사이트 루트까지의 상대 경로('../'), here: 현재 갈래, cur: 현재 항목 URL(루트 기준)
  function render(box, q, opt) {
    const res = search(q);
    if (!res.length) { box.innerHTML = '<p class="sres-none">기업용·공공용 모두에서 검색 결과가 없습니다.</p>'; return; }
    box.innerHTML = ORDER.map(b => {
      const list = res.filter(e => e.b === b);
      if (!list.length) return '';
      return `<div class="sres-sec${b === opt.here ? ' cur' : ''}">${NAMES[b]} ${list.length}</div><ul class="sres">${list.map(e =>
        `<li><a href="${opt.base}${e.u}" class="${e.u === opt.cur ? 'active' : ''}">${esc(e.t)}<small>${esc(e.c)}</small></a></li>`).join('')}</ul>`;
    }).join('');
  }

  window.YP_SEARCH = {
    render,
    save(q) { try { q ? sessionStorage.setItem(KEY, q) : sessionStorage.removeItem(KEY); } catch (e) {} },
    load() { try { return sessionStorage.getItem(KEY) || ''; } catch (e) { return ''; } },
  };
})();
