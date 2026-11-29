// ✍️ Authoring system (2.41): the hub for admins – 📊 overview with visitors of the portal page (per day, opened articles,
// time on the page, countries on a small world map, regions, top articles) and ⬇️ the download database (link or file).
(function () {
    'use strict';
    const T = s => (window.N8Kit && N8Kit.i18n ? N8Kit.i18n.t(s) : s);
    const h = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const loc = () => (window.N8Kit && N8Kit.locale ? N8Kit.locale() : 'de-DE');
    const num = n => Number(n || 0).toLocaleString(loc());
    const dur = s => { s = Math.round(s || 0); return s >= 3600 ? `${Math.floor(s / 3600)} h ${String(Math.floor(s % 3600 / 60)).padStart(2, '0')} min` : s >= 60 ? `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, '0')} s` : `${s} s`; };
    const mb = n => n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
    let WORLD = null, DAYS = 30;
    const countryName = cc => { if (cc === 'LAN') return T('Local network'); if (!cc) return T('unknown');
        try { return new Intl.DisplayNames([loc()], { type: 'region' }).of(cc) || cc; } catch (e) { return cc; } };
    const flag = cc => /^[A-Z]{2}$/.test(cc || '') ? String.fromCodePoint(...[...cc].map(c => 0x1F1A5 + c.charCodeAt(0))) : (cc === 'LAN' ? '🏠' : '🌐');

    // ------------------------------------------------------------ 📊 overview
    window.loadAuthorHub = async function () {
        const el = $('admin-author');
        if (!el.innerHTML) el.innerHTML = '<div class="tile dim">…</div>';
        let d;
        try { [d, WORLD] = await Promise.all([api('GET', `/api/admin/author/stats?days=${DAYS}`), WORLD || fetch('/static/worldmap.json').then(r => r.json())]); }
        catch (e) { el.innerHTML = `<div class="tile notice-box">⚠️ ${h(e.message)}</div>`; return; }
        const t = d.total, s = d.series;
        const kpi = (ic, label, v, sub) => `<div class="au-kpi"><div class="dim">${ic} ${h(T(label))}</div><b>${v}</b>${sub ? `<div class="dim">${sub}</div>` : ''}</div>`;
        el.innerHTML = `<div class="tile au-head"><div><h3>✍️ ${h(T('Authoring system'))}</h3><div class="subt">${h(T('Everything for the portal page in one place – news, gallery, downloads, portal page, widgets and Claude.'))}</div></div>
            <div class="au-quick"><button class="btn primary" data-go="news:new">＋ ${h(T('New news'))}</button><button class="btn" data-go="gallery">🗂️ ${h(T('Gallery'))}</button>
                <button class="btn" data-go="downloads">⬇️ ${h(T('Downloads'))}</button><button class="btn" data-go="mcp">🤖 Claude</button><a class="btn" href="${h((S.info && S.info.portal && S.info.portal.url) || '/portal')}" target="_blank" rel="noopener">🌐 ${h(T('Open portal page'))}</a></div>
            <div class="au-facts"><span>📝 ${num(d.news.published)} ${h(T('published'))} · ${num(d.news.drafts)} ${h(T('drafts'))}</span><span>🗂️ ${num(d.gallery.image + d.gallery.icon + d.gallery.logo)} ${h(T('in the gallery'))}</span>
                <span>⬇️ ${num(d.downloads.count)} ${h(T('downloads'))} · ${num(d.downloads.hits)} ${h(T('clicks'))}</span><span>🤖 ${d.mcp.enabled ? `${num(d.mcp.tokens)} ${h(T('tokens'))}` : h(T('off'))}</span></div></div>
        <div class="tile"><div class="tile-head"><h3>📈 ${h(T('Visitors of the portal page'))}</h3><span class="grow"></span>
            <div class="au-range">${[7, 30, 90, 365].map(n => `<button class="gal-f ${n === DAYS ? 'active' : ''}" data-days="${n}">${n === 365 ? h(T('1 year')) : n + ' ' + h(T('days'))}</button>`).join('')}</div></div>
            ${d.enabled ? '' : `<div class="notice-box warn">⚠️ ${h(T('Counting is switched off (Portal page → Count visitors of the portal page).'))}</div>`}
            <div class="au-kpis">
                ${kpi('👤', 'Visitors today', num(d.today.visitors), `${num(d.today.readers)} ${h(T('opened an article'))}`)}
                ${kpi('👥', 'Visitors', num(t.visitors), `${h(T('in'))} ${DAYS} ${h(T('days'))} · Ø ${num(Math.round(t.visitors / DAYS))}/${h(T('day'))}`)}
                ${kpi('📰', 'Opened an article', `${num(t.readers)} <small>(${t.read_rate} %)</small>`, `${num(t.reads)} ${h(T('articles read'))}`)}
                ${kpi('⏱️', 'Average time on the page', h(dur(t.avg_dur)), `${num(t.views)} ${h(T('page views'))}`)}</div>
            <div class="au-chart">${chart(s)}</div>
            <div class="au-legend"><span class="v">■ ${h(T('Visitors'))}</span><span class="r">■ ${h(T('opened an article'))}</span><span class="d">— ${h(T('Ø time on the page'))}</span></div></div>
        <div class="tiles au-two">
            <div class="tile"><div class="tile-head"><h3>🌍 ${h(T('Where the visitors come from'))}</h3></div>
                <div class="au-map" id="auMap">${map(d.countries)}</div><div class="au-tip" id="auTip" hidden></div>
                ${d.regions.length ? `<h4>📍 ${h(T('Regions'))}</h4><div class="au-list au-grid2">${d.regions.slice(0, 10).map(r => bar(`${flag(r.country)} ${h(r.region)}`, r.visitors, d.regions[0].visitors)).join('')}</div>` : ''}
                <div class="dim au-geo">${d.geoip.file ? `${h(T('GeoIP'))}: ${h(d.geoip.file)} · ${new Date(d.geoip.date * 1000).toLocaleDateString(loc())} · <a href="https://db-ip.com" target="_blank" rel="noopener">IP geolocation by DB-IP</a>`
                    : d.geoip.level === 'off' ? h(T('Countries are switched off.')) : `⚠️ ${h(T('No GeoIP database yet – it is loaded once a month.'))}`}
                    ${d.geoip.level !== 'off' ? ` <button class="btn small" id="auGeo">🔄 ${h(T('Load now'))}</button>` : ''}${d.geoip.error ? `<div class="err">${h(d.geoip.error)}</div>` : ''}</div></div>
            <div class="tile"><h3>🏳️ ${h(T('Countries'))}</h3>${d.countries.length ? `<div class="au-list au-cols">
                <div class="au-row au-th dim"><span class="l">${h(T('Country'))}</span><span></span><span class="n">${h(T('Visitors'))}</span><span class="n">${h(T('Readers'))}</span></div>
                ${d.countries.slice(0, 15).map(c => bar(`${flag(c.country)} ${h(countryName(c.country))}`, c.visitors, d.countries[0].visitors, num(c.readers))).join('')}</div>` : `<div class="dim">${h(T('No visitors yet.'))}</div>`}</div></div>
        <div class="tiles au-two">
            <div class="tile"><h3>🏆 ${h(T('Most read articles'))}</h3>${d.top.length ? `<table class="tbl au-top"><thead><tr><th>${h(T('Article'))}</th><th>${h(T('Readers'))}</th><th>${h(T('Views'))}</th><th>Ø ${h(T('time'))}</th></tr></thead><tbody>
                ${d.top.map(a => `<tr><td translate="no">${h(a.icon || '📰')} ${a.title ? h(a.title) : '#' + a.news_id}</td><td>${num(a.readers)}</td><td>${num(a.views)}</td><td>${h(dur(a.avg_dur))}</td></tr>`).join('')}</tbody></table>` : `<div class="dim">${h(T('No article opened yet.'))}</div>`}</div>
            <div class="tile"><h3>🕒 ${h(T('Time of day'))}</h3><div class="au-hours">${d.hours.map((v, i) => `<i style="height:${Math.max(2, v / Math.max(1, ...d.hours) * 100)}%" title="${i}:00 · ${v}"></i>`).join('')}</div>
                <div class="au-hours-x dim"><span>0</span><span>6</span><span>12</span><span>18</span><span>23</span></div>
                ${d.referrers.length ? `<h4>🔗 ${h(T('Came from'))}</h4><div class="au-list">${d.referrers.map(r => bar(h(r.ref), r.visitors, d.referrers[0].visitors)).join('')}</div>` : ''}
                <div class="dim au-privacy">🛡️ ${h(T('Without cookies and without storing IP addresses: a visitor is a number that changes every day; country and region come from a local database.'))}</div></div></div>`;
        el.querySelectorAll('[data-days]').forEach(b => b.onclick = () => { DAYS = +b.dataset.days; loadAuthorHub(); });
        el.querySelectorAll('[data-go]').forEach(b => b.onclick = () => { const [p, x] = b.dataset.go.split(':'); showAdmin(p); if (x === 'new' && window.newsEditor) setTimeout(() => newsEditor(), 300); });
        if ($('auGeo')) $('auGeo').onclick = async e => { e.target.disabled = true; try { await api('POST', '/api/admin/author/geoip', {}); toast('🌍 ' + T('GeoIP database loaded')); loadAuthorHub(); } catch (x) { toast(x.message, true); e.target.disabled = false; } };
        const mapEl = $('auMap'), tip = $('auTip'), by = Object.fromEntries(d.countries.map(c => [c.country, c]));
        mapEl.onmousemove = e => {
            const p = e.target.closest('path[data-cc]'); if (!p) { tip.hidden = true; return; }
            const c = by[p.dataset.cc], r = mapEl.getBoundingClientRect();
            tip.hidden = false; tip.style.left = (e.clientX - r.left + 14) + 'px'; tip.style.top = (e.clientY - r.top + 10) + 'px';
            tip.innerHTML = `${flag(p.dataset.cc)} <b>${h(countryName(p.dataset.cc))}</b><br>${c ? `${num(c.visitors)} ${h(T('Visitors'))} · ${num(c.readers)} ${h(T('Readers'))}` : h(T('no visitors'))}`;
        };
        mapEl.onmouseleave = () => { tip.hidden = true; };
    };

    function chart(s) {
        const W = 900, H = 220, P = 30, n = s.length, maxV = Math.max(1, ...s.map(x => x.visitors)), maxD = Math.max(1, ...s.map(x => x.avg_dur));
        const bw = (W - P * 2) / n, x = i => P + i * bw;
        const grid = [0, .5, 1].map(f => `<line x1="${P}" x2="${W - P}" y1="${H - 24 - f * (H - 44)}" y2="${H - 24 - f * (H - 44)}" class="g"/><text x="${P - 6}" y="${H - 20 - f * (H - 44)}" class="ax" text-anchor="end">${Math.round(f * maxV)}</text>`).join('');
        const bars = s.map((d, i) => { const hv = d.visitors / maxV * (H - 44), hr = d.readers / maxV * (H - 44), w = Math.max(2, bw * .72);
            return `<g><title>${new Date(d.day + 'T12:00').toLocaleDateString(loc())}: ${d.visitors} ${T('Visitors')}, ${d.readers} ${T('opened an article')}, Ø ${dur(d.avg_dur)}</title>
                <rect class="v" x="${x(i) + (bw - w) / 2}" y="${H - 24 - hv}" width="${w}" height="${hv}" rx="2"/><rect class="r" x="${x(i) + (bw - w) / 2}" y="${H - 24 - hr}" width="${w}" height="${hr}" rx="2"/></g>`; }).join('');
        const line = s.map((d, i) => `${i ? 'L' : 'M'}${(x(i) + bw / 2).toFixed(1)},${(H - 24 - d.avg_dur / maxD * (H - 44)).toFixed(1)}`).join('');
        const step = Math.ceil(n / 10);
        const labels = s.map((d, i) => i % step === 0 || i === n - 1 ? `<text x="${x(i) + bw / 2}" y="${H - 6}" class="ax" text-anchor="middle">${new Date(d.day + 'T12:00').toLocaleDateString(loc(), { day: 'numeric', month: 'numeric' })}</text>` : '').join('');
        return `<svg viewBox="0 0 ${W} ${H}" class="au-svg" preserveAspectRatio="none">${grid}${bars}<path d="${line}" class="d"/>${labels}
            <text x="${W - P}" y="12" class="ax" text-anchor="end" fill="#ffd60a">Ø ${dur(maxD)}</text></svg>`;
    }
    function map(countries) {
        if (!WORLD) return '';
        const max = Math.max(1, ...countries.filter(c => c.country !== 'LAN').map(c => c.visitors)), by = Object.fromEntries(countries.map(c => [c.country, c.visitors]));
        const paths = Object.entries(WORLD.countries).map(([cc, dd]) => {
            const v = by[cc] || 0, a = v ? 0.4 + 0.6 * Math.sqrt(v / max) : 0;
            return `<path d="${dd}" data-cc="${cc}" class="${v ? 'on' : ''}" style="${v ? `fill-opacity:${a.toFixed(2)}` : ''}"/>`;
        }).join('');
        return `<svg viewBox="0 0 ${WORLD.w} ${WORLD.h}" class="au-world">${paths}</svg>`;
    }
    const bar = (label, v, max, extra) => `<div class="au-row"><span class="l">${label}</span><span class="b"><i style="width:${Math.max(3, v / Math.max(1, max) * 100)}%"></i></span><span class="n">${num(v)}</span>${extra !== undefined ? `<span class="n dim">${extra}</span>` : ''}</div>`;

    // ------------------------------------------------------------ ⬇️ downloads
    let DL = { items: [], q: '' };
    window.loadDownloadsAdmin = async function () {
        const el = $('admin-downloads');
        try { DL = { ...DL, ...(await api('GET', `/api/admin/downloads?q=${encodeURIComponent(DL.q)}`)) }; } catch (e) { el.innerHTML = `<div class="tile notice-box">⚠️ ${h(e.message)}</div>`; return; }
        const cat = Object.fromEntries(DL.categories);
        el.innerHTML = `<div class="tile"><div class="tile-head"><h3>⬇️ ${h(T('Downloads'))}</h3><span class="dim">${h(T('Programs, images and manuals for the portal page – as link (default) or as file. Claude can fill the list too (MCP).'))}</span></div>
            <div class="gal-bar"><input type="search" id="dlQ" placeholder="🔎 ${h(T('Search'))}" value="${h(DL.q)}"><button class="btn primary" id="dlNew">＋ ${h(T('New download'))}</button></div>
            ${DL.items.length ? `<div class="table-wrap"><table class="tbl dl-tbl"><thead><tr><th></th><th>${h(T('Title'))}</th><th>${h(T('Kind'))}</th><th>${h(T('Category'))}</th><th>${h(T('Clicks'))}</th><th>${h(T('Status'))}</th><th></th></tr></thead><tbody>
            ${DL.items.map(d => `<tr data-id="${d.id}"><td>${d.logo ? `<img src="${h(d.logo)}" class="dl-logo" alt="">` : '📦'}</td>
                <td><b translate="no">${h(d.title)}</b>${d.version ? ` <span class="badge" translate="no">${h(d.version)}</span>` : ''}<div class="dim dl-desc" translate="no">${h(d.description).slice(0, 140)}</div></td>
                <td>${d.kind === 'link' ? `🔗 ${h(T('Link'))}<div class="dim dl-url" translate="no">${h(d.url)}</div>` : `📄 ${h(T('File'))}<div class="dim" translate="no">${h(d.filename || T('no file yet'))}${d.size ? ' · ' + mb(d.size) : ''}</div>${d.sha256 ? `<div class="dim dl-sha" translate="no" title="SHA-256">${h(d.sha256.slice(0, 16))}…</div>` : ''}`}</td>
                <td>${h(T(cat[d.category] || d.category))}</td><td>${num(d.hits)}</td>
                <td>${d.published ? `<span class="badge ok">${h(T('published'))}</span>` : `<span class="badge">${h(T('draft'))}</span>`}</td>
                <td class="nowrap"><a class="btn small" href="${h(d.href)}" target="_blank" title="${h(T('Test'))}">↗</a><button class="btn small" data-e="${d.id}">✏️</button><button class="btn small danger" data-x="${d.id}">🗑</button></td></tr>`).join('')}</tbody></table></div>`
            : `<div class="gal-empty dim">${h(T('No downloads yet.'))}</div>`}</div>`;
        let t; $('dlQ').oninput = e => { clearTimeout(t); t = setTimeout(() => { DL.q = e.target.value.trim(); loadDownloadsAdmin(); }, 300); };
        $('dlNew').onclick = () => dlEdit({});
        el.querySelectorAll('[data-e]').forEach(b => b.onclick = () => dlEdit(DL.items.find(x => x.id === +b.dataset.e)));
        el.querySelectorAll('[data-x]').forEach(b => b.onclick = async () => {
            const d = DL.items.find(x => x.id === +b.dataset.x);
            if (!confirm(T('Delete this download?') + '\n' + d.title)) return;
            await api('DELETE', '/api/admin/downloads/' + d.id); loadDownloadsAdmin();
        });
    };
    function dlEdit(d) {
        const kind = d.kind || 'link';
        modal(`<h3>${d.id ? '✏️ ' + h(T('Edit download')) : '＋ ' + h(T('New download'))}</h3><form class="news-form dl-form" onsubmit="event.preventDefault()">
            <div class="row"><label for="dfT">${h(T('Title'))}</label><input type="text" id="dfT" maxlength="140" value="${h(d.title || '')}" translate="no"></div>
            <div class="news-row3"><div class="row"><label for="dfV">${h(T('Version'))}</label><input type="text" id="dfV" maxlength="40" value="${h(d.version || '')}" translate="no"></div>
                <div class="row"><label for="dfC">${h(T('Category'))}</label><select id="dfC">${DL.categories.map(([k, l]) => `<option value="${k}" ${k === (d.category || 'software') ? 'selected' : ''}>${h(T(l))}</option>`).join('')}</select></div>
                <div class="row"><label for="dfS">${h(T('System (logo)'))}</label><select id="dfS"><option value="">–</option>${DL.systems.map(x => `<option value="${x}" ${x === d.system ? 'selected' : ''}>${x}</option>`).join('')}</select></div></div>
            <div class="row"><label for="dfD">${h(T('Description'))}</label><textarea id="dfD" rows="3" maxlength="4000" translate="no">${h(d.description || '')}</textarea></div>
            <div class="row"><label>${h(T('Kind'))}</label><div class="gal-filters dl-kind"><button type="button" class="gal-f ${kind === 'link' ? 'active' : ''}" data-k="link">🔗 ${h(T('Link'))} <span class="dim">(${h(T('default'))})</span></button><button type="button" class="gal-f ${kind === 'file' ? 'active' : ''}" data-k="file">📄 ${h(T('File'))}</button></div></div>
            <div class="row" id="dfLinkRow"><label for="dfU">${h(T('Address'))}</label><input type="url" id="dfU" value="${h(d.url || '')}" placeholder="https://github.com/…/releases/download/…" translate="no"></div>
            <div class="row" id="dfFileRow"><label>${h(T('File'))}</label><div class="dl-file"><label class="btn">📤 ${h(T('Choose file'))}<input type="file" id="dfF" hidden></label> <span class="dim" id="dfFN" translate="no">${h(d.filename ? d.filename + ' · ' + mb(d.size) : T('at most 50 MB – larger files as a link'))}</span></div></div>
            <label class="switch-row"><label class="switch"><input type="checkbox" id="dfP" ${d.published ? 'checked' : ''}><span></span></label> 🚀 ${h(T('Published'))}</label>
            <div class="actions"><button type="button" class="btn" onclick="closeModal()">${h(T('Cancel'))}</button><button type="button" class="btn primary" id="dfSave">💾 ${h(T('Save'))}</button></div></form>`, false, true);
        let k = kind, file = null;
        const paint = () => { $('dfLinkRow').hidden = k !== 'link'; $('dfFileRow').hidden = k !== 'file'; document.querySelectorAll('.dl-kind [data-k]').forEach(b => b.classList.toggle('active', b.dataset.k === k)); };
        document.querySelectorAll('.dl-kind [data-k]').forEach(b => b.onclick = () => { k = b.dataset.k; paint(); });
        $('dfF').onchange = e => { file = e.target.files[0]; if (file) { $('dfFN').textContent = `${file.name} · ${mb(file.size)}`; if (!$('dfT').value) $('dfT').value = file.name; } };
        paint();
        $('dfSave').onclick = async e => {
            e.target.disabled = true;
            try {
                if (k === 'file' && file && file.size > DL.max_file) throw new Error(T('At most 50 MB per file – larger files as a link (e.g. GitHub release).'));
                let r = await api('POST', '/api/admin/downloads', { id: d.id || null, title: $('dfT').value, version: $('dfV').value, category: $('dfC').value, system: $('dfS').value,
                    description: $('dfD').value, kind: k, url: $('dfU').value, published: $('dfP').checked });
                if (k === 'file' && file) {
                    const res = await fetch(`/api/admin/downloads/${r.item.id}/file`, { method: 'POST', body: file, credentials: 'same-origin',
                        headers: { 'X-N8': '1', 'Content-Type': file.type || 'application/octet-stream', 'X-Filename': encodeURIComponent(file.name) } });
                    const j = await res.json(); if (!res.ok) throw new Error(j.error || res.status);
                    if ($('dfP').checked) r = await api('POST', '/api/admin/downloads', { id: r.item.id, published: true, title: $('dfT').value, kind: 'file', category: $('dfC').value });
                }
                closeModal(); toast('💾 ' + T('Saved')); loadDownloadsAdmin();
            } catch (x) { toast(x.message, true); e.target.disabled = false; }
        };
        $('dfT').focus();
    }
})();
