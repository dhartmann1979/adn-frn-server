/* adn-frn-server – 📰 portal page: news of the operators (only admins write them, in Admin → 📰 Portal). */
'use strict';
const $ = id => document.getElementById(id);
const esc = PortalMD.esc;
const t = s => (window.N8Kit && N8Kit.i18n ? N8Kit.i18n.t(s) : s);
const P = { offset: 0, category: '', info: null, items: [], total: 0 };

async function api(url, method, body) {
    const r = await fetch(url, method ? { method, credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-N8': '1' },
        body: JSON.stringify(body || {}) } : { credentials: 'same-origin' });
    let j = {};
    try { j = await r.json(); } catch (e) { }
    if (!r.ok) throw new Error(j.error || r.statusText);
    return j;
}
function rgba(hex, a) {
    const n = parseInt(String(hex || '').slice(1), 16);
    if (!/^#[0-9a-f]{6}$/i.test(hex || '')) return `rgba(90,200,250,${a})`;
    return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}
function applyTheme(theme) {               // the same colours as the dashboard (N8 Theme 2)
    const r = N8Theme.apply(theme || {}), c = r.colors, light = r.light, set = (k, v) => document.documentElement.style.setProperty(k, v);
    set('--user-accent', c.accent); set('--user-text', c.text); set('--user-muted', rgba(c.text, light ? .68 : .64));
    set('--theme-accent-soft', rgba(c.accent, .18)); set('--theme-accent-border', rgba(c.accent, .38));
    set('--theme-popover', light ? 'rgba(255,255,255,.985)' : 'rgba(16,22,40,.985)');
    set('--theme-header', light ? 'rgba(255,255,255,.72)' : 'rgba(20,26,45,.55)');
}
const fmtDate = ts => ts ? new Date(ts * 1000).toLocaleDateString(N8Kit.locale(),
    { day: '2-digit', month: 'long', year: 'numeric' }) : '';
function fmtDur(s) {
    s = Math.round(s || 0);
    if (s < 60) return `${s} s`;
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
    return h ? `${h} h ${String(m).padStart(2, '0')} min` : `${m} min`;
}
const catOf = id => (P.info.categories || []).find(c => c.id === id) || { id, label: id };

function renderHeader(i) {
    document.title = `News – ${i.title}`;
    const role = { master: 'Master', backup: 'Backup', off: 'Standalone' }[i.role] || '';   // same look as the dashboard: small role tag
    $('title').innerHTML = esc(i.title) + (role ? ` <span class="title-role role-${esc(i.role)} notranslate" translate="no">[${role}]</span>` : '');
    $('subtitle').textContent = i.subtitle || '';
    // 2.36: menu and login on this address – Live, Statistics … are /dashboard of the same address (www…), not another domain
    const dash = i.dashboard_url || '/dashboard', go = h => dash + (h || '');
    ['tabLive', 'tabStats', 'tabStations', 'tabChat', 'tabMail', 'tabAuthor', 'tabAdmin'].forEach(id => { const a = $(id); if (a) a.href = go(a.dataset.hash); });
    $('tabNews').href = i.news_url || '/portal';
    $('tabAdmin').classList.toggle('hidden', !(i.user && i.user.admin));
    if ($('tabAuthor')) $('tabAuthor').classList.toggle('hidden', !(i.user && i.user.admin));
    $('tabChat').classList.toggle('hidden', !i.chat);
    $('tabMail').classList.toggle('hidden', !i.mail);
    $('liveBtn').href = dash;
    const ROLE = { superadmin: 'Superadmin', admin: 'Admin', user: 'User' }, u = i.user;
    N8Kit.userMenu($('userArea'), u && { name: u.display_name || u.username, role: u.role, sub: u.display_name ? u.username : '' }, {
        btnClass: u ? 'btn' : 'btn primary', loginLabel: t('Log in'), logoutLabel: t('Log out'), roleLabel: u && (ROLE[u.role] || u.role),
        onLogin: portalLogin,
        onLogout: async () => { try { await api('/api/auth/logout', 'POST'); } catch (e) { } location.reload(); },
        items: [
            { icon: '🔑', label: t('My account'), onClick: () => { location.href = go('#account'); } },
            { icon: '✉️', label: t('Webmail'), onClick: () => { location.href = go('#mail'); }, hidden: !i.mail },
            { icon: '⚙️', label: t('Admin'), onClick: () => { location.href = go('#admin'); }, hidden: !(u && u.admin), sep: true },
        ],
    });
    $('ver').textContent = `ADN FRN Server v${i.version}`;
    $('footerYear').textContent = new Date().getFullYear();
    if (window.N8Legal) N8Legal.footer(document.querySelector('footer.site-footer'));   // ⚖️ Impressum · Datenschutz (2.53)
}
// 2.36: log in right here on the portal (the same window as in the dashboard) – the session then holds for /dashboard too
function portalLogin() {
    N8Kit.login.open({
        logo: '/branding/logo', title: (P.info && P.info.title) || 'Auf der NachtSchicht', subtitle: t('Log in to manage the FRN server.'),
        remember: t('Stay logged in (30 days)'), closable: true,
        submit: async v => { await N8Auth.login(v, '/branding/logo'); N8Kit.login.close(); location.reload(); },   // 🛡️ 2.57
        passkey: N8Auth.supported() ? async o => { await N8Auth.passkeyLogin(o); location.reload(); } : null,
        autofill: N8Auth.supported() ? async rem => { if (await N8Auth.autofill(rem)) { location.reload(); return true; } return false; } : null,   // 2.58
    });
}
function renderHero(i) {
    $('heroTitle').textContent = i.title;
    $('heroKicker').textContent = '📰 ' + (i.subtitle || t('News'));
    $('heroIntro').innerHTML = PortalMD.render(i.intro || '');
    const f = [];
    if (i.live) f.push([t('Online now'), i.live.online]);
    if (i.today) f.push([t('Talks today'), i.today.talks ?? '–']);
    $('heroFacts').innerHTML = f.map(([k, v]) => `<div class="ph-fact"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div></div>`).join('');
    $('heroFacts').hidden = !f.length;
}
function renderSide(i) {
    $('todayBox').hidden = !i.today;
    if (i.today) {
        const d = i.today;
        $('todayStats').innerHTML = [[t('Talks'), d.talks ?? 0], [t('Airtime'), fmtDur(d.duration)], [t('Stations'), d.stations ?? 0], [t('Peak online'), d.peak_online ?? 0]]
            .map(([k, v]) => `<div class="ps-stat"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div></div>`).join('');
    }
    $('liveBox').hidden = !i.live;
    if (i.live) {
        $('liveOnline').textContent = `${i.live.online} ${t('online')}`;
        const rooms = i.live.rooms.filter(r => !r.parrot || r.stations);
        $('liveRooms').innerHTML = rooms.length ? rooms.map(r => `<div class="ps-room ${r.talking ? 'talking' : ''}">
            <div class="nm">${esc(r.name)}${r.talking ? `<span class="air">🎙️ ${esc(r.talking.callsign || '')} ${esc(r.talking.name || '')}</span>` : ''}</div>
            <div class="n">${r.stations}</div></div>`).join('') : `<div class="dim">${esc(t('No rooms'))}</div>`;
    }
    const kv = [];
    if (i.address) kv.push([t('FRN server'), `<code>${esc(i.address)}</code>`]);
    if (i.owner) kv.push([t('Operator'), esc(i.owner)]);
    if (i.website) kv.push([t('Website'), `<a href="${esc(i.website)}" target="_blank" rel="noopener">${esc(i.website.replace(/^https?:\/\//, ''))}</a>`]);
    $('connectInfo').innerHTML = kv.length ? `<div class="ps-kv">${kv.map(([k, v]) => `<span class="k">${esc(k)}</span><span>${v}</span>`).join('')}</div>` : '';
    $('connectBox').hidden = !kv.length;
    // the slim status line like on the dashboard
    if (i.live) {
        const air = i.live.rooms.find(r => r.talking);
        $('chipServer').className = 'n8-ss ' + (i.live.running ? 'ok' : 'bad'); $('chipServer').textContent = t('FRN server');
        $('chipOnline').className = 'n8-ss ok'; $('chipOnline').textContent = `${i.live.online} ${t('online')}`;
        $('chipAir').className = 'n8-ss ' + (air ? 'rx' : ''); $('chipAir').textContent = air ? `🎙️ ${air.talking.callsign} · ${air.name}` : t('Quiet');
    } else $('statusStrip').hidden = true;
}
// 🧩 widgets at the side: order and choice from the admin area (📰 Portal → 🧩 Widgets), live data of other N8 systems cached
const BUILTIN_BOX = { frn_today: 'todayBox', frn_rooms: 'liveBox', frn_connect: 'connectBox', downloads: 'dlBox' };
const W_ICON = { hblink4: '📡', crosslink: '🔀', hotspot: '📶', gateway: '🛰️' };
function ago(ts) {
    const s = Math.max(0, Date.now() / 1000 - (ts || 0));
    return s < 60 ? t('just now') : s < 3600 ? `${Math.floor(s / 60)} min` : s < 86400 ? `${Math.floor(s / 3600)} h` : fmtDate(ts);
}
function widgetCard(w) {
    const d = w.data || {}, st = w.stale ? 'stale' : d.status || 'ok';
    const title = w.title || d.title || '';
    const stTxt = w.stale ? `${t('no current data')} · ${t('as of')} ${ago(d.time)}` : d.status_text || (d.status === 'ok' ? t('online') : '');
    const kpis = (d.kpis || []).map(k => `<div class="ps-stat"><div class="k">${esc(t(k.label))}</div><div class="v">${esc(k.value)}</div></div>`).join('');
    const air = (d.on_air || []).map(a => `<div class="pw-air">🎙️ <b translate="no">${esc(a.call)}</b> <span translate="no">${esc(a.name)}</span><small translate="no">${esc(a.where)}</small></div>`).join('');
    const lh = (d.last_heard || []).map(x => `<div class="pw-lh-r"><span class="c" translate="no">${esc(x.call)}</span><span class="w" translate="no">${esc(x.name ? x.name + ' · ' : '')}${esc(x.where)}</span><span class="a">${esc(ago(x.ts))}</span></div>`).join('');
    return `<h3><span>${W_ICON[d.system] || '🧩'}</span><span translate="no">${esc(title)}</span><span class="pw-dot ${esc(st)}" title="${esc(stTxt)}"></span></h3>
        ${stTxt ? `<div class="pw-sub ${esc(st)}">${esc(stTxt)}</div>` : ''}
        ${kpis ? `<div class="ps-stats">${kpis}</div>` : ''}${air}
        ${lh ? `<div class="pw-lh"><div class="pw-lh-h">${esc(t('Last heard'))}</div>${lh}</div>` : ''}
        ${w.link ? `<a class="btn ps-cta" href="${esc(w.link)}" target="_blank" rel="noopener">${esc(t('Open ' + title))} ↗</a>` : ''}`;
}
function renderWidgets(i) {
    if (!Array.isArray(i.widgets)) return;               // older server: the three boxes as before
    const side = document.querySelector('.portal-side');
    document.querySelector('.portal-grid').classList.toggle('side-left', i.widgets_side === 'left');
    const shown = new Set();
    i.widgets.forEach(w => {
        let el;
        if (BUILTIN_BOX[w.kind]) {
            el = $(BUILTIN_BOX[w.kind]);
            if (w.title) { const h = el.querySelector('h3'); if (h && !h.dataset.orig) h.dataset.orig = h.innerHTML; if (h) h.firstChild.textContent = w.title + ' '; }
        } else {
            el = $('pw' + w.id) || Object.assign(document.createElement('div'), { id: 'pw' + w.id, className: 'card ps-box pw' });
            el.innerHTML = widgetCard(w);
            el.classList.toggle('stale', !!w.stale);
            el.hidden = false;
        }
        shown.add(el.id);
        side.appendChild(el);                             // in the chosen order
    });
    [...side.children].forEach(c => { c.dataset.off = shown.has(c.id) ? '' : '1'; if (!shown.has(c.id)) c.hidden = true; });
}
function renderCats(i) {
    const cats = [{ id: '', label: '🗂️ ' + t('All') }, ...(i.categories || [])];
    $('catFilter').innerHTML = cats.map(c => `<button data-c="${esc(c.id)}" class="${c.id === P.category ? 'active' : ''}">${esc(t(c.label))}</button>`).join('');
}
// 2.50: the overview – a lead story on top, the other news in an even grid. Header images are framed by their real size
// (image_w/image_h from the server): a banner logo (e.g. 1200×360) is always shown whole, a photo fills its frame.
const CAT_IC = { info: 'ℹ️', important: '⚠️', tech: '🛠️', event: '📅', net: '📻' };
const isNew = n => n.published_at && Date.now() / 1000 - n.published_at < 3 * 86400;
function media(n, lead) {
    const c = catOf(n.category);
    const badges = `<div class="nc-badges">${n.pinned ? `<span class="nc-pin">📌 ${esc(t('Pinned'))}</span>` : ''}<span class="nc-cat ${esc(n.category)}">${esc(t(c.label))}</span>${isNew(n) ? `<span class="nc-new">${esc(t('New'))}</span>` : ''}</div>`;
    if (!n.image_url) return lead ? '' : `<div class="nc-img nc-ph ph-${esc(n.category)}" aria-hidden="true"><span>${esc(n.icon || CAT_IC[n.category] || '📰')}</span>${badges}</div>`;
    const w = +n.image_w || 0, h = +n.image_h || 0, r = w && h ? w / h : 16 / 9;
    const img = `<img src="${esc(n.image_url)}" alt="${esc(n.image_alt || '')}" loading="${lead ? 'eager' : 'lazy'}" translate="no" style="object-position:center ${esc(n.image_focus || 'center')}"${w && h ? ` width="${w}" height="${h}"` : ''}>`;
    // lead: a wide picture (banner, logo) keeps its own shape – nothing is cut; a photo gets the 21:9 frame
    if (lead) return r >= 2 ? `<div class="nc-img fit-whole" style="aspect-ratio:${w} / ${h}">${img}${badges}</div>` : `<div class="nc-img fit-cover">${img}${badges}</div>`;
    // card (2:1 frame): pictures much wider or taller than the frame are shown whole on a blurred copy of themselves
    const fit = r > 2.25 || r < 1.45 ? 'fit-contain' : 'fit-cover';
    return `<div class="nc-img ${fit}">${fit === 'fit-contain' ? `<div class="nc-bg" style="background-image:url('${esc(n.image_url)}')"></div>` : ''}${img}${badges}</div>`;
}
function teaserOf(n, max) {
    if (n.teaser) return n.teaser;
    if (!n.body) return '';
    const p = plain(n);
    return p.length > max ? p.slice(0, max).replace(/\s+\S*$/, '') + ' …' : p;
}
function footer(n) {
    return `<div class="nc-foot"><span>📅 ${esc(fmtDate(n.published_at))}</span>${n.author_name ? `<span>✍️ <span translate="no">${esc(n.author_name)}</span></span>` : ''}${n.read_min ? `<span>⏱️ ${esc(String(n.read_min))} ${esc(t('min read'))}</span>` : ''}</div>`;
}
function card(n) {
    return `<article class="card news-card ${n.pinned ? 'pinned' : ''} cat-${esc(n.category)}" data-id="${n.id}" tabindex="0" aria-label="${esc(n.title)}">
        ${media(n, false)}
        <div class="nc-txt">
            <h3>${n.icon && n.image_url ? `<span class="ic">${esc(n.icon)}</span>` : ''}<span translate="no">${esc(n.title)}</span></h3>
            <div class="teaser" translate="no">${esc(teaserOf(n, 220))}</div>
            ${footer(n)}
        </div>
    </article>`;
}
function leadCard(n) {
    const c = catOf(n.category);
    return `<article class="card news-card news-lead ${n.image_url ? 'has-img' : 'no-img'} cat-${esc(n.category)}" data-id="${n.id}" tabindex="0" aria-label="${esc(n.title)}">
        ${media(n, true)}
        <div class="nc-txt">
            <div class="nl-kicker">${esc(n.pinned ? t('Top story') : t('Latest report'))}${n.image_url ? '' : ` · <span class="nc-cat ${esc(n.category)}">${esc(t(c.label))}</span>${isNew(n) ? ` <span class="nc-new">${esc(t('New'))}</span>` : ''}`}</div>
            <h2>${n.icon ? `<span class="ic">${esc(n.icon)}</span>` : ''}<span translate="no">${esc(n.title)}</span></h2>
            <div class="teaser" translate="no">${esc(teaserOf(n, 360))}</div>
            <div class="nl-row">${footer(n)}<span class="btn nl-go">${esc(t('Read more'))} →</span></div>
        </div>
    </article>`;
}
// 2.38: news from the N8 Editor are HTML (cleaned by the server), older ones Markdown
function plain(n) {
    if (n.body_format !== 'html') return n.body.replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/[#*>`_\[\]{}]/g, '').replace(/\/(klein|groß|riesig)/g, '');
    const d = document.createElement('div'); d.innerHTML = n.body; return d.textContent.replace(/\s+/g, ' ').trim();
}
function renderList() {
    $('newsHead').textContent = t('Latest news');
    const [lead, ...rest] = P.items;
    $('newsList').innerHTML = lead ? `${leadCard(lead)}${rest.length ? `<div class="pn-sub"><h3>${esc(t('More news'))}</h3><span class="pn-count">${esc(String(P.total - 1))}</span></div>
        <div class="news-list">${rest.map(card).join('')}</div>` : ''}`
        : `<div class="card empty">📭 ${esc(t('No news yet.'))}</div>`;
    $('moreBtn').hidden = P.items.length >= P.total;
}
function renderArticle(n) {
    const c = catOf(n.category);
    document.title = `${n.title} – ${P.info.title}`;
    $('newsHead').textContent = t('News');
    $('catFilter').hidden = true; $('moreBtn').hidden = true;
    // 2.36: the header image as the author set it – layout (wide, banner, 16:9, whole picture, left/right of the text, only on the
    // card), size and the part that stays when it is cut
    const lay = n.image_layout || 'wide', side = lay === 'left' || lay === 'right';
    // 2.50: a wide picture (banner, logo) in a cutting frame (wide, banner, 16:9) is shown whole in its own shape
    const iw = +n.image_w || 0, ih = +n.image_h || 0, whole = iw && ih && iw / ih >= 2 && ['wide', 'banner', 'classic'].includes(lay);
    const img = n.image_url && lay !== 'card' ? `<div class="nf-img hl-${esc(lay)} hs-${esc(n.image_size || 'm')}${whole ? ' is-whole' : ''}"${whole ? ` style="aspect-ratio:${iw} / ${ih}"` : ''}><img src="${esc(n.image_url)}" alt="${esc(n.image_alt || '')}" translate="no" style="object-position:center ${esc(n.image_focus || 'center')}"></div>` : '';
    $('newsList').innerHTML = `<article class="card news-full">
        ${side ? '' : img}
        <a class="btn small back" href="${esc((P.info && P.info.news_url) || '/portal')}">← ${esc(t('All news'))}</a>
        <div class="nc-meta" style="margin-top:10px">${n.pinned ? `<span class="nc-pin">📌 ${esc(t('Pinned'))}</span>` : ''}<span class="nc-cat ${esc(n.category)}">${esc(t(c.label))}</span>
            <span>${esc(fmtDate(n.published_at))}</span>${n.author_name ? `<span>· ✍️ ${esc(n.author_name)}</span>` : ''}
            ${n.updated_at && n.published_at && n.updated_at - n.published_at > 600 ? `<span>· ${esc(t('updated'))} ${esc(fmtDate(n.updated_at))}</span>` : ''}</div>
        <h2>${n.icon ? `<span>${esc(n.icon)}</span>` : ''}<span translate="no">${esc(n.title)}</span></h2>
        ${n.teaser ? `<div class="teaser" translate="no">${esc(n.teaser)}</div>` : ''}
        <div class="md ${n.body_format === 'html' ? 'md-html' : ''}" translate="no">${side ? img : ''}${n.body_format === 'html' ? n.body : PortalMD.render(n.body)}</div>
    </article>`;
}
// ⬇️ downloads (2.41): a box at the side, all of them under /downloads
const DLCAT = { software: '💾 Software', firmware: '🔧 Firmware', image: '💿 System image', docs: '📘 Manual & docs', config: '⚙️ Configuration', media: '🖼️ Pictures & media', other: '📦 Other' };
const fmtSize = n => n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
const dlItem = (d, full) => `<a class="ps-dl" href="${esc(d.href)}" ${d.kind === 'link' ? 'target="_blank" rel="noopener"' : 'download'}>
    ${d.logo ? `<img src="${esc(d.logo)}" alt="">` : '<span class="ps-dl-ic">📦</span>'}<span class="ps-dl-tx"><span><b translate="no">${esc(d.title)}</b>${d.version && !d.title.includes(d.version) ? ` <span class="ps-dl-ver" translate="no">${esc(d.version)}</span>` : ''}</span>
    <span class="dim">${d.kind === 'file' ? `📄 ${esc(d.filename)} · ${fmtSize(d.size)}` : `🔗 ${esc(t('Link'))}`}</span>
    ${full && d.description ? `<span class="ps-dl-desc" translate="no">${esc(d.description)}</span>` : ''}${full && d.sha256 ? `<span class="dim ps-dl-sha" translate="no">SHA-256 ${esc(d.sha256)}</span>` : ''}</span><span class="ps-dl-go">⬇️</span></a>`;
let DLS = null;
async function loadDownloads() {
    try { DLS = (await api('/api/portal/downloads')).items; } catch (e) { DLS = []; }
    $('dlBox').hidden = !DLS.length || location.pathname.startsWith('/downloads') || $('dlBox').dataset.off === '1';
    $('dlSide').innerHTML = DLS.slice(0, 5).map(d => dlItem(d, false)).join('');
    return DLS;
}
function renderDownloads() {
    const groups = {};
    (DLS || []).forEach(d => (groups[d.category] = groups[d.category] || []).push(d));
    $('newsList').innerHTML = `<article class="card news-full"><a class="btn small back" href="${esc((P.info && P.info.news_url) || '/portal')}">← ${esc(t('All news'))}</a>
        <h2>⬇️ ${esc(t('Downloads'))}</h2>${Object.keys(groups).length ? Object.entries(groups).map(([c, l]) => `<h3>${esc(t(DLCAT[c] || c))}</h3><div class="ps-dl-list">${l.map(d => dlItem(d, true)).join('')}</div>`).join('')
        : `<div class="dim">${esc(t('No downloads yet.'))}</div>`}</article>`;
    $('moreBtn').hidden = true; if ($('catFilter')) $('catFilter').hidden = true;
}
// 📈 visitors (2.41): how long the page was looked at – sendBeacon, no cookie (the server never stores the IP).
// 2.45: the page view itself is counted by the server when it delivers the page (works without JavaScript and with blockers)
const BEACON = { n: 0, a: 'portal', since: 0 };
function beacon(t, extra) {
    const body = JSON.stringify({ t, n: BEACON.n || 0, a: BEACON.a, ...(extra || {}) });
    try { if (!(navigator.sendBeacon && navigator.sendBeacon('/portal/beacon', new Blob([body], { type: 'text/plain' })))) fetch('/portal/beacon', { method: 'POST', body, keepalive: true }); } catch (e) { }
}
function beaconTime(kind) {
    if (!BEACON.since) return;
    const s = Math.round((Date.now() - BEACON.since) / 1000); BEACON.since = document.hidden ? 0 : Date.now();
    if (s > 0) beacon(kind, { s });
}
function startBeacon() {
    const m = location.pathname.match(/^\/news\/(\d+)/);
    BEACON.n = m ? +m[1] : 0; BEACON.a = m ? 'article' : location.pathname.startsWith('/downloads') ? 'downloads' : 'portal';
    BEACON.since = document.hidden ? 0 : Date.now();
    setInterval(() => { if (!document.hidden) beaconTime('ping'); }, 30000);
    document.addEventListener('visibilitychange', () => { if (document.hidden) beaconTime('leave'); else BEACON.since = Date.now(); });
    window.addEventListener('pagehide', () => beaconTime('leave'));
}
async function load(append) {
    const m = location.pathname.match(/^\/news\/(\d+)/);
    try {
        const [branding, d] = await Promise.all([P.info ? null : api('/api/branding').catch(() => null),
            m ? api(`/api/portal/news/${m[1]}`) : api(`/api/portal?offset=${P.offset}&category=${encodeURIComponent(P.category)}`)]);
        if (branding) applyTheme(branding.theme);
        P.info = d;
        renderHeader(d);
        if (location.pathname.startsWith('/downloads')) {
            renderHero(d); renderSide(d); renderWidgets(d);
            await loadDownloads(); renderDownloads();
        } else if (m) {
            const s = await api('/api/portal?offset=0').catch(() => null);
            if (s) { renderHero({ ...d, ...s }); renderSide(s); renderWidgets(s); }
            renderArticle(d.item);
        } else {
            renderHero(d); renderSide(d); renderWidgets(d); renderCats(d);
            P.items = append ? P.items.concat(d.news) : d.news; P.total = d.total;
            renderList();
        }
    } catch (e) {
        $('newsList').innerHTML = `<div class="card empty">⚠️ ${esc(e.message)}</div>`;
    }
}
async function loadLinks() {
    try {
        const d = await api('/api/links');
        $('linksMenu').classList.toggle('hidden', !d.enabled);
        $('linksMenu').querySelector('.links-label').textContent = d.label || '🔗 Links';
        $('linksPop').innerHTML = (d.links || []).map(x => `<a role="menuitem" ${x.new_tab ? 'target="_blank" rel="noopener noreferrer"' : ''} href="${esc(x.url)}">
            <span class="site-icon-wrap"><span class="site-icon-fallback">${esc(x.icon || '🔗')}</span>${x.logo ? `<img src="${esc(x.logo)}" alt="" onerror="this.remove()">` : x.site_icon && x.site_icon_url ? `<img src="${esc(x.site_icon_url)}" alt="" onerror="this.remove()">` : ''}</span><span>${esc(x.label)}</span></a>`).join('')
            || `<div class="links-loading">${esc(t('No links configured.'))}</div>`;
    } catch (e) { $('linksMenu').classList.add('hidden'); }
}
$('linksMenu').querySelector('.links-trigger').addEventListener('click', e => { e.stopPropagation(); $('linksMenu').classList.toggle('open'); });
document.addEventListener('click', e => { if (!$('linksMenu').contains(e.target)) $('linksMenu').classList.remove('open'); });
$('catFilter').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; P.category = b.dataset.c; P.offset = 0; load(false); });
$('moreBtn').addEventListener('click', () => { P.offset = P.items.length; load(true); });
$('newsList').addEventListener('click', e => { const c = e.target.closest('.news-card'); if (c) location.href = '/news/' + c.dataset.id; });
$('newsList').addEventListener('keydown', e => { const c = e.target.closest('.news-card'); if (c && e.key === 'Enter') location.href = '/news/' + c.dataset.id; });
window.addEventListener('n8:lang', () => load(false));
load(false); loadLinks(); loadDownloads(); startBeacon();
setInterval(() => { if (!location.pathname.startsWith('/news/') && !location.pathname.startsWith('/downloads') && !document.hidden && P.offset === 0) load(false); }, 30000);

// 🖼️ 2.34: pictures in the text open large (lightbox) – arrows/keys walk through the pictures of the article
document.addEventListener('click', e => {
    // older news: <a data-md-img><img>, N8-Editor news: the <img> itself
    const a = e.target.closest('a[data-md-img]') || (e.target.tagName === 'IMG' && e.target.closest('.md-html') ? e.target : null);
    if (!a || e.ctrlKey || e.metaKey || e.button) return;
    e.preventDefault();
    const sel = a.tagName === 'IMG' ? '.md-html img' : 'a[data-md-img]';
    const all = [...(a.closest('.md') || document).querySelectorAll(sel)].map(x => x.tagName === 'IMG' ? { href: x.src, img: x } : { href: x.href, img: x.querySelector('img') });
    let i = all.findIndex(x => x.img === (a.tagName === 'IMG' ? a : a.querySelector('img')));
    const box = document.createElement('div');
    box.className = 'md-lightbox';
    const show = () => {
        const img = all[i].img;
        box.innerHTML = `<div><img src="${esc(all[i].href)}" alt="${esc(img.alt)}">${img.alt ? `<div class="cap">${esc(img.alt)}</div>` : ''}</div>`
            + (all.length > 1 ? '<button class="nav prev" aria-label="◀">‹</button><button class="nav next" aria-label="▶">›</button>' : '');
    };
    const close = () => { box.remove(); document.removeEventListener('keydown', key); };
    const step = d => { i = (i + d + all.length) % all.length; show(); };
    const key = ev => { if (ev.key === 'Escape') close(); else if (ev.key === 'ArrowRight') step(1); else if (ev.key === 'ArrowLeft') step(-1); };
    box.addEventListener('click', ev => { const n = ev.target.closest('.nav'); if (n) { ev.stopPropagation(); step(n.classList.contains('next') ? 1 : -1); } else close(); });
    document.addEventListener('keydown', key);
    show(); document.body.appendChild(box);
});
