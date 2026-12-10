/* frn_adn web interface. No build step, no external libraries. */
'use strict';

const $ = id => document.getElementById(id);
const S = { info: null, me: null, live: null, ws: null, wsOk: false, services: {}, liveRoom: (() => { try { return localStorage.getItem('frnadn.liveRoom') || 'all'; } catch (e) { return 'all'; } })(), tab: 'live',
            stats: { range: 'today', metric: 'duration', data: null, slots: {} },
            admin: { tab: 'server', frn: null, room: null, logs: [], aclClients: [], linkItems: [], linkSettings: null, palettes: {} }, chat: { room: 'all', entries: [] } };

// ---------------------------------------------------------------- helpers
function esc(v) { return String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }
async function api(method, url, body) {
    const opt = { method, credentials: 'same-origin', headers: { 'X-N8': '1' } };
    if (body !== undefined) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
    const r = await fetch(url, opt);
    let j = {};
    try { j = await r.json(); } catch (e) {}
    if (!r.ok) { const err = new Error(j.error || r.statusText); err.status = r.status; throw err; }
    return j;
}
function fmtDur(s, short) {
    s = Math.round(s || 0);
    if (s < 60) return `${s} s`;
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
    if (h) return short ? `${h} h${m ? ' ' + m + ' m' : ''}` : `${h} h ${m} m`;
    return short || !sec ? `${m} m` : `${m} m ${sec} s`;
}
function fmtClock(sec) { sec = Math.max(0, Math.floor(sec)); return `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`; }
function fmtTime(ts) { return new Date(ts * 1000).toLocaleTimeString(N8Kit.locale(), { hour: '2-digit', minute: '2-digit', second: '2-digit' }); }
function fmtDate(ts) { return ts ? new Date(ts * 1000).toLocaleString(N8Kit.locale(), { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : '–'; }
function ago(ts) {
    const d = Date.now() / 1000 - ts;
    if (d < 60) return 'just now'; if (d < 3600) return `${Math.floor(d / 60)} min ago`;
    if (d < 86400) return `${Math.floor(d / 3600)} h ago`; return fmtDate(ts);
}
function since(ts) { if (!ts) return ''; const d = Date.now() / 1000 - ts; return d < 60 ? 'now' : d < 3600 ? `${Math.floor(d / 60)} min` : d < 86400 ? `${Math.floor(d / 3600)} h ${Math.floor((d % 3600) / 60)} m` : `${Math.floor(d / 86400)} d`; }
function fmtBytes(b) { if (b == null) return '–'; const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = 0; while (b >= 1024 && i < 4) { b /= 1024; i++; } return `${b.toFixed(b < 10 && i ? 1 : 0)} ${u[i]}`; }
function num(n) { return Number(n || 0).toLocaleString(N8Kit.locale()); }
function initials(c) { return esc((c || '?').replace(/[^A-Za-z0-9]/g, '').replace(/^([A-Z]{1,2}\d)/, '').slice(0, 2).toUpperCase() || (c || '?').slice(0, 2)); }
function hashStr(s) { let h = 0; for (const ch of String(s || '')) h = (h * 31 + ch.charCodeAt(0)) | 0; return Math.abs(h); }
function avatarColor(call) { const h = (hashStr(call) * 47) % 360; return `linear-gradient(135deg, hsl(${h} 70% 50%), hsl(${(h + 40) % 360} 75% 42%))`; }
// ---------------------------------------------------------------- client software avatars
// Own drawings (not the brand logos): a badge with the type name or a symbol. Admins can upload
// their own image per kind (Admin → Theme → Client logos); those come from /client-logos/<key>.
const SW_STYLE = {
    dmr:       { t: 'DMR', c: ['#2f6bff', '#1b2f8f'] },
    zello:     { g: 'walkie', t: 'Z', c: ['#ffb020', '#c2570c'] },
    svxlink:   { t: 'SVX', c: ['#22b35e', '#0f5a31'] },
    echolink:  { t: 'EL', c: ['#18a0d8', '#174a8c'] },
    allstar:   { t: 'ASL', c: ['#9a4dff', '#4a1d96'] },
    c4fm:      { t: 'YSF', c: ['#10b3a3', '#0f4f4a'] },
    dstar:     { t: 'D★', c: ['#6366f1', '#2e2a85'] },
    m17:       { t: 'M17', c: ['#f0503a', '#8a1c12'] },
    teamspeak: { g: 'headset', c: ['#7b8aa3', '#2b3446'] },
    crosslink: { g: 'link', c: ['#16c2d8', '#145d74'] },
    gateway:   { g: 'antenna', c: ['#3ccf6e', '#16622f'] },
    pc:        { g: 'monitor', c: ['#7c83ff', '#3b3a9e'] },
    parrot:    { g: 'echo', c: ['#30d158', '#0a84ff'] },
};
const SW_GLYPH = {
    walkie: '<rect x="20" y="22" width="22" height="32" rx="5" fill="none" stroke="#fff" stroke-width="4"/><path d="M26 22V9" stroke="#fff" stroke-width="4" stroke-linecap="round"/><path d="M26 31h10M26 37h10" stroke="#fff" stroke-width="3" stroke-linecap="round"/>',
    headset: '<path d="M15 38v-6a17 17 0 0 1 34 0v6" fill="none" stroke="#fff" stroke-width="4"/><rect x="12" y="36" width="9" height="14" rx="3" fill="#fff"/><rect x="43" y="36" width="9" height="14" rx="3" fill="#fff"/>',
    link: '<rect x="9" y="25" width="26" height="14" rx="7" fill="none" stroke="#fff" stroke-width="4"/><rect x="29" y="25" width="26" height="14" rx="7" fill="none" stroke="#fff" stroke-width="4"/>',
    antenna: '<path d="M32 26v28M24 54h16" stroke="#fff" stroke-width="4" stroke-linecap="round"/><circle cx="32" cy="22" r="4" fill="#fff"/><path d="M21 13a16 16 0 0 0 0 18M43 13a16 16 0 0 1 0 18" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round"/>',
    monitor: '<rect x="11" y="15" width="42" height="27" rx="4" fill="none" stroke="#fff" stroke-width="4"/><path d="M32 42v8M22 51h20" stroke="#fff" stroke-width="4" stroke-linecap="round"/>',
    echo: '<path d="M18 22h18a10 10 0 0 1 0 20H26l-8 7v-7" fill="none" stroke="#fff" stroke-width="4" stroke-linejoin="round"/><path d="M42 27a8 8 0 0 1 0 10M47 23a14 14 0 0 1 0 18" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/>',
};
const SW_LABEL = { dmr: 'DMR', zello: 'Zello', svxlink: 'SvxLink', echolink: 'EchoLink', allstar: 'AllStar', c4fm: 'C4FM / YSF', dstar: 'D-STAR', m17: 'M17',
                   teamspeak: 'TeamSpeak / Mumble', crosslink: 'Crosslink', gateway: 'Gateway (radio)', pc: 'PC / app', parrot: 'Parrot / echo test' };
const SW_SVG = {};
function swSvg(key) {
    if (SW_SVG[key]) return SW_SVG[key];
    const st = SW_STYLE[key] || SW_STYLE.pc;
    const id = 'g' + key;
    const text = st.t && !st.g ? `<text x="32" y="${st.t.length > 2 ? 40 : 42}" text-anchor="middle" font-family="Inter,Arial,sans-serif" font-weight="800" font-size="${st.t.length > 2 ? 20 : 25}" fill="#fff">${st.t}</text>` : '';
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${st.c[0]}"/><stop offset="1" stop-color="${st.c[1]}"/></linearGradient></defs>`
        + `<rect width="64" height="64" fill="url(#${id})"/>${st.g ? SW_GLYPH[st.g] : ''}${text}</svg>`;
    return (SW_SVG[key] = 'data:image/svg+xml,' + encodeURIComponent(svg));
}
function avatar(call, cls, sw) {
    if (sw && SW_STYLE[sw]) {
        const own = S.clientLogos && S.clientLogos[sw];
        const src = own ? `/client-logos/${sw}?v=${own}` : swSvg(sw);
        return `<span class="avatar sw ${cls || ''}" title="${esc(SW_LABEL[sw] || sw)}"><img src="${src}" alt="${esc(SW_LABEL[sw] || sw)}" data-err="src" data-src="${swSvg(sw)}"></span>`;
    }
    return `<span class="avatar ${cls || ''}" style="background:${avatarColor(call)}">${initials(call)}</span>`;
}
async function loadClientLogos() {
    try { const d = await api('GET', '/api/client-logos'); S.clientLogos = Object.fromEntries(d.kinds.filter(k => k.own).map(k => [k.key, k.own])); }
    catch (e) { S.clientLogos = {}; }
}
// 2.46: role from the server response (AL) – live list, station window and directory
function roleOf(c) {
    if (!c) return '';
    if (c.role !== undefined) return c.role || '';
    return { OWNER: 'owner', NETOWNER: 'netowner', ADMIN: 'admin' }[c.access] || '';
}
// 2.77: one badge per role – same symbols and colours as the N8-Client (server owner, room owner, admin); a granted or removed
// admin right shows at once but stays faint until the FRN server wrote it into its admin list (role_pending)
const ROLE_LABEL = { owner: ['👑', 'Server owner'], netowner: ['⭐', 'Room owner'], admin: ['🛡️', 'Admin'] };
function roleBadge(c) {
    const r = roleOf(c), x = ROLE_LABEL[r];
    const p = c && c.role_pending, t = x ? x[1] + (p ? ' – waiting for the server' : '') : '';
    return x ? `<span class="role-badge ${r}${p ? ' pending' : ''}" title="${esc(t)}" aria-label="${esc(t)}">${x[0]}</span>` : '';
}
function rolePill(c) {
    const r = roleOf(c), x = ROLE_LABEL[r];
    return x ? `<span class="pill role-pill ${r}${c && c.role_pending ? ' pending' : ''}">${x[0]} ${esc(x[1])}</span>` : '';
}
// 2.46: station uses the N8-Client (registered itself via POST /api/n8/hello)
const N8_OS = { windows: 'Windows', macos: 'macOS', linux: 'Linux', android: 'Android', ios: 'iOS', web: 'Web' };
const N8_MODE = { client: 'Client', crosslink: 'Crosslink', gateway: 'Gateway' };
function n8Text(a) {
    if (!a) return '';
    return [`${a.name || 'N8-Client'} ${a.version || ''}`.trim(), N8_OS[a.os] || '', a.mode && a.mode !== 'client' ? N8_MODE[a.mode] || '' : ''].filter(Boolean).join(' · ');
}
function n8Badge(c) {
    return c && c.app ? `<img class="n8c-badge" src="/static/n8logos/n8-client-badge.png" alt="N8" title="${esc(n8Text(c.app))}">` : '';
}
async function renderClientLogoAdmin() {
    const el = $('clientLogoAdmin'); if (!el) return;
    let d; try { d = await api('GET', '/api/client-logos'); } catch (e) { el.innerHTML = `<div class="notice-box">⚠️ ${esc(e.message)}</div>`; return; }
    el.innerHTML = `<h3>📡 Client logos</h3>
        <p class="subt">Stations show the software or network they come from as their avatar – detected from band, description and client type (crosslink, gateway, PC).
        The built-in pictures are simple badges. You can replace each one with your own image (PNG, JPEG, WebP, GIF, ICO or plain SVG, max. 512 KB) –
        for example an official logo, if you are allowed to use it.</p>
        <div class="cl-grid">${d.kinds.map(k => `<div class="cl-item">
            <span class="avatar sw"><img src="${k.own ? `/client-logos/${k.key}?v=${k.own}` : swSvg(k.key)}" alt=""></span>
            <div class="cl-txt"><b>${esc(k.label)}</b><small>${k.own ? 'own image' : 'built-in'}</small></div>
            <label class="btn small">⬆️<input type="file" hidden accept="image/png,image/jpeg,image/webp,image/gif,image/svg+xml,.ico" data-change="uploadClientLogo" ${ACT(String(k.key), '@this')}></label>
            ${k.own ? `<button class="btn small" title="Back to the built-in picture" data-click="deleteClientLogo" ${ACT(String(k.key))}>↺</button>` : ''}</div>`).join('')}</div>`;
}
async function uploadClientLogo(key, input) {
    const f = input.files && input.files[0]; if (!f) return;
    if (f.size > 512 * 1024) { toast('The image must be smaller than 512 KB.', true); return; }
    try { await api('POST', `/api/admin/client-logos/${key}`, { data: await readFileData(f) }); toast('Logo saved.'); await loadClientLogos(); renderClientLogoAdmin(); renderAllLive(); }
    catch (e) { toast(e.message, true); }
}
async function deleteClientLogo(key) {
    try { await api('DELETE', `/api/admin/client-logos/${key}`); toast('Built-in picture again.'); await loadClientLogos(); renderClientLogoAdmin(); renderAllLive(); }
    catch (e) { toast(e.message, true); }
}
function renderAllLive() { try { renderRooms(); renderFunk(); renderLH(); } catch (e) { /* not on the live tab yet */ } }
const FLAGS = { germany: 'DE', deutschland: 'DE', austria: 'AT', 'österreich': 'AT', switzerland: 'CH', schweiz: 'CH', netherlands: 'NL', niederlande: 'NL',
    holland: 'NL', belgium: 'BE', belgien: 'BE', luxembourg: 'LU', luxemburg: 'LU', france: 'FR', frankreich: 'FR', italy: 'IT', italien: 'IT',
    spain: 'ES', spanien: 'ES', portugal: 'PT', poland: 'PL', polen: 'PL', 'czech republic': 'CZ', czechia: 'CZ', tschechien: 'CZ', denmark: 'DK',
    'dänemark': 'DK', sweden: 'SE', schweden: 'SE', norway: 'NO', norwegen: 'NO', finland: 'FI', finnland: 'FI', 'united kingdom': 'GB', uk: 'GB',
    england: 'GB', scotland: 'GB', ireland: 'IE', irland: 'IE', hungary: 'HU', ungarn: 'HU', slovakia: 'SK', slowakei: 'SK', slovenia: 'SI',
    croatia: 'HR', kroatien: 'HR', romania: 'RO', rumänien: 'RO', bulgaria: 'BG', greece: 'GR', griechenland: 'GR', turkey: 'TR', 'türkei': 'TR',
    russia: 'RU', russland: 'RU', ukraine: 'UA', usa: 'US', 'united states': 'US', canada: 'CA', kanada: 'CA', australia: 'AU', brazil: 'BR',
    serbia: 'RS', lithuania: 'LT', latvia: 'LV', estonia: 'EE', iceland: 'IS', malta: 'MT', cyprus: 'CY', liechtenstein: 'LI' };
function flag(country) {
    const c = (country || '').trim(); if (!c) return '';
    const iso = /^[A-Z]{2}$/.test(c) ? c : FLAGS[c.toLowerCase()];
    if (!iso) return '';
    return `<span class="flag" title="${esc(c)}">${String.fromCodePoint(...[...iso].map(ch => 0x1F1E6 + ch.charCodeAt(0) - 65))}</span>`;
}
function isRadio(c) { return Number(c.client) === 1 || /MHz|kHz|\bFM\b|PMR|CB|Relais|Repeater/i.test(c.band || ''); }
function bandHtml(c) { if (!c.band) return ''; return `<span class="band" title="${esc(c.band)}">${isRadio(c) ? '📻' : '💻'} <span class="band-txt">${esc(c.band.length > 22 ? c.band.slice(0, 21) + '…' : c.band)}</span></span>`; }
function place(c) { return [c.city, c.country && !flag(c.country) ? c.country : ''].filter(Boolean).join(', '); }
function toast(msg, bad) {
    const t = document.createElement('div');
    t.className = 'chip ' + (bad ? 'bad' : 'ok');
    t.style.cssText = 'position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:4000;box-shadow:0 10px 30px rgba(0,0,0,.4);max-width:90vw;white-space:normal';
    t.textContent = msg; document.body.appendChild(t); setTimeout(() => t.remove(), bad ? 6000 : 3200);
}
async function loadPublicLinks() {
    try {
        const d = await api('GET', '/api/links');
        const pop = $('linksPop');
        if (!pop) return;
        $('linksMenu').classList.toggle('hidden', !d.enabled || d.style === 'bar');
        $('linksBar').hidden = !d.enabled || d.style !== 'bar';
        $('linksMenu').querySelector('.links-label').textContent = d.label || '🔗 Links';
        const markup = (d.links || []).map(x => `<a ${x.new_tab && !x.url.startsWith('#') ? 'target="_blank" rel="noopener noreferrer"' : ''} href="${esc(x.url)}">${linkSiteIcon(x)}<span>${esc(x.label)}</span></a>`).join('');
        pop.innerHTML = markup ? markup.replaceAll('<a ', '<a role="menuitem" ') : '<div class="links-loading">No links configured.</div>';
        $('linksBar').innerHTML = markup;
        document.querySelectorAll('#linksPop img, #linksBar img').forEach(bindSiteIcon);
    } catch (e) { const pop = $('linksPop'); if (pop) pop.innerHTML = '<div class="links-loading">Links unavailable.</div>'; }
}
function bindSiteIcon(img) {
    img.addEventListener('error', () => {
        const tries = Number(img.dataset.retry || 0);
        if (tries >= 2) { img.remove(); return; }
        img.dataset.retry = String(tries + 1);
        setTimeout(() => { if (img.isConnected) img.src = img.src.split('?')[0] + '?retry=' + img.dataset.retry; }, 3500);
    });
}
function linkSiteIcon(item) {
    const fallback = `<span class="site-icon-fallback">${esc(item.icon || '🔗')}</span>`;
    return `<span class="site-icon-wrap">${fallback}${item.logo ? `<img src="${esc(item.logo)}" alt="">` : item.site_icon && item.site_icon_url ? `<img src="${esc(item.site_icon_url)}" alt="">` : ''}</span>`;
}
function toggleLinks(ev) {
    ev.stopPropagation();
    const menu = $('linksMenu'); menu.classList.toggle('open');
    menu.querySelector('.links-trigger')?.setAttribute('aria-expanded', menu.classList.contains('open') ? 'true' : 'false');
    if (menu.dataset.bound !== '1') { menu.dataset.bound = '1'; document.addEventListener('click', e => { if (!menu.contains(e.target)) menu.classList.remove('open'); }); }
}
function rgba(hex, alpha) {
    const n = parseInt(String(hex || '').slice(1), 16);
    if (!/^#[0-9a-f]{6}$/i.test(hex || '') || !Number.isFinite(n)) return `rgba(90,200,250,${alpha})`;
    return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${alpha})`;
}
function darken(hex, factor) {
    const n = parseInt(String(hex || '').slice(1), 16);
    if (!/^#[0-9a-f]{6}$/i.test(hex || '') || !Number.isFinite(n)) return '#070b17';
    return '#' + [n >> 16, (n >> 8) & 255, n & 255].map(x => Math.round(x * factor).toString(16).padStart(2, '0')).join('');
}
// Colours come from the shared N8 Theme 2 engine (static/n8-theme.js); the --theme-*/--user-* variables
// of this stylesheet are derived from the same colours.
function applyTheme(theme) {
    const r = N8Theme.apply(theme || {});
    const c = r.colors, light = r.light, root = document.documentElement;
    const panelSolid = light ? '#ffffff' : '#141a2e';
    const set = (k, v) => root.style.setProperty(k, v);
    set('--user-accent', c.accent); set('--user-text', c.text); set('--user-muted', rgba(c.text, light ? .68 : .64));
    set('--theme-accent-soft', rgba(c.accent, .18));
    set('--theme-accent-border', rgba(c.accent, .38));
    set('--theme-accent-focus', rgba(c.accent, .62));
    set('--theme-accent-shadow', rgba(c.accent, .16));
    set('--theme-accent-glow', rgba(c.accent, .35));
    set('--theme-input-bg', light ? 'rgba(255,255,255,.85)' : 'rgba(0,0,0,.28)');
    set('--theme-input-border', rgba(c.text, light ? .18 : .14));
    set('--theme-option-bg', panelSolid);
    set('--theme-popover', light ? 'rgba(255,255,255,.985)' : 'rgba(16,22,40,.985)');
    set('--theme-header', light ? 'rgba(255,255,255,.72)' : 'rgba(20,26,45,.55)');
    return r;
}
function renderFooter(info) {
    const b = (info && info.build) || {};
    const d = b.date ? new Date(b.date) : new Date();
    $('footerYear').textContent = d.getFullYear();
    if (window.N8Legal) N8Legal.footer($('siteFooter'));   // ⚖️ Impressum · Datenschutz (2.53)
    $('ver').textContent = `ADN FRN Server v${(info && info.version) || '?'}${b.commit ? ' (' + b.commit + ')' : ''}`;
    $('footerDate').textContent = b.date ? d.toLocaleDateString(N8Kit.locale(), { day: '2-digit', month: 'short', year: 'numeric' }) : '';
}
function isAdmin() { return S.me && (S.me.role === 'admin' || S.me.role === 'superadmin'); }
function bindSeg(id, fn) {
    $(id).addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; document.querySelectorAll(`#${id} button`).forEach(x => x.classList.toggle('active', x === b)); fn(b.dataset.v); });
}

// ---------------------------------------------------------------- boot
async function boot() {
    try {
        const [info, branding] = await Promise.all([api('GET', '/api/info'), api('GET', '/api/branding')]);
        applyTheme(branding.theme);
        loadClientLogos().then(() => renderAllLive());
        S.info = info; S.me = info.user || null;
        if (info.login_required && !S.me) { renderHeader(); if (!info.setup_needed) openLogin(true); return; }
        renderHeader(); renderUser(); loadPublicLinks();
        if (S.me && S.me.mfa_setup && window.openSecurity) setTimeout(openSecurity, 300);    // 🛡️ 2.58: rule – set up the second factor first
        renderFooter(info);
        const live = await api('GET', '/api/live');
        S.live = live; renderLive();
        connectWS();
        loadToday();
        const h = location.hash.replace('#', '');
        if (document.body.dataset.app === 'mail' && S.info.mail && !h) showTab('mail');      // ✉️ 2.49: /mail opens N8 Mail
        if (h) { const [t, a] = h.split('/'); if (['stats', 'stations', 'chat'].includes(t) || (t === 'mail' && S.info.mail && !S.info.mail.external)) showTab(t); else if ((t === 'admin' || t === 'author') && isAdmin()) showTab(t, a); else if (t === 'account' && S.me) { history.replaceState(null, '', location.pathname); openAccount(); } }
    } catch (e) { console.error(e); setTimeout(boot, 3000); }
}
function renderHeader() {
    const i = S.info || {};
    // Rolle des Servers als Suffix: Auf der NachtSchicht [Master] / [Backup] / [Standalone]
    const role = { master: 'Master', backup: 'Backup', off: 'Standalone' }[i.role] || '';
    $('title').innerHTML = esc(i.title || 'Auf der NachtSchicht') + (role ? ` <span class="title-role role-${esc(i.role)} notranslate" translate="no">[${role}]</span>` : '');
    document.title = (i.title || 'Auf der NachtSchicht') + (role ? ` [${role}]` : '');
    if (document.body.dataset.app === 'mail') {           // ✉️ 2.49: N8 Mail – own name and logo in the ADN-FRN header
        $('title').innerHTML = 'N8 Mail' + (role ? ` <span class="title-role role-${esc(i.role)} notranslate" translate="no">[${role}]</span>` : '');
        document.title = 'N8 Mail · ' + (i.title || 'Auf der NachtSchicht');
    }
    const parts = [i.subtitle, i.address ? `<span class="addr">${esc(i.address)}</span>` : '', i.demo ? 'Demo' : ''].filter(Boolean);
    $('subtitle').innerHTML = parts.map(p => p.startsWith('<') ? p : esc(p)).join(' · ');
    $('tabAdminBtn').classList.toggle('hidden', !isAdmin());
    if ($('tabAuthorBtn')) $('tabAuthorBtn').classList.toggle('hidden', !isAdmin());
    $('tabChatBtn').classList.toggle('hidden', !i.chat);
    if ($('tabMailBtn')) $('tabMailBtn').classList.toggle('hidden', !i.mail);
    if ($('tabMailBtn')) $('tabMailBtn').dataset.ext = (i.mail && i.mail.external) || '';       // 2.80: ✉️ N8M-Groupware elsewhere
    if ($('tabNewsLink')) { $('tabNewsLink').classList.toggle('hidden', !i.portal); if (i.portal) $('tabNewsLink').href = i.portal.url; }
    if ($('tabDownloadsLink')) { $('tabDownloadsLink').classList.toggle('hidden', !i.portal); if (i.portal) $('tabDownloadsLink').href = i.portal.downloads_url || '/downloads'; }   // 2.69
    $('setupBanner').classList.toggle('hidden', !i.setup_needed);
}
// Abstürze (N8 Kit): Hinweisfenster nach der Anmeldung (und beim Laden als Admin), bis die Befunde als gelesen markiert sind
async function checkCrashes(force) {
    if (!isAdmin()) return;
    const d = await N8Kit.sys.crashPopup({ req: api, force, open: () => showTab('admin', 'sys-crashes'),
        onAck: () => { S.crashNew = 0; if (S.tab === 'admin') showAdmin(S.admin.tab); } });
    const n = d ? d.unacked || 0 : 0;
    if (n !== (S.crashNew || 0)) { S.crashNew = n; if (S.tab === 'admin') showAdmin(S.admin.tab); }
}
function renderUser() {
    const el = $('userArea');
    if (isAdmin() && !S.crashChecked) { S.crashChecked = true; setTimeout(() => checkCrashes(), 900); setTimeout(() => window.checkDbcrypt && checkDbcrypt(), 1200); setTimeout(checkLegal, 1500); }
    if (!S.me) S.crashChecked = false;
    // N8 Kit 1.6: 🔐 Login, or avatar + name ▾ (my account, admin, mail, log out) – the same in every N8 system
    const ROLE = { superadmin: 'Superadmin', admin: 'Admin', user: 'User' };
    N8Kit.userMenu(el, S.me && { name: S.me.display_name || S.me.username, role: S.me.role, sub: S.me.display_name ? S.me.username : '' }, {
        btnClass: S.me ? 'btn' : 'btn primary', loginLabel: 'Log in', logoutLabel: 'Log out', roleLabel: S.me && (ROLE[S.me.role] || S.me.role),
        onLogin: () => openLogin(), onLogout: logout,
        items: [
            { icon: '🔑', label: 'My account', onClick: openAccount },
            { icon: '🛡️', label: 'Security & login', onClick: () => window.openSecurity && openSecurity() },
            { icon: '✉️', label: 'Webmail', onClick: () => { if (S.info.mail.external) location.href = S.info.mail.external; else showTab('mail'); }, hidden: !(S.info && S.info.mail) },
            { icon: '⚙️', label: 'Admin', onClick: () => showTab('admin'), hidden: !isAdmin(), sep: true },
        ],
    });
    if (!S.me) return;
    window.dispatchEvent(new Event('n8:login'));   // update notice for admins (N8 Kit)
}

// ---------------------------------------------------------------- modals
// Request an FRN password from the SystemManager (like "Get Password" in the FRN client)
async function openFrnPassword(which) {
    let d = {}; try { d = await api('GET', '/api/admin/frn-password' + (which ? '?for=' + which : '')); } catch (e) { toast(e.message, true); return; }
    S.frnPwFor = d;
    modal(`<h2>📧 Request FRN password${which ? ` – ${which === 'backup' ? 'Backup' : 'Master'}` : ''}</h2>
        ${which && !d.own ? '<div class="notice-box">This account is for the other server: enter e-mail and password there under SystemManager.</div>' : ''}
        <p class="dim" style="margin:0 0 4px">The SystemManager e-mails a password for a new FRN account.</p>
        <p class="dim" style="margin:0 0 4px">Afterwards enter e-mail and password above under SystemManager and save. For a second server use a different name (e.g. “Server Test”) – callsign and name together must be new.</p>
        <p class="dim mono" style="margin:0 0 10px;font-size:12px">${esc(d.host)}:10025</p>
        <form data-submit="sendFrnPassword" data-args="[&quot;@this&quot;]">
            <div class="row"><label>Callsign</label><input name="callsign" value="${esc(d.callsign)}" required></div>
            <div class="row"><label>Name</label><input name="name" value="${esc(d.name)}" required></div>
            <div class="row"><label>E-mail (the password is sent there)</label><input type="email" name="email" value="${esc(d.email)}" required></div>
            <div class="row"><label>Band / channel</label><input name="band" value="${esc(d.band)}" placeholder="PC Only, Crosslink or 438.950FM CTC71.9"></div>
            <div class="row"><label>Description</label><input name="description" value="${esc(d.description)}"></div>
            <div class="row"><label>Country</label><input name="country" value="${esc(d.country)}" required></div>
            <div class="row"><label>City - part</label><input name="city" value="${esc(d.city)}" placeholder="Minden - JO42" required></div>
            <div class="err" id="frnPwErr"></div><div class="notice-box" id="frnPwOk" style="display:none"></div>
            <div class="actions"><button type="button" class="btn" data-click="closeModal">Close</button><button class="btn primary">📧 Request password</button></div>
        </form>`, false, true);
}
async function sendFrnPassword(f) {
    const b = f.querySelector('button.primary'); b.disabled = true; $('frnPwErr').textContent = '';
    try {
        const r = await api('POST', '/api/admin/frn-password', { ...Object.fromEntries(new FormData(f)), use_email: !S.frnPwFor || S.frnPwFor.own !== false });
        const ok = $('frnPwOk'); ok.style.display = ''; ok.textContent = (r.ok ? '✅ ' : '⚠️ ') + r.message;
        if (r.ok) toast('FRN password requested');
    } catch (e) { $('frnPwErr').textContent = e.message; } finally { b.disabled = false; }
}
function modal(html, locked, wide) {
    $('modalRoot').innerHTML = `<div class="overlay" id="ov"><div class="modal ${wide ? 'wide' : ''}">${html}</div></div>`;
    if (!locked) $('ov').addEventListener('click', e => { if (e.target.id === 'ov') closeModal(); });
    if (locked) $('ov').dataset.locked = '1';
}
function closeModal() { $('modalRoot').innerHTML = ''; }
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('ov')?.dataset.locked) closeModal(); });
function openLogin(locked) {
    N8Kit.login.open({
        logo: '/branding/logo', title: (S.info && S.info.title) || 'Auf der NachtSchicht',
        subtitle: locked ? 'This dashboard is private. Please log in.' : 'Log in to manage the FRN server.',
        remember: 'Stay logged in (30 days)', closable: !locked,
        submit: async v => afterLogin(await N8Auth.login(v, '/branding/logo')),     // 🛡️ 2.57: asks for the second factor itself
        passkey: N8Auth.supported() ? async o => afterLogin(await N8Auth.passkeyLogin(o)) : null,
        autofill: N8Auth.supported() ? async rem => { const u = await N8Auth.autofill(rem); if (u) { afterLogin(u); return true; } return false; } : null,
    });
}
function afterLogin(user) {
    S.me = user; closeModal();
    if (S.ws) { const w = S.ws; S.ws = null; try { w.close(); } catch (e) {} }
    setTimeout(boot, 0);
}

async function logout() { await api('POST', '/api/auth/logout', {}); location.hash = ''; location.reload(); }
function openAccount() {
    modal(`<h2>🔑 My account</h2>
        <form data-submit="saveAccount" data-args="[&quot;@this&quot;]">
            <div class="row"><label>Username</label><input type="text" name="username" value="${esc(S.me.username)}" autocomplete="username"></div>
            <div class="row"><label>Current password</label><input type="password" name="old" required autocomplete="current-password"></div>
            <div class="row"><label>New password (min. 10)</label><input type="password" name="new" required minlength="10" autocomplete="new-password"></div>
            <div class="row"><label>Repeat</label><input type="password" name="rep" required minlength="10" autocomplete="new-password"></div>
            <div class="err" id="accErr"></div>
            <div class="actions"><button type="button" class="btn" data-click="closeModal">Cancel</button><button class="btn primary">Save</button></div>
        </form>`);
}
async function saveAccount(f) {
    if (f.new.value !== f.rep.value) { $('accErr').textContent = 'The new passwords differ.'; return; }
    try { await api('POST', '/api/auth/password', { old: f.old.value, new: f.new.value, username: f.username.value.trim() }); closeModal(); toast('Saved. Please log in again.'); setTimeout(() => location.reload(), 1200); }
    catch (e) { $('accErr').textContent = e.message; }
}
function confirmBox(text, okLabel, cls) {
    return new Promise(res => {
        modal(`<h2>${esc(text.title)}</h2><p class="dim">${text.body}</p>
            <div class="actions"><button class="btn" id="cNo">Cancel</button><button class="btn ${cls || 'primary'}" id="cYes">${esc(okLabel)}</button></div>`);
        $('cNo').onclick = () => { closeModal(); res(false); };
        $('cYes').onclick = () => { closeModal(); res(true); };
    });
}

// ---------------------------------------------------------------- 📈 visitors (2.45): time on the page and the tabs
// The server counts the page itself when it delivers it; the page only reports which tab is open (statistics, stations, chat,
// webmail …) and how many seconds it was looked at – sendBeacon, no cookie, the server never stores the IP.
const VB = { a: 'live', since: document.hidden ? 0 : Date.now() };
function vbeacon(t, extra) {
    const body = JSON.stringify({ t, a: VB.a, ...(extra || {}) });
    try { if (!(navigator.sendBeacon && navigator.sendBeacon('/portal/beacon', new Blob([body], { type: 'text/plain' })))) fetch('/portal/beacon', { method: 'POST', body, keepalive: true }); } catch (e) { }
}
function vbeaconTime(kind) {
    if (!VB.since) return;
    const s = Math.round((Date.now() - VB.since) / 1000); VB.since = document.hidden ? 0 : Date.now();
    if (s > 0) vbeacon(kind, { s });
}
function vbeaconTab(tab) {
    const a = tab === 'author' ? 'author' : tab;
    if (!a || a === VB.a) return;
    vbeaconTime('leave'); VB.a = a; vbeacon('tab');
}
setInterval(() => { if (!document.hidden) vbeaconTime('ping'); }, 30000);
document.addEventListener('visibilitychange', () => { if (document.hidden) vbeaconTime('leave'); else VB.since = Date.now(); });
window.addEventListener('pagehide', () => vbeaconTime('leave'));

// ---------------------------------------------------------------- tabs
function showTab(tab, sub) {
    vbeaconTab(tab);
    // ✍️ the authoring system is the admin area with only its own branch (2.41)
    S.authorMode = tab === 'author';
    if (S.authorMode && !(sub && AUTHOR_GROUP().items.some(i => i.id === String(sub).split(':')[0]))) sub = 'author';
    S.tab = tab;
    document.querySelectorAll('#mainTabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
    ['live', 'stats', 'stations', 'chat', 'mail', 'admin'].forEach(t => $('tab-' + t) && $('tab-' + t).classList.toggle('hidden', t !== (tab === 'author' ? 'admin' : tab)));
    document.body.classList.toggle('author-mode', S.authorMode);
    document.body.classList.toggle('on-live', tab === 'live');     // 📟 2.81: auf Live steht „On air“ nur im Funkdisplay
    if (tab === 'live') renderFunk();
    if (tab === 'stats') loadStats();
    if (tab === 'mail' && window.loadWebmail) loadWebmail();
    n8MailBrand(tab === 'mail');
    if (tab === 'stations') loadDirectory();
    if (tab === 'chat') loadChat();
    if (tab === 'admin' || tab === 'author') showAdmin(sub || (tab === 'author' ? 'author' : S.admin.tab));
    history.replaceState(null, '', tab === 'live' ? location.pathname : '#' + tab + (tab === 'admin' || tab === 'author' ? '/' + (sub || S.admin.tab) : ''));
    hideTip();
}
// ✉️ 2.49: in the Mail tab the browser tab shows N8 Mail (icon set of N8 Mail), elsewhere the site icon again
function n8MailBrand(on) {
    const links = [...document.querySelectorAll('link[rel="icon"], link[rel="apple-touch-icon"]')];
    links.forEach(l => { if (!l.dataset.orig) l.dataset.orig = l.getAttribute('href'); });
    const set = { 'favicon.ico': l => l.rel === 'icon' && !l.sizes.length, 'favicon-32.png': l => l.getAttribute('sizes') === '32x32', 'favicon-16.png': l => l.getAttribute('sizes') === '16x16',
        'apple-touch-icon.png': l => l.rel === 'apple-touch-icon' };
    links.forEach(l => {
        const f = Object.keys(set).find(k => set[k](l));
        l.setAttribute('href', on && f ? '/static/n8logos/icons/mail/' + f : l.dataset.orig);
    });
    if (document.body.dataset.app === 'mail') return;
    if (!document.body.dataset.title) document.body.dataset.title = document.title;
    if (on) { if (!document.title.startsWith('N8 Mail')) { document.body.dataset.title = document.title; document.title = 'N8 Mail · ' + document.title; } }
    else if (document.title.startsWith('N8 Mail · ')) document.title = document.title.slice(10);
}
$('mainTabs').addEventListener('click', e => { const b = e.target.closest('button[data-tab]'); if (b && b.dataset.ext) { location.href = b.dataset.ext; return; } if (b) showTab(b.dataset.tab); });

// ---------------------------------------------------------------- websocket
function connectWS() {
    const ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
    S.ws = ws;
    ws.onopen = () => { S.wsOk = true; renderChips(); };
    ws.onclose = () => { S.wsOk = false; renderChips(); setTimeout(() => { if (S.ws === ws) connectWS(); }, 3000); };
    ws.onmessage = m => { try { onEvent(JSON.parse(m.data)); } catch (e) { console.error(e); } };
}
let todayT = null, heardT = null;
function onEvent(ev) {
    switch (ev.type) {
        case 'hello': S.live = ev.live; renderLive(); break;
        case 'room': {
            if (!S.live) return;
            const i = S.live.rooms.findIndex(r => r.name === ev.room.name);
            if (i >= 0) S.live.rooms[i] = ev.room; else S.live.rooms.push(ev.room);
            renderRooms(); renderFunk(); renderChips(); break;
        }
        case 'rooms': if (S.live) { S.live.rooms = ev.rooms; renderLive(); } break;
        case 'heard':
            if (S.live) { S.live.last_heard.unshift(ev.entry); S.live.last_heard.length = Math.min(S.live.last_heard.length, 40); renderLH(ev.entry.id); renderFunk(); }
            clearTimeout(todayT); todayT = setTimeout(() => { loadToday(); if (S.tab === 'stats') loadStats(); }, 1500);
            break;
        case 'heard_update': clearTimeout(heardT); heardT = setTimeout(async () => { S.live = await api('GET', '/api/live'); renderLive(); }, 800); break;
        case 'visit': if (S.live) { S.live.visits.unshift(ev.entry); S.live.visits.length = Math.min(S.live.visits.length, 25); renderFeed(true); } break;
        case 'chat': S.chat.entries.unshift(ev.entry); if (S.tab === 'chat') renderChat(); break;
        case 'chat_deleted': S.chat.entries = S.chat.entries.filter(x => x.id !== ev.id); if (S.tab === 'chat') renderChat(); break;
        case 'chat_cleared': if (S.tab === 'chat') loadChat(); break;
        case 'server': if (S.live) { S.live.server = ev.server; renderChips(); } break;
        case 'info': api('GET', '/api/info').then(i => { S.info = { ...S.info, ...i }; renderHeader(); }); break;
        case 'links': loadPublicLinks(); break;
        case 'client_logos': loadClientLogos().then(() => renderAllLive()); break;
        case 'log': S.admin.logs.push(ev.entry); if (S.admin.logs.length > 600) S.admin.logs.shift(); appendLog(ev.entry); break;
    }
}

// ---------------------------------------------------------------- live
function rooms() { return (S.live && S.live.rooms) || []; }
function renderLive() { renderRoomBar(); renderChips(); renderFunk(); renderRooms(); renderLH(); renderFeed(); renderTiles(); }
function renderChips() {
    // status strip under the menu: a coloured dot says it, the text stays short
    const set = (id, cls, text) => { const e = $(id); e.className = 'n8-ss ' + cls; e.textContent = text; e.title = text; };
    set('chipLive', S.wsOk ? 'ok' : 'bad', S.wsOk ? 'Live data' : 'Live data offline');
    const st = S.live && S.live.server;
    if (!st) set('chipServer', '', 'FRN server');
    else set('chipServer', st.running ? (st.warning ? 'warn' : 'ok') : st.service === 'active' && !st.error ? 'warn' : 'bad',
             st.running ? (st.warning ? 'FRN server · SystemManager warning' : 'FRN server') : st.error ? 'FRN server: error' : st.service === 'active' ? 'FRN server starting' : 'FRN server stopped');
    const online = rooms().reduce((a, r) => a + r.clients.filter(c => !c.parrot).length, 0);
    set('chipOnline', online ? 'info' : 'idle', '');
    $('chipOnline').innerHTML = `<b>${online}</b>&nbsp;online`;
    const talkers = rooms().map(r => r.talking).filter(Boolean);
    set('chipAir', talkers.length ? 'ok' : 'plain', talkers.length ? `🎙️ On air: ${talkers.map(t => t.callsign || '?').join(', ')}` : '💤 Quiet');
    renderTiles(); renderFunk();
}
const CL_ICON = { 0: ['🔗', 'Crosslink'], 1: ['📻', 'Gateway (radio)'], 2: ['💻', 'PC only'] };
function clIcon(c) { if (c.parrot) return '<span title="Parrot – echo test">🦜</span>'; const x = CL_ICON[Number(c.client)] || CL_ICON[2]; return `<span title="${x[1]}">${x[0]}</span>`; }
function clientOrder(c) {
    if (c.parrot) return -1;
    const type = Number(c.client);
    if (type === 2) return 5;
    if (type === 0) return 0;
    if (['OWNER', 'NETOWNER', 'ADMIN'].includes(c.access)) return 1;
    if (Number(c.status) === 0) return 2;
    if (Number(c.status) === 1) return 3;
    return 4;
}
// 📟 2.81: Funkdisplay wie die Mini-Ansicht des N8-Clients auf PoC-Geräten (N8-GD-88-Stil, lib/ui/widgets/mini_funk.dart):
// blaue Statuszeile, Kanalzeile, großes Rufzeichen, Kästchen, Zustand mit Zeit, zuletzt gehört, Heute und unten ein Pegelfeld.
// Hier – und nur hier – erscheint, wer gerade spricht (früher eigener Bereich „On air“).
const GD_SEGS = 24;
function gdClock() { const d = new Date(); return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; }
function gdIso(country) { const c = (country || '').trim(); return /^[A-Z]{2}$/.test(c) ? c : FLAGS[c.toLowerCase()] || ''; }
function gdWifi(ok) {
    // Punkt und drei Bögen wie SignalPainter.wifi; offline blass mit Querstrich
    const o = ok ? 1 : .28;
    return `<svg class="gd-ic" viewBox="0 0 18 16" aria-hidden="true"><circle cx="9" cy="14" r="1.8" fill="currentColor" opacity="${o}"/>
        ${[5, 9, 13].map(r => `<path d="M${9 - r * .78} ${15 - r * .62} A ${r} ${r} 0 0 1 ${9 + r * .78} ${15 - r * .62}" fill="none" stroke="currentColor" stroke-width="2" opacity="${o}"/>`).join('')}
        ${ok ? '' : '<path d="M2 2 L16 15" stroke="currentColor" stroke-width="1.8"/>'}</svg>`;
}
function gdHm(sec) { sec = Math.max(0, Math.floor(Number(sec) || 0)); return sec >= 3600 ? `${Math.floor(sec / 3600)}:${String(Math.floor(sec % 3600 / 60)).padStart(2, '0')} h` : fmtClock(sec); }
function gdTalkSecs(t) { return Math.max(0, Date.now() / 1000 - Number(t.start || 0)); }
function gdMeter(talk, tot) {
    // Pegelfeld: das Portal hört kein Audio – statt eines erfundenen Pegels zeigt der Balken die Sendezeit,
    // gemessen an der maximalen Sendezeit des Raums (TOT), ohne TOT an 3 Minuten
    const max = Number(tot) > 0 ? Number(tot) : 180;
    const sec = talk ? gdTalkSecs(talk) : 0, lit = talk ? Math.max(1, Math.min(GD_SEGS, Math.ceil(sec / max * GD_SEGS))) : 0;
    const segs = Array.from({ length: GD_SEGS }, (_, i) => `<i class="${i < lit ? (i >= GD_SEGS * .9 ? 'r' : i >= GD_SEGS * .7 ? 'a' : 'g') : ''}"></i>`).join('');
    const val = !talk ? '–' : Number(tot) > 0 ? fmtClock(Math.max(0, max - sec)) : fmtClock(sec);
    return `<div class="gd-meter"><span class="gd-mk">${Number(tot) > 0 ? 'TOT' : 'TX'}</span><span class="gd-segs">${segs}</span><span class="gd-mv notranslate">${esc(val)}</span></div>`;
}
function renderFunk() {
    const el = $('gdDisplay'); if (!el) return;
    const rs = rooms(), st = S.live && S.live.server, sel = liveSel(), D = S.todayData;
    const T = !D ? null : sel === 'all' ? D.totals : (D.rooms || []).find(r => r.name === sel) || { talks: 0, duration: 0 };
    const running = !!(st && st.running), starting = !!(st && !st.running && st.service === 'active' && !st.error);
    // 2.82: mit gewähltem Raum (Raum-Leiste) zeigt das Display nur diesen Raum; Sprecher in anderen Räumen stehen als Hinweis darunter
    const all = rs.filter(r => r.talking).map(r => ({ r, t: r.talking }));
    const talks = sel === 'all' ? all : all.filter(x => x.r.name === sel), elsewhere = sel === 'all' ? [] : all.filter(x => x.r.name !== sel);
    const online = rs.reduce((a, r) => a + r.clients.filter(c => !c.parrot).length, 0);
    const cur = talks[0];
    const state = !S.wsOk ? 'wait' : cur ? 'rx' : running ? 'idle' : starting ? 'wait' : 'off';
    const chip = { rx: 'RX', idle: 'zZz', off: 'AUS', wait: '···' }[state];
    const q = running ? ['QRV', 'g'] : starting ? ['QRL', 'a'] : ['QRT', 'r'];
    // Raum für Kanalzeile und großen Namen: wo gesprochen wird, sonst der in der Raum-Leiste gewählte bzw. vollste
    const room = cur ? cur.r : rs.find(r => r.name === sel) || [...rs].sort((a, b) => b.clients.length - a.clients.length)[0];
    const ri = room ? rs.indexOf(room) + 1 : 0, pos = rs.length ? `${ri}/${rs.length}` : '';
    const title = (S.info && S.info.title) || 'FRN';
    const badge = (txt, cls) => `<span class="gd-b ${cls || ''}">${txt}</span>`;
    let head, mid = [];
    if (cur) {
        const t = cur.t, iso = gdIso(t.country), kind = t.parrot ? 'Parrot' : (CL_ICON[Number(t.client)] || CL_ICON[2])[1];
        head = `<div class="gd-ch"><b class="gd-n">${ri}</b><span class="gd-lbl notranslate">${esc(cur.r.name)}</span><span class="gd-pos">${pos}</span></div>
            <div class="gd-big ${t.parrot ? '' : 'station-link'}" ${t.parrot ? '' : `data-click="openStation" ${ACT(t.callsign || '')}`}><span class="notranslate">${esc(t.callsign || '?')}</span></div>
            <div class="gd-det notranslate">${esc([t.name, t.city].filter(Boolean).join(' · ') || ' ')}</div>
            <div class="gd-bs">${badge('FRN', 'bl')}${badge(q[0], q[1])}${badge(`<span>${esc(kind)}</span>`)}${t.band ? badge(`<span class="notranslate">${esc(t.band.length > 18 ? t.band.slice(0, 17) + '…' : t.band)}</span>`) : ''}${iso ? badge(iso, 'dim') : ''}</div>`;
        mid.push(`<div class="gd-st"><span class="gd-stt">Receiving</span><span class="timer" data-start="${Number(t.start) || 0}">${fmtClock(gdTalkSecs(t))}</span></div>`);
        const more = talks.slice(1).map(x => `${esc(x.t.callsign || '?')} <span class="gd-dim">(${esc(x.r.name)})</span>`).join(', ');
        mid.push(more ? `<div class="gd-sub"><span>Also on air</span> <span class="notranslate">${more}</span></div>`
            : `<div class="gd-sub notranslate">${esc(t.descr || (cur.r.tot ? `max. ${cur.r.tot} s` : ''))}&nbsp;</div>`);
    } else {
        const n = room ? room.clients.filter(c => !c.parrot).length : 0;
        head = `<div class="gd-ch"><span class="gd-lbl notranslate">${esc(title)}</span><span class="gd-pos">${pos}</span></div>
            <div class="gd-big"><b class="gd-n">${ri || ''}</b> <span class="notranslate">${esc(room ? room.name : '—')}</span></div>
            <div class="gd-det">${state === 'off' ? '<span>FRN server off</span>' : `<span class="notranslate">${online}</span> <span>online</span> · <span class="notranslate">${n}</span> <span>in the room</span>`}</div>
            <div class="gd-bs">${badge('FRN', 'bl')}${badge(q[0], q[1])}${room && room.tot ? badge(`TOT ${fmtClock(room.tot)}`, 'dim') : ''}</div>`;
    }
    if (elsewhere.length) mid.push(`<div class="gd-sub"><span>On air in</span> <span class="notranslate">${elsewhere.map(x => `${esc(x.r.name)}: ${esc(x.t.callsign || '?')}`).join(', ')}</span></div>`);
    const last = S.live && (S.live.last_heard || []).find(e => sel === 'all' || e.room === sel);
    mid.push(last ? `<div class="gd-ln"><span class="gd-dim">Last</span> <b class="notranslate">${esc([last.callsign || '?', last.name || ''].join(' ').trim())}</b><span class="gd-ago">${esc(ago(last.ts + last.duration))}</span></div>`
        : `<div class="gd-ln gd-dim">Nothing heard yet.</div>`);
    if (T) mid.push(`<div class="gd-ln gd-dim"><span>Today</span> <span class="notranslate">${num(T.talks)}× · ${gdHm(T.duration)}</span></div>`);
    el.className = 'gd ' + state;
    el.innerHTML = `<div class="gd-bar"><span class="gd-chip">${chip}</span><span class="gd-r">${gdWifi(S.wsOk)}<span class="gd-on">👥 ${online}</span><span class="gd-clk">${gdClock()}</span></span></div>
        <div class="gd-body"><div class="gd-top">${head}</div><div class="gd-mid">${mid.join('')}</div>${gdMeter(cur && cur.t, cur ? cur.r.tot : room && room.tot)}</div>`;
}
// Sendezeit und Uhr laufen jede Sekunde mit, ohne das Display neu zu zeichnen
setInterval(() => {
    const el = $('gdDisplay'); if (!el || S.tab !== 'live') return;
    const c = el.querySelector('.gd-clk'); if (c && c.textContent !== gdClock()) c.textContent = gdClock();
    if (el.classList.contains('rx')) { const cur = rooms().find(r => r.talking && (liveSel() === 'all' || r.name === liveSel())); const m = el.querySelector('.gd-meter'); if (cur && m) m.outerHTML = gdMeter(cur.talking, cur.tot); }
}, 1000);
setInterval(() => document.querySelectorAll('.timer[data-start]').forEach(t => t.textContent = fmtClock(Date.now() / 1000 - Number(t.dataset.start))), 1000);
setInterval(() => { if (S.tab === 'live') document.querySelectorAll('[data-since]').forEach(e => e.textContent = since(Number(e.dataset.since))); }, 30000);

// 🗂️ 2.82: EINE Raum-Leiste oben auf der Live-Seite schaltet alle Bereiche um – Funkdisplay, Kacheln, Last heard und Rooms
// (früher eigene Raum-Reiter in „Rooms“ und ein eigener Filter bei „Last heard“). „All“ = alle Räume.
function liveSel() { const r = S.liveRoom; return r !== 'all' && rooms().some(x => x.name === r) ? r : 'all'; }
function setLiveRoom(name) {
    S.liveRoom = name || 'all';
    try { localStorage.setItem('frnadn.liveRoom', S.liveRoom); } catch (e) {}
    renderRoomBar(); renderFunk(); renderRooms(); renderLH(); renderTiles();
}
function renderRoomBar() {
    const bar = $('liveRoomBar'); if (!bar) return;
    const rs = rooms(), sel = liveSel(), total = rs.reduce((a, r) => a + r.clients.filter(c => !c.parrot).length, 0);
    const tab = (v, label, n) => `<button type="button" class="room-tab ${sel === v ? 'active' : ''}" role="tab" data-room="${esc(v)}" aria-selected="${sel === v}">
        <span class="room-tab-name">${label}</span><span class="room-count ${n ? '' : 'zero'}">${n}</span></button>`;
    bar.innerHTML = `<div class="room-tabs" role="tablist" aria-label="FRN rooms">${tab('all', '<span>All</span>', total)}${rs.map(r =>
        tab(r.name, `${r.hidden ? '🔒 ' : ''}<span class="notranslate">${esc(r.name)}</span>`, r.clients.filter(c => !c.parrot).length)).join('')}</div>`;
}
$('liveRoomBar').addEventListener('click', e => { const b = e.target.closest('.room-tab'); if (b && b.dataset.room !== liveSel()) setLiveRoom(b.dataset.room); });
function roomBlock(r) {
    const n = r.clients.filter(c => !c.parrot).length;
    const rows = r.clients.map((c, i) => ({ c, i })).sort((a, b) => clientOrder(a.c) - clientOrder(b.c) || a.i - b.i).map(({ c }) => `<div class="st-row ${c.talking ? 'talk' : ''} ${c.parrot ? '' : 'station-link'}" ${c.parrot ? '' : `data-click="openStation" ${ACT(c.callsign)}`}>
        ${avatar(c.callsign, 'sm', c.parrot ? 'parrot' : c.sw)}<div class="c"><b class="st-call">${roleBadge(c)}${esc(c.callsign)}${n8Badge(c)}</b>${c.talking ? '<span class="mic"></span>' : ''}${c.muted ? ' <span title="muted">🔇</span>' : ''}
        <small>${esc(c.name)}${c.name && (c.city || c.country) ? ' · ' : ''}${flag(c.country)} ${esc(place(c))}</small></div>
        <div class="r"><span class="band" title="${esc(c.band)}">${clIcon(c)} <span class="band-txt">${esc((c.band || '').length > 22 ? c.band.slice(0, 21) + '…' : c.band || '')}</span></span>${c.since ? `<div data-since="${c.since}">${since(c.since)}</div>` : ''}</div>
    </div>`).join('');
    return `<div class="room"><div class="room-head"><span class="dot ${S.live.server && S.live.server.running ? 'on' : 'off'}"></span><h3>${r.hidden ? '🔒 ' : ''}${esc(r.name)}</h3>
        ${r.parrot ? '<span class="pill" title="Parrot echo test is on">🦜</span>' : ''}<span class="room-count ${n ? '' : 'zero'}">${n}</span></div>
        ${rows || '<div class="none">Nobody in this room</div>'}</div>`;
}
function renderRooms() {
    const rs = rooms(), sel = liveSel();
    $('roomCount').textContent = sel === 'all' ? rs.length : '';
    if (!rs.length) { $('rooms').innerHTML = '<div class="card empty">No open rooms.</div>'; return; }
    $('rooms').innerHTML = (sel === 'all' ? rs : rs.filter(r => r.name === sel)).map(roomBlock).join('');
}
// Kacheln: alle Räume oder nur der gewählte (Zahlen von heute je Raum aus /api/stats)
function renderTiles() {
    const D = S.todayData; if (!D || !$('sTalks')) return;
    const sel = liveSel(), T = D.totals;
    const R = sel === 'all' ? null : (D.rooms || []).find(r => r.name === sel) || { talks: 0, duration: 0, stations: 0 };
    const P = sel === 'all' ? T : (D.room_peaks || {})[sel] || { peak_online: 0, peak_ts: null };
    const room = sel === 'all' ? null : rooms().find(r => r.name === sel);
    $('sOnline').textContent = room ? room.clients.filter(c => !c.parrot).length : rooms().reduce((a, r) => a + r.clients.filter(c => !c.parrot).length, 0);
    $('sTalks').textContent = num((R || T).talks); $('sAir').textContent = fmtDur((R || T).duration, true);
    $('sSt').textContent = (R || T).stations;
    $('sPeak').innerHTML = `${P.peak_online || 0}${P.peak_ts ? `<small>${new Date(P.peak_ts * 1000).toLocaleTimeString(N8Kit.locale(), { hour: '2-digit', minute: '2-digit' })}</small>` : ''}`;
}
// Last heard: compact rows like the DMR dashboard – desktop one line, phone two short lines.
// The first 8 (phone 5) entries are shown, "Show all" shows the rest.
function renderLH(newId) {
    if (!S.live) return;
    let rows = S.live.last_heard || [];
    if (liveSel() !== 'all') rows = rows.filter(e => e.room === liveSel());
    rows = rows.slice(0, 20);
    const more = $('lhMore');
    if (!rows.length) { $('lhBody').innerHTML = '<div class="lh-empty">Nothing heard yet.</div>'; if (more) more.hidden = true; return; }
    // desktop: last heard scrolls inside its box next to the rooms, so all rows are shown; phone/tablet: 5 / 8 + "Show all"
    const limit = matchMedia('(max-width: 760px)').matches ? 5 : matchMedia('(min-width: 1101px)').matches ? 1000 : 8;
    if (more) { more.hidden = rows.length <= limit; more.textContent = S.lhAll ? 'Show less ▴' : `Show all ${rows.length} ▾`; }
    if (!S.lhAll) rows = rows.slice(0, limit);
    $('lhBody').innerHTML = rows.map(e => `<div class="lh-row ${e.id === newId ? 'new' : ''}" role="listitem">
        <span class="lh-c lh-time">${fmtTime(e.ts)}</span>
        <span class="lh-c lh-st">${e.callsign ? `<span class="who station-link" data-click="openStation" ${ACT(e.callsign)}>${avatar(e.callsign, 'sm', e.sw)}<span class="lh-who"><span class="lh-l1"><b>${esc(e.callsign)}</b>${flag(e.country)}</span><small>${esc(e.name || place(e))}</small></span></span>` : '<span class="dim">unknown station</span>'}</span>
        <span class="lh-c lh-room"><span class="pill tg">${esc(e.room)}</span></span>
        <span class="lh-c lh-dur">${fmtDur(e.duration)}</span>
        <span class="lh-c lh-band">${bandHtml(e)}</span></div>`).join('');
}
function renderFeed(flash) {
    const v = (S.live && S.live.visits) || [];
    $('feed').innerHTML = v.length ? v.slice(0, 40).map((e, i) => `<div class="ev ${flash && i === 0 ? 'new' : ''}"><span class="t">${fmtTime(e.ts).slice(0, 5)}</span>
        <span>${e.action === 'login' ? '🟢' : '⚪'}</span><span style="min-width:0;flex:1"><b class="station-link" data-click="openStation" ${ACT(e.callsign)}>${esc(e.callsign)}</b>
        <span class="dim">${e.action === 'login' ? 'joined' : 'left'}</span> ${esc(e.room)}</span></div>`).join('') : '<div class="empty">No logins yet.</div>';
}
async function loadToday() {
    try {
        const d = await api('GET', '/api/stats?range=today');
        S.todayData = d; renderTiles(); renderFunk();
    } catch (e) {}
}
setInterval(loadToday, 5 * 60 * 1000);

// ---------------------------------------------------------------- station view
async function openStation(call) {
    if (!call) return;
    modal('<div class="empty">Loading …</div>', false, true);
    let d;
    try { d = await api('GET', `/api/station/${encodeURIComponent(call)}`); } catch (e) { $('ov').querySelector('.modal').innerHTML = `<div class="empty">${esc(call)}: ${esc(e.message)}</div>`; return; }
    const s = d.station;
    const maxH = Math.max(...d.hours, 1);
    const bars = d.hours.map((h, i) => `<rect x="${i * 15 + 1}" y="${60 - Math.max(h ? 3 : 1, h / maxH * 56)}" width="13" height="${Math.max(h ? 3 : 1, h / maxH * 56)}" rx="3" fill="${h ? '#3987e5' : 'rgba(255,255,255,.08)'}"><title>${String(i).padStart(2, '0')}:00 · ${fmtDur(h)}</title></rect>`).join('');
    $('ov').querySelector('.modal').innerHTML = `
        <div class="st-head">${avatar(s.callsign, 'xl', s.sw)}<div style="min-width:0">
            <div class="st-call">${esc(s.callsign)} ${flag(s.country)}</div>
            <div class="dim">${esc(s.name)}${s.name && place(s) ? ' · ' : ''}${esc(place(s))}${s.country && flag(s.country) ? ' · ' + esc(s.country) : ''}</div>
            <div style="margin-top:6px;display:flex;gap:6px;flex-wrap:wrap">${s.band ? `<span class="pill">${isRadio(s) ? '📻' : '💻'} ${esc(s.band)}</span>` : ''}${s.descr ? `<span class="pill">${esc(s.descr)}</span>` : ''}
            ${d.online.length ? d.online.map(o => `<span class="pill ok">🟢 online in ${esc(o.room)}</span>`).join('') : `<span class="pill">last seen ${ago(s.last_ts)}${s.last_net ? ' · ' + esc(s.last_net) : ''}</span>`}
            ${rolePill(d.online.length ? d.online[0] : s)}
            ${(() => { const live = d.online.find(o => o.app); const a = live ? live.app : s.app;
                return a ? `<span class="pill n8-pill"><img class="n8c-badge" src="/static/n8logos/n8-client-badge.png" alt="">${esc(n8Text(a))}${!live && s.app_ts ? ` <span class="dim">· ${ago(s.app_ts)}</span>` : ''}</span>` : ''; })()}</div></div>
            <button class="btn small" style="margin-left:auto;align-self:flex-start" data-click="closeModal">✕</button></div>
        <div class="kpis" style="margin:14px 0 10px">
            <div class="kpi"><div class="k">🎙️ Talks (30 d)</div><div class="v">${d.talks_30d}</div></div>
            <div class="kpi"><div class="k">⏱️ Airtime (30 d)</div><div class="v">${fmtDur(d.duration_30d, true)}</div></div>
            <div class="kpi"><div class="k">🚪 Logins (30 d)</div><div class="v">${d.visits_30d}</div></div>
            <div class="kpi"><div class="k">🕑 Online (30 d)</div><div class="v">${fmtDur(d.online_30d, true)}</div></div></div>
        ${d.rooms.length ? `<div class="dim" style="font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;margin:6px 0">Rooms</div>
            <div style="display:flex;flex-wrap:wrap;gap:6px">${d.rooms.map(r => `<span class="pill tg">${esc(r.net)} · ${fmtDur(r.duration, true)}</span>`).join('')}</div>` : ''}
        <div class="dim" style="font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;margin:12px 0 4px">Talks by hour of day (30 days)</div>
        <svg viewBox="0 0 360 74" style="width:100%;height:auto;display:block">${bars}${[0, 6, 12, 18, 23].map(h => `<text x="${h * 15 + 7.5}" y="72" text-anchor="middle" font-size="9" fill="rgba(235,240,250,.5)">${h}</text>`).join('')}</svg>
        ${d.recent.length ? `<div class="tbl-wrap" style="margin-top:10px"><table class="tbl"><thead><tr><th>Time</th><th>Room</th><th class="num">Duration</th></tr></thead><tbody>
            ${d.recent.map(r => `<tr><td>${fmtDate(r.ts)}</td><td>${esc(r.net)}</td><td class="num">${fmtDur(r.duration)}</td></tr>`).join('')}</tbody></table></div>` : '<div class="empty">No talks recorded yet.</div>'}
        <div class="dim" style="font-size:12px;margin-top:8px">First seen ${fmtDate(s.first_ts)} · ${num(d.talks_total)} talks, ${fmtDur(d.duration_total, true)} in total</div>`;
    stationServers(s.callsign, d.online.length > 0);
    stationAdmin(s.callsign, d.online);
}
// 🛡️ 2.78: admins of the portal make a station admin of its room – without the FRN server owner (the Java server takes
// AA/DA only from him). The portal writes AdminListNN.xml; the FRN server uses it after its restart.
function stationAdmin(call, online) {
    const m = $('ov') && $('ov').querySelector('.modal');
    if (!isAdmin() || !m || !online.length) return;
    const bar = document.createElement('div'); bar.className = 'st-adm';
    bar.innerHTML = online.map(o => {
        const r = roleOf(o), own = r === 'owner' || r === 'netowner';
        return `<div class="st-adm-row"><span class="dim st-adm-l"><span aria-hidden="true">🛡️</span> <span>Admin in</span> <b>${esc(o.room)}</b></span>
            ${own ? `${rolePill(o)}<span class="dim">has every right in the room</span>`
                : `<button type="button" class="btn small ${r === 'admin' ? 'danger' : 'primary'}" data-room="${esc(o.room)}" data-id="${esc(o.cid)}" data-on="${r === 'admin' ? '' : '1'}">${r === 'admin' ? 'Take admin rights away' : 'Make admin'}</button>`}
            ${o.restart_wait ? '<span class="pill warn st-adm-w"><span aria-hidden="true">⏳</span> <span>after restart of the FRN server</span></span>' : ''}</div>`;
    }).join('') + '<div class="dim st-adm-h">Works without the FRN owner: the portal writes the admin list of the room. The FRN server uses it after its restart.</div>';
    bar.addEventListener('click', async e => {
        const b = e.target.closest('button[data-room]'); if (!b) return;
        b.disabled = true;
        try {
            const r = await api('POST', '/api/admin/room-admin', { room: b.dataset.room, id: b.dataset.id, admin: !!b.dataset.on });
            setRestart(r.restart_needed);
            toast(r.changed ? (b.dataset.on ? 'Admin set – restart the FRN server to apply it' : 'Admin rights taken away – restart the FRN server to apply it') : 'No changes');
            openStation(call);
        } catch (err) { toast(err.message, true); b.disabled = false; }
    });
    const after = m.querySelector('.st-srv') || m.querySelector('.st-head'); after ? after.after(bar) : m.appendChild(bar);
}
// 🔁 Master & Backup in the station window: MAIN and BACKUP as push buttons (dashboard of each), admins can force to MAIN
async function stationServers(call, onHere) {
    const cl = S.info && S.info.cluster, m = $('ov') && $('ov').querySelector('.modal');
    if (!cl || !['master', 'backup'].includes(cl.role) || !m) return;
    const own = location.origin + '/', url = { master: cl.role === 'master' ? own : cl.peer_url, backup: cl.role === 'backup' ? own : cl.peer_url };
    const bar = document.createElement('div'); bar.className = 'st-srv';
    const draw = (on, w) => {
        const b = (k, icon, label) => `<a class="btn small st-srv-b ${on === k ? 'on' : ''}" ${url[k] ? `href="${esc(url[k])}"` : ''} ${k !== cl.role ? 'target="_blank" rel="noopener"' : ''}
            title="${esc(url[k] || '')}">${icon} ${label}${on === k ? ' <span class="st-srv-dot">●</span>' : ''}</a>`;
        bar.innerHTML = `<span class="dim st-srv-l">Server</span>${b('master', '👑', 'MAIN')}${b('backup', '🛟', 'BACKUP')}
            <span class="dim st-srv-t">${on === 'master' ? '<span>connected to the MAIN</span>' : on === 'backup' ? '<span class="cl-warn">connected to the BACKUP – belongs on the MAIN</span>'
                : w && w.error ? `<span class="cl-bad">${esc(w.error)}</span>` : onHere ? '' : '<span>not connected</span>'}</span>
            ${isAdmin() && on === 'backup' && !(w && w.maintenance) ? '<button type="button" class="btn small danger st-srv-f" data-click="stationForceMain" data-args="[&quot;@this&quot;]">🧲 Force to the MAIN</button>' : ''}`;
    };
    draw(onHere ? cl.role : null, null);
    const head = m.querySelector('.st-head'); head ? head.after(bar) : m.appendChild(bar);
    if (!isAdmin()) return;
    try { const w = await api('GET', `/api/admin/cluster/where?call=${encodeURIComponent(call)}`); if (bar.isConnected) draw(w.on, w); } catch (e) { /* only the buttons */ }
}
async function stationForceMain(btn) {
    if (!await confirmBox({ title: 'Force to the MAIN?', body: 'FRN cannot move a single station: the FRN server of the BACKUP stops for a short time, so all stations connected there switch to the MAIN (their backup address). Whoever is transmitting on the BACKUP right now is cut off.' }, 'Force to the MAIN', 'danger')) return;
    btn.disabled = true;
    try {
        const r = await api('POST', '/api/admin/cluster/return', {});
        toast(r.stopped ? `Stations sent back – ${r.clients} on the way to the master` : (r.detail || 'Nothing to send back'), r.ok === false);
    } catch (e) { toast(e.message, true); }
    btn.disabled = false;
}

// ---------------------------------------------------------------- statistics (same charts as the N8schicht dashboard)
const COLORS = ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'];   // validated for the dark surface
const OTHER = '#6b7385';
const SEQ = ['rgba(57,135,229,.18)', 'rgba(57,135,229,.36)', 'rgba(57,135,229,.56)', 'rgba(57,135,229,.78)', '#3987e5'];
function roomColor(n) { const st = S.stats.slots; return n != null && st[n] != null ? COLORS[st[n]] : OTHER; }
function assignColors(series) {
    const keep = {}, used = new Set(), old = S.stats.slots;
    series.forEach(s => { if (s.room != null && old[s.room] != null && !used.has(old[s.room])) { keep[s.room] = old[s.room]; used.add(keep[s.room]); } });
    series.forEach(s => { if (s.room == null || keep[s.room] != null) return; const f = COLORS.findIndex((_, i) => !used.has(i)); if (f >= 0) { keep[s.room] = f; used.add(f); } });
    S.stats.slots = keep;
}
async function loadStats() { try { S.stats.data = await api('GET', `/api/stats?range=${S.stats.range}`); renderStats(); } catch (e) { console.warn(e); } }
bindSeg('stRange', v => { S.stats.range = v; loadStats(); });
bindSeg('stMetric', v => { S.stats.metric = v; renderStats(); });
function sFmt(v) { return S.stats.metric === 'talks' ? Math.round(v).toLocaleString(N8Kit.locale()) : fmtDur(v, true); }
function renderStats() {
    const d = S.stats.data; if (!d) return;
    assignColors(d.series || []);
    const T = d.totals;
    $('kTalks').textContent = num(T.talks); $('kAir').textContent = fmtDur(T.duration, true);
    $('kSt').textContent = T.stations; $('kPeak').textContent = T.peak_online;
    renderBars(d); renderTime(d); renderOnline(d); renderHeat(d); renderStatTables(d);
}
function empty(el, t) { el.innerHTML = `<div class="empty">${t || 'No talks in this period yet.'}</div>`; }
function renderBars(d) {
    const el = $('stBars'), m = S.stats.metric;
    const rows = [...(d.stations || [])].sort((a, b) => b[m] - a[m] || b.duration - a.duration).slice(0, 10);
    $('stTopNote').textContent = m === 'talks' ? 'by talks' : 'by airtime';
    if (!rows.length) return empty(el);
    const W = Math.max(280, el.clientWidth || 420), rowH = 30, barH = 14, labelW = Math.min(170, Math.max(100, W * 0.36)), valW = 64;
    const max = Math.max(...rows.map(r => r[m])) || 1, plotW = W - labelW - valW;
    let svg = `<svg viewBox="0 0 ${W} ${rows.length * rowH}" role="img" aria-label="Top stations">`;
    rows.forEach((r, i) => {
        const y = i * rowH + (rowH - barH) / 2, w = Math.max(3, (r[m] / max) * plotW), rr = Math.min(4, w / 2);
        const room = Math.floor((labelW - 16 - r.callsign.length * 8.4) / 7.2);
        const name = r.name && room >= 3 ? esc(r.name.length > room ? r.name.slice(0, room - 1) + '…' : r.name) : '';
        svg += `<g class="hit" data-i="${i}" style="cursor:pointer"><rect x="0" y="${i * rowH}" width="${W}" height="${rowH}" fill="transparent"/>
            <text x="0" y="${i * rowH + rowH / 2 + 1}" dominant-baseline="middle" font-size="12.5" font-weight="700" fill="#f5f7fb">${esc(r.callsign)}${name ? `<tspan font-weight="500" fill="rgba(235,240,250,0.62)" dx="6">${name}</tspan>` : ''}</text>
            <path d="M${labelW},${y} h${w - rr} a${rr},${rr} 0 0 1 ${rr},${rr} v${barH - 2 * rr} a${rr},${rr} 0 0 1 -${rr},${rr} h-${w - rr} z" fill="${roomColor(r.room)}"/>
            <text x="${labelW + w + 8}" y="${i * rowH + rowH / 2 + 1}" dominant-baseline="middle" font-size="12" fill="rgba(235,240,250,0.8)">${sFmt(r[m])}</text></g>`;
    });
    el.innerHTML = svg + '</svg>';
    el.querySelectorAll('.hit').forEach(g => {
        const r = rows[+g.dataset.i];
        g.addEventListener('mousemove', ev => tip(ev, `<b>${esc(r.callsign)}${r.name ? ' · ' + esc(r.name) : ''}</b>` + tipRow(null, 'Airtime', fmtDur(r.duration)) +
            tipRow(null, 'Talks', r.talks) + tipRow(roomColor(r.room), 'Mostly in', esc(r.room)) + tipRow(null, 'Last', fmtDate(r.last))));
        g.addEventListener('mouseleave', hideTip);
        g.addEventListener('click', () => { hideTip(); openStation(r.callsign); });
    });
}
function bucketLabel(d, i, long) {
    const t = new Date(d.buckets[i] * 1000);
    if (d.bucket === 'hour') { const h = String(t.getHours()).padStart(2, '0'); return long ? `${t.toLocaleDateString(N8Kit.locale(), { weekday: 'short', day: '2-digit', month: '2-digit' })} ${h}:00–${String((t.getHours() + 1) % 24).padStart(2, '0')}:00` : h; }
    if (d.bucket === 'month') return t.toLocaleDateString(N8Kit.locale(), long ? { month: 'long', year: 'numeric' } : { month: 'short' });
    return long ? t.toLocaleDateString(N8Kit.locale(), { weekday: 'long', day: '2-digit', month: '2-digit' }) : t.toLocaleDateString(N8Kit.locale(), { day: '2-digit', month: '2-digit' }).replace(/\.$/, '');
}
function niceMax(v, dur) {
    if (dur) { for (const s of [60, 120, 300, 600, 900, 1200, 1800, 3600, 7200, 10800, 18000, 36000, 72000, 144000, 360000]) if (s * 4 >= v) return s * 4; return Math.ceil(v / 4 / 36000) * 36000 * 4; }
    const p = Math.pow(10, Math.floor(Math.log10(Math.max(1, v / 4))));
    for (const k of [1, 2, 2.5, 5, 10]) if (k * p * 4 >= v) return Math.max(4, k * p * 4);
    return v;
}
function axisEvery(n) { return n <= 8 ? 1 : n <= 24 ? 3 : n <= 31 ? 5 : 10; }
function renderTime(d) {
    const el = $('stTime'), lg = $('stLegend'), m = S.stats.metric, n = d.buckets.length, series = d.series || [];
    const label = s => s.room == null ? s.name : s.room;
    if (!series.length || !d.totals.talks) { lg.innerHTML = ''; return empty(el); }
    lg.innerHTML = series.map(s => `<span><i style="background:${roomColor(s.room)}"></i>${esc(label(s))}</span>`).join('');
    const totals = Array.from({ length: n }, (_, i) => series.reduce((a, s) => a + (s[m][i] || 0), 0));
    const yMax = niceMax(Math.max(...totals) || 1, m === 'duration');
    const W = Math.max(300, el.clientWidth || 600), H = 210, L = 44, R = 6, T = 6, B = 22, pw = W - L - R, ph = H - T - B;
    const cw = pw / n, bw = Math.max(3, Math.min(26, cw * 0.68)), y = v => T + ph - (v / yMax) * ph;
    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Activity per room">`;
    for (let k = 0; k <= 4; k++) { const v = yMax * k / 4, yy = y(v);
        svg += `<line x1="${L}" x2="${W - R}" y1="${yy}" y2="${yy}" stroke="rgba(255,255,255,${k ? 0.07 : 0.18})"/><text x="${L - 6}" y="${yy}" text-anchor="end" dominant-baseline="middle" font-size="10.5" fill="rgba(235,240,250,0.55)">${k ? sFmt(v) : '0'}</text>`; }
    const every = axisEvery(n);
    for (let i = 0; i < n; i++) {
        const cx = L + cw * i + cw / 2;
        if (i % every === 0) svg += `<text x="${cx}" y="${H - 6}" text-anchor="middle" font-size="10.5" fill="rgba(235,240,250,0.55)">${bucketLabel(d, i)}</text>`;
        let acc = 0;
        const segs = series.map(s => ({ s, v: s[m][i] || 0 })).filter(x => x.v > 0);
        segs.forEach((x, j) => {
            const y1 = y(acc); acc += x.v; const top = j === segs.length - 1;
            let h = y1 - y(acc) - (top ? 0 : 2); if (h < 1) h = 1;
            const xx = cx - bw / 2, r = top ? Math.min(4, bw / 2, h) : 0;
            svg += `<path class="col c${i}" d="M${xx},${y1} v-${h - r} a${r},${r} 0 0 1 ${r},-${r} h${bw - 2 * r} a${r},${r} 0 0 1 ${r},${r} v${h - r} z" fill="${roomColor(x.s.room)}"/>`;
        });
        svg += `<rect class="hc" data-i="${i}" x="${L + cw * i}" y="${T}" width="${cw}" height="${ph}" fill="transparent"/>`;
    }
    el.innerHTML = svg + '</svg>';
    const cols = el.querySelectorAll('.col');
    el.querySelectorAll('.hc').forEach(h => {
        const i = +h.dataset.i;
        h.addEventListener('mousemove', ev => {
            cols.forEach(c => c.style.opacity = c.classList.contains('c' + i) ? '1' : '0.35');
            let html = `<b>${bucketLabel(d, i, true)}</b>`;
            series.forEach(s => { if (s[m][i]) html += tipRow(roomColor(s.room), label(s), sFmt(s[m][i])); });
            html += totals[i] ? tipRow(null, 'Total', sFmt(totals[i])) : '<div class="r"><span>no talks</span></div>';
            tip(ev, html);
        });
        h.addEventListener('mouseleave', () => { cols.forEach(c => c.style.opacity = ''); hideTip(); });
    });
}
function renderOnline(d) {
    const el = $('stOnline'), v = d.online || [], n = v.length;
    if (!v.some(x => x > 0)) return empty(el, 'No samples in this period yet.');
    const W = Math.max(300, el.clientWidth || 600), H = 170, L = 34, R = 8, T = 8, B = 22, pw = W - L - R, ph = H - T - B;
    const yMax = niceMax(Math.max(...v), false), x = i => L + (n === 1 ? pw / 2 : pw * i / (n - 1)), y = val => T + ph - val / yMax * ph;
    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Stations online">`;
    for (let k = 0; k <= 4; k++) { const val = yMax * k / 4; svg += `<line x1="${L}" x2="${W - R}" y1="${y(val)}" y2="${y(val)}" stroke="rgba(255,255,255,${k ? .07 : .18})"/><text x="${L - 6}" y="${y(val)}" text-anchor="end" dominant-baseline="middle" font-size="10.5" fill="rgba(235,240,250,.55)">${Math.round(val)}</text>`; }
    const every = axisEvery(n);
    for (let i = 0; i < n; i += every) svg += `<text x="${x(i)}" y="${H - 6}" text-anchor="middle" font-size="10.5" fill="rgba(235,240,250,.55)">${bucketLabel(d, i)}</text>`;
    const pts = v.map((val, i) => `${x(i)},${y(val)}`).join(' ');
    svg += `<polygon points="${x(0)},${y(0)} ${pts} ${x(n - 1)},${y(0)}" fill="rgba(57,135,229,.16)"/><polyline points="${pts}" fill="none" stroke="#3987e5" stroke-width="2" stroke-linejoin="round"/>`;
    svg += `<line id="olX" x1="0" x2="0" y1="${T}" y2="${T + ph}" stroke="rgba(255,255,255,.35)" visibility="hidden"/><circle id="olP" r="4" fill="#3987e5" stroke="#0b1224" stroke-width="2" visibility="hidden"/>`;
    svg += `<rect id="olHit" x="${L}" y="${T}" width="${pw}" height="${ph}" fill="transparent"/>`;
    el.innerHTML = svg + '</svg>';
    const hit = el.querySelector('#olHit'), lx = el.querySelector('#olX'), pt = el.querySelector('#olP'), svgEl = el.querySelector('svg');
    hit.addEventListener('mousemove', ev => {
        const r = svgEl.getBoundingClientRect(), px = (ev.clientX - r.left) / r.width * W;
        const i = Math.max(0, Math.min(n - 1, Math.round((px - L) / (n === 1 ? 1 : pw / (n - 1)))));
        lx.setAttribute('x1', x(i)); lx.setAttribute('x2', x(i)); lx.setAttribute('visibility', 'visible');
        pt.setAttribute('cx', x(i)); pt.setAttribute('cy', y(v[i])); pt.setAttribute('visibility', 'visible');
        tip(ev, `<b>${bucketLabel(d, i, true)}</b>` + tipRow('#3987e5', 'Stations online (max.)', v[i]));
    });
    hit.addEventListener('mouseleave', () => { lx.setAttribute('visibility', 'hidden'); pt.setAttribute('visibility', 'hidden'); hideTip(); });
}
function renderHeat(d) {
    const el = $('stHeat'), h = d.heat || [], days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    const max = Math.max(...h.flat(), 0);
    $('heatNote').textContent = `airtime, last ${Math.round(d.heat_days)} days`;
    if (!max) return empty(el);
    const step = v => v <= 0 ? null : SEQ[Math.min(4, Math.floor(v / max * 4.999))];
    let html = '<div class="heat"><span></span>' + Array.from({ length: 24 }, (_, i) => `<span class="hl">${i % 3 === 0 ? i : ''}</span>`).join('');
    h.forEach((row, di) => {
        html += `<span class="lbl">${days[di]}</span>` + row.map((v, hi) => `<span class="cell" data-d="${di}" data-h="${hi}" style="${step(v) ? `background:${step(v)}` : ''}"></span>`).join('');
    });
    html += `</div><div class="heat-legend">less ${SEQ.map(c => `<i style="background:${c}"></i>`).join('')} more</div>`;
    el.innerHTML = html;
    el.querySelectorAll('.cell').forEach(c => {
        c.addEventListener('mousemove', ev => tip(ev, `<b>${days[c.dataset.d]} ${String(c.dataset.h).padStart(2, '0')}:00–${String((+c.dataset.h + 1) % 24).padStart(2, '0')}:00</b>` + tipRow('#3987e5', 'Airtime', fmtDur(h[c.dataset.d][c.dataset.h]))));
        c.addEventListener('mouseleave', hideTip);
    });
}
function renderStatTables(d) {
    const maxS = Math.max(...d.rooms.map(r => r.share), 0) || 1;
    $('stRoomTable').innerHTML = d.rooms.length ? d.rooms.map(r => `<tr><td><b>${esc(r.name)}</b></td><td class="num">${num(r.talks)}</td><td class="num">${fmtDur(r.duration, true)}</td>
        <td class="num hide-sm">${r.stations}</td><td class="hide-sm"><span class="share"><span class="bar"><div style="width:${r.share / maxS * 100}%;background:${roomColor(r.name)}"></div></span>${Math.round(r.share * 100)} %</span></td></tr>`).join('')
        : '<tr><td colspan="5" class="empty">–</td></tr>';
    $('stStTable').innerHTML = d.stations.length ? d.stations.slice(0, 15).map(s => `<tr><td><span class="who station-link" data-click="openStation" ${ACT(s.callsign)}>${avatar(s.callsign, 'sm')}<span><b>${esc(s.callsign)}</b> ${flag(s.country)}<small>${esc(s.name || '')}</small></span></span></td>
        <td class="num">${num(s.talks)}</td><td class="num">${fmtDur(s.duration, true)}</td><td class="hide-sm">${esc(s.room)}</td></tr>`).join('')
        : '<tr><td colspan="4" class="empty">–</td></tr>';
}
function tipRow(c, l, v) { return `<div class="r"><span>${c ? `<i style="background:${c}"></i>` : ''}${esc(String(l))}</span><span>${v}</span></div>`; }
function tip(ev, html) {
    const t = $('tip'); t.innerHTML = html; t.style.display = 'block';
    let x = ev.clientX + 14, y = ev.clientY + 14;
    if (x + t.offsetWidth > innerWidth - 8) x = ev.clientX - t.offsetWidth - 14;
    if (y + t.offsetHeight > innerHeight - 8) y = ev.clientY - t.offsetHeight - 14;
    t.style.left = Math.max(8, x) + 'px'; t.style.top = Math.max(8, y) + 'px';
}
function hideTip() { $('tip').style.display = 'none'; }
let rsT = null; addEventListener('resize', () => { clearTimeout(rsT); rsT = setTimeout(() => { if (S.tab === 'stats') renderStats(); }, 150); });

// ---------------------------------------------------------------- stations directory
const DIR = { data: null, filter: 'all', limit: 100 };
async function loadDirectory() { try { DIR.data = (await api('GET', '/api/stations')).stations; renderDirectory(); } catch (e) { toast(e.message, true); } }
function renderDirectory() {
    if (!DIR.data) return;
    const q = $('dirSearch').value.trim().toLowerCase();
    const online = new Map(); rooms().forEach(r => r.clients.forEach(c => online.set(c.callsign, r.name)));
    let rows = DIR.data;
    if (DIR.filter === 'online') rows = rows.filter(r => online.has(r.callsign));
    if (DIR.filter === 'talked') rows = rows.filter(r => r.talks > 0).sort((a, b) => b.duration - a.duration);
    if (q) rows = rows.filter(r => [r.callsign, r.name, r.city, r.country].some(x => (x || '').toLowerCase().includes(q)));
    $('dirCount').textContent = num(rows.length);
    $('dirBody').innerHTML = rows.slice(0, DIR.limit).map(r => `<tr><td><span class="who station-link" data-click="openStation" ${ACT(r.callsign)}>${avatar(r.callsign, 'sm', r.sw)}<span><b>${roleBadge(r)}${esc(r.callsign)}${n8Badge(r)}</b><small>${esc(r.name)}</small></span></span></td>
        <td class="hide-sm">${flag(r.country)} ${esc(place(r))}</td><td class="hide-sm">${bandHtml(r)}</td>
        <td class="num">${r.talks || '<span class="dim">–</span>'}</td><td class="num hide-sm">${r.talks ? fmtDur(r.duration, true) : ''}</td>
        <td>${online.has(r.callsign) ? `<span class="pill ok">🟢 ${esc(online.get(r.callsign))}</span>` : `${ago(r.last_ts)}${r.last_net ? ` <span class="dim">· ${esc(r.last_net)}</span>` : ''}`}</td></tr>`).join('')
        || '<tr><td colspan="6" class="empty">No station found.</td></tr>';
    $('dirMore').classList.toggle('hidden', rows.length <= DIR.limit);
    $('dirMore').textContent = `Show all ${num(rows.length)}`;
}
let dirT = null;
$('dirSearch').addEventListener('input', () => { clearTimeout(dirT); dirT = setTimeout(() => { DIR.limit = 100; renderDirectory(); }, 120); });
$('dirMore').addEventListener('click', () => { DIR.limit = 100000; renderDirectory(); });
bindSeg('dirFilter', v => { DIR.filter = v; DIR.limit = 100; renderDirectory(); });

// ---------------------------------------------------------------- chat
async function loadChat() {
    try { S.chat.entries = (await api('GET', '/api/chat?limit=200')).entries; renderChat(); } catch (e) { $('chatList').innerHTML = `<div class="empty">${esc(e.message)}</div>`; }
    if (isAdmin()) loadChatCompose(); else $('chatCompose').classList.add('hidden');
}
// 💬 2.37: admins write in the room chat – the dashboard logs in to the room as a small FRN client (Settings → 💬 Room chat)
async function loadChatCompose() {
    let d; try { d = S.chat.adm = await api('GET', '/api/admin/chat'); } catch (e) { return; }
    const el = $('chatCompose'); el.classList.remove('hidden');
    const cur = S.chat.room !== 'all' && d.rooms.includes(S.chat.room) ? S.chat.room : (S.chat.to || d.rooms.find(r => !/^test$/i.test(r)) || d.rooms[0] || '');
    const cl = d.clean || {}, plan = { daily: 'every day', weekly: 'every week', monthly: 'every month' }[cl.mode];
    const ready = d.enabled && d.configured;
    el.innerHTML = `<form class="chat-form" id="chatForm" data-submit="sendChat">
        <select id="chatRoom" title="Room">${d.rooms.map(r => `<option ${r === cur ? 'selected' : ''}>${esc(r)}</option>`).join('')}</select>
        <input type="text" id="chatText" maxlength="400" autocomplete="off" placeholder="${esc(ready ? 'Message to everybody in the room …' : 'Set up first: Settings → 💬 Room chat')}" ${ready ? '' : 'disabled'} translate="no">
        <button class="btn primary" id="chatSendBtn" ${ready ? '' : 'disabled'}>📤 <span>Send</span></button>
        <button type="button" class="btn" data-click="clearChat" title="Clean up">🧹 <span>Clean up</span></button></form>
        <div class="chat-info dim">${ready ? `✍️ <span>You write as</span> <b translate="no">${esc((d.callsign || '').toUpperCase())}</b>${d.sign ? ` <span>with</span> <code translate="no">[${esc(S.me.username)}]</code>` : ''}${connInfo(d)}`
            : `⚙️ <span>Writing needs an FRN account of its own</span> – <a href="#" data-click="showTab" data-args="[&quot;admin&quot;, &quot;settings:chat&quot;]">Settings → 💬 Room chat</a>`}
            · 🧹 ${plan ? `<span>Clean-up</span> <span>${esc(plan)}</span> – <span>next</span> ${esc(fmtDate(cl.next))}` : `<span>Messages are kept</span> ${esc(cl.days)} <span>days</span>`}
            · ${num(d.count)} <span>messages</span></div>`;
    $('chatRoom').onchange = e => { S.chat.to = e.target.value; };
}
function connInfo(d) {                // rooms where the chat account is logged in right now
    const c = (d.rooms_state || []);
    return c.length ? ` · 🔗 <span>in the room</span> <span translate="no">${esc(c.map(x => x.room).join(', '))}</span>` : '';
}
async function sendChat() {
    const t = $('chatText'), room = $('chatRoom').value, txt = t.value.trim();
    if (!txt) return;
    $('chatSendBtn').disabled = true;
    try { await api('POST', '/api/admin/chat/send', { room, text: txt }); t.value = ''; S.chat.to = room; toast(`📤 → ${room}`); }
    catch (e) { toast(e.message, true); }
    $('chatSendBtn').disabled = false; t.focus();
}
async function clearChat() {
    const room = S.chat.room !== 'all' ? S.chat.room : '';
    if (!await confirmBox({ title: room ? `Clean up the chat of ${room}?` : 'Clean up the whole chat?', body: 'The stored messages are deleted from the dashboard (the FRN clients keep theirs). This cannot be undone.' }, 'Delete', 'danger')) return;
    try { const r = await api('POST', '/api/admin/chat/clear', { room }); toast(`🧹 ${r.deleted}`); loadChat(); } catch (e) { toast(e.message, true); }
}
async function delChat(id) {
    try { await api('DELETE', `/api/admin/chat/${id}`); } catch (e) { toast(e.message, true); }
}
function renderChat() {
    const names = [...new Set(S.chat.entries.map(e => e.net || e.room))];
    $('chatFilter').innerHTML = [['all', 'All'], ...names.slice(0, 6).map(n => [n, n])].map(([v, l]) => `<button data-v="${esc(v)}" class="${S.chat.room === v ? 'active' : ''}">${esc(l)}</button>`).join('');
    const rows = S.chat.entries.filter(e => S.chat.room === 'all' || (e.net || e.room) === S.chat.room);
    $('chatList').innerHTML = rows.length ? rows.map(e => `<div class="msg">${avatar(e.callsign || '?', 'sm')}<div class="bubble"><div class="h"><b>${esc(e.callsign || 'unknown')}</b> · ${esc(e.net || e.room)} · ${fmtDate(e.ts)}${e.private ? ' · 🔒 private' : ''}${isAdmin() && e.id ? ` <button class="msg-del" title="Delete" data-click="delChat" ${ACT(+e.id)}>✕</button>` : ''}</div>
        <div class="txt">${esc(e.text)}</div></div></div>`).join('') : '<div class="empty">No messages yet.</div>';
}
$('chatFilter').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; S.chat.room = b.dataset.v; renderChat(); });

// ---------------------------------------------------------------- admin
// Admin menu: the same tree in every N8 system (N8 Kit) – Betrieb · Benutzer & Zugang · Darstellung · System
const ADMIN_PANES = ['settings', 'rooms', 'lists', 'accounts', 'users', 'system', 'theme', 'links', 'import', 'logs', 'audit', 'sys', 'news', 'gallery', 'portalcfg', 'widgets', 'mcp', 'author', 'downloads', 'mailsrv', 'mailboxes', 'mailshared', 'maileas', 'maildmarc', 'maildns', 'maildomains', 'dbcrypt', 'legal', 'mfa', 'emergency'];
// ✍️ 2.41: the authoring system – its own menu item for admins (a hub: overview with visitors, news, gallery, downloads …),
// the same branch also in the admin menu
const AUTHOR_GROUP = () => ({ id: 'portal', label: '✍️ Authoring system', items: [{ id: 'author', label: '📊 Overview' }, { id: 'news', label: '📝 News' },
    { id: 'gallery', label: '🗂️ Gallery' }, { id: 'downloads', label: '⬇️ Downloads' }, { id: 'portalcfg', label: '⚙️ Portal page' },
    { id: 'widgets', label: '🧩 Widgets' }, { id: 'mcp', label: '🤖 Claude & MCP' }] });
function adminGroups() {
    const G = N8Kit.nav.GROUPS;
    if (S.authorMode) return [AUTHOR_GROUP()];
    return [
        { id: 'betrieb', label: G.betrieb, items: [{ id: 'settings', label: '⚙️ Settings',
            children: (S.admin.sections || []).map(sec => ({ id: 'settings:' + sec.id, label: sec.title })) }, { id: 'rooms', label: '🏠 Rooms' }, { id: 'lists', label: '🛡️ Server lists' },
            { id: 'accounts', label: '🔑 FRN accounts' }, { id: 'import', label: '📥 Import' }, { id: 'logs', label: '📜 Logs' }] },
        // 📰 Portal: news (only admins are authors) and the portal page with its own domain
        AUTHOR_GROUP(),
        { id: 'zugang', label: G.zugang, items: [{ id: 'users', label: '👥 Benutzer' }, { id: 'mfa', label: '🛡️ 2FA & Anmeldung' }, { id: 'emergency', label: '🆘 Notzugang' }, { id: 'sessions', label: '🔑 Sitzungen' }, { id: 'audit', label: '📜 Protokoll' }] },
        { id: 'darstellung', label: G.darstellung, items: [{ id: 'theme', label: '🎨 Theme' }, { id: 'links', label: '🔗 Links' },
            { id: 'legal', label: '⚖️ Impressum & Datenschutz', ...(S.legalWarn ? { badge: '!', badgeClass: 'warn' } : {}) }] },
        // ✉️ N8 Mail: Postfix, Dovecot, Rspamd – every dashboard user has a mailbox
        { id: 'email', label: '✉️ E-Mail', items: [{ id: 'mailsrv', label: '📮 Mail server' }, { id: 'mailboxes', label: '📬 Mailboxes' }, { id: 'mailshared', label: '👥 Shared mailboxes' },
            { id: 'maileas', label: '📱 ActiveSync & Autodiscover' },
            { id: 'maildmarc', label: '🛡️ DMARC & BIMI' }, { id: 'maildns', label: '🧾 DNS templates' }] },
        { id: 'netz', label: G.netz, items: [{ id: 'ports', label: '🔌 Ports' }, { id: 'domains', label: '🔒 Domains & HTTPS' }, { id: 'maildomains', label: '✉️ Mail domains' }] },
        { id: 'system', label: G.system, items: [{ id: 'system', label: '🖥️ Server & data' }, ...N8Kit.nav.SYS_ITEMS.map(([id, label]) => ({ id, label, ...(id === 'sys-crashes' && S.crashNew ? { badge: String(S.crashNew), badgeClass: 'bad' } : {}) })),
            { id: 'backup', label: '💾 Backup', hidden: !(S.me && S.me.role === 'superadmin') },
            { id: 'dbcrypt', label: '🔐 Database encryption', ...(S.dbcOff ? { badge: '!', badgeClass: 'warn' } : {}) }] },
    ];
}
function showAdmin(a) {
    const [base, sub] = String(a || '').split(':');
    if (!adminGroups().some(g => g.items.some(i => i.id === base))) a = S.authorMode ? 'author' : 'settings';
    S.admin.tab = a;
    const nav = () => N8Kit.nav.tree($('adminNav'), adminGroups(), { active: a, key: S.authorMode ? 'frnadn-author' : 'frnadn-admin', onSelect: showAdmin });
    if (S.authorMode || S.tab === 'admin') history.replaceState(null, '', '#' + (S.authorMode ? 'author' : 'admin') + '/' + a);
    nav();
    const KIT = { users: 'access', sessions: 'access', audit: 'access', ports: 'net', domains: 'net' };   // N8 Kit 1.4
    const pane = base.startsWith('sys-') || KIT[base] ? 'sys' : base === 'backup' ? 'system' : (ADMIN_PANES.includes(base) ? base : 'settings');
    ADMIN_PANES.forEach(x => $('admin-' + x).classList.toggle('hidden', x !== pane));
    if (KIT[base] === 'access') {          // 👥 Benutzer & Zugang – wie HBlink4-FreeRadioID, gleich in allen N8-Systemen
        const el = $('admin-sys'); el.className = 'tab-pane-inner';
        N8Kit.access.view(el, base, { req: api, me: S.me || {}, fields: ['display_name'], toast: (m, bad) => toast(m, bad),
            roles: [{ id: 'superadmin', label: 'Superadmin', assign: 'none' }, { id: 'admin', label: 'Admin', assign: 'superadmin' }, { id: 'user', label: 'Benutzer', assign: 'all' }],
            note: 'Admins verwalten Räume, Listen, Benutzer und Einstellungen. Der Superadmin wird bei der Installation angelegt (python -m frnadn set-superadmin).',
            // 🛡️ 2.57: second factor of each user – and „2FA zurücksetzen“ when phone and keys are lost
            columns: [{ label: '2FA', html: u => u.mfa && u.mfa.active ? `<span class="n8-role n8-role-user" title="${esc([u.mfa.totp ? 'Authenticator-App' : '', u.mfa.passkeys ? u.mfa.passkeys + ' Passkey(s)' : '', u.mfa.mail_pw_off ? 'Passwort für Mailprogramme gesperrt' : ''].filter(Boolean).join(' · '))}">🛡️ ${u.mfa.totp ? '📱' : ''}${u.mfa.passkeys ? '🔑' : ''}${u.mfa.mail_pw_off ? ' ✉️🔒' : ''}</span>` : '<span class="dim">–</span>' }],
            actions: u => u.mfa && u.mfa.active && (u.role !== 'admin' || (S.me || {}).role === 'superadmin') && (u.role !== 'superadmin' || (S.me || {}).role === 'superadmin')
                ? [{ label: '2FA zurücksetzen', run: (x, reload) => adminMfaReset(x.id, x.username).then(reload) }] : [] });
    } else if (KIT[base] === 'net') {      // 🌐 Netz, Ports & Domains – wie N8 Crosslink
        const el = $('admin-sys'); el.className = 'tab-pane-inner';
        N8Kit.net.view(el, base, { req: api, toast: (m, bad) => toast(m, bad) });
    } else if (pane === 'sys') loadSysView(base.slice(4));
    else ({ settings: loadSettings, rooms: loadRoomsAdmin, lists: loadLists, accounts: loadAccounts, users: loadUsers,
       system: loadSystem, theme: loadThemeAdmin, links: loadLinksAdmin, import: loadImportAdmin, logs: loadLogs, audit: loadAudit,
       news: loadNewsAdmin, gallery: loadGalleryAdmin, mcp: loadMcpAdmin, author: loadAuthorHub, downloads: loadDownloadsAdmin, portalcfg: loadPortalAdmin, widgets: loadWidgetsAdmin, mailsrv: loadMailSrv, mailboxes: loadMailboxes, mailshared: loadMailShared, maileas: loadMailEas, maildmarc: loadMailDmarc,
       maildns: loadMailDns, maildomains: loadMailDomains, dbcrypt: loadDbcryptAdmin, legal: loadLegalAdmin, mfa: loadMfaAdmin, emergency: loadEmergencyAdmin })[pane]()
       .then(() => {
           if (pane === 'system') {             // 💾 Backup has its own entry like in the other N8 systems
               [...$('admin-system').children].forEach(c => { c.hidden = base === 'backup' ? c.id !== 'backupTiles' : c.id === 'backupTiles'; });
               return;
           }
           if (pane !== 'settings') return;
           nav();                                // the sections of the settings are the children in the menu
           document.querySelectorAll('#admin-settings form[data-sec]').forEach(f => { f.hidden = !!sub && f.dataset.sec !== sub; });
           const top = $('setServerTile'); if (top) top.hidden = !!sub;
           const box = document.querySelector('#admin-settings .tiles'); if (box) box.classList.toggle('one', !!sub);
       })
       .catch(e => $('admin-' + pane).innerHTML = `<div class="tile"><div class="notice-box">⚠️ ${esc(e.message)}</div></div>`);
    if (S.tab === 'admin') history.replaceState(null, '', '#admin/' + a);
}
// Admin → System: update, services, permissions & sudo, keep-alive – the N8 Kit views, identical in every N8 system
function loadSysView(name) {
    N8Kit.sys.view($('admin-sys'), name, {
        req: api, console: 'sudo /opt/adn-frn-server/scripts/n8-admin.sh', onAck: () => { S.crashNew = 0; if (S.tab === 'admin') showAdmin(S.admin.tab); },
        update: window.adnUpdate ? { load: window.adnUpdate.load, onInstall: () => window.upgradeNow('github') } : undefined,
        extra: box => { if (window.adnUpdate) window.adnUpdate.java(box); },
    });
}
function setRestart(on) { $('restartBanner').classList.toggle('hidden', !on); }
async function serverCtl(action, btn) {
    const txt = { restart: ['Restart the FRN server?', 'All stations are disconnected and reconnect by themselves after a few seconds. The new configuration is used.', 'Restart'],
        stop: ['Stop the FRN server?', 'All stations are disconnected and nobody can connect until it is started again.', 'Stop'],
        start: ['Start the FRN server?', 'The FRN server starts with the current configuration.', 'Start'] }[action];
    if (!await confirmBox({ title: txt[0], body: txt[1] }, txt[2], action === 'stop' ? 'danger' : 'primary')) return;
    if (btn) btn.disabled = true;
    try { const r = await api('POST', `/api/admin/server/${action}`, {}); setRestart(false); toast(action === 'stop' ? 'FRN server stopped' : 'FRN server is starting …'); S.live && (S.live.server = r.server); }
    catch (e) { toast(e.message, true); }
    if (btn) btn.disabled = false;
    if (S.tab === 'admin' && ['settings', 'system'].includes(S.admin.tab)) setTimeout(() => showAdmin(S.admin.tab), 2500);
}
function restartServer(btn) { return serverCtl('restart', btn); }
function serverBox(st, jar) {
    const ok = st.running, svc = st.service || 'unknown';
    return `<div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap">
        <span class="dot ${ok ? 'on' : 'off'}"></span><b>Java FRN server</b>
        <span class="dim">${ok ? `port ${esc(st.listen.join(', '))} · ${st.clients} stations · since ${fmtDate(st.started)}` : svc === 'active' ? 'starting …' : `service ${esc(svc)}`}
            · ${esc(st.version || (jar ? jar.version + ' (' + jar.build + ')' : 'version unknown'))}</span>
        <span style="flex:1"></span>
        ${svc === 'active' ? `<button class="btn small" data-click="serverCtl" data-args="[&quot;stop&quot;, &quot;@this&quot;]">⏹ Stop</button>` : `<button class="btn small" data-click="serverCtl" data-args="[&quot;start&quot;, &quot;@this&quot;]">▶ Start</button>`}
        <button class="btn small primary" data-click="serverCtl" data-args="[&quot;restart&quot;, &quot;@this&quot;]">🔄 Restart</button></div>
        ${st.error ? `<div class="notice-box" style="margin-top:10px">⚠️ ${esc(st.error)}<div style="margin-top:6px">📋 <span>The reason is in the public FRN error log:</span> <a href="#" data-click="showAdmin" data-args="[&quot;logs&quot;]">Logs → FRN error log</a> · <a href="http://log.freeradionetwork.de:60080/error_log.php" target="_blank" rel="noopener">open the complete log ↗</a></div></div>` : ''}`;
}
function fieldHtml(f) {
    const lbl = `<label for="f_${f.key}">${esc(f.label)}</label>`;
    const help = f.help ? `<div class="help">${esc(f.help)}</div>` : '';
    let input;
    if (f.kind === 'bool') input = `<label class="switch"><input type="checkbox" id="f_${f.key}" name="${f.key}" ${f.value ? 'checked' : ''}><span></span></label>`;
    else if (f.kind === 'choice') input = `<select id="f_${f.key}" name="${f.key}">${f.choices.map(c => `<option value="${esc(c[0])}" ${String(c[0]) === String(f.value ?? '') ? 'selected' : ''}>${esc(c[1])}</option>`).join('')}</select>`;
    else if (f.kind === 'longtext') return `<div class="row wide">${lbl}<textarea id="f_${f.key}" name="${f.key}" spellcheck="false" style="min-height:70px">${esc(f.value)}</textarea>${help}</div>`;
    else if (f.kind === 'password') input = `<div class="pw-wrap"><input type="password" id="f_${f.key}" name="${f.key}" value="${esc(f.value)}" autocomplete="new-password"><button type="button" class="btn small" data-click="pwEyeClear" data-args="[&quot;@this&quot;]">👁</button></div>`;
    else if (f.kind === 'int' && f.choices && f.choices.length) {     // presets, a value set by hand stays selectable
        const opts = f.choices.some(c => String(c[0]) === String(f.value)) ? f.choices : [[f.value, `${f.value} (custom)`], ...f.choices];
        input = `<select id="f_${f.key}" name="${f.key}">${opts.map(c => `<option value="${esc(c[0])}" ${String(c[0]) === String(f.value ?? '') ? 'selected' : ''}>${esc(c[1])}</option>`).join('')}</select>`;
    }
    else if (f.kind === 'int') input = `<input type="number" id="f_${f.key}" name="${f.key}" value="${esc(f.value ?? '')}" ${f.min != null ? `min="${f.min}"` : ''} ${f.max != null ? `max="${f.max}"` : ''}>`;
    else input = `<input type="text" id="f_${f.key}" name="${f.key}" value="${esc(f.value ?? '')}">`;
    return `<div class="row">${lbl}${input}${help}</div>`;
}
function formValues(form) { const v = {}; form.querySelectorAll('[name]').forEach(i => { if (i.dataset.skip) return; v[i.name] = i.type === 'checkbox' ? i.checked : i.value; }); return v; }

// settings: everything of server.properties plus the dashboard
async function loadSettings() {
    const d = await api('GET', '/api/admin/settings');
    S.admin.sections = d.sections.filter(x => x.id !== 'https');      // HTTPS steht nur unter 🌐 Netz, Ports & Domains
    setRestart(d.restart_needed);
    $('admin-settings').innerHTML = `<div class="tile" id="setServerTile" style="margin-bottom:14px">${serverBox(d.server, d.jar)}
        <div class="actions" style="justify-content:flex-start;margin-top:10px"><button class="btn small" data-click="checkUpdate" data-args="[&quot;@this&quot;]">⬆️ Check for update</button>
            <button class="btn small" data-click="showProps">🧾 Show server.properties</button><span class="dim" id="javaUpdInfo" style="font-size:12.5px"></span></div></div>
        <div class="tiles">${S.admin.sections.map(sec => `
        <form class="tile" data-sec="${sec.id}" data-submit="saveSettings" data-args="[&quot;@this&quot;]"><h3>${esc(sec.title)}</h3><div class="subt">${esc(sec.subtitle)}</div>
            ${sec.id === 'sysman' ? '<div class="notice-box">🌐 Registered at the SystemManager the server is listed in the FRN system and checks the logins there. The SystemManager tests that address and port are reachable from the internet – set up port forwarding first.</div><div class="notice-box">🔑 Every FRN server needs its own FRN account – the same e-mail and password on two servers are refused (“the same credentials are already online on another server”). <button type="button" class="btn small" style="margin-left:6px" data-click="openFrnPassword">📧 Request FRN password</button></div>' : ''}
            ${sec.id === 'cluster' ? '<div id="clusterBox" class="cl-box"><span class="dim">…</span></div>' : ''}
            ${sec.id === 'sysman' ? `<div class="el-inline"><h4>📋 Public FRN error log <span id="frnElBadge"></span></h4>
                <div class="subt">The reason for refused logins (wrong FRN password, unknown owner, multiple connection …) – also checked in the background: right after a problem of the FRN server, then every 2 minutes, new reasons appear in the events.</div>
                <div id="frnElList"><div class="dim">loading …</div></div>
                <div class="actions" style="justify-content:flex-start"><button type="button" class="btn small" data-click="loadFrnErrorlog" data-args="[true]">🔄 Reload</button>
                <a class="btn small" href="http://log.freeradionetwork.de:60080/error_log.php" target="_blank" rel="noopener">📋 Open the complete error log ↗</a></div></div>` : ''}
            ${sec.fields.map(fieldHtml).join('')}<div class="actions">${sec.id === 'cluster' ? '<button type="button" class="btn" data-click="clusterKey" data-args="[&quot;@this&quot;]">🎲 New key</button>' : ''}<button class="btn primary">Save</button></div></form>`).join('')}</div>`;
    if (S.admin.sections.some(x => x.id === 'cluster')) loadCluster();
    if ($('frnElList')) loadFrnErrorlog(false);
}

// 🔁 Master & Backup – status, sync, maintenance switch, FRN password for both servers (frnadn/cluster.py)
async function loadCluster() {
    const box = $('clusterBox'); if (!box) return;
    let d; try { d = await api('GET', '/api/admin/cluster'); } catch (e) { box.innerHTML = `<div class="notice-box">⚠️ ${esc(e.message)}</div>`; return; }
    const role = { off: 'Single server', master: 'Master', backup: 'Backup' }[d.role] || d.role;
    const p = d.peer, last = d.last || {}, m = d.maintenance && d.maintenance.since;
    const peer = !p ? (d.role === 'off' ? '' : '<span class="dim">Enter the partner and the sync key, then save.</span>')
        : p.ok === false ? `<span class="cl-bad">✕ ${esc(p.error)}</span>`
        : `<span class="cl-ok">✓ ${esc(p.title || '')}</span> <span class="dim">· <span>${esc(({ master: 'Master', backup: 'Backup' })[p.role] || p.role)}</span> · ${esc(p.version)} · <span>${p.frn && p.frn.running ? `FRN: ${p.frn.clients} stations` : 'FRN stopped'}</span></span>`;
    const bits = !last.ok ? [] : [last.changed === false ? 'unchanged' : 'taken over',
        ...(last.counts ? [`${last.counts.rooms} rooms`, `${last.counts.frn_accounts} accounts`, `${last.counts.frn_lists + last.counts.room_access} list entries`] : []),
        ...(last.parts && last.parts.length ? [`${last.parts.length} parts updated`] : []), ...(last.files ? [`${last.files} files`] : []),
        ...(last.blobs ? [`${last.blobs} download files`] : []),
        ...(last.restart === 'done' ? ['FRN server restarted'] : last.restart && last.restart.startsWith('pending') ? ['restart pending – stations connected'] : [])];
    const lastTxt = !last.time ? '<span class="dim">never</span>'
        : last.ok ? `<span class="cl-ok">✓</span> ${fmtDate(last.time)} <span class="dim">${bits.map(b => `· <span>${esc(b)}</span>`).join(' ')}</span>`
        : `<span class="cl-bad">✕ ${fmtDate(last.time)}</span> <span class="cl-bad">${esc(last.error || '')}</span>`;
    const same = d.same_account || (d.guard && d.guard.since) ? `<div class="notice-box cl-alarm">⛔ <b>Master and backup use the same FRN account.</b> <span>The SystemManager lets only one of them online – the other one gets “wrong credentials” and its FRN server stops. Request an own FRN password for the backup and enter it there under SystemManager.</span>
        ${d.guard && d.guard.since ? `<div style="margin-top:6px">🔒 <b>FRN server here stopped and locked</b> <span class="dim">· ${fmtDate(d.guard.since)}</span> – <span>it starts by itself as soon as an own FRN account is saved under SystemManager.</span></div>`
          : d.role === 'master' ? '<div style="margin-top:6px">🔒 <span>The backup stops and locks its FRN server by itself (at the next sync or status check) – the master stays online.</span></div>' : ''}</div>` : '';
    const rows = d.role === 'off' ? '<div class="dim">Choose the role of this server below: the master gives its configuration, the backup takes it over every full hour. The failover itself is done by FRN: the clients go to the backup address when this server is gone.</div>' : `
        <div class="cl-grid">
            <span>Role</span><b><span>${esc(role)}</span>${m ? ' · <span class="cl-warn">🛠️ maintenance – stations are on the backup</span>' : ''}</b>
            <span>Partner</span><div>${peer}</div>
            <span>Last sync</span><div>${lastTxt}</div>
            ${d.next ? `<span>Next sync</span><div>${fmtDate(d.next)}</div>` : ''}
            ${d.role === 'master' && d.last_export && d.last_export.time ? `<span>Last fetch by the backup</span><div>${fmtDate(d.last_export.time)}</div>` : ''}
            <span>Pushed to the clients</span><div>${d.pushed && d.pushed.host ? `<span class="mono">${esc(d.pushed.host)}:${esc(d.pushed.port)}</span> <span class="dim">· <span>${d.role === 'master' ? 'every client on the MAIN gets the BACKUP at login' : 'every client on the BACKUP gets the MAIN at login'}</span>${d.pushed.source === 'manual' ? ' · <span>set by hand under FRN server</span>' : d.pushed.source === 'dashboard' ? ' · <span>FRN address of the partner not known yet – sync once</span>' : ''}</span>` : '–'}</div>
            <span>Transfer</span><div>🔐 <span>encrypted with the sync key</span></div>
        </div>
        <div class="actions" style="justify-content:flex-start">
            <button type="button" class="btn small primary" data-click="clusterSync" data-args="[&quot;@this&quot;]">🔄 Sync now</button>
            ${d.role === 'master' ? (m ? '<button type="button" class="btn small" data-click="clusterMaint" data-args="[false, &quot;@this&quot;]">↩️ Take back from the backup</button>'
                                       : '<button type="button" class="btn small" data-click="clusterMaint" data-args="[true, &quot;@this&quot;]">🛠️ Hand over to the backup</button>') : ''}
        </div>`;
    const acc = (a, who) => !a ? `<span class="dim">unknown – sync or open the partner once</span>`
        : a.standalone ? '<span class="dim">stand-alone (no SystemManager)</span>'
        : a.email ? `<span class="mono">${esc(a.email)}</span> <span class="dim">· <span>${a.password_set ? '🔑 password set' : '⚠️ no password'}</span>${a.host ? ' · ' + esc(a.host) : ''}</span>`
        : '<span class="cl-bad">no FRN account entered</span>';
    const accounts = d.accounts ? `<div class="cl-acc"><div class="cl-acc-h">🔑 <b>FRN accounts at the SystemManager</b> <span class="dim">– never touched by the sync, every server keeps its own</span></div>
        <div class="cl-grid"><span>Master</span><div class="${d.same_account ? 'cl-bad' : ''}">${acc(d.accounts.master)}</div>
        <span>Backup</span><div class="${d.same_account ? 'cl-bad' : ''}">${acc(d.accounts.backup)}</div></div>
        <div class="cl-own">
            <div class="cl-own-l">FRN account of this server (${d.role === 'master' ? 'Master' : 'Backup'})</div>
            <input type="text" inputmode="email" name="sysman.email" data-skip="1" placeholder="E-mail" value="${esc(d.accounts[d.role] ? d.accounts[d.role].email || '' : '')}" autocomplete="off" spellcheck="false">
            <input type="password" name="sysman.password" data-skip="1" placeholder="${d.accounts[d.role] && d.accounts[d.role].password_set ? '•••••••• (unchanged)' : 'FRN password'}" autocomplete="new-password">
            <button type="button" class="btn small primary" data-click="clusterOwnSave" data-args="[&quot;@this&quot;]">💾 Save account</button></div></div>` : '';
    // 📡 where are the stations – and send stray ones back to the master
    const mine = d.frn ? d.frn.clients : 0, theirs = p && p.ok !== false && p.frn ? (p.frn.running ? p.frn.clients : null) : undefined;
    const cnt = n => n === undefined ? '<span class="dim">unknown</span>' : n === null ? '<span class="dim">FRN stopped</span>' : `<b>${n}</b> <span>${n === 1 ? 'station' : 'stations'}</span>`;
    const onB = d.role === 'backup' ? mine : theirs, lr = d.last_return || {}, pend = (d.return_pending && d.return_pending.since) || (p && p.frn && p.frn.returning);
    const stray = !m && onB > 0 ? ' <span class="cl-warn">⚠️ <span>stray – they belong on the master</span></span>' : '';
    const lastRet = !lr.time ? '<span class="dim">never</span>'
        : `<span class="${lr.ok === false ? 'cl-bad' : 'cl-ok'}">${lr.ok === false ? '✕' : '✓'}</span> ${fmtDate(lr.time)} <span class="dim">· <span>${esc(lr.by || '')}</span>${lr.detail ? ` · <span>${esc(lr.detail)}</span>` : ''}</span>`;
    const stations = d.role === 'off' ? '' : `<div class="cl-acc"><div class="cl-acc-h">📡 <b>Stations</b> <span class="dim">– where the stations are connected now</span></div>
        <div class="cl-grid"><span>Master</span><div>${cnt(d.role === 'master' ? mine : theirs)}</div>
            <span>Backup</span><div>${cnt(onB)}${stray}${pend ? ' <span class="cl-warn">⏳ <span>sending back – the FRN server of the backup starts again shortly</span></span>' : ''}</div>
            <span>Last sent back</span><div>${lastRet}</div>
            <span>Automatically</span><div>${d.auto_return ? '✅ <span>on – every 5 minutes</span>' : '<span class="dim">off – set below</span>'} <span class="dim">· <span>pause</span> ${esc(d.return_pause)} s</span></div></div>
        <div class="actions" style="justify-content:flex-start">${m ? '<span class="dim">Maintenance is on – “Take back from the backup” brings the stations back.</span>'
            : `<button type="button" class="btn small primary" data-click="clusterReturn" data-args="[&quot;@this&quot;]">🧲 Force stations back to the master</button>
               <span class="dim" style="font-size:12.5px">The FRN server of the backup stops for a short time – its stations switch to the master.</span>`}</div></div>`;
    // 💤 2.55: standby of the backup – FRN and mail server off while the master runs
    const sb = d.standby || {}, sbs = sb.state || {}, pst = p && p.standby ? p.standby : {};
    const sbState = d.role === 'backup' ? sbs : pst;
    const sbMode = !sb.on && d.role === 'backup' ? '<span class="dim">off – FRN and mail server run here as before</span>'
        : sbState.mode === 'standby' ? '<span class="cl-ok">💤 <span>standby – FRN and mail server of the backup are off, the master serves</span></span>'
        : sbState.mode === 'active' ? '<span class="cl-warn">🔥 <span>backup active – FRN and mail server run on the backup</span></span>'
        : '<span class="dim">not checked yet</span>';
    // 🔀 2.61: FRN stations that still come to the backup in standby go on to the master (only the FRN port)
    const fw = d.role === 'backup' ? (sb.forward || {}) : (p && p.forward) || {};
    const fwNow = f => `<b>${esc(f.active || 0)}</b> <span>${f.active === 1 ? 'station' : 'stations'}</span> <span>now</span> <span class="dim">· ${esc(f.total || 0)} <span>since the start</span></span>`;
    const fwList = f => (f.connections || []).length ? `<details class="cl-scope" style="margin-top:4px"><summary class="dim">📋 <span>Forwarded connections</span></summary><ul class="cl-local">${(f.connections || []).map(c =>
        `<li class="mono">${esc(c.ip)} <span class="dim">· <span>since</span> ${fmtDate(c.since)}</span></li>`).join('')}</ul></details>` : '';
    const fwRow = d.role === 'off' ? '' : `<span>FRN stations</span><div>${
        d.role === 'master' ? (!p || !p.forward ? '<span class="dim">unknown</span>' : fw.running ? `🔀 <span>the backup forwards stray stations here</span> · ${fwNow(fw)}` : '<span class="dim">the backup does not forward right now</span>')
        : !fw.on ? '<span class="dim">forwarding off – stations that still come here get no answer in standby</span>'
        : fw.running ? `<span class="cl-ok">🔀 <span>forwarded to the master</span></span> <span class="dim mono">:${esc(fw.port)} → ${esc(fw.target)}</span><br>${fwNow(fw)}${fwList(fw)}`
        : fw.error ? `<span class="cl-warn">⚠️ <span>${esc(fw.error)}</span></span> <span class="dim mono">→ ${esc(fw.target)}</span>`
        : `<span class="dim">own FRN server serves – forwarding only in standby</span> <span class="dim mono">→ ${esc(fw.target)}</span>`}</div>`;
    const standby = d.role === 'off' ? '' : `<div class="cl-acc"><div class="cl-acc-h">💤 <b>Standby of the backup</b> <span class="dim">– the hourly sync goes on</span></div>
        <div class="cl-grid"><span>State</span><div>${sbMode}${sbState.since ? ` <span class="dim">· <span>since</span> ${fmtDate(sbState.since)}</span>` : ''}</div>
            ${sbState.reason ? `<span>Reason</span><div>${esc(sbState.reason)}${sbState.fails ? ` <span class="dim">· ${esc(sbState.fails)}/3 <span>checks failed</span></span>` : ''}</div>` : ''}
            ${sbState.checked ? `<span>Last check</span><div>${fmtDate(sbState.checked)} <span class="dim">· <span>every minute</span></span></div>` : ''}
            ${d.role === 'backup' ? `<span>Web requests</span><div>${sb.redirect && sbState.mode === 'standby' ? `↪️ <span>go to the master</span> <span class="dim mono">${esc(d.peer_url || '')}</span> <span class="dim">· <a href="/standby-bypass">/standby-bypass</a> <span>lets this browser work here</span></span>` : '<span class="dim">served here</span>'}</div>` : ''}
            ${fwRow}
            <span>Mail server here</span><div>${!sb.mail || !sb.mail.enabled ? '<span class="dim">not switched on</span>' : sb.mail.running ? '<span class="cl-ok">✓ <span>running</span></span>' : sb.mail.standby ? '💤 <span>standby</span>' : '<span class="cl-bad">✕ <span>does not answer</span></span>'}</div></div>
        <div class="dim" style="font-size:12.5px;margin-top:6px">Master away for 3 minutes or in maintenance → the backup starts its FRN and mail server. Then switch the IP / DNS of the names to the backup. Master back (FRN server up for 2 minutes) → standby again</div>
        ${d.role === 'backup' ? '<div class="actions" style="justify-content:flex-start"><button type="button" class="btn small" data-click="clusterStandby" data-args="[&quot;@this&quot;]">🔍 Check now</button></div>' : ''}</div>`;
    // ⬆️ updates of both servers – each with check and update now
    const card = (w, label) => `<div class="cl-upd-card" id="clUpd-${w}"><h4>${w === 'master' ? '👑' : '🛟'} <span>${label}</span>${w === d.role ? ' <span class="dim">(<span>this server</span>)</span>' : ''}</h4>
        <div class="cl-upd-body"><span class="dim">…</span></div>
        <div class="actions"><button type="button" class="btn small" data-click="clusterUpd" ${ACT(String(w), 'check', '@this')}>🔍 Check</button>
            <button type="button" class="btn small primary" data-click="clusterUpd" ${ACT(String(w), 'run', '@this')}>⬆️ Update now</button></div></div>`;
    const updates = d.role === 'off' ? '' : `<div class="cl-acc"><div class="cl-acc-h">⬆️ <b>Updates of both servers</b> <span class="dim">– dashboard from GitHub and Java FRN server, the partner over the encrypted connection</span></div>
        <div class="cl-upd">${card('master', 'Master')}${card('backup', 'Backup')}</div></div>`;
    box.innerHTML = same + rows + clusterScope(d) + standby + stations + updates + accounts + `<div class="actions" style="justify-content:flex-start">
        <span class="dim" style="font-size:12.5px">Every server needs its own FRN account:</span>
        <button type="button" class="btn small" data-click="openFrnPassword" data-args="[&quot;master&quot;]">📧 FRN password Master</button>
        <button type="button" class="btn small" data-click="openFrnPassword" data-args="[&quot;backup&quot;]">📧 FRN password Backup</button></div>`;
    if (d.role !== 'off') ['master', 'backup'].forEach(w => clusterUpd(w, 'status'));
}
// 📋 2.54: what goes to the backup – from the registry of cluster.py (everything new must be listed there)
const CL_GROUPS = { frn: '📡 FRN', portal: '📰 Portal & authoring system', users: '👤 Users', mail: '✉️ N8 Mail', mcp: '🤖 Claude & MCP',
    look: '🎨 Look', stats: '📈 Visitor statistics (added up)', settings: '⚙️ Settings & more' };
const CL_ITEMS = { rooms: 'Rooms', room_access: 'Access lists', frn_lists: 'Admin, mute and block lists', frn_accounts: 'FRN accounts',
    stations: 'Station directory', news: 'News', news_images: 'Pictures in news', media: 'Gallery', downloads: 'Downloads',
    download_files: 'Download files', portal_widgets: 'Widgets', users: 'Dashboard users and their mailboxes', mail_aliases: 'Aliases',
    mail_signatures: 'Signatures', mail_oof: 'Automatic replies', mail_rules: 'Mail rules', mail_shared: 'Shared mailboxes', mail_groups: 'Groups', mail_group_members: 'Group members',
    mail_perms: 'Permissions (shares, send as)', mcp_tokens: 'MCP access', mcp_clients: 'OAuth clients', mcp_oauth: 'OAuth tokens',
    client_logos: 'Client logos', portal_visits: 'Portal visitors', site_visits: 'Visitors per domain', site_areas: 'Visited areas',
    portal_reads: 'Read articles', 'branding/': 'Logo, site icon, link menu', 'dav/': 'Calendars and contacts', settings: 'Settings' };
function clusterScope(d) {
    const sc = d.scope; if (!sc || d.role === 'off') return '';
    const item = x => x.startsWith('kv:') ? 'Theme, legal notice, release news, calendar feeds, BIMI logo' : CL_ITEMS[x] || x;
    const syn = Object.entries(sc.synced).filter(([, v]) => v.length).map(([g, v]) =>
        `<span>${esc(CL_GROUPS[g] || g)}</span><div>${v.map(x => `<span class="cl-chip">${esc(item(x))}</span>`).join(' ')}</div>`).join('');
    const loc = Object.entries(sc.local).map(([why, v]) => `<li><span>${esc(why)}</span> <span class="dim mono">${v.map(esc).join(', ')}</span></li>`).join('');
    return `<div class="cl-acc"><details class="cl-scope"><summary>📋 <b>What goes to the backup</b> <span class="dim">– everything, also every new feature (the master is where things are edited)</span></summary>
        <div class="cl-grid">${syn}</div>
        <div class="cl-acc-h" style="margin-top:10px">🏠 <b>Stays on each server</b></div><ul class="cl-local">${loc}
        <li><span>Settings of this machine</span> <span class="dim mono">${sc.local_settings.map(esc).join(', ')}</span></li></ul></details></div>`;
}
async function clusterStandby(btn) {
    btn.disabled = true;
    try { const r = await api('POST', '/api/admin/cluster/standby', {}); toast((r.state && r.state.reason) || 'Checked'); loadCluster(); }
    catch (e) { toast(e.message, true); } finally { btn.disabled = false; }
}
async function clusterReturn(btn) {
    if (!await confirmBox({ title: 'Force the stations back to the master?', body: 'The FRN server of the backup stops for a short time (pause set below) and starts again. Its stations lose the connection for a moment and switch to the master – their backup address. Whoever is transmitting there right now is cut off.' }, 'Send back', 'danger')) return;
    btn.disabled = true; toast('Sending the stations back …');
    try {
        const r = await api('POST', '/api/admin/cluster/return', {});
        toast(r.stopped ? `Stations sent back – ${r.clients} on the way to the master` : (r.detail || 'Nothing to send back'), r.ok === false);
    } catch (e) { toast(e.message, true); }
    btn.disabled = false; loadCluster();
    setTimeout(() => { if ($('clusterBox')) loadCluster(); }, 25000);
}
const _clUpdPoll = {};
function clusterUpdBody(d) {
    if (!d) return '<span class="dim">…</span>';
    if (d.ok === false) return `<div class="cl-bad">✕ <span>${esc(d.error || 'not reachable')}</span></div>`;
    const db = d.dashboard || {}, j = d.java || {}, r = d.result;
    const line = (label, cur, upd, latest, err) => `<span>${label}</span><div><span class="mono">${esc(cur || '–')}</span> ${err ? `<span class="cl-bad">✕ <span>${esc(err)}</span></span>`
        : upd ? `<span class="cl-warn">→ <span class="mono">${esc(latest || 'new')}</span> <span>available</span></span>` : '<span class="cl-ok">✓ <span>up to date</span></span>'}</div>`;
    return `<div class="cl-grid">${line('Dashboard', db.installed + (db.commit ? ' · ' + db.commit : ''), db.update, db.latest + (db.behind ? ` (${db.behind} commits)` : ''), db.error)}
        ${line('Java FRN server', j.installed, j.update, j.latest, j.error)}
        <span>Checked</span><div>${d.checked ? fmtDate(d.checked) : '<span class="dim">never</span>'}</div>
        ${r && r.time ? `<span>Last update</span><div><span class="${r.ok ? 'cl-ok' : 'cl-bad'}">${r.ok ? '✓' : '✕'}</span> ${fmtDate(r.time)} <span class="dim">${esc(r.from || '')} → ${esc(r.to || '')} ${esc(r.message || '')}</span></div>` : ''}</div>
        ${db.update && db.commits && db.commits.length ? `<ul class="cl-commits">${db.commits.map(c => `<li><span class="mono">${esc(c.short)}</span> ${esc(c.message || '')}</li>`).join('')}</ul>` : ''}
        ${db.update && !db.can && db.hint ? `<div class="notice-box" style="margin-top:8px">${esc(db.hint)}</div>` : ''}
        ${d.running ? '<div class="cl-warn" style="margin-top:8px">⏳ <span>Update running – the web interface restarts</span></div>' : ''}`;
}
async function clusterUpd(w, action, btn) {
    const card = $('clUpd-' + w); if (!card) return;
    const body = card.querySelector('.cl-upd-body'), label = w === 'master' ? 'Master' : 'Backup';
    if (action === 'run') {
        if (!await confirmBox({ title: `Update the ${label} now?`, body: 'Installs what is new: the Java FRN server (it restarts – its stations switch to the partner for a moment; on the master the backup sends them back afterwards) and the dashboard (as root: fast-forward, packages, permissions, restart, check – otherwise the previous version is restored).' }, 'Update now')) return;
    }
    if (btn) btn.disabled = true;
    if (action !== 'status') body.innerHTML = `<span class="dim">${action === 'run' ? '⏳ <span>Updating</span> …' : '🔍 <span>Checking</span> …'}</span>`;
    let d;
    try { d = await api('POST', '/api/admin/cluster/update', { server: w, action }); }
    catch (e) { d = { ok: false, error: e.message }; }
    if (btn) btn.disabled = false;
    if (action === 'run' && d.steps) {
        modal(`<h2>⬆️ <span>Update</span> ${label}</h2><div class="cl-steps">${d.steps.map(x => `<div>${x.ok ? '✅' : '⚠️'} <span>${esc(x.step)}</span> <span class="dim">${esc(x.detail || '')}</span></div>`).join('')}</div>
            <div class="actions"><button class="btn primary" data-click="closeModal">OK</button></div>`);
        if (d.restarting) clusterUpdFollow(w, d, !!d.self);
        else clusterUpd(w, 'status');
        return;
    }
    if (!card.isConnected) return;
    body.innerHTML = clusterUpdBody(d);
}
function clusterUpdFollow(w, from, self) {
    const t0 = Date.now() / 1000;
    // the dashboard of that server restarts: ask again until it answers with the new version (at most 5 minutes)
    clearInterval(_clUpdPoll[w]); let n = 0;
    const body = () => { const c = $('clUpd-' + w); return c && c.querySelector('.cl-upd-body'); };
    if (body()) body().innerHTML = '<span class="cl-warn">⏳ <span>Update running – the web interface restarts</span> …</span>';
    _clUpdPoll[w] = setInterval(async () => {
        if (++n > 38 || !body()) { clearInterval(_clUpdPoll[w]); return; }
        let d; try { d = await api('POST', '/api/admin/cluster/update', { server: w, action: 'status' }); } catch (e) { return; }
        const done = d.version !== from.version || (d.dashboard || {}).commit !== from.commit || (d.result && d.result.time > t0);
        if (d.ok === false || d.running || !done) return;
        clearInterval(_clUpdPoll[w]);
        toast(d.result && d.result.ok === false && d.result.time > t0 ? `${w === 'master' ? 'Master' : 'Backup'}: ${d.result.message || 'update failed'}` : `${w === 'master' ? 'Master' : 'Backup'}: version ${d.version} running`, !!(d.result && d.result.ok === false && d.result.time > t0));
        if (self) setTimeout(() => location.reload(), 1500); else if (body()) body().innerHTML = clusterUpdBody(d);
    }, 8000);
}
async function clusterOwnAccount(f) {
    const ch = {}; const e = f.querySelector('[name="sysman.email"]').value.trim(), p = f.querySelector('[name="sysman.password"]').value;
    ch['sysman.email'] = e; if (p) ch['sysman.password'] = p;
    try {
        const r = await api('POST', '/api/admin/settings', { changes: ch });
        toast(r.changed.length ? 'FRN account saved – restart the FRN server to log in with it' : 'No changes'); setRestart(r.restart_needed);
    } catch (x) { toast(x.message, true); }
    loadCluster();
}
async function clusterSync(btn) {
    btn.disabled = true; toast('Syncing …');
    try { const r = await api('POST', '/api/admin/cluster/sync', {}); r.ok ? toast(r.changed === false ? 'Sync: unchanged' : 'Sync: configuration taken over') : toast(r.error || 'Sync failed', true); }
    catch (e) { toast(e.message, true); }
    btn.disabled = false; loadCluster();
}
async function clusterKey(btn) {
    if (!await confirmBox({ title: 'Create a new sync key?', body: 'The key is saved here. Enter the same key on the other server – until then the sync does not work.' }, 'Create')) return;
    try {
        const r = await api('POST', '/api/admin/cluster/key', {});
        modal(`<h2>🎲 New sync key</h2><p class="dim">Copy it and enter it on the other server under Master & Backup.</p>
            <pre class="term" style="user-select:all;white-space:pre-wrap;word-break:break-all">${esc(r.key)}</pre>
            <div class="actions"><button class="btn" data-click="copyToast" ${ACT(r.key)}>📋 Copy</button><button class="btn primary" data-click="adminModalDone">Done</button></div>`);
    } catch (e) { toast(e.message, true); }
}
async function clusterMaint(on, btn) {
    const t = on ? ['Hand over to the backup?', 'The configuration is synced to the backup first. Then the FRN server here stops – the stations switch to the backup by themselves (FRN backup address). The dashboard keeps running.', 'Hand over']
                 : ['Take back from the backup?', 'The FRN server here starts again. Then the backup restarts its FRN server, so its stations come back here.', 'Take back'];
    if (!await confirmBox({ title: t[0], body: t[1] }, t[2], on ? 'danger' : 'primary')) return;
    btn.disabled = true; toast(on ? 'Handing over …' : 'Taking back …');
    try {
        const r = await api('POST', '/api/admin/cluster/maintenance', { on });
        modal(`<h2>${on ? '🛠️ Handed over to the backup' : '↩️ Taken back'}</h2><div class="cl-steps">${r.steps.map(x => `<div>${x.ok ? '✅' : '⚠️'} <span>${esc(x.step)}</span> <span class="dim">${esc(x.detail || '')}</span></div>`).join('')}</div>
            <div class="actions"><button class="btn primary" data-click="closeModal">OK</button></div>`);
    } catch (e) { toast(e.message, true); }
    btn.disabled = false; loadCluster();
}
async function saveSettings(form) {
    try {
        const r = await api('POST', '/api/admin/settings', { changes: formValues(form) });
        toast(r.dashboard_restart_needed ? 'HTTPS settings saved. Restart the dashboard service to apply them.' : (r.changed.length ? `Saved (${r.changed.length})` : 'No changes')); setRestart(r.restart_needed);
        const i = await api('GET', '/api/info'); S.info = { ...S.info, ...i }; renderHeader(); loadPublicLinks();
    } catch (e) { toast(e.message, true); }
}
async function checkUpdate(btn) {
    btn.disabled = true; $('javaUpdInfo').textContent = 'checking freeradionetwork.de …';
    try {
        const r = await api('GET', '/api/admin/server/update');
        if (!r.ok) $('javaUpdInfo').textContent = `not reachable: ${r.error}`;
        else if (r.update) $('javaUpdInfo').innerHTML = `Version <b>${esc(r.latest.version)}</b> (${esc(r.latest.build)}) is available – installed ${esc(r.installed ? r.installed.version : '?')}. <button class="btn small primary" data-click="installUpdate" data-args="[&quot;@this&quot;]">Install</button>`;
        else $('javaUpdInfo').textContent = `✓ up to date (${r.installed ? r.installed.version + ', ' + r.installed.build : '?'})`;
    } catch (e) { $('javaUpdInfo').textContent = e.message; }
    btn.disabled = false;
}
async function installUpdate(btn) {
    if (!await confirmBox({ title: 'Install the update?', body: 'FRN_Server.zip is loaded from freeradionetwork.de, FRN_Server.jar replaced and the FRN server restarted.' }, 'Install')) return;
    btn.disabled = true; $('javaUpdInfo').textContent = 'downloading …';
    try { const r = await api('POST', '/api/admin/server/update', {}); toast(`Installed: ${r.installed ? r.installed.version : ''}`); loadSettings(); } catch (e) { toast(e.message, true); btn.disabled = false; }
}
async function showProps() {
    const r = await api('GET', '/api/admin/server/properties');
    modal(`<h2>🧾 server.properties</h2><p class="dim" style="margin:4px 0 8px">${esc(r.path)} – written from the database, do not edit by hand.</p>
        <pre class="term" style="max-height:60vh;overflow:auto">${esc(r.text)}</pre><div class="actions"><button class="btn" data-click="closeModal">Close</button></div>`, false, true);
}

// rooms (netNN of server.properties)
const ROOM_FIELDS = [
    ['enabled', 'Room is open (_enable)', 'bool', 'Off: the server does not offer this room'],
    ['hidden', 'Hidden on the dashboard', 'bool', 'Only after login on the dashboard (the FRN clients still see it)'],
    ['owners', 'Room owners (_owner)', 'text', 'E-mails, comma separated; NETOWNER rights in this room. Empty = server owner. Admins of the room need no owner: 🛡️ Make admin in the station window or the admin list under Lists'],
    ['show_info', 'Info message (_show_infomessage)', 'choice', 'Who sees the info message of the access list', [['acl', 'only clients affected by the access list'], ['always', 'always']]],
    ['tot', 'Max. transmission (_tot, s)', 'int', 'Default 180'],
    ['speechpause', 'Speech pause (_speechpause, ms)', 'int', '0 = none'],
    ['speechpause_msg', 'Speech pause message', 'text', 'Sent to PC-only clients; {callsign} is replaced'],
    ['parrot', 'Parrot (_parrot_enable)', 'bool', 'Echo test: plays back every transmission'],
    ['parrot_startstop', 'Parrot start/stop (_parrot_startstop_enable)', 'bool', 'The parrot can be switched on and off by text message'],
    ['unmute_min', 'Unmute after (_unmute, min)', 'int', '0 = muted until unmuted'],
    ['acl_cl', 'Crosslinks allowed (_acl_cl)', 'text', 'Empty = all, none = no crosslinks, or e-mails'],
    ['acl_gw', 'Gateways allowed (_acl_gw)', 'text', 'Empty = all, none = no gateways, or e-mails'],
    ['acl_info', 'Message for refused crosslinks/gateways (_acl_info)', 'text', 'Simple HTML'],
    ['bl_regexp', 'Block pattern (_bl_regexp)', 'text', 'Regular expression on name, e-mail and city'],
    ['bl_info', 'Message for blocked clients (_bl_info)', 'text', 'Simple HTML'],
    ['tg_params', 'Telegram bot (_tgbot_params)', 'text', 'min. transmission ms;min. idle ms;bot token;channel ID – e.g. 6000;30000;123:ABC;-100123'],
];
async function loadRoomsAdmin() {
    const d = await api('GET', '/api/admin/rooms');
    setRestart(d.restart_needed);
    S.admin.rooms = d.rooms;
    if (!d.rooms.find(r => r.id === S.admin.room)) S.admin.room = d.rooms[0] && d.rooms[0].id;
    const r = d.rooms.find(x => x.id === S.admin.room);
    const f = (k, l, kind, help, choices) => fieldHtml({ key: k, label: l, kind, help, choices, value: r[k] });
    const net = x => 'net' + String(x.idx).padStart(2, '0');
    $('admin-rooms').innerHTML = `<div class="grid rooms-admin">
        <div class="tile"><h3>🏠 Rooms</h3><div class="subt">Order on the dashboard; the FRN clients see the rooms sorted by name. ⭐ = default room, 🦜 = net00, the test/parrot room.</div>
            <div class="room-list">${d.rooms.map((x, i) => `<div class="room-item ${x.id === S.admin.room ? 'active' : ''}" data-click="roomSelect" ${ACT(x.id)}>
                <span class="n">${x.name === d.default_room ? '⭐ ' : ''}${x.idx === 0 ? '🦜 ' : ''}${x.hidden ? '🔒 ' : ''}${x.enabled ? '' : '⛔ '}${esc(x.name)} <span class="dim mono" style="font-size:11px">${net(x)}</span></span><span class="room-count ${x.online ? '' : 'zero'}">${x.online}</span>
                <button class="btn small" title="Up" data-stop data-click="moveRoom" ${ACT(i, -1)} ${i ? '' : 'disabled'}>▲</button>
                <button class="btn small" title="Down" data-stop data-click="moveRoom" ${ACT(i, 1)} ${i < d.rooms.length - 1 ? '' : 'disabled'}>▼</button></div>`).join('')}</div>
            <form class="actions" style="justify-content:stretch" data-submit="addRoom" data-args="[&quot;@this&quot;]">
                <input type="text" name="name" placeholder="New room" required style="flex:2"><select name="tpl" style="flex:1" title="Copy settings from"><option value="">empty</option>${d.rooms.map(x => `<option value="${x.id}">${esc(x.name)}</option>`).join('')}</select>
                <button class="btn primary">➕ Add</button></form></div>
        ${r ? `<form class="tile" data-submit="" id="roomForm"><h3>${esc(r.name)} <span class="dim mono" style="font-size:12px">${net(r)}</span></h3>
            <div class="subt">${r.online} stations online · the FRN server uses changes after a restart${r.idx === 0 ? ' · net00 is always the test/parrot room of the server' : ''}</div>
            ${f('name', 'Name (' + net(r) + ')', 'text', '')}
            ${ROOM_FIELDS.filter(x => !(r.idx === 0 && x[0] === 'parrot')).map(([k, l, kind, help, ch]) => f(k, l, kind, help, ch)).join('')}
            <div class="actions">${r.name !== d.default_room && r.idx !== 0 ? `<button type="button" class="btn" data-click="makeDefault" ${ACT(r.name)}>⭐ Default room</button>` : ''}
                ${r.idx !== 0 ? `<button type="button" class="btn danger" data-click="deleteRoom" ${ACT(r.id, r.name)}>🗑️ Delete</button>` : ''}<span style="flex:1"></span>
                <button type="button" class="btn primary" data-click="saveRoom">Save</button></div></form>` : '<div class="tile empty">No room.</div>'}</div>`;
}
async function saveRoom() {
    try { const r = await api('PATCH', `/api/admin/rooms/${S.admin.room}`, { values: formValues($('roomForm')) }); setRestart(r.restart_needed); toast('Saved – restart the FRN server to use it'); loadRoomsAdmin(); } catch (e) { toast(e.message, true); }
}
async function addRoom(f) {
    try { const r = await api('POST', '/api/admin/rooms', { name: f.name.value.trim(), template: f.tpl.value ? Number(f.tpl.value) : null }); S.admin.room = r.id; toast('Room created'); loadRoomsAdmin(); } catch (e) { toast(e.message, true); }
}
async function moveRoom(i, delta) {
    const ids = S.admin.rooms.map(r => r.id), j = i + delta; [ids[i], ids[j]] = [ids[j], ids[i]];
    try { await api('POST', '/api/admin/rooms/order', { ids }); loadRoomsAdmin(); } catch (e) { toast(e.message, true); }
}
async function deleteRoom(id, name) {
    if (!await confirmBox({ title: `Delete room ${name}?`, body: 'After the next restart of the FRN server the room is gone; its stations land in the default room. Statistics are kept.' }, 'Delete', 'danger')) return;
    try { await api('DELETE', `/api/admin/rooms/${id}`); toast('Deleted'); loadRoomsAdmin(); } catch (e) { toast(e.message, true); }
}
async function makeDefault(name) { try { await api('POST', '/api/admin/settings', { changes: { 'frn.default_room': name } }); loadRoomsAdmin(); } catch (e) { toast(e.message, true); } }

// ACL lists: SQLite-backed forms exported to the FRN server's XML files.
const ACL_LABEL = { admin: '🛡️ Admins', mute: '🔇 Muted', block: '⛔ Blocked', access: '🔐 Access list' };
function aclListForm(room, kind, entries) {
    const kindEntries = entries || [];
    const rows = kindEntries.length ? kindEntries.map(e => `<form class="acl-entry" data-acl-form data-action="edit" data-kind="${kind}" data-room="${room.id}" data-row="${esc(e.row_id)}">
        <input type="hidden" name="id" value="${esc(e.id)}">
        <label>FRN ID<input type="text" name="id_display" value="${esc(e.id)}" readonly title="The entry ID is kept for compatibility"></label>
        <label>E-mail<input type="text" name="email" value="${esc(e.email)}" maxlength="250" required></label>
        <label>Callsign<input type="text" name="callsign" value="${esc(e.callsign)}" maxlength="30"></label>
        <label>Name<input type="text" name="name" value="${esc(e.name)}" maxlength="80"></label>
        <label>Client type<select name="client_type"><option value="0" ${e.client_type === '0' ? 'selected' : ''}>Crosslink</option><option value="1" ${e.client_type === '1' ? 'selected' : ''}>Gateway</option><option value="2" ${e.client_type === '2' ? 'selected' : ''}>PC Only</option></select></label>
        <label>Band / channel<input type="text" name="band_channel" value="${esc(e.band_channel)}" maxlength="100"></label>
        <label>Country<input type="text" name="country" value="${esc(e.country)}" maxlength="80"></label>
        <label>City<input type="text" name="city" value="${esc(e.city)}" maxlength="100"></label>
        ${kind === 'access' ? `<label class="acl-check"><input type="checkbox" name="can_tx" ${e.can_tx ? 'checked' : ''}> Can transmit</label>` : ''}
        <div class="acl-actions"><button class="btn small" type="submit">Save</button><button class="btn small danger" type="button" data-acl-delete>Remove</button></div>
    </form>`).join('') : '<div class="empty acl-empty">No entries in this list.</div>';
    const pick = S.admin.aclClients.length ? `<label class="acl-pick">Copy an online station <select data-acl-client><option value="">Select a connected station…</option>${S.admin.aclClients.map((c, i) => `<option value="${i}">${esc(c.callsign)} · ${esc(c.email || 'no e-mail')} · ${esc(c.id)}</option>`).join('')}</select></label>` : '';
    return `<section class="acl-list"><h4>${ACL_LABEL[kind]} <span class="count">${kindEntries.length}</span></h4>${rows}
        <form class="acl-entry acl-add" data-acl-form data-action="add" data-kind="${kind}" data-room="${room.id}">
            <div class="acl-add-title">Add entry</div>${pick}
            <label>FRN client ID<input type="text" name="id" maxlength="120" required></label>
            <label>E-mail<input type="text" name="email" maxlength="250" required></label>
            <label>Callsign<input type="text" name="callsign" maxlength="30"></label>
            <label>Name<input type="text" name="name" maxlength="80"></label>
            <label>Client type<select name="client_type"><option value="0">Crosslink</option><option value="1">Gateway</option><option value="2" selected>PC Only</option></select></label>
            <label>Band / channel<input type="text" name="band_channel" value="PC Only" maxlength="100"></label>
            <label>Country<input type="text" name="country" maxlength="80"></label>
            <label>City<input type="text" name="city" maxlength="100"></label>
            ${kind === 'access' ? '<label class="acl-check"><input type="checkbox" name="can_tx" checked> Can transmit</label>' : ''}
            <div class="acl-actions"><button class="btn primary small" type="submit">Add to list</button></div>
        </form></section>`;
}
async function loadLists() {
    try {
        const d = await api('GET', '/api/admin/acl');
        S.admin.aclClients = d.clients || [];
        $('admin-lists').innerHTML = `<div class="tile"><h3>🛡️ Server access lists</h3>
            <div class="subt">Lists are stored in SQLite and written in the FRN server's XML format. Existing XML entries are imported automatically. Changes take effect after restarting the FRN server; original XML files are backed up before replacement.</div>
            ${d.errors && d.errors.length ? `<div class="notice-box">Some ACL files could not be imported: ${d.errors.map(esc).join('<br>')}</div>` : ''}
            ${d.rooms.map(room => {
                const file = kind => d.files.find(f => f.room_id === room.id && f.kind === ({admin:'AdminList',mute:'MuteList',block:'BlockList',access:'AccessList'}[kind]));
                return `<section class="acl-room"><h3>🏠 ${esc(room.name)} <span class="dim mono">net${String(room.idx).padStart(2, '0')}</span></h3>
                    <form class="acl-mode" data-acl-form data-action="config" data-kind="access" data-room="${room.id}">
                        <label><input type="checkbox" name="access_on" ${room.access_on ? 'checked' : ''}> Only allow entries on the access list</label>
                        <label><input type="checkbox" name="txright_on" ${room.txright_on ? 'checked' : ''}> Require talk permission</label>
                        <label class="acl-notice">Access message<textarea name="notice" maxlength="1000">${esc(room.notice)}</textarea></label>
                        <div class="acl-actions"><button class="btn small" type="submit">Save access settings</button></div>
                    </form>
                    <div class="acl-grid">${['admin','mute','block','access'].map(kind => aclListForm(room, kind, file(kind)?.entries || [])).join('')}</div>
                </section>`;
            }).join('') || '<div class="empty">No rooms configured.</div>'}
            <div class="notice-box">FRN owners and admins can still change these lists in the FRN client. The dashboard imports changes from the XML files before displaying or editing them.</div>
        </div>`;
    } catch (e) { $('admin-lists').innerHTML = `<div class="tile empty">${esc(e.message)}</div>`; }
}
async function saveAclForm(f, action = f.dataset.action) {
    const kind = f.dataset.kind, room_id = Number(f.dataset.room);
    const b = { action, kind, room_id };
    if (action === 'config') {
        b.access_on = f.elements.access_on.checked; b.txright_on = f.elements.txright_on.checked;
        b.notice = f.elements.notice.value;
    } else {
        const entry = Object.fromEntries(new FormData(f));
        entry.id = f.dataset.action === 'edit' ? f.elements.id.value : entry.id;
        entry.can_tx = f.elements.can_tx ? f.elements.can_tx.checked : true;
        b.entry = entry;
        if (action === 'edit') { b.row_id = f.dataset.row; b.old_email = f.elements.email.defaultValue; }
    }
    try {
        const r = await api('POST', '/api/admin/acl', b);
        setRestart(r.restart_needed);
        toast('ACL saved. Restart the FRN server to apply the change.');
        await loadLists();
    } catch (e) { toast(e.message, true); }
}
$('admin-lists').addEventListener('submit', e => {
    const f = e.target.closest('[data-acl-form]');
    if (!f) return;
    e.preventDefault(); saveAclForm(f);
});
$('admin-lists').addEventListener('click', async e => {
    const button = e.target.closest('[data-acl-delete]');
    if (!button) return;
    const f = button.closest('[data-acl-form]');
    if (!await confirmBox({ title: 'Remove this ACL entry?', body: 'The list file will be backed up before it is rewritten. Restart the FRN server to apply the change.' }, 'Remove', 'danger')) return;
    try {
        const r = await api('POST', '/api/admin/acl', { action: 'delete', kind: f.dataset.kind, room_id: Number(f.dataset.room), row_id: f.dataset.row });
        setRestart(r.restart_needed); toast('ACL entry removed. Restart the FRN server to apply the change.'); await loadLists();
    } catch (err) { toast(err.message, true); }
});
$('admin-lists').addEventListener('change', e => {
    const select = e.target.closest('[data-acl-client]');
    if (!select || select.value === '') return;
    const c = S.admin.aclClients[Number(select.value)], f = select.closest('form');
    if (!c || !f) return;
    for (const [key, value] of Object.entries({ id: c.id, email: c.email, callsign: c.callsign, name: c.name,
        client_type: c.client_type, band_channel: c.band_channel })) if (f.elements[key] && value) f.elements[key].value = value;
});

// own password list (stand-alone: acl/FRNPasswd.xml)
async function loadAccounts() {
    const d = await api('GET', '/api/admin/accounts');
    $('admin-accounts').innerHTML = `<div class="grid users-grid">
        <div class="tile"><h3>🔑 FRN accounts</h3><div class="subt">The password list of the server for <b>stand-alone</b> mode (acl/FRNPasswd.xml).
            ${!d.standalone ? '<br>⚠️ The server is registered at the SystemManager: logins are checked there, this list is not used.' : d.enabled ? ' Only these accounts get in.' : '<br>⚠️ The list is switched off (Settings → SystemManager): every password is accepted.'}</div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Station</th><th>E-mail</th><th class="hide-sm">Last login</th><th></th></tr></thead><tbody>
        ${d.accounts.map(a => `<tr><td><b>${esc(a.callsign)}</b> ${a.disabled ? '<span class="pill bad">locked</span>' : ''}<br><span class="dim">${esc(a.name)}</span></td><td class="mono" style="font-size:12.5px">${esc(a.email)}</td>
            <td class="hide-sm">${a.last_login ? fmtDate(a.last_login) : '–'}</td><td class="num"><button class="btn small" data-click="editAccount" ${ACT(a)}>Edit</button></td></tr>`).join('') || '<tr><td colspan="4" class="empty">No accounts yet.</td></tr>'}
        </tbody></table></div></div>
        <form class="tile" data-submit="saveAccountEntry" data-args="[&quot;@this&quot;]"><h3>➕ New FRN account</h3>
            <div class="row"><label>E-mail (login of the FRN client)</label><input type="text" name="email" required></div>
            <div class="row"><label>Callsign</label><input type="text" name="callsign" required></div>
            <div class="row"><label>Name</label><input type="text" name="name"></div>
            <div class="row"><label>FRN password</label><input type="password" name="password" required minlength="4" autocomplete="new-password"><div class="help">The server needs the password itself in FRNPasswd.xml (file readable only by the service).</div></div>
            <div class="actions"><button class="btn primary">Create</button></div></form></div>`;
}
async function saveAccountEntry(f, close) {
    try { const r = await api('POST', '/api/admin/accounts', { email: f.email.value, callsign: f.callsign.value, name: f.name.value, password: f.password.value, disabled: f.disabled ? f.disabled.checked : false });
        if (close) closeModal(); setRestart(r.restart_needed); toast('Saved'); loadAccounts(); } catch (e) { toast(e.message, true); }
}
function editAccount(a) {
    modal(`<h2>${esc(a.callsign || a.email)}</h2><form data-submit="saveAccountEntry" data-args="[&quot;@this&quot;, true]">
        <input type="hidden" name="email" value="${esc(a.email)}">
        <div class="row"><label>Callsign</label><input type="text" name="callsign" value="${esc(a.callsign)}"></div>
        <div class="row"><label>Name</label><input type="text" name="name" value="${esc(a.name)}"></div>
        <div class="row"><label>New password (empty = keep)</label><input type="password" name="password" minlength="4" autocomplete="new-password"></div>
        <label style="display:flex;gap:8px;align-items:center" class="dim"><input type="checkbox" name="disabled" ${a.disabled ? 'checked' : ''}> Locked</label>
        <div class="actions"><button type="button" class="btn danger" data-click="delAccount" ${ACT(a.email)}>Delete</button><span style="flex:1"></span>
        <button type="button" class="btn" data-click="closeModal">Cancel</button><button class="btn primary">Save</button></div></form>`);
}
async function delAccount(email) { closeModal(); if (!await confirmBox({ title: `Delete ${email}?`, body: 'The station cannot log in with this account any more (after the next restart).' }, 'Delete', 'danger')) return;
    try { const r = await api('DELETE', `/api/admin/accounts/${encodeURIComponent(email)}`); setRestart(r.restart_needed); loadAccounts(); } catch (e) { toast(e.message, true); } }

// users
async function loadUsers() {
    const d = await api('GET', '/api/admin/users');
    const sa = S.me.role === 'superadmin';
    $('admin-users').innerHTML = `<div class="grid users-grid">
        <div class="tile"><h3>👥 Users</h3><div class="subt">Superadmin: everything, also admins. Admins: everything except other admins. Users: see the dashboard also when it is private, and hidden rooms.</div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>User</th><th>Role</th><th class="hide-sm">Last login</th><th></th></tr></thead><tbody>
        ${d.users.map(u => `<tr><td><b>${esc(u.username)}</b> ${u.disabled ? '<span class="pill bad">locked</span>' : ''} ${u.mfa && u.mfa.active ? `<span class="pill ok u-mfa" title="${[u.mfa.totp ? 'App' : '', u.mfa.passkeys ? u.mfa.passkeys + ' Passkey' : ''].filter(Boolean).join(' · ')}">🛡️ 2FA</span>` : ''}<br><span class="dim">${esc(u.display_name)}</span></td>
            <td><span class="pill ${u.role === 'superadmin' ? 'warn' : u.role === 'admin' ? 'ok' : ''}">${u.role}</span></td><td class="hide-sm">${u.last_login ? fmtDate(u.last_login) : '–'}</td>
            <td class="num">${u.role === 'superadmin' || (u.role === 'admin' && !sa) ? '' : `<button class="btn small" data-click="editUser" ${ACT(u)}>Edit</button>`}</td></tr>`).join('')}
        </tbody></table></div></div>
        <form class="tile" data-submit="createUser" data-args="[&quot;@this&quot;]"><h3>➕ New user</h3>
            <div class="row"><label>Username</label><input type="text" name="username" required></div>
            <div class="row"><label>Name</label><input type="text" name="display_name"></div>
            <div class="row"><label>Password (min. 10)</label><input type="password" name="password" required minlength="10" autocomplete="new-password"></div>
            <div class="row"><label>Role</label><select name="role"><option value="user">User</option>${sa ? '<option value="admin">Admin</option>' : ''}</select></div>
            <div class="actions"><button class="btn primary">Create</button></div></form></div>
`;
}
async function createUser(f) {
    try { await api('POST', '/api/admin/users', { username: f.username.value, display_name: f.display_name.value, password: f.password.value, role: f.role.value }); toast('User created'); loadUsers(); }
    catch (e) { toast(e.message, true); }
}
function editUser(u) {
    const sa = S.me.role === 'superadmin';
    modal(`<h2>Edit ${esc(u.username)}</h2><form data-submit="saveUser" ${ACT(u.id, '@this')}>
        <div class="row"><label>Username</label><input type="text" name="username" value="${esc(u.username)}"></div>
        <div class="row"><label>Name</label><input type="text" name="display_name" value="${esc(u.display_name)}"></div>
        <div class="row"><label>Role</label><select name="role"><option value="user" ${u.role === 'user' ? 'selected' : ''}>User</option>${sa ? `<option value="admin" ${u.role === 'admin' ? 'selected' : ''}>Admin</option>` : ''}</select></div>
        <div class="row"><label>New password (empty = keep)</label><input type="password" name="password" minlength="10" autocomplete="new-password"></div>
        <label style="display:flex;gap:8px;align-items:center" class="dim"><input type="checkbox" name="disabled" ${u.disabled ? 'checked' : ''}> Locked</label>
        ${u.mfa && u.mfa.active ? `<div class="notice-box">🛡️ Two-factor login is on${u.mfa.totp ? ' · authenticator app' : ''}${u.mfa.passkeys ? ' · ' + u.mfa.passkeys + ' passkey(s)' : ''}${u.mfa.mail_pw_off ? ' · password locked for mail programs' : ''}.
            <button type="button" class="btn small" data-click="adminMfaReset" ${ACT(u.id, u.username)}>Reset 2FA</button></div>` : ''}
        <div class="err" id="uErr"></div>
        <div class="actions"><button type="button" class="btn danger" data-click="delUser" ${ACT(u.id, u.username)}>Delete</button><span style="flex:1"></span>
        <button type="button" class="btn" data-click="closeModal">Cancel</button><button class="btn primary">Save</button></div></form>`);
}
async function saveUser(id, f) {
    const b = { username: f.username.value, display_name: f.display_name.value, role: f.role.value, disabled: f.disabled.checked };
    if (f.password.value) b.password = f.password.value;
    try { await api('PATCH', `/api/admin/users/${id}`, b); closeModal(); toast('Saved'); loadUsers(); } catch (e) { $('uErr').textContent = e.message; }
}
async function delUser(id, name) {
    closeModal();
    if (!await confirmBox({ title: `Delete ${name}?`, body: 'The user and all sessions are removed.' }, 'Delete', 'danger')) return;
    try { await api('DELETE', `/api/admin/users/${id}`); toast('Deleted'); loadUsers(); } catch (e) { toast(e.message, true); }
}

// system
async function loadSystem() {
    const d = await api('GET', '/api/admin/system'), i = d.info, st = d.server;
    const memUsed = i.mem_total ? (i.mem_total - i.mem_available) : null;
    const sa = S.me.role === 'superadmin';
    $('admin-system').innerHTML = `<div class="grid g2">
        <div class="tile"><h3>🛰️ FRN server</h3><div class="kv" style="margin-top:10px">
            <div class="k">Service</div><div class="v">${st.running ? '<span class="pill ok">running</span>' : `<span class="pill bad">${esc(st.service)}</span>`}${st.restarts ? ` <span class="dim">${st.restarts} restarts</span>` : ''}</div>
            <div class="k">Port</div><div class="v mono" style="font-size:12px">${esc((st.listen || []).join(', ') || '–')}</div>
            <div class="k">Running since</div><div class="v">${fmtDate(st.started)}</div>
            <div class="k">Stations online</div><div class="v">${d.online}</div>
            <div class="k">Program</div><div class="v">Java FRN_Server ${esc(st.version || (d.jar ? d.jar.version + ' (' + d.jar.build + ')' : '?'))}</div>
            <div class="k">FRN_Server.jar</div><div class="v mono" style="font-size:11px">${esc(d.jar_path)}</div>
            <div class="k">Configuration</div><div class="v mono" style="font-size:11px">${esc(d.frn_home)}</div>
            <div class="k">frn_adn</div><div class="v">${esc(d.app_version)}${d.demo ? ' (demo)' : ''} · up ${fmtDur(d.uptime, true)} · ${d.sockets} browsers</div></div>
            ${st.error ? `<div class="notice-box" style="margin-top:10px">⚠️ ${esc(st.error)}</div>` : ''}
            <div class="actions"><button class="btn" data-click="restartApp">♻️ Restart dashboard</button><button class="btn primary" data-click="serverCtl" data-args="[&quot;restart&quot;, &quot;@this&quot;]">🔄 Restart FRN server</button></div></div>
        <div class="tile"><h3>🗄️ Data (SQLite)</h3><div class="kv" style="margin-top:10px">
            <div class="k">Rooms</div><div class="v">${num(d.counts.rooms)}</div><div class="k">FRN accounts</div><div class="v">${num(d.counts.frn_accounts)}</div>
            <div class="k">Talks</div><div class="v">${num(d.counts.talks)}${d.since ? ` <span class="dim">since ${fmtDate(d.since)}</span>` : ''}</div>
            <div class="k">Daily totals</div><div class="v">${num(d.counts.talk_daily)}</div>
            <div class="k">Logins</div><div class="v">${num(d.counts.visits)}</div><div class="k">Stations</div><div class="v">${num(d.counts.stations)}</div>
            <div class="k">Chat messages</div><div class="v">${num(d.counts.chat)}</div>
            <div class="k">Database</div><div class="v">${fmtBytes(d.db_size)} <span class="dim mono" style="font-size:11px">${esc(d.data_dir)}</span></div>
            <div class="k">Encryption</div><div class="v">${d.dbcrypt && d.dbcrypt.encrypted ? `🔐 SQLCipher · <span class="mono">${esc(d.dbcrypt.fingerprint || '')}</span>` : `<span class="cl-bad">🔓 <span>not encrypted</span></span> <button class="btn small" data-click="showAdmin" data-args="[&quot;dbcrypt&quot;]">🧭 <span>Assistant</span></button>`}</div>
            <div class="k">Statistics cache</div><div class="v">${num(d.cache.hits)} hits · ${num(d.cache.misses)} computed</div></div></div>
        <div class="tile" id="dbmaintTile"><h3>🧹 Database maintenance</h3><div class="empty">Loading …</div></div>
        <div class="tile"><h3>🖥️ Machine</h3><div class="kv" style="margin-top:10px">
            <div class="k">Host</div><div class="v">${esc(i.hostname)} · ${esc((i.ips || []).join(', '))}</div><div class="k">System</div><div class="v">${esc(i.os)}</div>
            <div class="k">Load</div><div class="v">${i.load.join(' · ')} (${i.cpus} cores)</div>
            <div class="k">Memory</div><div class="v">${fmtBytes(memUsed)} of ${fmtBytes(i.mem_total)}</div>
            <div class="k">Disk</div><div class="v">${fmtBytes(i.disk_total - i.disk_free)} of ${fmtBytes(i.disk_total)}</div>
            <div class="k">Uptime</div><div class="v">${fmtDur(i.uptime, true)}</div></div>
            ${sa ? '<div class="actions"><button class="btn" data-click="power" data-args="[&quot;reboot&quot;]">🔄 Reboot</button><button class="btn danger" data-click="power" data-args="[&quot;poweroff&quot;]">⏻ Shut down</button></div>' : ''}</div>
        </div>
        ${sa ? '<div class="grid g2" style="margin-top:14px" id="backupTiles"><div class="tile"><div class="empty">Loading …</div></div></div>' : ''}`;
    if (sa) loadBackups();
    loadDbMaint();
}

// ---------------------------------------------------------------- 🧹 2.44: weekly database maintenance (n8_dbmaint.py)
const DBM_DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const DBM_MODE = { vacuum: 'full VACUUM', incremental: 'incremental VACUUM', none: 'without VACUUM' };
function dbmResult(r) {
    if (!r) return '<span class="dim">not yet</span>';
    return `${fmtDate(r.time)} · ${r.ok ? `<span class="pill ok">ok</span> <span>${esc(DBM_MODE[r.mode] || r.mode || '')}</span> · ${fmtBytes(r.freed_bytes || 0)} <span>freed</span> · ${(r.duration || 0).toFixed(1)} s`
        : `<span class="pill bad">error</span> <span class="dim">${esc(r.error || '')}</span>`}`;
}
async function loadDbMaint() {
    const el = $('dbmaintTile'); if (!el) return;
    let d; try { d = await api('GET', '/api/admin/dbmaint'); } catch (e) { el.innerHTML = `<h3>🧹 Database maintenance</h3><div class="notice-box">⚠️ ${esc(e.message)}</div>`; return; }
    const i = d.info, l = d.last, free = i.pages ? Math.round(100 * i.free_pages / i.pages) : 0;
    el.innerHTML = `<h3>🧹 Database maintenance</h3>
        <div class="subt">Once a week the database is checked, shrunk (free space goes back to the disk) and optimized – the encrypted database too. Old talks, logins, chat and visitor statistics are removed after the days under ⚙️ Settings → 🗄️ Data.</div>
        <div class="kv" style="margin-top:10px">
            <div class="k">Automatic</div><div class="v">${d.on ? `<span class="pill ok">on</span> <span>every</span> <span>${esc(DBM_DAYS[d.weekday])}</span> · ${String(d.hour).padStart(2, '0')}:00` : '<span class="pill">off</span>'}</div>
            <div class="k">Next run</div><div class="v">${d.running ? '<span class="pill warn">running …</span>' : d.next ? fmtDate(d.next) : '–'}</div>
            <div class="k">Last run</div><div class="v">${dbmResult(l)}</div>
            <div class="k">Check</div><div class="v">${l && l.check ? (l.check === 'ok' ? '<span class="pill ok">ok</span>' : `<span class="pill bad">${esc(l.check)}</span>`) : '–'}</div>
            <div class="k">Database file</div><div class="v">${fmtBytes(i.db_bytes)} · WAL ${fmtBytes(i.wal_bytes)}</div>
            <div class="k">Free inside</div><div class="v">${fmtBytes(i.free_bytes)} (${free} %)</div>
            <div class="k">auto_vacuum</div><div class="v mono">${esc(i.auto_vacuum)}</div>
            <div class="k">SQLite</div><div class="v">${esc(i.sqlite)}${d.encrypted ? ' · 🔐 SQLCipher' : ''} · N8 DB-Wartung ${esc(d.version)}</div></div>
        ${(d.history || []).length > 1 ? `<details style="margin-top:8px"><summary>Earlier runs</summary><div class="kv" style="margin-top:6px">${d.history.slice(1).map(h => `<div class="k">${esc(h.actor === 'auto' ? 'automatic' : h.actor)}</div><div class="v">${dbmResult(h)}</div>`).join('')}</div></details>` : ''}
        <div class="actions"><button class="btn primary" data-click="runDbMaint" data-args="[false, &quot;@this&quot;]">🧹 Optimize now</button>
            <button class="btn" data-click="runDbMaint" data-args="[true, &quot;@this&quot;]">🗜️ Full VACUUM</button></div>`;
}
async function runDbMaint(vacuum, btn) {
    if (vacuum && !await confirmBox({ title: 'Full VACUUM?', body: 'The database is rewritten and defragmented. While it runs (a few seconds to minutes) the dashboard waits.' }, 'Start')) return;
    if (btn) btn.disabled = true;
    try {
        const r = await api('POST', '/api/admin/dbmaint/run', { vacuum });
        if (r.ok) toast(`🧹 Database optimized – ${fmtBytes(r.result.freed_bytes || 0)} freed`); else toast(r.result.error, true);
    } catch (e) { toast(e.message, true); }
    loadDbMaint();
}

// ---------------------------------------------------------------- backup & restore (superadmin)
// Encrypted .frnbak with its own password (same format as the other N8schicht projects)
async function loadBackups(manifest) {
    const el = $('backupTiles'); if (!el) return;
    let d; try { d = await api('GET', '/api/admin/backups'); } catch (e) { el.innerHTML = `<div class="tile"><div class="notice-box">⚠️ ${esc(e.message)}</div></div>`; return; }
    const lr = d.last_restore;
    el.innerHTML = `<form class="tile" data-submit="createBackup" data-args="[&quot;@this&quot;]"><h3>💾 Backup</h3>
        <div class="subt">Everything in one encrypted file (.frnbak): settings, users, rooms, access lists, FRN accounts, statistics, chat,
        client logos, branding and the configuration of the FRN server. Choose a password – without it the backup cannot be opened, keep it in your password safe.
        The latest backups stay on the server.</div>
        <div class="row"><label>Password for the backup (min. 10 characters)</label><input type="password" name="pw" minlength="${d.min_password}" required autocomplete="new-password"></div>
        <div class="row"><label>Repeat</label><input type="password" name="pw2" required autocomplete="new-password"></div>
        <div class="actions"><button class="btn primary">💾 Create backup</button></div>
        ${d.backups.length ? `<div class="tbl-wrap" style="margin-top:10px"><table class="tbl"><thead><tr><th>Backup</th><th class="num">Size</th><th></th></tr></thead><tbody>
            ${d.backups.map(b => `<tr><td>${fmtDate(b.created)}<br><span class="dim mono" style="font-size:11px">${esc(b.name)}</span></td><td class="num">${fmtBytes(b.size)}</td>
            <td class="num"><a class="btn small" style="text-decoration:none" href="/api/admin/backups/${encodeURIComponent(b.name)}" download>⬇️ Download</a> <button type="button" class="btn small danger" data-click="deleteBackup" ${ACT(b.name)}>✕</button></td></tr>`).join('')}</tbody></table></div>` : '<div class="empty">No backups yet.</div>'}</form>
      <form class="tile" data-submit="restoreBackup" data-args="[&quot;@this&quot;]"><h3>♻️ Restore</h3>
        <div class="subt">Replaces database, branding and FRN configuration with the backup. The dashboard restarts, applies the backup and then
        restarts the FRN server – connected stations reconnect by themselves. The current state is kept in before-restore-… in the data directory.
        Afterwards you log in with the accounts from the backup.</div>
        ${lr ? `<div class="notice-box"><span>${lr.ok ? '✅ Last restore' : '⚠️ Last restore failed'}</span>: <span>${fmtDate(lr.applied)}</span> · <span class="mono">${esc(lr.ok ? ((lr.manifest || {}).host || '') + ' ' + ((lr.manifest || {}).version || '') : lr.error || '')}</span></div>` : ''}
        <div class="row"><label>Backup file (.frnbak)</label><input type="file" name="file" accept=".frnbak"></div>
        <div class="row"><label>Password of the backup</label><input type="password" name="pw" autocomplete="off"></div>
        <div id="restoreInfo">${manifest ? restoreInfo(manifest) : ''}</div>
        ${manifest ? '<div class="row"><label>Type RESTORE to confirm</label><input type="text" name="confirm" autocomplete="off"></div>' : ''}
        <div class="actions"><button type="button" class="btn" data-click="checkRestore" data-args="[&quot;@form&quot;]">🔍 Check</button>${manifest ? '<button class="btn danger">♻️ Restore now</button>' : ''}</div></form>`;
}
function restoreInfo(m) {
    const c = m.counts || {};
    return `<div class="kv" style="margin:8px 0"><div class="k">Backup</div><div class="v"><span class="mono">${esc([m.title, m.host, m.created_by].filter(Boolean).join(' · '))}</span> · ${fmtDate(m.created)}</div>
        <div class="k">Version</div><div class="v">adn-frn-server ${esc(m.version || '')}</div>
        <div class="k">Rooms</div><div class="v">${num(c.rooms)}</div><div class="k">Users</div><div class="v">${num(c.users)}</div>
        <div class="k">FRN accounts</div><div class="v">${num(c.accounts)}</div><div class="k">Stations</div><div class="v">${num(c.stations)}</div>
        <div class="k">Talks</div><div class="v">${num(c.talks)}</div></div>`;
}
async function createBackup(f) {
    if (f.pw.value !== f.pw2.value) { toast('The passwords differ.', true); return; }
    const b = f.querySelector('button.primary'); b.disabled = true;
    try { const r = await api('POST', '/api/admin/backups', { password: f.pw.value }); toast('Backup created'); await loadBackups();
          location.href = '/api/admin/backups/' + encodeURIComponent(r.name); }
    catch (e) { toast(e.message, true); } finally { b.disabled = false; }
}
async function deleteBackup(name) {
    if (!await confirmBox({ title: 'Delete this backup?', body: name }, 'Delete', 'danger')) return;
    try { await api('DELETE', '/api/admin/backups/' + encodeURIComponent(name)); loadBackups(); } catch (e) { toast(e.message, true); }
}
async function checkRestore(f) {
    const file = f.file.files[0];
    try {
        if (file) {
            const r = await fetch('/api/admin/restore/upload', { method: 'POST', body: file, credentials: 'same-origin', headers: { 'X-N8': '1', 'Content-Type': 'application/octet-stream' } });
            if (!r.ok) { const j = await r.json().catch(() => ({})); throw new Error(j.error || j.detail || 'Upload failed'); }
        }
        const pw = f.pw.value;
        const d = await api('POST', '/api/admin/restore/check', { password: pw });
        S.admin.restorePw = pw;
        await loadBackups(d.manifest);
        const nf = $('backupTiles').querySelectorAll('form')[1]; nf.pw.value = pw;
    } catch (e) { toast(e.message, true); }
}
async function restoreBackup(f) {
    if (!await confirmBox({ title: 'Restore this backup now?', body: 'The dashboard restarts and replaces all data with the backup; the FRN server restarts too.' }, 'Restore', 'danger')) return;
    try {
        await api('POST', '/api/admin/restore', { password: f.pw.value, confirmation: (f.confirm || {}).value || '' });
        toast('Restoring – the dashboard restarts …');
        setTimeout(() => location.reload(), 6000);
    } catch (e) { toast(e.message, true); }
}

async function loadThemeAdmin() {
    const d = await api('GET', '/api/branding');
    S.admin.branding = d.theme; S.admin.saved = d.theme;
    renderThemeAdmin();
}
function renderThemeAdmin() {
    const t = S.admin.branding || N8Theme.DEFAULTS;
    const stamp = Date.now();
    $('admin-theme').innerHTML = `<div class="tile theme-card">
        <h3>🎨 Colours</h3>
        <p class="subt">Pick a colour profile, then change any colour you like – or build a completely own scheme. The whole page shows it right away; it only stays after <b>Save</b>. Same colour engine as HBlink4-FreeRadioID and N8-HotSpot.</p>
        ${N8Theme.editorHtml(t, 'themeEditor')}
    </div>
    <div class="tile theme-card">
        <h3>🖼️ Logo &amp; site icon</h3>
        <div class="theme-assets">
            <div class="theme-asset"><div class="theme-asset-preview"><img id="logoPreview" src="/branding/logo?v=${stamp}" alt="Current dashboard logo"></div><div>
                <b>Dashboard logo</b><p class="subt">PNG image, up to 2 MB. Shown in the header and sign-in dialog.</p>
                <input type="file" id="themeLogoFile" accept="image/png"><label class="theme-toggle"><input type="checkbox" id="resetLogo"> Use default logo</label>
            </div></div>
            <div class="theme-asset"><div class="theme-asset-preview"><img id="siteIconPreview" src="/branding/site-icon?v=${stamp}" alt="Current site icon"></div><div>
                <b>Site icon / favicon</b><p class="subt">PNG or ICO, up to 2 MB. Used in browser tabs and bookmarks.</p>
                <input type="file" id="themeSiteIconFile" accept="image/png,.ico,image/x-icon"><label class="theme-toggle"><input type="checkbox" id="resetSiteIcon"> Use default site icon</label>
            </div></div>
        </div>
        <div class="actions"><button class="btn" data-click="themeReset">↺ N8 standard</button>
            <button class="btn" data-click="themeDiscard">Discard changes</button>
            <button class="btn primary" data-click="saveBranding" data-args="[&quot;@this&quot;]">💾 Save colours, logo &amp; icon</button></div>
        <div class="dim" id="themeInfo" role="status"></div>
    </div>
    <div class="tile theme-card" id="clientLogoAdmin"></div>`;
    N8Theme.bindEditor($('themeEditor'), t2 => applyTheme(t2));
    $('themeLogoFile').addEventListener('change', () => { $('resetLogo').checked = false; previewUpload('themeLogoFile', 'logoPreview'); });
    $('themeSiteIconFile').addEventListener('change', () => { $('resetSiteIcon').checked = false; previewUpload('themeSiteIconFile', 'siteIconPreview'); });
    $('resetLogo').addEventListener('change', () => { if ($('resetLogo').checked) { $('themeLogoFile').value = ''; $('logoPreview').src = '/static/n8logos/frn.svg'; } });
    $('resetSiteIcon').addEventListener('change', () => { if ($('resetSiteIcon').checked) { $('themeSiteIconFile').value = ''; $('siteIconPreview').src = '/static/n8logos/frn.svg'; } });
    renderClientLogoAdmin();
}
function previewUpload(fileId, imageId) {
    const file = $(fileId).files?.[0];
    if (file) $(imageId).src = URL.createObjectURL(file);
}
function themeFormValue() { return N8Theme.readEditor($('themeEditor')); }
function readFileData(file) {
    return new Promise((resolve, reject) => { const r = new FileReader(); r.onload = () => resolve(r.result); r.onerror = reject; r.readAsDataURL(file); });
}
async function saveBranding(btn) {
    const logo = $('themeLogoFile').files?.[0], icon = $('themeSiteIconFile').files?.[0];
    if ((logo && logo.size > 2 * 1024 * 1024) || (icon && icon.size > 2 * 1024 * 1024)) { toast('Logo and site icon must each be no larger than 2 MB.', true); return; }
    const payload = { theme: themeFormValue(), reset_logo: $('resetLogo').checked, reset_site_icon: $('resetSiteIcon').checked };
    try {
        if (logo) payload.logo = await readFileData(logo);
        if (icon) payload.site_icon = await readFileData(icon);
        if (btn) btn.disabled = true;
        const d = await api('POST', '/api/admin/branding', payload);
        S.admin.branding = d.theme; S.admin.saved = d.theme; applyTheme(d.theme);
        const stamp = Date.now();
        document.querySelectorAll('.brand img, .logo').forEach(x => x.src = '/branding/logo?v=' + stamp);
        document.querySelector('link[rel="icon"]').href = '/branding/site-icon?v=' + stamp;
        $('themeInfo').textContent = 'Theme and branding saved for all visitors.';
        toast('Theme saved.'); await loadThemeAdmin();
    } catch (e) { $('themeInfo').textContent = e.message; toast(e.message, true); }
    finally { if (btn) btn.disabled = false; }
}

async function loadLinksAdmin() {
    const d = await api('GET', '/api/admin/links');
    S.admin.linkItems = (d.links || []).map(x => ({ ...x }));
    S.admin.linkSettings = { enabled: d.enabled, label: d.label, style: d.style };
    renderLinksAdmin();
}
function renderLinksAdmin() {
    const s = S.admin.linkSettings || { enabled: true, label: '🔗 Links', style: 'menu' };
    $('admin-links').innerHTML = `<div class="tile links-editor">
        <h3>🔗 Dashboard link menu</h3>
        <p class="subt">Edit the link menu or button row. Website favicons are fetched securely and cached in the SQLite database.</p>
        <div class="links-editor-options">
            <label class="theme-toggle"><input type="checkbox" id="linksEnabled" ${s.enabled ? 'checked' : ''}> Show links on the dashboard</label>
            <label>Menu button text<input type="text" id="linksLabel" maxlength="30" value="${esc(s.label)}"></label>
            <label>Display<select id="linksStyle"><option value="menu" ${s.style === 'menu' ? 'selected' : ''}>Dropdown menu</option><option value="bar" ${s.style === 'bar' ? 'selected' : ''}>Row of buttons</option></select></label>
        </div>
        <div id="linkRows">${S.admin.linkItems.map((x, i) => linkEditorRow(x, i)).join('') || '<div class="empty">No links added.</div>'}</div>
        <div class="actions"><button class="btn" data-link-add>＋ Add link</button><button class="btn" data-click="loadLinksAdmin">Reset changes</button><button class="btn" data-click="saveLinksAdmin" data-args="[&quot;@this&quot;, true]">Save &amp; refresh site icons</button><button class="btn primary" data-click="saveLinksAdmin" data-args="[&quot;@this&quot;]">Save links</button></div>
        <div class="dim" id="linksInfo" role="status"></div>
    </div>`;
    $('admin-links').querySelectorAll('.link-row-preview img').forEach(bindSiteIcon);
}
function linkEditorRow(x, i) {
    return `<div class="link-editor-row" data-link-row="${i}">
        <label>Name<input type="text" data-field="label" maxlength="50" required value="${esc(x.label || '')}"></label>
        <label>Address<input type="text" data-field="url" maxlength="500" placeholder="https://example.org" required value="${esc(x.url || '')}"></label>
        <label>Fallback icon<input type="text" data-field="icon" maxlength="8" value="${esc(x.icon || '🔗')}" title="Emoji used when the website has no cached icon"></label>
        <div class="link-row-options"><label><input type="checkbox" data-field="site_icon" ${x.site_icon !== false ? 'checked' : ''}> Site icon</label><label><input type="checkbox" data-field="new_tab" ${x.new_tab !== false ? 'checked' : ''}> New tab</label></div>
        <div class="link-row-actions"><span class="link-row-preview">${linkSiteIcon(x)}</span><button class="btn small" data-link-up title="Move up">↑</button><button class="btn small" data-link-down title="Move down">↓</button><button class="btn small danger" data-link-remove title="Remove">×</button></div>
    </div>`;
}
$('admin-links').addEventListener('click', e => {
    if (e.target.closest('[data-link-add], [data-link-remove], [data-link-up], [data-link-down]')) syncLinkEditor();
    if (e.target.closest('[data-link-add]')) {
        if (S.admin.linkItems.length >= 20) { toast('You can add up to 20 links.', true); return; }
        S.admin.linkItems.push({ label: '', url: '', icon: '🔗', site_icon: true, new_tab: true }); renderLinksAdmin(); return;
    }
    const row = e.target.closest('[data-link-row]');
    if (!row) return;
    const i = Number(row.dataset.linkRow);
    if (e.target.closest('[data-link-remove]')) S.admin.linkItems.splice(i, 1);
    else if (e.target.closest('[data-link-up]') && i > 0) [S.admin.linkItems[i - 1], S.admin.linkItems[i]] = [S.admin.linkItems[i], S.admin.linkItems[i - 1]];
    else if (e.target.closest('[data-link-down]') && i < S.admin.linkItems.length - 1) [S.admin.linkItems[i + 1], S.admin.linkItems[i]] = [S.admin.linkItems[i], S.admin.linkItems[i + 1]];
    else return;
    renderLinksAdmin();
});
function syncLinkEditor() {
    const root = $('linkRows');
    if (!root) return;
    S.admin.linkItems = [...root.querySelectorAll('[data-link-row]')].map(row => ({
        label: row.querySelector('[data-field="label"]').value.trim(), url: row.querySelector('[data-field="url"]').value.trim(),
        icon: row.querySelector('[data-field="icon"]').value.trim(), site_icon: row.querySelector('[data-field="site_icon"]').checked,
        new_tab: row.querySelector('[data-field="new_tab"]').checked
    }));
}
async function saveLinksAdmin(btn, refreshIcons = false) {
    syncLinkEditor();
    const items = S.admin.linkItems;
    if (btn) btn.disabled = true;
    try {
        const d = await api('POST', '/api/admin/links', { enabled: $('linksEnabled').checked, label: $('linksLabel').value,
            style: $('linksStyle').value, items, refresh_icons: refreshIcons });
        S.admin.linkItems = (d.links || []).map(x => ({ ...x }));
        S.admin.linkSettings = { enabled: d.enabled, label: d.label, style: d.style };
        renderLinksAdmin(); await loadPublicLinks();
        $('linksInfo').textContent = refreshIcons ? 'Links saved and site icons refreshed into SQLite.' : 'Links saved. Site icons are cached in SQLite.';
        toast(refreshIcons ? 'Links saved and site icons refreshed.' : 'Links saved.');
    } catch (e) { $('linksInfo').textContent = e.message; toast(e.message, true); }
    finally { if (btn) btn.disabled = false; }
}

async function loadImportAdmin() {
    $('admin-import').innerHTML = `<div class="tile import-card">
        <h3>📥 Import legacy server.properties</h3>
        <p class="subt">Optional: import settings from the previous FRN installation into this fresh installation. Only supported properties and room definitions are transferred. The old database, Java JAR, ACL lists and password XML files are not copied.</p>
        <div class="import-drop">
            <label for="propertiesFile">Select the old server.properties file</label>
            <input type="file" id="propertiesFile" accept=".properties,text/plain">
            <button class="btn primary" data-click="importProperties">Import server.properties</button>
        </div>
        <div id="importInfo" class="dim" role="status" style="margin-top:12px"></div>
    </div>`;
}
// checkAllUpdates / upgradeNow: simple fallbacks – static/extras.js replaces them with the detailed version
async function checkAllUpdates(btn) {
    if (btn) btn.disabled = true;
    try {
        const r = await api('POST', '/api/admin/updates/check', {});
        const gh = r.github || {}, java = r.java || {};
        $('updInfo').innerHTML = `GitHub: ${gh.ok ? (gh.update ? '<b>update available</b>' : 'up to date') : 'check failed: ' + esc(gh.error || 'unknown')} · Java FRN: ${java.ok ? (java.update ? '<b>update available</b>' : 'up to date') : 'check failed: ' + esc(java.error || 'unknown')}`;
        $('upgradeJava').disabled = !java.update;
        $('upgradeGit').disabled = !gh.update;
    } catch(e) { $('updInfo').textContent = e.message; }
    finally { if (btn) btn.disabled = false; }
}
async function upgradeNow(target, btn) {
    const title = target === 'java' ? 'Upgrade Java FRN server?' : 'Upgrade dashboard from GitHub?';
    const body = target === 'java' ? 'The current FRN_Server.jar will be replaced and the Java server restarted.' : 'The dashboard checkout will be fast-forwarded. The FRN server restarts to refresh its live status, then restart the dashboard to load the update.';
    if (!await confirmBox({title, body}, 'Upgrade')) return;
    btn.disabled = true;
    try {
        await api('POST', '/api/admin/updates/upgrade', {target});
        toast('Upgrade completed.');
        await checkAllUpdates();
    } catch(e) { toast(e.message, true); btn.disabled = false; }
}
async function importProperties() {
    const file = $('propertiesFile')?.files?.[0];
    if (!file) { toast('Select a server.properties file first.', true); return; }
    if (!await confirmBox({title:'Import server.properties?', body:'Supported settings will be imported into the dashboard database. The current server.properties is backed up first. Room-specific ACLs and other XML files are not modified.'}, 'Import')) return;
    try {
        const text = await file.text();
        const r = await api('POST', '/api/admin/server/properties/import', {text});
        $('importInfo').textContent = 'Imported settings: ' + r.imported.join(', ') + ' · Rooms: ' + (r.rooms || []).join(', ') + (r.backup ? ' · Backup: ' + r.backup : '');
        toast('Configuration imported. Restart the FRN server to apply it.');
    } catch(e) { $('importInfo').textContent = e.message; toast(e.message, true); }
}


async function restartApp() {
    if (!await confirmBox({ title: 'Restart the dashboard?', body: 'Only frn_adn starts again (a few seconds); the FRN server keeps running.' }, 'Restart')) return;
    try { await api('POST', '/api/admin/restart', {}); toast('Restarting …'); setTimeout(() => location.reload(), 6000); } catch (e) { toast(e.message, true); }
}
async function power(a) {
    if (!await confirmBox({ title: a === 'reboot' ? 'Reboot the machine?' : 'Shut down the machine?', body: a === 'reboot' ? 'The FRN server is back after about a minute.' : 'The FRN server stays off until the machine is started again.' }, a === 'reboot' ? 'Reboot' : 'Shut down', 'danger')) return;
    try { await api('POST', '/api/admin/power', { action: a }); toast(a === 'reboot' ? 'Rebooting …' : 'Shutting down …'); } catch (e) { toast(e.message, true); }
}

// public FRN error log of freeradionetwork.de
async function loadFrnErrorlog(force) {
    const box = $('frnElList'); if (!box) return;
    let d; try { d = await api('GET', '/api/admin/frn-errorlog' + (force ? '?force=1' : '')); } catch (e) { box.innerHTML = `<div class="notice-box">⚠️ ${esc(e.message)}</div>`; return; }
    const n = d.mine.reduce((a, g) => a + g.count, 0);
    $('frnElBadge').innerHTML = d.error ? '<span class="badge warn">not reachable</span>' : n ? `<span class="badge err">${n} ${N8Kit.i18n.t('entries about this server')}</span>` : '<span class="badge ok">nothing about this server</span>';
    const when = (ts) => ts.slice(8, 10) + '.' + ts.slice(5, 7) + '. ' + ts.slice(11, 16);
    const row = (g) => `<tr><td style="white-space:nowrap">${esc(when(g.ts))}${g.count > 1 ? `<div class="dim" style="font-size:12px">${g.count}× ${N8Kit.i18n.t('since')} ${esc(g.first.slice(11, 16))}</div>` : ''}</td>
        <td>${g.kind === 'Client' ? '👤 Client' : '🖥️ Server'}<div class="dim mono" style="font-size:12px">${esc(g.id)}${g.name ? ', ' + esc(g.name) : ''}</div></td>
        <td style="white-space:normal;min-width:320px"><b>${esc(g.message)}</b>${g.hint ? `<div style="margin-top:3px">💡 ${esc(N8Kit.i18n.t(g.hint))}</div>` : g.hint_en ? `<div class="dim">${esc(g.hint_en)}</div>` : ''}</td></tr>`;
    box.innerHTML = (d.error ? `<div class="notice-box">⚠️ ${esc(d.error)}</div>` : '')
        + (d.mine.length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Time</th><th>Who</th><th>Message</th></tr></thead><tbody>${d.mine.map(row).join('')}</tbody></table></div>`
            : d.error ? '' : `<div class="dim">✅ ${N8Kit.i18n.t('No entries about this server in the last entries of the log')} (${d.total}${d.span ? ', ' + esc(d.span[0].slice(11, 16)) + '–' + esc(d.span[1].slice(11, 16)) : ''}).</div>`)
        + `<div class="dim" style="font-size:12px;margin-top:8px">${N8Kit.i18n.t('Server')} ${esc(d.scope.servers.join(', ') || '–')} · ${N8Kit.i18n.t('Callsigns')} ${esc(d.scope.callsigns.join(', ') || '–')}${d.others && d.others.length ? ` · ${N8Kit.i18n.t('other stations in the log')}: ${d.others.slice(0, 6).map(g => esc(g.id)).join(', ')}` : ''}</div>`;
}

// logs
async function loadLogs() {
    const [d, v] = await Promise.all([api('GET', '/api/admin/logs'), api('GET', '/api/admin/visits?limit=100')]);
    S.admin.logs = d.entries;
    $('admin-logs').innerHTML = `<div class="tile" style="margin-bottom:14px"><h3>📋 Public FRN error log <span id="frnElBadge"></span></h3>
        <div class="subt">For problems always look here first: the FRN SystemManager of freeradionetwork.de writes every refused login of servers and clients there (wrong FRN password, multiple connection, port not reachable …) – the reason the FRN server itself does not tell. Shown are entries about this server address, the owner's callsign and stations refused here. New entries also appear in the events below.</div>
        <div id="frnElList"><div class="dim">loading …</div></div>
        <div class="actions" style="justify-content:flex-start"><button class="btn small" data-click="loadFrnErrorlog" data-args="[true]">🔄 Reload</button>
            <a class="btn small" href="http://log.freeradionetwork.de:60080/error_log.php" target="_blank" rel="noopener">📋 Open the complete error log ↗</a></div></div>
        <div class="tile"><h3>📜 Events (live)</h3><div class="term logview" id="logView"></div>
        <div class="actions" style="justify-content:flex-start"><button class="btn" data-click="loadJournal" data-args="[&quot;frnlog&quot;]">🛰️ server.log of the FRN server</button>
            <button class="btn" data-click="loadJournal" data-args="[&quot;frn-server&quot;]">Journal frn-server</button><button class="btn" data-click="loadJournal" data-args="[&quot;frnadn&quot;]">Journal frnadn</button>
            <label class="acl-check" title="Stations disconnecting (end of stream), connections without FRN login (no input) – only counted"><input type="checkbox" id="jQuiet" checked data-change="journalQuiet"> Hide harmless lines</label></div>
        <pre class="term hidden" id="jView" style="height:360px"></pre></div>
        <div class="tile" style="margin-top:14px"><h3>🚪 Logins</h3><div class="subt">With e-mail and address – only visible to admins.</div><div class="tbl-wrap" style="max-height:460px;overflow:auto"><table class="tbl">
        <thead><tr><th>Login</th><th>Station</th><th>Room</th><th class="hide-sm">E-mail</th><th class="hide-sm">Address</th><th class="num">Online</th></tr></thead><tbody>
        ${v.entries.map(x => `<tr><td>${fmtDate(x.login_ts)}</td><td><b>${esc(x.callsign)}</b> <span class="dim">${esc(x.name)}</span></td><td>${esc(x.net)}</td>
            <td class="hide-sm mono" style="font-size:12px">${esc(x.email)}</td><td class="hide-sm mono" style="font-size:12px">${esc(x.peer)}</td>
            <td class="num">${x.logout_ts ? fmtDur(x.logout_ts - x.login_ts, true) : '<span class="pill ok">online</span>'}</td></tr>`).join('') || '<tr><td colspan="6" class="empty">No logins recorded yet.</td></tr>'}
        </tbody></table></div></div>`;
    renderLogs();
    loadFrnErrorlog();
}
function logLine(e) {
    const cls = { denied: 'e', login: 'g', logout: 't', config: 'w', error: 'e', frnlog: 'w' }[e.kind] || '';
    return `<div class="${cls}"><span class="t">${fmtTime(e.ts)}</span> ${esc(e.text)}</div>`;
}
function renderLogs() { const v = $('logView'); if (!v) return; v.innerHTML = S.admin.logs.slice(-400).map(logLine).join('') || '<div class="t">No events yet.</div>'; v.scrollTop = v.scrollHeight; }
function appendLog(e) {
    const v = $('logView'); if (!v) return;
    const atEnd = v.scrollTop + v.clientHeight >= v.scrollHeight - 30;
    v.insertAdjacentHTML('beforeend', logLine(e)); if (atEnd) v.scrollTop = v.scrollHeight;
}
async function loadJournal(what) {
    const j = $('jView'); j.classList.remove('hidden'); j.textContent = 'Loading …'; S.jLast = what;
    const q = $('jQuiet') && $('jQuiet').checked ? '&quiet=1' : '';
    try { j.textContent = (await api('GET', what === 'frnlog' ? `/api/admin/frnlog?lines=400${q}` : `/api/admin/journal?lines=300&unit=${what}${q}`)).text; j.scrollTop = j.scrollHeight; } catch (e) { j.textContent = e.message; }
}

// sessions & audit
async function loadAudit() {
    const [s, a] = await Promise.all([api('GET', '/api/admin/sessions'), api('GET', '/api/admin/audit')]);
    const lbl = { login: '🔓 Login', login_failed: '⛔ Login failed', settings_changed: '⚙️ Dashboard settings', frn_config: '🛰️ server.json', service: '🔄 Service',
        user_created: '➕ User', user_changed: '✏️ User', user_deleted: '🗑️ User', password_changed: '🔑 Password', reboot: '🔄 Reboot', poweroff: '⏻ Shutdown',
        session_revoked: '🚫 Session', update: '⬆️ Update', frn_start: '▶ FRN server', frn_stop: '⏹ FRN server', frn_restart: '🔄 FRN server',
        frn_update: '⬆️ FRN update', frn_password_request: '📧 FRN password requested', rooms: '🏠 Rooms', frn_account: '🔑 FRN account', app_restart: '♻️ Dashboard',
        api_token_created: '🔌 API token', api_token_revoked: '🔌 API token revoked', acl: '🚦 Lists', backup_created: '💾 Backup created', backup_downloaded: '💾 Backup downloaded', backup_deleted: '💾 Backup deleted', backup_restore: '♻️ Restore started', backup_restored: '♻️ Backup restored' };
    $('admin-audit').innerHTML = `<div class="grid g2">
        <div class="tile"><h3>🔑 Active sessions</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th>User</th><th>IP</th><th class="hide-sm">Since</th><th></th></tr></thead><tbody>
        ${s.sessions.map(x => `<tr><td>${esc(x.username)}</td><td class="mono">${esc(x.ip)}</td><td class="hide-sm">${fmtDate(x.created_at)}</td><td class="num"><button class="btn small" data-click="revokeS" ${ACT(String(x.id))}>End</button></td></tr>`).join('')}
        </tbody></table></div></div>
        <div class="tile"><h3>📜 Change log</h3><div class="tbl-wrap" style="max-height:520px;overflow:auto"><table class="tbl"><thead><tr><th>Time</th><th>What</th><th>Who</th><th class="hide-sm">Details</th></tr></thead><tbody>
        ${a.entries.map(x => `<tr><td>${fmtDate(x.ts)}</td><td>${lbl[x.action] || esc(x.action)}</td><td>${esc(x.username)}</td><td class="hide-sm dim" style="white-space:normal;max-width:320px">${esc(x.detail)}${x.ip ? ` · ${esc(x.ip)}` : ''}</td></tr>`).join('')}
        </tbody></table></div></div></div>`;
}
async function revokeS(id) { try { await api('DELETE', `/api/admin/sessions/${id}`); loadAudit(); } catch (e) { toast(e.message, true); } }

// 🛡️ 2.79: früher Inline-Ausdrücke in onclick=/onchange= (Content-Security-Policy ohne 'unsafe-inline', siehe act.js)
function pwEyeClear(btn) { const i = btn.previousElementSibling; i.type = i.type === 'password' ? 'text' : 'password'; if (i.value === '••••••••') i.value = ''; }
function clusterOwnSave(btn) { return clusterOwnAccount(btn.closest('.cl-own')); }
function copyToast(t) { if (navigator.clipboard) navigator.clipboard.writeText(t); toast('Copied'); }
function adminModalDone() { closeModal(); showAdmin(S.admin.tab); }
function roomSelect(id) { S.admin.room = id; loadRoomsAdmin(); }
function themeReset() { N8Theme.setEditor($('themeEditor'), N8Theme.DEFAULTS); applyTheme(themeFormValue()); }
function themeDiscard() { loadThemeAdmin(); applyTheme(S.admin.saved); }
function journalQuiet() { if (S.jLast) loadJournal(S.jLast); }
function lhMoreToggle() { S.lhAll = !S.lhAll; renderLH(); }

boot();
document.body.classList.toggle('on-live', S.tab === 'live');

// collapsible section headers (state kept per browser, like on the DMR dashboard)
(function () {
    const KEY = 'frnadn.collapsed';
    let st = {}; try { st = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) {}
    const apply = k => { const on = !!st[k]; document.querySelectorAll(`[data-section="${k}"]`).forEach(h => h.classList.toggle('collapsed', on));
        document.querySelectorAll(`[data-body="${k}"]`).forEach(b => b.classList.toggle('hidden', on)); };
    document.querySelectorAll('.collapsible[data-section]').forEach(h => { apply(h.dataset.section);
        h.addEventListener('click', () => { st[h.dataset.section] = !st[h.dataset.section]; try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) {} apply(h.dataset.section); }); });
})();

// Desktop live page: last heard and rooms fill the rest of the window (same height, both scroll inside),
// so on air, the lists and everything above fit on one screen. Recomputed when on air or the window changes.
(function () {
    const page = $('tab-live'), box = page && page.querySelector('.lv-lh');
    if (!box || !window.ResizeObserver) return;
    const fit = () => {
        if (!matchMedia('(min-width: 1101px)').matches || page.classList.contains('hidden')) return;
        const top = box.getBoundingClientRect().top + scrollY;
        page.style.setProperty('--lv-h', Math.max(420, Math.min(1000, innerHeight - top - 16)) + 'px');
    };
    new ResizeObserver(fit).observe(page.querySelector('.lv-top'));
    addEventListener('resize', fit);
    setTimeout(fit, 300);
})();


// ---------------------------------------------------------------- ⚖️ Impressum & Datenschutz (N8 Legal, 2.53)
async function loadLegalAdmin() {
    const el = $('admin-legal'); el.className = 'tab-pane-inner';
    await N8Legal.view(el, { req: api, toast: (m, bad) => toast(m, bad), onChange: checkLegal });
}
async function checkLegal() {
    if (!isAdmin() || !window.N8Legal) return;
    let d; try { d = await api('GET', '/api/admin/legal'); } catch (e) { return; }
    const warn = !!(d.warnings || []).length;
    if (warn !== !!S.legalWarn) { S.legalWarn = warn; if (S.tab === 'admin') showAdmin(S.admin.tab); }
    N8Legal.banner($('legalBanner'), { req: api, onOpen: () => { if (typeof showTab === 'function') showTab('admin'); showAdmin('legal'); } });
}
