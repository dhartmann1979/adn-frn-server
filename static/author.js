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
    let WORLD = null, DAYS = 30, HOST = '';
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
            ${d.enabled ? '' : `<div class="notice-box warn">⚠️ ${h(T('Counting is switched off (Portal page → Count visitors (all domains)).'))}</div>`}
            <div class="au-kpis">
                ${kpi('👤', 'Visitors today', num(d.today.visitors), `${num(d.today.readers)} ${h(T('opened an article'))}`)}
                ${kpi('👥', 'Visitors', num(t.visitors), `${h(T('in'))} ${DAYS} ${h(T('days'))} · Ø ${num(Math.round(t.visitors / DAYS))}/${h(T('day'))}`)}
                ${kpi('📰', 'Opened an article', `${num(t.readers)} <small>(${t.read_rate} %)</small>`, `${num(t.reads)} ${h(T('articles read'))}`)}
                ${kpi('⏱️', 'Average time on the page', h(dur(t.avg_dur)), `${num(t.views)} ${h(T('page views'))}`)}</div>
            <div class="au-chart">${chart(s)}</div>
            <div class="au-legend"><span class="v">■ ${h(T('Visitors'))}</span><span class="r">■ ${h(T('opened an article'))}</span><span class="d">— ${h(T('Ø time on the page'))}</span></div></div>
        ${sitesTile(d.sites)}
        <div class="tiles au-two">
            <div class="tile"><div class="tile-head"><h3>🌍 ${h(T('Where the visitors come from'))}</h3><span class="grow"></span>
                <select id="auHost" class="au-host" aria-label="${h(T('Domain'))}"><option value="">${h(T('All domains'))}</option>${(d.sites.hosts || []).map((x, i) => `<option value="${i}" ${String(i) === HOST ? 'selected' : ''} translate="no">${h(x.host)}${x.server !== 'here' ? ' · ' + h(serverName(x.server)) : ''}</option>`).join('')}</select></div>
                <div class="au-map" id="auMap"></div><div class="au-tip" id="auTip" hidden></div>
                ${d.sites.regions.length ? `<h4>📍 ${h(T('Regions'))}</h4><div class="au-list au-grid2">${d.sites.regions.slice(0, 10).map(r => bar(`${flag(r.country)} ${h(r.region)}`, r.visitors, d.sites.regions[0].visitors)).join('')}</div>` : ''}
                <div class="dim au-geo">${d.geoip.file ? `${h(T('GeoIP'))}: ${h(d.geoip.file)} · ${new Date(d.geoip.date * 1000).toLocaleDateString(loc())} · <a href="https://db-ip.com" target="_blank" rel="noopener">IP geolocation by DB-IP</a>`
                    : d.geoip.level === 'off' ? h(T('Countries are switched off.')) : `⚠️ ${h(T('No GeoIP database yet – it is loaded once a month.'))}`}
                    ${d.geoip.level !== 'off' ? ` <button class="btn small" id="auGeo">🔄 ${h(T('Load now'))}</button>` : ''}${d.geoip.error ? `<div class="err">${h(d.geoip.error)}</div>` : ''}</div></div>
            <div class="tile"><h3>🏳️ ${h(T('Countries'))}</h3><div id="auCountries"></div></div></div>
        <div class="tiles au-two">
            <div class="tile"><h3>🏆 ${h(T('Most read articles'))}</h3>${d.top.length ? `<table class="tbl au-top"><thead><tr><th>${h(T('Article'))}</th><th>${h(T('Readers'))}</th><th>${h(T('Views'))}</th><th>Ø ${h(T('time'))}</th></tr></thead><tbody>
                ${d.top.map(a => `<tr><td translate="no">${h(a.icon || '📰')} ${a.title ? h(a.title) : '#' + a.news_id}</td><td>${num(a.readers)}</td><td>${num(a.views)}</td><td>${h(dur(a.avg_dur))}</td></tr>`).join('')}</tbody></table>` : `<div class="dim">${h(T('No article opened yet.'))}</div>`}</div>
            <div class="tile"><h3>🕒 ${h(T('Time of day'))}</h3><div class="au-hours">${d.hours.map((v, i) => `<i style="height:${Math.max(2, v / Math.max(1, ...d.hours) * 100)}%" title="${i}:00 · ${v}"></i>`).join('')}</div>
                <div class="au-hours-x dim"><span>0</span><span>6</span><span>12</span><span>18</span><span>23</span></div>
                ${d.referrers.length ? `<h4>🔗 ${h(T('Came from'))}</h4><div class="au-list">${d.referrers.map(r => bar(h(r.ref), r.visitors, d.referrers[0].visitors)).join('')}</div>` : ''}
                <div class="dim au-privacy">🛡️ ${h(T('Without cookies and without storing IP addresses: a visitor is a number that changes every day; country and region come from a local database.'))}</div></div></div>`;
        el.querySelectorAll('[data-days]').forEach(b => b.onclick = () => { DAYS = +b.dataset.days; HOST = ''; loadAuthorHub(); });
        el.querySelectorAll('[data-go]').forEach(b => b.onclick = () => { const [p, x] = b.dataset.go.split(':'); showAdmin(p); if (x === 'new' && window.newsEditor) setTimeout(() => newsEditor(), 300); });
        if ($('auGeo')) $('auGeo').onclick = async e => { e.target.disabled = true; try { await api('POST', '/api/admin/author/geoip', {}); toast('🌍 ' + T('GeoIP database loaded')); loadAuthorHub(); } catch (x) { toast(x.message, true); e.target.disabled = false; } };
        const mapEl = $('auMap'), tip = $('auTip');
        let by = {};
        const geo = () => {   // 🌐 2.45: all domains together or one domain (select above the map)
            const one = HOST !== '' && d.sites.hosts[+HOST], list = one ? one.countries : d.sites.countries;
            by = Object.fromEntries(list.map(c => [c.country, c]));
            mapEl.innerHTML = map(list);
            $('auCountries').innerHTML = list.length ? `<div class="au-list">
                <div class="au-row au-th dim"><span class="l">${h(T('Country'))}</span><span></span><span class="n">${h(T('Visitors'))}</span></div>
                ${list.slice(0, 15).map(c => bar(`${flag(c.country)} ${h(countryName(c.country))}`, c.visitors, list[0].visitors)).join('')}</div>`
                : `<div class="dim">${h(T('No visitors yet.'))}</div>`;
        };
        geo();
        $('auHost').onchange = e => { HOST = e.target.value; geo(); };
        el.querySelectorAll('[data-host]').forEach(b => b.onclick = () => { HOST = b.dataset.host; $('auHost').value = HOST; geo(); $('auMap').scrollIntoView({ behavior: 'smooth', block: 'center' }); });
        mapEl.onmousemove = e => {
            const p = e.target.closest('path[data-cc]'); if (!p) { tip.hidden = true; return; }
            const c = by[p.dataset.cc], r = mapEl.getBoundingClientRect();
            tip.hidden = false; tip.style.left = (e.clientX - r.left + 14) + 'px'; tip.style.top = (e.clientY - r.top + 10) + 'px';
            tip.innerHTML = `${flag(p.dataset.cc)} <b>${h(countryName(p.dataset.cc))}</b><br>${c ? `${num(c.visitors)} ${h(T('Visitors'))}` : h(T('no visitors'))}`;
        };
        mapEl.onmouseleave = () => { tip.hidden = true; };
    };

    // ------------------------------------------------------------ 🌐 every domain and subdomain (2.45)
    const AREA = { portal: ['📰', 'Portal page (news)'], article: ['📄', 'Articles'], downloads: ['⬇️', 'Downloads'], software: ['📦', 'N8-Software'], live: ['🎙️', 'Live dashboard'],
        stats: ['📊', 'Statistics'], stations: ['📻', 'Stations'], chat: ['💬', 'Chat'], mail: ['✉️', 'Webmail'], author: ['✍️', 'Authoring system'],
        admin: ['⚙️', 'Admin area'], account: ['👤', 'Account'], other: ['📁', 'Other pages'] };
    const areaName = a => { const x = AREA[a] || ['📁', a]; return `${x[0]} ${h(T(x[1]))}`; };
    const serverName = r => r === 'backup' ? T('Backup server') : r === 'master' ? T('Master server') : T('this server');
    const hostName = x => x.host === '*' ? h(T('other names')) : x.host === 'IP' ? h(T('IP address')) : `<span translate="no">${h(x.host)}</span>`;
    function sitesTile(st) {
        const t = st.total, hosts = st.hosts || [];
        const kpi = (ic, label, v, sub) => `<div class="au-kpi"><div class="dim">${ic} ${h(T(label))}</div><b>${v}</b>${sub ? `<div class="dim">${sub}</div>` : ''}</div>`;
        const peer = st.peer ? (st.peer.ok ? `<div class="dim au-peer">🔗 ${h(T('Including the domains of the partner server'))} (${h(serverName(st.peer.role))}) – ${h(T('its visitors are added, they cannot be matched with ours.'))}</div>`
            : `<div class="notice-box warn">⚠️ ${h(serverName(st.peer.role))}: ${h(st.peer.error || '')}</div>`) : '';
        const matrix = x => {
            const cs = x.countries.slice(0, 6).map(c => c.country), cell = {};
            x.matrix.forEach(m => { cell[m.area + '|' + (cs.includes(m.country) ? m.country : '*')] = (cell[m.area + '|' + (cs.includes(m.country) ? m.country : '*')] || 0) + m.visitors; });
            const rest = x.countries.length > cs.length;
            return `<div class="table-wrap"><table class="tbl au-matrix"><thead><tr><th>${h(T('Area'))}</th>${cs.map(c => `<th title="${h(countryName(c))}">${flag(c)} ${h(c || '?')}</th>`).join('')}${rest ? `<th>${h(T('other'))}</th>` : ''}<th>${h(T('Visitors'))}</th><th>${h(T('Views'))}</th><th>Ø ${h(T('time'))}</th></tr></thead><tbody>
                ${x.areas.map(a => `<tr><td>${areaName(a.area)}</td>${cs.map(c => `<td>${cell[a.area + '|' + c] ? num(cell[a.area + '|' + c]) : '<span class="dim">–</span>'}</td>`).join('')}${rest ? `<td>${cell[a.area + '|*'] ? num(cell[a.area + '|*']) : '<span class="dim">–</span>'}</td>` : ''}<td><b>${num(a.visitors)}</b></td><td>${num(a.views)}</td><td>${h(dur(a.avg_dur))}</td></tr>`).join('')}</tbody></table></div>`;
        };
        return `<div class="tile au-sites"><div class="tile-head"><h3>🌐 ${h(T('All domains & subdomains'))}</h3><span class="grow"></span><span class="dim">${h(T('Every page this server delivers is counted – also without JavaScript.'))}</span></div>
            ${peer}
            <div class="au-kpis">
                ${kpi('👥', 'Visitors in total', num(t.visitors), `${h(T('in'))} ${DAYS} ${h(T('days'))} · ${h(T('all domains'))}`)}
                ${kpi('🌐', 'Domains', num(t.hosts), hosts.slice(0, 3).map(x => hostName(x)).join(' · '))}
                ${kpi('👁️', 'Page views', num(t.views), `Ø ${num(t.visitors ? Math.round(t.views / t.visitors * 10) / 10 : 0)} ${h(T('per visitor'))}`)}
                ${kpi('⏱️', 'Average time', h(dur(t.avg_dur)), h(T('per visitor and day')))}</div>
            ${hosts.length ? `<div class="table-wrap"><table class="tbl au-hosts"><thead><tr><th>${h(T('Domain'))}</th><th>${h(T('Visitors'))}</th><th>${h(T('Views'))}</th><th>Ø ${h(T('time'))}</th><th>${h(T('Countries'))}</th><th>${h(T('Areas'))}</th></tr></thead><tbody>
                ${hosts.map((x, i) => `<tr><td><button class="linkish" data-host="${i}" title="${h(T('Show on the map'))}">${hostName(x)}</button>${x.server !== 'here' ? ` <span class="badge">${h(serverName(x.server))}</span>` : ''}</td>
                    <td><b>${num(x.visitors)}</b></td><td>${num(x.views)}</td><td>${h(dur(x.avg_dur))}</td>
                    <td><div class="au-chips">${x.countries.slice(0, 4).map(c => `<span title="${h(countryName(c.country))}">${flag(c.country)} ${num(c.visitors)}</span>`).join('')}</div></td>
                    <td><div class="au-chips">${x.areas.slice(0, 3).map(a => `<span>${areaName(a.area)} ${num(a.visitors)}</span>`).join('')}</div></td></tr>`).join('')}
                <tr class="au-sum"><td>∑ ${h(T('All domains'))}</td><td><b>${num(t.visitors)}</b></td><td>${num(t.views)}</td><td>${h(dur(t.avg_dur))}</td>
                    <td><div class="au-chips">${st.countries.slice(0, 4).map(c => `<span title="${h(countryName(c.country))}">${flag(c.country)} ${num(c.visitors)}</span>`).join('')}</div></td>
                    <td><div class="au-chips">${st.areas.slice(0, 3).map(a => `<span>${areaName(a.area)} ${num(a.visitors)}</span>`).join('')}</div></td></tr></tbody></table></div>
            <h4>🧭 ${h(T('From where into which area'))}</h4>
            ${hosts.map((x, i) => `<details class="au-det" ${i === 0 ? 'open' : ''}><summary>${hostName(x)}${x.server !== 'here' ? ` <span class="badge">${h(serverName(x.server))}</span>` : ''} <span class="dim">· ${num(x.visitors)} ${h(T('Visitors'))} · ${num(x.views)} ${h(T('page views'))}</span></summary>${matrix(x)}</details>`).join('')}
            <h4>∑ ${h(T('Areas of all domains'))}</h4><div class="au-list au-grid2">${st.areas.map(a => bar(areaName(a.area), a.visitors, st.areas[0].visitors)).join('')}</div>`
            : `<div class="dim">${h(T('No visitors yet.'))}</div>`}</div>`;
    }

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
    let DL = { items: [], q: '', p: '*' };   // 2.62: p = project filter ('*' = all)
    window.loadDownloadsAdmin = async function () {
        const el = $('admin-downloads');
        try { DL = { ...DL, ...(await api('GET', `/api/admin/downloads?q=${encodeURIComponent(DL.q)}`)) }; } catch (e) { el.innerHTML = `<div class="tile notice-box">⚠️ ${h(e.message)}</div>`; return; }
        const cat = Object.fromEntries(DL.categories), proj = Object.fromEntries(DL.projects || []), order = (DL.projects || []).map(([k]) => k);
        const catOrder = DL.categories.map(([k]) => k), vk = v => String(v || '').split(/[^0-9A-Za-z]+/).map(x => /^\d+$/.test(x) ? x.padStart(6, '0') : x).join('.');
        const shown = DL.items.filter(d => DL.p === '*' || d.system === DL.p), by = {};
        shown.forEach(d => (by[d.system] = by[d.system] || []).push(d));
        const groups = Object.entries(by).sort((a, b) => (order.indexOf(a[0]) + 99) % 99 - (order.indexOf(b[0]) + 99) % 99)
            .map(([k, l]) => [k, l.sort((a, b) => catOrder.indexOf(a.category) - catOrder.indexOf(b.category) || (vk(b.version) > vk(a.version) ? 1 : vk(b.version) < vk(a.version) ? -1 : 0))]);
        el.innerHTML = `<div class="tile"><div class="tile-head"><h3>⬇️ ${h(T('Downloads'))}</h3><span class="dim">${h(T('Programs, images and manuals for the portal page – as link (default) or as file. Claude can fill the list too (MCP).'))}</span></div>
            <div class="gal-bar"><input type="search" id="dlQ" placeholder="🔎 ${h(T('Search'))}" value="${h(DL.q)}"><button class="btn primary" id="dlNew">＋ ${h(T('New download'))}</button></div>
            <div class="gal-filters dl-proj-f">${[['*', '🗂️ ' + T('All projects')], ...DL.projects.filter(([k]) => DL.items.some(d => d.system === k))].map(([k, l]) =>
                `<button type="button" class="gal-f ${DL.p === k ? 'active' : ''}" data-p="${h(k)}" translate="no">${k !== '*' && k ? `<img src="/static/n8logos/${h(k)}-mini.svg" alt="" class="dl-chip-logo" style="width:18px;height:18px;border-radius:5px;vertical-align:-4px;margin-right:4px">` : ''}${h(T(l))} <span class="dim">${k === '*' ? DL.items.length : DL.items.filter(d => d.system === k).length}</span></button>`).join('')}</div>
            <p class="dim dl-keep">🧹 ${DL.keep ? h(T('Per project and part only the newest versions stay:')) + ` <b>${DL.keep}</b>` : h(T('All versions stay.'))} · 📌 ${h(T('marked downloads always stay'))} · <a href="#" id="dlKeepSet">${h(T('Change'))}</a></p>
            ${shown.length ? groups.map(([sys, parts]) => `<h4 class="dl-proj-h">${sys ? `<img src="/static/n8logos/${h(sys)}-mini.svg" class="dl-logo" alt="">` : '📦'} <span translate="no">${h(T(proj[sys] || sys))}</span></h4>
            <div class="table-wrap"><table class="tbl dl-tbl"><thead><tr><th>${h(T('Part'))}</th><th>${h(T('Title'))}</th><th>${h(T('Kind'))}</th><th>${h(T('Clicks'))}</th><th>${h(T('Status'))}</th><th></th></tr></thead><tbody>
            ${parts.map(d => `<tr data-id="${d.id}"><td class="nowrap">${h(T(cat[d.category] || d.category))}</td>
                <td><b translate="no">${h(d.title)}</b>${d.version ? ` <span class="badge" translate="no">${h(d.version)}</span>` : ''}${d.keep ? ` <span title="${h(T('Always stays'))}">📌</span>` : ''}<div class="dim dl-desc" translate="no">${h(d.description).slice(0, 140)}</div></td>
                <td>${d.kind === 'link' ? `🔗 ${h(T('Link'))}<div class="dim dl-url" translate="no">${h(d.url)}</div>` : `📄 ${h(T('File'))}<div class="dim" translate="no">${h(d.filename || T('no file yet'))}${d.size ? ' · ' + mb(d.size) : ''}</div>${d.sha256 ? `<div class="dim dl-sha" translate="no" title="SHA-256">${h(d.sha256.slice(0, 16))}…</div>` : ''}`}</td>
                <td>${num(d.hits)}</td>
                <td>${d.published ? `<span class="badge ok">${h(T('published'))}</span>` : `<span class="badge">${h(T('draft'))}</span>`}</td>
                <td class="nowrap"><a class="btn small" href="${h(d.href)}" target="_blank" title="${h(T('Test'))}">↗</a><button class="btn small" data-e="${d.id}">✏️</button><button class="btn small danger" data-x="${d.id}">🗑</button></td></tr>`).join('')}</tbody></table></div>`).join('')
            : `<div class="gal-empty dim">${h(T('No downloads yet.'))}</div>`}</div>`;
        el.querySelectorAll('[data-p]').forEach(b => b.onclick = () => { DL.p = b.dataset.p; loadDownloadsAdmin(); });
        $('dlKeepSet').onclick = async e => {
            e.preventDefault();
            const v = prompt(T('Keep how many versions per project and part? (0 = all)'), String(DL.keep));
            if (v === null || !/^\d{1,2}$/.test(v.trim())) return;
            try { await api('POST', '/api/admin/settings', { changes: { 'downloads.keep_versions': +v.trim() } }); toast('💾 ' + T('Saved')); loadDownloadsAdmin(); } catch (x) { toast(x.message, true); }
        };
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
                <div class="row"><label for="dfC">${h(T('Part'))}</label><select id="dfC">${DL.categories.map(([k, l]) => `<option value="${k}" ${k === (d.category || 'software') ? 'selected' : ''}>${h(T(l))}</option>`).join('')}</select></div>
                <div class="row"><label for="dfS">${h(T('Project'))}</label><select id="dfS">${DL.projects.map(([x, l]) => `<option value="${x}" ${x === (d.system ?? (DL.p !== '*' ? DL.p : '')) ? 'selected' : ''} translate="no">${h(T(l))}</option>`).join('')}</select></div></div>
            <div class="row"><label for="dfD">${h(T('Description'))}</label><textarea id="dfD" rows="3" maxlength="4000" translate="no">${h(d.description || '')}</textarea></div>
            <div class="row"><label>${h(T('Kind'))}</label><div class="gal-filters dl-kind"><button type="button" class="gal-f ${kind === 'link' ? 'active' : ''}" data-k="link">🔗 ${h(T('Link'))} <span class="dim">(${h(T('default'))})</span></button><button type="button" class="gal-f ${kind === 'file' ? 'active' : ''}" data-k="file">📄 ${h(T('File'))}</button></div></div>
            <div class="row" id="dfLinkRow"><label for="dfU">${h(T('Address'))}</label><input type="url" id="dfU" value="${h(d.url || '')}" placeholder="https://github.com/…/releases/download/…" translate="no"></div>
            <div class="row" id="dfFileRow"><label>${h(T('File'))}</label><div class="dl-file"><label class="btn">📤 ${h(T('Choose file'))}<input type="file" id="dfF" hidden></label> <span class="dim" id="dfFN" translate="no">${h(d.filename ? d.filename + ' · ' + mb(d.size) : T('at most 50 MB – larger files as a link'))}</span></div></div>
            <label class="switch-row"><label class="switch"><input type="checkbox" id="dfP" ${d.published ? 'checked' : ''}><span></span></label> 🚀 ${h(T('Published'))}</label>
            <label class="switch-row"><label class="switch"><input type="checkbox" id="dfK" ${d.keep ? 'checked' : ''}><span></span></label> 📌 ${h(T('Always keep (not removed with older versions)'))}</label>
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
                    description: $('dfD').value, kind: k, url: $('dfU').value, published: $('dfP').checked, keep: $('dfK').checked });
                if (k === 'file' && file) {
                    const res = await fetch(`/api/admin/downloads/${r.item.id}/file`, { method: 'POST', body: file, credentials: 'same-origin',
                        headers: { 'X-N8': '1', 'Content-Type': file.type || 'application/octet-stream', 'X-Filename': encodeURIComponent(file.name) } });
                    const j = await res.json(); if (!res.ok) throw new Error(j.error || res.status);
                    if ($('dfP').checked) r = await api('POST', '/api/admin/downloads', { id: r.item.id, published: true, title: $('dfT').value, kind: 'file', category: $('dfC').value });
                }
                closeModal(); toast('💾 ' + T('Saved') + ((r.item.pruned || []).length ? ` · 🧹 ${r.item.pruned.length} ${T('older versions removed')}` : '')); loadDownloadsAdmin();
            } catch (x) { toast(x.message, true); e.target.disabled = false; }
        };
        $('dfT').focus();
    }
})();
