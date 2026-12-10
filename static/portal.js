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
    // 2.69: ⬇️ Downloads in the menu – the active tab follows the page
    const onDl = location.pathname.startsWith('/downloads'), onSw = location.pathname.startsWith('/software');
    $('tabNews').classList.toggle('active', !onDl && !onSw); $('tabDownloads').classList.toggle('active', onDl);
    $('tabSoftware').classList.toggle('active', onSw); $('tabSoftware').hidden = i.software === false;   // 2.73: 📦 N8-Software
    if (onDl) document.title = `${t('Downloads')} – ${i.title}`;
    if (onSw) document.title = `N8-Software – ${i.title}`;
    $('tabAdmin').classList.toggle('hidden', !(i.user && i.user.admin));
    if ($('tabAuthor')) $('tabAuthor').classList.toggle('hidden', !(i.user && i.user.admin));
    $('tabChat').classList.toggle('hidden', !i.chat);
    $('tabMail').classList.toggle('hidden', !i.mail);
    $('liveBtn').href = dash;
    const ROLE = { superadmin: 'Superadmin', admin: 'Admin', user: 'User' }, u = i.user;
    N8Kit.userMenu($('userArea'), u && { name: u.display_name || u.username, role: u.role, sub: u.display_name ? u.username : '' }, {
        btnClass: u ? 'btn' : 'btn primary', loginLabel: t('Log in'), logoutLabel: t('Log out'), roleLabel: u && (ROLE[u.role] || u.role),
        onLogin: () => portalLogin(),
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
// 2.69: after = an address to go to after the login (a file of the download center)
function portalLogin(after, subtitle) {
    const done = () => { if (typeof after === 'string' && after) { location.href = after; setTimeout(() => location.reload(), 1500); } else location.reload(); };
    N8Kit.login.open({
        logo: '/branding/logo', title: (P.info && P.info.title) || 'Auf der NachtSchicht', subtitle: subtitle || t('Log in to manage the FRN server.'),
        remember: t('Stay logged in (30 days)'), closable: true,
        submit: async v => { await N8Auth.login(v, '/branding/logo'); N8Kit.login.close(); done(); },   // 🛡️ 2.57
        passkey: N8Auth.supported() ? async o => { await N8Auth.passkeyLogin(o); done(); } : null,
        autofill: N8Auth.supported() ? async rem => { if (await N8Auth.autofill(rem)) { done(); return true; } return false; } : null,   // 2.58
    });
}
function renderHero(i) {
    $('heroTitle').textContent = i.title;
    $('heroKicker').textContent = '📰 ' + (i.subtitle || t('News'));
    $('heroIntro').innerHTML = PortalMD.render(i.intro || '');
}
// ⚡ 2.59: the side follows live – the server pushes changes (Server-Sent Events), the page changes only what changed (morph):
// no flicker, no rebuild, numbers blink briefly when they change, new rows fade in.
function morph(el, html) {
    const tpl = document.createElement('template');
    tpl.innerHTML = html;
    patchKids(el, tpl.content);
}
const keyOf = n => n.nodeType === 1 ? n.getAttribute('data-k') || '' : '';
function patchKids(par, src) {
    let cur = par.firstChild;
    const anim = !!cur;                                   // new rows in a box that showed something already fade in
    for (const n of [...src.childNodes]) {
        if (cur && cur.nodeType === n.nodeType && cur.nodeName === n.nodeName && keyOf(cur) === keyOf(n)) {
            patchNode(cur, n); cur = cur.nextSibling; continue;
        }
        let m = null;
        if (keyOf(n)) for (let c = cur; c; c = c.nextSibling) if (c.nodeName === n.nodeName && keyOf(c) === keyOf(n)) { m = c; break; }
        if (m) { par.insertBefore(m, cur); patchNode(m, n); cur = m.nextSibling; continue; }
        const add = document.importNode(n, true);
        if (anim && add.nodeType === 1) add.classList.add('rx-new');
        par.insertBefore(add, cur);
    }
    while (cur) { const nx = cur.nextSibling; par.removeChild(cur); cur = nx; }
}
function patchNode(a, b) {
    if (a.nodeType === 3 || a.nodeType === 8) {
        if (a.nodeValue !== b.nodeValue) {
            a.nodeValue = b.nodeValue;
            const v = a.parentNode && a.parentNode.closest && a.parentNode.closest('[data-v]');
            if (v) { v.classList.remove('rx-blink'); void v.offsetWidth; v.classList.add('rx-blink'); }
        }
        return;
    }
    if (a.nodeType !== 1) return;
    for (const at of [...a.attributes]) if (!b.hasAttribute(at.name) && at.name !== 'hidden') a.removeAttribute(at.name);
    for (const at of [...b.attributes]) if (a.getAttribute(at.name) !== at.value) a.setAttribute(at.name, at.value);
    patchKids(a, b);
}

const S = { live: null, today: null, graph: null, widgets: null, side: null };      // what the side shows now
function setSide(d, full) {
    if (full) { S.live = d.live || null; S.today = d.today || null; S.graph = d.graph || null; }
    ['live', 'today', 'graph', 'widgets'].forEach(k => { if (k in d) S[k] = d[k]; });
    if ('widgets_side' in d) S.side = d.widgets_side;
    if ('side' in d) S.side = d.side;
}
const view = () => ({ ...(P.info || {}), live: S.live, today: S.today, graph: S.graph, widgets: S.widgets, widgets_side: S.side });
function paintSide() {
    const i = view();
    renderFacts(i); renderSide(i); renderWidgets(i);
}
function clock(s) {
    s = Math.max(0, Math.floor(s || 0));
    return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}
function renderFacts(i) {
    const f = [];
    if (i.live) f.push([t('Online now'), i.live.online]);
    if (i.today) f.push([t('Talks today'), i.today.talks ?? '–']);
    morph($('heroFacts'), f.map(([k, v]) => `<div class="ph-fact" data-k="${esc(k)}"><div class="k">${esc(k)}</div><div class="v" data-v>${esc(v)}</div></div>`).join(''));
    $('heroFacts').hidden = !f.length;
}
function renderSide(i) {
    $('todayBox').hidden = !i.today || $('todayBox').dataset.off === '1';
    if (i.today) {
        const d = i.today;
        morph($('todayStats'), [[t('Talks'), d.talks ?? 0], [t('Airtime'), fmtDur(d.duration)], [t('Stations'), d.stations ?? 0], [t('Peak online'), d.peak_online ?? 0]]
            .map(([k, v]) => `<div class="ps-stat" data-k="${esc(k)}"><div class="k">${esc(k)}</div><div class="v" data-v>${esc(v)}</div></div>`).join(''));
    }
    $('liveBox').hidden = !i.live || $('liveBox').dataset.off === '1';
    if (i.live) {
        $('liveOnline').textContent = `${i.live.online} ${t('online')}`;
        const rooms = i.live.rooms.filter(r => !r.parrot || r.stations);
        morph($('liveRooms'), rooms.length ? rooms.map(r => `<div class="ps-room ${r.talking ? 'talking' : ''}" data-k="${esc(r.name)}">
            <div class="nm">${esc(r.name)}${r.talking ? `<span class="air">🎙️ ${esc(r.talking.callsign || '')} ${esc(r.talking.name || '')}</span>` : ''}</div>
            <div class="n" data-v>${r.stations}</div></div>`).join('') : `<div class="dim">${esc(t('No rooms'))}</div>`);
    }
    const kv = [];
    if (i.address) kv.push([t('FRN server'), `<code>${esc(i.address)}</code>`]);
    if (i.owner) kv.push([t('Operator'), esc(i.owner)]);
    if (i.website) kv.push([t('Website'), `<a href="${esc(i.website)}" target="_blank" rel="noopener">${esc(i.website.replace(/^https?:\/\//, ''))}</a>`]);
    morph($('connectInfo'), kv.length ? `<div class="ps-kv">${kv.map(([k, v]) => `<span class="k">${esc(k)}</span><span>${v}</span>`).join('')}</div>` : '');
    $('connectBox').hidden = !kv.length || $('connectBox').dataset.off === '1';
    // the slim status line like on the dashboard
    if (i.live) {
        const air = i.live.rooms.find(r => r.talking);
        $('statusStrip').hidden = false;
        $('chipServer').className = 'n8-ss ' + (i.live.running ? 'ok' : 'bad'); $('chipServer').textContent = t('FRN server');
        $('chipOnline').className = 'n8-ss ok'; $('chipOnline').textContent = `${i.live.online} ${t('online')}`;
        $('chipAir').className = 'n8-ss ' + (air ? 'rx' : ''); $('chipAir').textContent = air ? `🎙️ ${air.talking.callsign} · ${air.name}` : t('Quiet');
    } else $('statusStrip').hidden = true;
}

// 📻 2.59: the box „FRN“ – everything of the own server in the look of a radio display
function lhRows(list, n) {                                // 2.64: always n rows – the widget keeps its size when entries come and go
    const rows = (list || []).slice(0, n).map(x => `<div class="rx-lh-r" data-k="${esc((x.call || '') + '|' + (x.ts || ''))}">
        <span class="c" translate="no">${esc(x.call)}</span><span class="w" translate="no">${esc(x.name ? x.name + ' · ' : '')}${esc(x.where || '')}</span>
        <span class="a">${esc(ago(x.ts))}</span></div>`);
    for (let k = rows.length; k < n; k++) rows.push(`<div class="rx-lh-r rx-void" data-k="e${k}"><span class="c">–</span><span class="w"></span><span class="a"></span></div>`);
    return rows.join('');
}
const LH_ROWS = {};                                         // remote widgets: the most rows a widget ever had (at most 5)
function graphHtml(g) {
    const n = (g.minutes || []).length;
    if (!n) return '';
    const mx = Math.max(1, ...g.minutes), mo = Math.max(1, ...(g.online || [0]));
    const bars = g.minutes.map((m, k) => {
        const h = new Date((g.buckets[k] || 0) * 1000).getHours();
        const tip = `${String(h).padStart(2, '0')}:00 · ${g.talks[k] || 0} ${t('Talks')} · ${fmtDur(m * 60)} · ${(g.online || [])[k] || 0} ${t('online')}`;
        return `<i data-k="${k}" title="${esc(tip)}" style="height:${m ? Math.max(6, Math.round(m / mx * 100)) : 2}%"${k === n - 1 ? ' class="now"' : ''}></i>`;
    }).join('');
    const pts = (g.online || []).map((o, k) => `${(k + .5) / n * 100},${(100 - o / mo * 92).toFixed(1)}`).join(' ');
    return `<div class="rx-graph" title="${esc(t('Last 24 hours'))}"><div class="rx-bars">${bars}</div>
        <svg class="rx-line" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><polyline points="${pts}"/></svg></div>
        <div class="rx-axis"><span>−24 h</span><span><b class="lg-b"></b>${esc(t('Airtime'))} <b class="lg-l"></b>${esc(t('online'))}</span><span>${esc(t('now'))}</span></div>`;
}
function frnCard(i, w) {
    const L = i.live, td = i.today, g = i.graph;
    const air = L ? L.rooms.filter(r => r.talking) : [];
    const lh = L ? L.last_heard || [] : [];
    const on = L ? L.online : null;
    const led = !L ? '' : L.running ? (air.length ? 'rx' : 'ok') : 'down';
    // 2.64: the display always has the same two lines – nothing jumps when somebody starts or stops talking
    let top;
    if (air.length) {
        const r = air[0], a = r.talking;
        top = `<div class="rx-air on" data-k="air"><span class="rx-mode">RX</span><span class="rx-call" translate="no">${esc(a.callsign || '')}</span>
            <span class="rx-timer" data-start="${esc(a.start || '')}">${clock(Date.now() / 1000 - (a.start || Date.now() / 1000))}</span>
            <div class="rx-who" translate="no">${esc(a.name || '')}${a.city ? ' · ' + esc(a.city) : ''} · ${esc(r.name)}${air.length > 1 ? `<b class="rx-plus" title="${esc(air.slice(1).map(x => x.talking.callsign + ' · ' + x.name).join(', '))}">+${air.length - 1} RX</b>` : ''}</div></div>`;
    } else if (L) {
        top = `<div class="rx-air" data-k="air"><span class="rx-mode">${L.running ? 'QRV' : 'OFF'}</span><span class="rx-call dim">${esc(L.running ? t('Quiet') : t('FRN server off'))}</span>
            <span class="rx-timer"></span><div class="rx-who">${lh[0] ? `${esc(t('last'))}: <b translate="no">${esc(lh[0].call)}</b> · ${esc(ago(lh[0].ts))}` : '&nbsp;'}</div></div>`;
    } else top = '';
    const k = [];
    if (td) k.push(['TX', t('Talks'), td.talks ?? 0], ['TOT', t('Airtime'), fmtDur(td.duration)], ['STN', t('Stations'), td.stations ?? 0], ['PK', t('Peak'), td.peak_online ?? 0]);
    else if (L) k.push(['ON', t('online'), on]);
    const kpis = k.length ? `<div class="rx-kpis">${k.map(([s, l, v]) => `<div class="rx-k" data-k="${s}" title="${esc(l)}${td ? ' · ' + esc(t('Today')) : ''}"><span class="l">${esc(l)}</span><span class="v" data-v>${esc(v)}</span></div>`).join('')}</div>` : '';
    const rooms = L ? L.rooms.filter(r => !r.parrot || r.stations) : [];
    // 2.64: rooms as slim badges in one line, always in the same order (the one on air glows); more than fit → „+n“
    const rs = rooms;
    const chips = L ? `<div class="rx-rooms" data-k="rooms">${rs.slice(0, 6).map(r => `<span class="rx-room${r.talking ? ' talk' : ''}${r.stations ? '' : ' rx-idle'}" data-k="${esc(r.name)}" title="${esc(r.name)}: ${r.stations} ${esc(t('online'))}"><span translate="no">${esc(r.name)}</span><b data-v>${r.stations}</b></span>`).join('')}${rs.length > 6 ? `<span class="rx-room more" title="${esc(rs.slice(6).map(r => r.name + ' ' + r.stations).join(', '))}">+${rs.length - 6}</span>` : ''}</div>` : '';
    const lhH = L ? `<div class="rx-lh"><div class="rx-lh-h">${esc(t('Last heard'))}</div>${lhRows(lh, 4)}</div>` : '';
    const dash = (i.dashboard_url || '/dashboard');
    return `<h3 class="rx-head" data-k="h"><span class="rx-ico">📻</span><span class="rx-name" translate="no">${esc(w.title || 'FRN')}</span>
            ${on != null ? `<span class="rx-tag" data-v>${esc(on)} ${esc(t('online'))}</span>` : ''}<span class="rx-led ${led}" title="${esc(t('FRN server'))}"></span></h3>
        <div class="rx-lcd" data-k="lcd">${top}${kpis}${g ? graphHtml(g) : ''}${lhH}</div>
        ${chips}
        <div class="rx-foot" data-k="f">${i.address ? `<code translate="no" title="${esc(t('FRN server'))}">${esc(i.address)}</code><button type="button" class="rx-copy" data-copy="${esc(i.address)}" title="${esc(t('Copy'))}">⧉</button>` : ''}
            <a class="btn rx-btn" href="${esc(dash)}">▶ ${esc(t('Live view'))}</a></div>`;
}

// 🧩 widgets at the side: order and choice from the admin area (📰 Portal → 🧩 Widgets), live data of other N8 systems cached
const BUILTIN_BOX = { frn: 'frnBox', frn_today: 'todayBox', frn_rooms: 'liveBox', frn_connect: 'connectBox', downloads: 'dlBox' };
const W_ICON = { hblink4: '📡', crosslink: '🔀', hotspot: '📶', gateway: '🛰️', groupware: '✉️' };
function ago(ts) {
    const s = Math.max(0, Date.now() / 1000 - (ts || 0));
    return s < 60 ? t('just now') : s < 3600 ? `${Math.floor(s / 60)} min` : s < 86400 ? `${Math.floor(s / 3600)} h` : fmtDate(ts);
}
function widgetCard(w) {
    const d = w.data || {}, st = w.stale ? 'stale' : d.status || 'ok';
    const title = w.title || d.title || '';
    const stTxt = w.stale ? `${t('no current data')} · ${t('as of')} ${ago(d.time)}` : d.status_text || (d.status === 'ok' ? t('online') : '');
    const air = d.on_air || [];
    const top = air.length
        ? `<div class="rx-air on" data-k="air"><span class="rx-mode">RX</span><span class="rx-call" translate="no">${esc(air[0].call)}</span><span class="rx-timer"></span>
            <div class="rx-who" translate="no">${esc(air[0].name ? air[0].name + ' · ' : '')}${esc(air[0].where || '')}${air.length > 1 ? `<b class="rx-plus" title="${esc(air.slice(1).map(a => a.call + ' · ' + a.where).join(', '))}">+${air.length - 1} RX</b>` : ''}</div></div>`
        : `<div class="rx-air" data-k="air"><span class="rx-mode">${st === 'ok' ? 'QRV' : st === 'stale' ? '···' : '!'}</span><span class="rx-call dim">${esc(st === 'ok' ? t('Quiet') : stTxt)}</span><span class="rx-timer"></span>
            <div class="rx-who">${st === 'ok' && stTxt && stTxt !== t('online') ? esc(stTxt) : '&nbsp;'}</div></div>`;
    const kpis = (d.kpis || []).slice(0, 4).map(k => `<div class="rx-k" data-k="${esc(k.label)}" title="${esc(t(k.label))}"><span class="l">${esc(t(k.label))}</span><span class="v" data-v>${esc(k.value)}</span></div>`).join('');
    const nLh = LH_ROWS[w.id] = Math.min(5, Math.max(LH_ROWS[w.id] || 0, (d.last_heard || []).length));
    const lh = nLh ? lhRows(d.last_heard, nLh) : '';
    return `<h3 class="rx-head" data-k="h"><span class="rx-ico">${W_ICON[d.system] || '🧩'}</span><span class="rx-name" translate="no">${esc(title)}</span>
            <span class="rx-led ${esc(air.length && st === 'ok' ? 'rx' : st)}" title="${esc(stTxt)}"></span></h3>
        <div class="rx-lcd" data-k="lcd">${top}${kpis ? `<div class="rx-kpis">${kpis}</div>` : ''}
            ${lh ? `<div class="rx-lh"><div class="rx-lh-h">${esc(t('Last heard'))}</div>${lh}</div>` : ''}</div>
        ${w.link ? `<div class="rx-foot" data-k="f"><span class="rx-sub ${esc(st)}">${esc(st !== 'ok' && air.length ? stTxt : '')}</span><a class="btn rx-btn" href="${esc(w.link)}">▶ ${esc(t('Live view'))}</a></div>` : ''}`;
}
function renderWidgets(i) {
    if (!Array.isArray(i.widgets)) return;               // older server: the three boxes as before
    const side = document.querySelector('.portal-side');
    document.querySelector('.portal-grid').classList.toggle('side-left', i.widgets_side === 'left');
    const shown = new Set();
    i.widgets.forEach(w => {
        let el;
        if (w.kind === 'frn') {
            el = $('frnBox');
            if (!i.live && !i.today && !i.address) { el.hidden = true; return; }
            morph(el, frnCard(i, w));
            el.hidden = false;
        } else if (BUILTIN_BOX[w.kind]) {
            el = $(BUILTIN_BOX[w.kind]);
            if (w.title) { const h = el.querySelector('h3'); if (h && !h.dataset.orig) h.dataset.orig = h.innerHTML; if (h) h.firstChild.textContent = w.title + ' '; }
        } else {
            el = $('pw' + w.id) || Object.assign(document.createElement('div'), { id: 'pw' + w.id, className: 'card ps-box rx pw' });
            morph(el, widgetCard(w));
            el.classList.toggle('stale', !!w.stale);
            el.hidden = false;
        }
        shown.add(el.id);
        if (el.parentNode !== side || side.children[shown.size - 1] !== el) side.insertBefore(el, side.children[shown.size - 1] || null);   // in the chosen order, moved only when needed
    });
    [...side.children].forEach(c => { c.dataset.off = shown.has(c.id) ? '' : '1'; if (!shown.has(c.id)) c.hidden = true; });
}
document.addEventListener('click', e => {               // ⧉ copy the address of the FRN server
    const b = e.target.closest('.rx-copy');
    if (!b) return;
    try { navigator.clipboard.writeText(b.dataset.copy); b.textContent = '✓'; setTimeout(() => { b.textContent = '⧉'; }, 1200); } catch (x) { }
});

// the stream: first everything, then only what changed; fallback: ask every 15 s
const LIVE = { es: null, poll: null, fails: 0, hiddenAt: 0 };
function liveMsg(d) { setSide(d, !!d.full); paintSide(); }
function liveOpen() {
    if (LIVE.es || document.hidden) return;
    if (!window.EventSource) return livePoll();
    const es = new EventSource('/api/portal/live');
    LIVE.es = es;
    es.addEventListener('side', ev => { LIVE.fails = 0; try { liveMsg(JSON.parse(ev.data)); } catch (x) { } });
    es.onerror = () => {
        if (es.readyState === 2) {                        // closed for good (e.g. too many streams, a proxy without streams)
            liveClose();
            if (++LIVE.fails >= 2) { livePoll(); setTimeout(() => { if (LIVE.poll) { clearInterval(LIVE.poll); LIVE.poll = null; LIVE.fails = 0; liveOpen(); } }, 120000); }
            else setTimeout(liveOpen, 3000);
        }
    };
}
function liveClose() { if (LIVE.es) { LIVE.es.close(); LIVE.es = null; } }
function livePoll() {
    if (LIVE.poll) return;
    const ask = async () => { if (!document.hidden) try { liveMsg(await api('/api/portal/live?once=1')); } catch (x) { } };
    ask(); LIVE.poll = setInterval(ask, 15000);
}
document.addEventListener('visibilitychange', () => {   // a hidden tab gives its stream back after a minute
    if (document.hidden) { LIVE.hiddenAt = Date.now(); setTimeout(() => { if (document.hidden && Date.now() - LIVE.hiddenAt >= 59000) liveClose(); }, 60000); }
    else if (!LIVE.poll) liveOpen();
});
setInterval(() => {                                     // ⏱️ the talk timer runs on the page, without asking
    document.querySelectorAll('.rx-timer[data-start]').forEach(x => { const s = +x.dataset.start; if (s) x.textContent = clock(Date.now() / 1000 - s); });
}, 1000);
setInterval(() => { if (!document.hidden && S.widgets) paintSide(); }, 20000);   // „3 min“ → „4 min“ without asking the server
function renderCats(i) {
    const cats = [{ id: '', label: '🗂️ ' + t('All') }, ...(i.categories || [])];
    // 2.67: sections of the paper – plain words, no symbols
    $('catFilter').innerHTML = cats.map(c => `<button data-c="${esc(c.id)}" class="${c.id === P.category ? 'active' : ''}">${esc(t(c.label).replace(/^[\p{Extended_Pictographic}\uFE0F\u200D\s]+/u, ''))}</button>`).join('');
}
// 2.50: the overview – a lead story on top, the other news in an even grid. Header images are framed by their real size
// (image_w/image_h from the server): a banner logo (e.g. 1200×360) is always shown whole, a photo fills its frame.
const CAT_IC = { info: 'ℹ️', important: '⚠️', tech: '🛠️', event: '📅', net: '📻' };
const isNew = n => n.published_at && Date.now() / 1000 - n.published_at < 3 * 86400;
// 2.63: calmer look – category as a small label with a coloured dot (no emoji on the picture), meta as plain text
const catName = n => t(catOf(n.category).label).replace(/^[\p{Extended_Pictographic}️‍\s]+/u, '');
const catTag = n => `<span class="nc-cat ${esc(n.category)}">${esc(catName(n))}</span>`;
function media(n, lead) {
    const badges = `<div class="nc-badges">${n.pinned ? `<span class="nc-pin">${esc(t('Pinned'))}</span>` : ''}${catTag(n)}${isNew(n) ? `<span class="nc-new">${esc(t('New'))}</span>` : ''}</div>`;
    if (!n.image_url) return lead ? '' : `<div class="nc-img nc-ph ph-${esc(n.category)}" aria-hidden="true"><span>${esc(n.icon || CAT_IC[n.category] || '📰')}</span>${badges}</div>`;
    const w = +n.image_w || 0, h = +n.image_h || 0, r = w && h ? w / h : 16 / 9;
    const img = `<img src="${esc(n.image_url)}" alt="${esc(n.image_alt || '')}" loading="${lead ? 'eager' : 'lazy'}" translate="no" style="object-position:center ${esc(n.image_focus || 'center')}"${w && h ? ` width="${w}" height="${h}"` : ''}>`;
    // lead: a wide picture (banner, logo) keeps its own shape – nothing is cut; a photo gets the 21:9 frame
    if (lead) return r >= 2 ? `<div class="nc-img fit-whole" style="aspect-ratio:${w} / ${h}">${img}${badges}</div>` : `<div class="nc-img fit-cover">${img}${badges}</div>`;
    // card (12:5 frame): pictures much wider or taller than the frame are shown whole on a calm, blurred copy of themselves
    const fit = r > 2.65 || r < 1.6 ? 'fit-contain' : 'fit-cover';
    return `<div class="nc-img ${fit}">${fit === 'fit-contain' ? `<div class="nc-bg" style="background-image:url('${esc(n.image_url)}')"></div>` : ''}${img}${badges}</div>`;
}
function teaserOf(n, max) {
    if (n.teaser) return n.teaser;
    if (!n.body) return '';
    const p = plain(n);
    return p.length > max ? p.slice(0, max).replace(/\s+\S*$/, '') + ' …' : p;
}
function footer(n) {
    const parts = [esc(fmtDate(n.published_at))];
    if (n.author_name) parts.push(`<span translate="no">${esc(n.author_name)}</span>`);
    if (n.read_min) parts.push(`${esc(String(n.read_min))} ${esc(t('min read'))}`);
    return `<div class="nc-foot">${parts.map(x => `<span>${x}</span>`).join('')}</div>`;
}
// 2.63: older news as a calm list – small picture, label, date, title and one line of the teaser
function row(n) {
    const w = +n.image_w || 0, h = +n.image_h || 0, r = w && h ? w / h : 16 / 9;
    const thumb = n.image_url ? `<img src="${esc(n.image_url)}" alt="" loading="lazy" class="${r > 2.65 || r < 1.6 ? 'fit-contain' : 'fit-cover'}" style="object-position:center ${esc(n.image_focus || 'center')}">`
        : `<span>${esc(n.icon || CAT_IC[n.category] || '📰')}</span>`;
    return `<article class="news-row cat-${esc(n.category)}" data-id="${n.id}" tabindex="0" aria-label="${esc(n.title)}">
        <div class="nr-thumb ${n.image_url ? '' : 'nc-ph ph-' + esc(n.category)}">${thumb}</div>
        <div class="nr-txt"><div class="nr-meta">${catTag(n)}<span>${esc(fmtDate(n.published_at))}</span>${n.read_min ? `<span>${esc(String(n.read_min))} ${esc(t('min read'))}</span>` : ''}</div>
            <h4 translate="no">${esc(n.title)}</h4><div class="nr-teaser" translate="no">${esc(teaserOf(n, 160))}</div></div>
        <span class="nr-go" aria-hidden="true">›</span>
    </article>`;
}
function card(n) {
    return `<article class="card news-card ${n.pinned ? 'pinned' : ''} cat-${esc(n.category)}" data-id="${n.id}" tabindex="0" aria-label="${esc(n.title)}">
        ${media(n, false)}
        <div class="nc-txt">
            <h3><span translate="no">${esc(n.title)}</span></h3>
            <div class="teaser" translate="no">${esc(teaserOf(n, 220))}</div>
            ${footer(n)}
        </div>
    </article>`;
}
function leadCard(n) {
    return `<article class="card news-card news-lead ${n.image_url ? 'has-img' : 'no-img'} cat-${esc(n.category)}" data-id="${n.id}" tabindex="0" aria-label="${esc(n.title)}">
        ${media(n, true)}
        <div class="nc-txt">
            <div class="nl-kicker">${esc(n.pinned ? t('Top story') : t('Latest report'))}${n.image_url ? '' : ` ${catTag(n)}${isNew(n) ? ` <span class="nc-new">${esc(t('New'))}</span>` : ''}`}</div>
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
// 📰 2.67: the overview as a daily paper – masthead with date, sections (rubrics), the lead story with a slim picture next to
// "In brief", then three columns with column rules, then the archive as a two-column list
const RUB = n => `<span class="pp-rub ${esc(n.category)}">${esc(catName(n))}</span>`;
function slimPic(n, cls) {
    if (!n.image_url) return '';
    const w = +n.image_w || 0, h = +n.image_h || 0, r = w && h ? w / h : 16 / 9;
    const wide = r >= 2;                       // banner / logo: whole, on a calm blurred copy of itself
    return `<div class="pp-pic ${cls} ${wide ? 'whole' : 'cover'}">${wide ? `<div class="nc-bg" style="background-image:url('${esc(n.image_url)}')"></div>` : ''}<img src="${esc(n.image_url)}" alt="${esc(n.image_alt || '')}" loading="${cls === 'lead' ? 'eager' : 'lazy'}" translate="no" style="object-position:center ${esc(n.image_focus || 'center')}"></div>`;
}
function meta(n, author) {
    const parts = [esc(fmtDate(n.published_at))];
    if (author && n.author_name) parts.push(`<span translate="no">${esc(n.author_name)}</span>`);
    if (n.read_min) parts.push(`${esc(String(n.read_min))} ${esc(t('min read'))}`);
    return `<div class="pp-meta">${parts.map(x => `<span>${x}</span>`).join('')}</div>`;
}
const kicker = n => `<div class="pp-kick">${n.pinned ? `<span class="pp-pin">${esc(t('Pinned'))}</span>` : ''}${RUB(n)}${isNew(n) ? `<span class="nc-new">${esc(t('New'))}</span>` : ''}</div>`;
function leadStory(n) {
    return `<article class="pp-lead news-item" data-id="${n.id}" tabindex="0" aria-label="${esc(n.title)}">
        ${slimPic(n, 'lead')}${kicker(n)}
        <h2 translate="no">${esc(n.title)}</h2>
        <p class="pp-teaser" translate="no">${esc(teaserOf(n, 320))}</p>
        <div class="pp-row">${meta(n, true)}<span class="pp-more">${esc(t('Read more'))} →</span></div>
    </article>`;
}
function brief(n) {
    return `<article class="pp-brief news-item" data-id="${n.id}" tabindex="0" aria-label="${esc(n.title)}">${kicker(n)}
        <h4 translate="no">${esc(n.title)}</h4><p translate="no">${esc(teaserOf(n, 120))}</p>${meta(n)}</article>`;
}
function column(n) {
    return `<article class="pp-story news-item" data-id="${n.id}" tabindex="0" aria-label="${esc(n.title)}">${slimPic(n, 'col')}${kicker(n)}
        <h3 translate="no">${esc(n.title)}</h3><p class="pp-teaser" translate="no">${esc(teaserOf(n, 180))}</p>${meta(n)}</article>`;
}
function archiveRow(n) {
    return `<article class="pp-arch news-item" data-id="${n.id}" tabindex="0" aria-label="${esc(n.title)}">
        <span class="pp-adate">${esc(new Date(n.published_at * 1000).toLocaleDateString(N8Kit.locale(), { day: '2-digit', month: '2-digit', year: '2-digit' }))}</span>
        ${RUB(n)}<span class="pp-atitle" translate="no">${esc(n.title)}</span></article>`;
}
function renderPaperHead() {
    const d = new Date();
    $('paperLine').innerHTML = `<span>${esc(d.toLocaleDateString(N8Kit.locale(), { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }))}</span>
        <span translate="no">${esc((P.info && P.info.title) || '')}</span><span>${esc(String(P.total))} ${esc(t(P.total === 1 ? 'report' : 'reports'))}</span>`;
}
function renderList() {
    document.querySelector('.portal-news').classList.add('paper');
    $('newsHead').textContent = t('Newsroom');
    renderPaperHead();
    const it = P.items, lead = it[0], briefs = it.slice(1, 4), rest = it.slice(4);
    const nGrid = Math.min(6, rest.length >= 3 ? Math.floor(rest.length / 3) * 3 : rest.length), grid = rest.slice(0, nGrid), arch = rest.slice(nGrid);
    const sec = txt => `<h3 class="pp-sec"><span>${esc(t(txt))}</span></h3>`;
    $('newsList').innerHTML = lead ? `<div class="pp-front${briefs.length ? '' : ' solo'}">${leadStory(lead)}
            ${briefs.length ? `<aside class="pp-briefs"><h3 class="pp-bhead">${esc(t('In brief'))}</h3>${briefs.map(brief).join('')}</aside>` : ''}</div>
        ${grid.length ? `${sec('More news')}<div class="pp-cols">${grid.map(column).join('')}</div>` : ''}
        ${arch.length ? `${sec('Archive')}<div class="pp-archive">${arch.map(archiveRow).join('')}</div>` : ''}`
        : `<div class="card empty">📭 ${esc(t('No news yet.'))}</div>`;
    $('moreBtn').hidden = P.items.length >= P.total;
}
function renderArticle(n) {
    document.querySelector('.portal-news').classList.remove('paper');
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
const DLCAT = { software: '💾 Software', firmware: '🔧 Firmware', image: '💿 System image', docs: '📘 Manual', config: '⚙️ Configuration', media: '🖼️ Pictures & media', other: '📦 Other' };
// 2.69: platform of a download (recognised by the server from file name, title and address)
const DLPF = { source: '🧾 Source code', windows: '🪟 Windows', macos: '🍎 macOS', linux: '🐧 Linux', android: '🤖 Android', ios: '📱 iOS', sbc: '🍓 Single-board computer', pdf: '📄 PDF' };
const fmtSize = n => n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
// 2.69: a file is 🔒 for guests – the click opens the login and then starts the download
const dlItem = (d, full) => `<a class="ps-dl${d.locked ? ' is-locked' : ''}" href="${esc(d.href)}" ${d.locked ? `data-dl-login="${esc(d.href)}" title="${esc(t('Log in to download this file'))}"` : d.kind === 'link' ? 'target="_blank" rel="noopener"' : 'download'}>
    ${d.logo ? `<img src="${esc(d.logo)}" alt="">` : '<span class="ps-dl-ic">📦</span>'}<span class="ps-dl-tx"><span><b translate="no">${esc(d.title)}</b>${d.version && !d.title.includes(d.version) ? ` <span class="ps-dl-ver" translate="no">${esc(d.version)}</span>` : ''}${d.platform && DLPF[d.platform] ? ` <span class="ps-dl-pf pf-${esc(d.platform)}">${esc(t(DLPF[d.platform]))}</span>` : ''}</span>
    <span class="dim">${d.kind === 'file' ? `📄 ${esc(d.filename)} · ${fmtSize(d.size)}` : `🔗 ${esc(t('Link'))}`}${full && d.updated_at ? ` · ${esc(fmtDate(d.updated_at))}` : ''}</span>
    ${full && d.description ? `<span class="ps-dl-desc" translate="no">${esc(d.description)}</span>` : ''}${full && d.sha256 ? `<span class="dim ps-dl-sha" translate="no">SHA-256 ${esc(d.sha256)}</span>` : ''}</span>${d.locked ? `<span class="ps-dl-lock">🔒 <span class="t">${esc(t('Log in'))}</span></span>` : '<span class="ps-dl-go">⬇️</span>'}</a>`;
let DLS = null;
async function loadDownloads() {
    try { DLT = await api('/api/portal/downloads'); DLS = DLT.items; } catch (e) { DLS = []; DLT = null; }
    $('dlBox').hidden = !DLS.length || location.pathname.startsWith('/downloads') || $('dlBox').dataset.off === '1';
    $('dlSide').innerHTML = DLS.slice(0, 5).map(d => dlItem(d, false)).join('');
    return DLS;
}
// 2.62: 🗂️ download center in two levels – project (main category) → part (💾 Software, 📘 Manual …), newest version first;
// /downloads/<project> shows one project. Per project and part only the newest versions stay (keep).
// 2.69: own menu entry; all files of a version together (by platform), search, sort (project / newest / A–Z / most loaded) and
// platform filter; guests see everything, files open the login first.
let DLT = null;
const DLV = { q: '', sort: 'project', pf: '' };
try { const o = JSON.parse(localStorage.getItem('n8.dl.view') || '{}'); if (['project', 'new', 'az', 'hits'].includes(o.sort)) DLV.sort = o.sort; } catch (e) { }
function dlMatch(d) {
    if (DLV.pf && (d.platform || '') !== DLV.pf) return false;
    if (!DLV.q) return true;
    const q = DLV.q.toLowerCase();
    return [d.title, d.description, d.version, d.filename, d.project, t(DLPF[d.platform] || ''), t(DLCAT[d.category] || '')].some(x => String(x || '').toLowerCase().includes(q));
}
function renderDownloads() {
    document.querySelector('.portal-news').classList.remove('paper');
    const ph = document.querySelector('.pn-head'); if (ph) ph.style.display = 'none';   // 2.69: no news headline over the download center
    const proj = (location.pathname.match(/^\/downloads\/([a-z0-9]+)/) || [])[1] || '';
    const all = (DLT && DLT.projects) || [], keep = (DLT && DLT.keep) || 0;
    const pid = p => p.id || 'allgemein', shown = proj ? all.filter(p => pid(p) === proj) : all;
    const chips = all.length > 1 ? `<nav class="ps-dl-chips"><a href="/downloads" class="${proj ? '' : 'on'}">🗂️ ${esc(t('All projects'))}</a>${all.map(p =>
        `<a href="/downloads/${esc(pid(p))}" class="${pid(p) === proj ? 'on' : ''}" translate="no">${p.logo ? `<img src="${esc(p.logo)}" alt="">` : '📦'} ${esc(t(p.title))} <span class="n">${p.count}</span></a>`).join('')}</nav>` : '';
    const items = shown.flatMap(p => p.parts.flatMap(pt => pt.items));
    const pfs = Object.keys(DLPF).filter(k => items.some(d => d.platform === k));
    const tools = items.length ? `<div class="ps-dl-tools">
        <input type="search" id="dlQ" placeholder="🔎 ${esc(t('Search downloads …'))}" value="${esc(DLV.q)}" aria-label="${esc(t('Search downloads …'))}">
        <label class="ps-dl-sort">${esc(t('Sort'))} <select id="dlSort">${[['project', '🗂️ ' + t('By project')], ['new', '🆕 ' + t('Newest first')], ['az', '🔤 ' + t('A–Z')], ['hits', '🔥 ' + t('Most downloaded')]]
            .map(([k, l]) => `<option value="${k}"${DLV.sort === k ? ' selected' : ''}>${esc(l)}</option>`).join('')}</select></label>
        ${pfs.length > 1 ? `<div class="ps-dl-pfs" role="group" aria-label="${esc(t('Platform'))}"><button type="button" data-pf="" class="${DLV.pf ? '' : 'on'}">${esc(t('All platforms'))}</button>${pfs.map(p =>
            `<button type="button" data-pf="${esc(p)}" class="${DLV.pf === p ? 'on' : ''}">${esc(t(DLPF[p] || p))}</button>`).join('')}</div>` : ''}</div>` : '';
    const guest = DLT && DLT.files_locked && items.some(d => d.kind === 'file')
        ? `<div class="ps-dl-guest">🔒 ${esc(t('Links can be used by everybody – files stored here can be downloaded after logging in.'))} <button type="button" class="btn small primary" data-dl-login="">${esc(t('Log in'))}</button></div>` : '';
    const vrow = (g, first) => `<div class="ps-dl-vg${first ? ' ps-dl-new' : ''}">${g.version ? `<div class="ps-dl-vh"><span class="ps-dl-ver" translate="no">${esc(g.version)}</span>${first ? `<span class="ps-dl-tag">${esc(t('newest'))}</span>` : ''}${g.updated_at ? `<span class="dim">${esc(fmtDate(g.updated_at))}</span>` : ''}</div>` : ''}
        <div class="ps-dl-list">${g.items.map(d => dlItem(d, first)).join('')}</div></div>`;
    const part = (pt, pr) => {
        const vs = (pt.versions || pt.items.map(d => ({ version: d.version, items: [d] }))).map(g => ({ ...g, items: g.items.filter(dlMatch) })).filter(g => g.items.length);
        if (!vs.length) return '';
        const [head, ...rest] = vs;
        return `<section class="ps-dl-part"><h4>${esc(t(DLCAT[pt.id] || pt.title))}${keep && pr.id ? ` <span class="dim">· ${esc(t('the last'))} ${keep} ${esc(t('versions'))}</span>` : ''}</h4>
            ${vrow(head, true)}
            ${rest.length ? `<details class="ps-dl-older"${proj || DLV.q || DLV.pf ? ' open' : ''}><summary>${esc(t('Older versions'))} (${rest.length})</summary>${rest.map(g => vrow(g, false)).join('')}</details>` : ''}</section>`;
    };
    let body;
    if (DLV.sort === 'project') {
        const secs = shown.map(p => ({ p, html: p.parts.map(x => part(x, p)).join('') })).filter(x => x.html);
        body = secs.map(({ p, html }) => `<section class="ps-dl-proj" id="p-${esc(pid(p))}">
            <header>${p.logo ? `<img src="${esc(p.logo)}" alt="">` : '<span class="ps-dl-ic">📦</span>'}<h3 translate="no">${esc(t(p.title))}</h3><span class="dim">${p.count} ${esc(t(p.count === 1 ? 'download' : 'downloads'))}</span>
            <a class="ps-dl-perma" href="/downloads/${esc(pid(p))}" title="${esc(t('Only this project'))}">↗</a></header>
            <div class="ps-dl-parts">${html}</div></section>`).join('');
    } else {
        const cmp = { new: (a, b) => (b.updated_at || 0) - (a.updated_at || 0), hits: (a, b) => (b.hits || 0) - (a.hits || 0) || (b.updated_at || 0) - (a.updated_at || 0),
            az: (a, b) => String(t(a.project)).localeCompare(String(t(b.project)), N8Kit.locale()) || a.title.localeCompare(b.title, N8Kit.locale(), { numeric: true }) }[DLV.sort];
        const flat = items.filter(dlMatch).sort(cmp);
        body = flat.length ? `<div class="ps-dl-list ps-dl-flat">${flat.map(d => dlItem(d, true)).join('')}</div>` : '';
    }
    $('newsList').innerHTML = `<article class="card news-full ps-dlc"><a class="btn small back" href="${esc((P.info && P.info.news_url) || '/portal')}">← ${esc(t('All news'))}</a>
        <h2>⬇️ ${esc(t('Download center'))}</h2>${guest}${chips}${tools}<div id="dlBody">${body || `<div class="dim ps-dl-none">${esc(t(items.length ? 'Nothing found.' : 'No downloads yet.'))}</div>`}</div></article>`;
    $('moreBtn').hidden = true; if ($('catFilter')) $('catFilter').hidden = true;
}
// 📦 2.73: N8-Software – installation guides; the page itself is drawn by n8-software.js
async function renderSoftware() {
    document.querySelector('.portal-news').classList.remove('paper');
    const ph = document.querySelector('.pn-head'); if (ph) ph.style.display = 'none';
    $('moreBtn').hidden = true; if ($('catFilter')) $('catFilter').hidden = true;
    const pid = (location.pathname.match(/^\/software\/([a-z0-9]+)/) || [])[1] || '';
    try {
        const sw = await api('/api/portal/software');
        N8Software.render($('newsList'), sw, sw.products.some(p => p.id === pid) ? pid : '', P.info && P.info.news_url);
    } catch (e) { $('newsList').innerHTML = `<div class="card empty">⚠️ ${esc(e.message)}</div>`; }
}
function rerenderDownloads(focusQ) {
    renderDownloads();
    if (focusQ && $('dlQ')) { const q = $('dlQ'); q.focus(); q.setSelectionRange(q.value.length, q.value.length); }
}
$('newsList').addEventListener('input', e => { if (e.target.id === 'dlQ') { DLV.q = e.target.value.trim(); rerenderDownloads(true); } });
$('newsList').addEventListener('change', e => {
    if (e.target.id !== 'dlSort') return;
    DLV.sort = e.target.value; try { localStorage.setItem('n8.dl.view', JSON.stringify({ sort: DLV.sort })); } catch (x) { }
    rerenderDownloads();
});
// a 🔒 file (also in the side box) or the login button of the hint: log in, then the download starts
document.addEventListener('click', e => {
    const pf = e.target.closest('.ps-dl-pfs button');
    if (pf) { DLV.pf = pf.dataset.pf; rerenderDownloads(); return; }
    const l = e.target.closest('[data-dl-login]');
    if (!l) return;
    e.preventDefault();
    const to = l.dataset.dlLogin;
    portalLogin(to || '', to ? t('Log in to download this file.') : '');
});
// /dl/<id> sends guests here with ?login=<id> – the login opens right away
(() => {
    const m = location.search.match(/[?&]login=(\d+)/);
    if (!m || !location.pathname.startsWith('/downloads')) return;
    history.replaceState(null, '', location.pathname);
    const go = () => (window.N8Kit && N8Kit.login ? portalLogin('/dl/' + m[1], t('Log in to download this file.')) : setTimeout(go, 200));
    setTimeout(go, 300);
})();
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
    BEACON.n = m ? +m[1] : 0; BEACON.a = m ? 'article' : location.pathname.startsWith('/downloads') ? 'downloads' : location.pathname.startsWith('/software') ? 'software' : 'portal';
    BEACON.since = document.hidden ? 0 : Date.now();
    setInterval(() => { if (!document.hidden) beaconTime('ping'); }, 30000);
    document.addEventListener('visibilitychange', () => { if (document.hidden) beaconTime('leave'); else BEACON.since = Date.now(); });
    window.addEventListener('pagehide', () => beaconTime('leave'));
}
let NEWS_SIG = '';
async function load(append, quiet) {
    const m = location.pathname.match(/^\/news\/(\d+)/);
    try {
        const [branding, d] = await Promise.all([P.info ? null : api('/api/branding').catch(() => null),
            m ? api(`/api/portal/news/${m[1]}`) : api(`/api/portal?offset=${P.offset}&category=${encodeURIComponent(P.category)}`)]);
        if (branding) applyTheme(branding.theme);
        P.info = d;
        if (!quiet) renderHeader(d);
        if (location.pathname.startsWith('/downloads')) {
            renderHero(d); setSide(d, true); paintSide();
            await loadDownloads(); renderDownloads();
        } else if (location.pathname.startsWith('/software')) {      // 📦 2.73: N8-Software (n8-software.js)
            renderHero(d); setSide(d, true); paintSide();
            if (!quiet) await renderSoftware();
        } else if (m) {
            const s = await api('/api/portal?offset=0').catch(() => null);
            if (s) { P.info = { ...s, ...d }; renderHero(P.info); setSide(s, true); paintSide(); }
            renderArticle(d.item);
        } else {
            renderHero(d); setSide(d, true); paintSide(); if (!quiet) renderCats(d);
            const items = append ? P.items.concat(d.news) : d.news, sig = JSON.stringify([items, d.total]);
            if (!quiet || sig !== NEWS_SIG) { P.items = items; P.total = d.total; renderList(); }   // ⚡ 2.59: the news list only when something changed
            NEWS_SIG = sig;
        }
    } catch (e) {
        if (!quiet) $('newsList').innerHTML = `<div class="card empty">⚠️ ${esc(e.message)}</div>`;
    }
}
async function loadLinks() {
    try {
        const d = await api('/api/links');
        $('linksMenu').classList.toggle('hidden', !d.enabled);
        $('linksMenu').querySelector('.links-label').textContent = d.label || '🔗 Links';
        $('linksPop').innerHTML = (d.links || []).map(x => `<a role="menuitem" ${x.new_tab ? 'target="_blank" rel="noopener noreferrer"' : ''} href="${esc(x.url)}">
            <span class="site-icon-wrap"><span class="site-icon-fallback">${esc(x.icon || '🔗')}</span>${x.logo ? `<img src="${esc(x.logo)}" alt="" data-err="remove">` : x.site_icon && x.site_icon_url ? `<img src="${esc(x.site_icon_url)}" alt="" data-err="remove">` : ''}</span><span>${esc(x.label)}</span></a>`).join('')
            || `<div class="links-loading">${esc(t('No links configured.'))}</div>`;
    } catch (e) { $('linksMenu').classList.add('hidden'); }
}
$('linksMenu').querySelector('.links-trigger').addEventListener('click', e => { e.stopPropagation(); $('linksMenu').classList.toggle('open'); });
document.addEventListener('click', e => { if (!$('linksMenu').contains(e.target)) $('linksMenu').classList.remove('open'); });
$('catFilter').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; P.category = b.dataset.c; P.offset = 0; load(false); });
$('moreBtn').addEventListener('click', () => { P.offset = P.items.length; load(true); });
$('newsList').addEventListener('click', e => { const c = e.target.closest('.news-card, .news-row, .news-item'); if (c) location.href = '/news/' + c.dataset.id; });
$('newsList').addEventListener('keydown', e => { const c = e.target.closest('.news-card, .news-row, .news-item'); if (c && e.key === 'Enter') location.href = '/news/' + c.dataset.id; });
window.addEventListener('n8:lang', () => load(false));
load(false).then(liveOpen); loadLinks(); loadDownloads(); startBeacon();
// news: asked every 2 minutes – the widgets come live over the stream
setInterval(() => { if (!location.pathname.startsWith('/news/') && !location.pathname.startsWith('/downloads') && !location.pathname.startsWith('/software') && !document.hidden && P.offset === 0) load(false, true); }, 120000);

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
