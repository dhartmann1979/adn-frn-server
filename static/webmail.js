/* adn-frn-server – ✉️ Webmail (N8 Mail): the mailbox of the logged-in user.
 * Folders | list | message. HTML mails open in a sandboxed frame without scripts; remote images only on request.
 * Uses the helpers of app.js: api, $, esc, toast, confirmBox, S. */
'use strict';

const WM = { me: null, folder: 'INBOX', page: 0, q: '', list: null, sel: null, msg: null, checked: new Set(), timer: null };
const wmT = s => (window.N8Kit && N8Kit.i18n ? N8Kit.i18n.t(s) : s);
const FOLDER_ICON = { inbox: '📥', drafts: '📝', sent: '📤', junk: '🚫', trash: '🗑️', '': '📁' };
const FOLDER_NAME = { inbox: 'Inbox', drafts: 'Drafts', sent: 'Sent', junk: 'Junk', trash: 'Trash' };

function wmDate(ts) {
    if (!ts) return '';
    const d = new Date(ts * 1000), now = new Date();
    const de = N8Kit.locale();
    if (d.toDateString() === now.toDateString()) return d.toLocaleTimeString(de, { hour: '2-digit', minute: '2-digit' });
    if (now - d < 6 * 864e5) return d.toLocaleDateString(de, { weekday: 'short', hour: '2-digit', minute: '2-digit' });
    return d.toLocaleDateString(de, { day: '2-digit', month: '2-digit', year: '2-digit' });
}
function wmSize(n) { return n > 1048576 ? (n / 1048576).toFixed(1) + ' MB' : n > 1024 ? Math.round(n / 1024) + ' KB' : n + ' B'; }
function wmFolderLabel(f) { return f.role && FOLDER_NAME[f.role] ? wmT(FOLDER_NAME[f.role]) : f.name; }

async function loadWebmail() {
    const el = $('wm');
    if (!WM.me) el.innerHTML = '<div class="tile dim">loading …</div>';
    try { WM.me = await api('GET', '/api/mail/me'); }
    catch (e) { el.innerHTML = `<div class="tile notice-box">⚠️ ${esc(e.message)}</div>`; return; }
    renderWmShell();
    await wmLoadList();
    clearInterval(WM.timer);
    WM.timer = setInterval(() => { if (S.tab === 'mail' && !document.hidden) wmRefresh(); }, 30000);
}
async function wmRefresh() {
    try { WM.me = await api('GET', '/api/mail/me'); renderWmFolders(); await wmLoadList(true); } catch (e) { }
}
function renderWmShell() {
    $('wm').innerHTML = `
    <aside class="wm-side tile">
        <button class="btn primary wm-new" id="wmNew">✏️ ${esc(wmT('Write'))}</button>
        <div class="wm-me"><b translate="no">${esc(WM.me.address)}</b>${WM.me.aliases.length ? `<div class="dim" translate="no">${WM.me.aliases.map(esc).join('<br>')}</div>` : ''}</div>
        <div class="wm-views" id="wmViews" ${WM.me.dav ? '' : 'hidden'}>
            <button class="wm-view" data-v="mail">✉️ ${esc(wmT('Mail'))}</button><button class="wm-view" data-v="cal">📅 ${esc(wmT('Calendar'))}</button><button class="wm-view" data-v="book">👤 ${esc(wmT('Contacts'))}</button></div>
        <nav id="wmFolders"></nav>
        <div class="wm-sidebtns" id="wmSideBtns"><button class="btn small" id="wmSigBtn">✍️ ${esc(wmT('Signatures'))}</button></div>
        <div class="wm-quota" id="wmQuota"></div>
        <details class="wm-help"><summary>📱 ${esc(wmT('Mail program'))}</summary>
            <div class="dim">IMAP <code>${esc(WM.me.server.host)}</code> 993 SSL/TLS<br>SMTP <code>${esc(WM.me.server.host)}</code> 465 SSL/TLS · 587 STARTTLS<br>${esc(wmT('User: your address · password: your dashboard password'))}</div></details>
    </aside>
    <section class="wm-list tile">
        <div class="wm-tools"><input type="search" id="wmSearch" placeholder="🔎 ${esc(wmT('Search'))}" value="${esc(WM.q)}">
            <button class="btn small" id="wmReload" title="Reload">🔄</button></div>
        <div class="wm-bulk" id="wmBulk" hidden></div>
        <div id="wmItems"></div>
        <div class="wm-pager" id="wmPager"></div>
    </section>
    <section class="wm-read tile" id="wmRead"><div class="wm-empty">✉️ ${esc(wmT('Choose a message'))}</div></section>
    <section class="wm-pim tile" id="wmPim" hidden></section>`;
    renderWmFolders();
    $('wmViews').querySelectorAll('[data-v]').forEach(b => b.onclick = () => wmView(b.dataset.v));
    wmView(WM.view || 'mail', true);
    $('wmNew').onclick = () => wmCompose();
    $('wmSigBtn').onclick = () => wmSigManager();
    $('wmReload').onclick = () => wmRefresh();
    let t; $('wmSearch').oninput = e => { clearTimeout(t); t = setTimeout(() => { WM.q = e.target.value.trim(); WM.page = 0; wmLoadList(); }, 400); };
}
// ✉️ / 📅 / 👤 – the webmail has three views (2.38); calendar and contacts live in webmail-pim.js
function wmView(v, first) {
    if (!WM.me.dav || !window.wmPimRender) v = 'mail';
    WM.view = v;
    $('wm').classList.toggle('pim', v !== 'mail');
    $('wmViews').querySelectorAll('[data-v]').forEach(b => b.classList.toggle('active', b.dataset.v === v));
    $('wmPim').hidden = v === 'mail';
    if (v !== 'mail') wmPimRender(v); else if (!first) wmLoadList(true);
}
function renderWmFolders() {
    $('wmFolders').innerHTML = WM.me.folders.map(f => `<button class="wm-folder ${f.name === WM.folder ? 'active' : ''}" data-f="${esc(f.name)}">
        <span>${FOLDER_ICON[f.role] || '📁'} ${esc(wmFolderLabel(f))}</span>${f.unseen ? `<span class="badge">${f.unseen}</span>` : ''}</button>`).join('');
    $('wmFolders').querySelectorAll('[data-f]').forEach(b => b.onclick = () => { if (WM.view !== 'mail') wmView('mail'); WM.folder = b.dataset.f; WM.page = 0; WM.sel = null; WM.checked.clear(); renderWmFolders(); wmLoadList(); wmShowEmpty(); });
    const q = WM.me.quota;
    $('wmQuota').innerHTML = q ? `<div class="wm-qbar"><i style="width:${Math.min(100, q.used_kb / q.limit_kb * 100).toFixed(1)}%"></i></div>
        <div class="dim">${(q.used_kb / 1024).toFixed(1)} / ${(q.limit_kb / 1024).toFixed(0)} MB</div>` : '';
}
function wmShowEmpty() { $('wmRead').innerHTML = `<div class="wm-empty">✉️ ${esc(wmT('Choose a message'))}</div>`; $('wm').classList.remove('reading'); }
async function wmLoadList(quiet) {
    try { WM.list = await api('GET', `/api/mail/list?folder=${encodeURIComponent(WM.folder)}&page=${WM.page}&q=${encodeURIComponent(WM.q)}`); }
    catch (e) { if (!quiet) $('wmItems').innerHTML = `<div class="notice-box">⚠️ ${esc(e.message)}</div>`; return; }
    renderWmList();
}
function renderWmList() {
    const L = WM.list, sent = (WM.me.folders.find(f => f.name === WM.folder) || {}).role === 'sent';
    $('wmItems').innerHTML = L.items.length ? L.items.map(m => `<div class="wm-item ${m.seen ? '' : 'unseen'} ${WM.sel === m.uid ? 'active' : ''}" data-uid="${m.uid}">
        <input type="checkbox" class="wm-ck" data-uid="${m.uid}" ${WM.checked.has(m.uid) ? 'checked' : ''}>
        <div class="wm-who" translate="no">${esc(sent ? (m.to[0] || '') : (m.from.name || m.from.address))}</div>
        <div class="wm-when">${m.flagged ? '⭐ ' : ''}${m.attachment ? '📎 ' : ''}${esc(wmDate(m.date))}</div>
        <div class="wm-subj" translate="no">${m.answered ? '↩ ' : ''}${esc(m.subject)}</div></div>`).join('')
        : `<div class="wm-empty">📭 ${esc(wmT(WM.q ? 'Nothing found' : 'No messages'))}</div>`;
    const pages = Math.ceil(L.total / L.per);
    $('wmPager').innerHTML = pages > 1 ? `<button class="btn small" ${WM.page ? '' : 'disabled'} data-p="-1">‹</button><span class="dim">${WM.page + 1} / ${pages} · ${L.total}</span><button class="btn small" ${WM.page + 1 < pages ? '' : 'disabled'} data-p="1">›</button>`
        : `<span class="dim">${L.total} ${esc(wmT('messages'))}</span>`;
    $('wmPager').querySelectorAll('[data-p]').forEach(b => b.onclick = () => { WM.page += +b.dataset.p; wmLoadList(); });
    $('wmItems').querySelectorAll('.wm-item').forEach(it => { it.onclick = e => { if (e.target.classList.contains('wm-ck')) return; wmOpen(+it.dataset.uid); };
        it.oncontextmenu = e => wmListContext(e, +it.dataset.uid); });
    $('wmItems').querySelectorAll('.wm-ck').forEach(c => c.onchange = () => { c.checked ? WM.checked.add(+c.dataset.uid) : WM.checked.delete(+c.dataset.uid); renderWmBulk(); });
    renderWmBulk();
}
function renderWmBulk() {
    const n = WM.checked.size, b = $('wmBulk');
    b.hidden = !n;
    if (!n) return;
    b.innerHTML = `<span>${n} ${esc(wmT('selected'))}</span><button class="btn small" data-a="seen">✓ ${esc(wmT('read'))}</button><button class="btn small" data-a="unseen">● ${esc(wmT('unread'))}</button>
        <button class="btn small" data-a="spam">🚫 ${esc(wmT('Spam'))}</button><button class="btn small danger" data-a="delete">🗑️</button>`;
    b.querySelectorAll('[data-a]').forEach(x => x.onclick = () => wmAct(x.dataset.a, [...WM.checked]));
}
async function wmAct(action, uids) {
    try {
        await api('POST', '/api/mail/act', { folder: WM.folder, uids, action });
        WM.checked.clear();
        if (['delete', 'spam', 'inbox'].includes(action) && uids.includes(WM.sel)) { WM.sel = null; wmShowEmpty(); }
        await wmRefresh();
    } catch (e) { toast(e.message, true); }
}
async function wmOpen(uid) {
    WM.sel = uid; renderWmList();
    $('wm').classList.add('reading');
    $('wmRead').innerHTML = '<div class="wm-empty">…</div>';
    let m; try { m = await api('GET', `/api/mail/msg?folder=${encodeURIComponent(WM.folder)}&uid=${uid}`); } catch (e) { $('wmRead').innerHTML = `<div class="notice-box">⚠️ ${esc(e.message)}</div>`; return; }
    WM.msg = m;
    const chk = Object.entries(m.checks || {}).filter(([, v]) => v).map(([k, v]) => `<span class="badge ${v === 'pass' ? 'ok' : v === 'none' ? '' : 'err'}">${k.toUpperCase()} ${esc(v)}</span>`).join(' ');
    $('wmRead').innerHTML = `<div class="wm-rtools">
            <button class="btn small wm-back" id="wmBack">← ${esc(wmT('Back'))}</button>
            <button class="btn small" id="wmReply">↩ ${esc(wmT('Reply'))}</button><button class="btn small" id="wmReplyAll">↩↩ ${esc(wmT('Reply all'))}</button>
            <button class="btn small" id="wmFwd">↪ ${esc(wmT('Forward'))}</button><button class="btn small" id="wmFlag">⭐</button>
            <button class="btn small" id="wmSpam">${(WM.me.folders.find(f => f.name === WM.folder) || {}).role === 'junk' ? '📥 ' + esc(wmT('Not spam')) : '🚫 ' + esc(wmT('Spam'))}</button>
            <button class="btn small danger" id="wmDel">🗑️</button></div>
        <h2 class="wm-h" translate="no">${esc(m.subject || '(no subject)')}</h2>
        <div class="wm-meta" translate="no"><div><b>${esc(m.from)}</b></div><div class="dim">${esc(wmT('to'))} ${esc(m.to)}${m.cc ? ' · cc ' + esc(m.cc) : ''}</div>
            <div class="dim">${m.date ? esc(new Date(m.date * 1000).toLocaleString(N8Kit.locale())) : ''} ${chk}${m.spam ? ' <span class="badge warn">Spam</span>' : ''}</div></div>
        <div id="wmInvite"></div>
        ${m.attachments.length ? `<div class="wm-atts">${m.attachments.map(a => `<a class="btn small" href="/api/mail/att?folder=${encodeURIComponent(WM.folder)}&uid=${m.uid}&part=${a.part}" translate="no">📎 ${esc(a.name)} <span class="dim">${wmSize(a.size)}</span></a>`).join('')}</div>` : ''}
        ${m.html ? `<div class="wm-htmlbar"><button class="btn small" id="wmText">📝 Text</button><button class="btn small" id="wmHtml">🌐 HTML</button><button class="btn small" id="wmImg" hidden>🖼️ ${esc(wmT('Load images'))}</button></div>` : ''}
        <div class="wm-body" id="wmBody"></div>`;
    const showText = () => { $('wmBody').innerHTML = `<pre class="wm-text" translate="no">${esc(m.text || '')}</pre>`; if ($('wmImg')) $('wmImg').hidden = true; };
    const showHtml = images => {
        $('wmBody').innerHTML = `<iframe class="wm-frame" sandbox="allow-popups allow-popups-to-escape-sandbox" referrerpolicy="no-referrer"
            src="/api/mail/html?folder=${encodeURIComponent(WM.folder)}&uid=${m.uid}&images=${images ? 1 : 0}"></iframe>`;
        if ($('wmImg')) $('wmImg').hidden = images;
    };
    if (m.html) { $('wmText').onclick = showText; $('wmHtml').onclick = () => showHtml(false); $('wmImg').onclick = () => showHtml(true); showHtml(false); } else showText();
    $('wmBack').onclick = () => { WM.sel = null; wmShowEmpty(); renderWmList(); };
    $('wmReply').onclick = () => wmCompose('reply'); $('wmReplyAll').onclick = () => wmCompose('all'); $('wmFwd').onclick = () => wmCompose('fwd');
    $('wmFlag').onclick = () => wmAct('flag', [uid]);
    $('wmSpam').onclick = () => wmAct((WM.me.folders.find(f => f.name === WM.folder) || {}).role === 'junk' ? 'inbox' : 'spam', [uid]);
    $('wmDel').onclick = () => wmAct('delete', [uid]);
    if (m.invite && window.wmInviteCard) wmInviteCard(m);
    if (!WM.list.items.find(x => x.uid === uid)?.seen) setTimeout(wmRefresh, 400);
}
function wmQuoteHtml(m) {
    const head = `${esc(wmT('On'))} ${m.date ? esc(new Date(m.date * 1000).toLocaleString(N8Kit.locale())) : ''}, ${esc(m.from)}:`;
    return `<div><br></div><div>${head}</div><blockquote style="margin: 0 0 0 6px; padding-left: 10px; border-left: 3px solid #9aa4b6; color: #555">${esc(m.text || '').replace(/\n/g, '<br>')}</blockquote>`;
}
// ✍️ 2.38: signatures – kept on the server; the admins' server signature is offered to everybody
async function wmSigs() { try { WM.sigs = await api('GET', '/api/mail/signatures'); } catch (e) { WM.sigs = { items: [], server: '', force: false }; } return WM.sigs; }
function wmSigOptions(sel) {
    const S_ = WM.sigs || { items: [] };
    return `<option value="">${esc(wmT('No signature'))}</option>` + S_.items.map(x => `<option value="${x.id}" ${String(sel) === String(x.id) ? 'selected' : ''}>${esc(x.name)}</option>`).join('')
        + (S_.server && !S_.force ? `<option value="server" ${sel === 'server' ? 'selected' : ''}>🏢 ${esc(wmT('Server signature'))}</option>` : '');
}
function wmSigHtml(v) {
    if (!v) return '';
    if (v === 'server') return WM.sigs.server;
    const x = (WM.sigs.items || []).find(i => String(i.id) === String(v));
    return x ? x.html : '';
}
async function wmCompose(kind, preset) {
    const m = WM.msg;
    preset = preset || {};
    let to = preset.to || '', cc = '', subject = preset.subject || '', body = '', irt = '', refs = '';
    if (kind && m) {
        const re = s => /^(re|aw|antw):/i.test(s) ? s : 'Re: ' + s;
        if (kind === 'fwd') {
            subject = /^(fwd?|wg):/i.test(m.subject) ? m.subject : 'Fwd: ' + m.subject;
            body = `<div><br></div><div>-------- ${esc(wmT('Forwarded message'))} --------</div><div>From: ${esc(m.from)}<br>To: ${esc(m.to)}<br>Subject: ${esc(m.subject)}</div><div><br></div><div>${esc(m.text || '').replace(/\n/g, '<br>')}</div>`;
        } else {
            to = m.reply_to || m.from; subject = re(m.subject || ''); body = wmQuoteHtml(m); irt = m.message_id; refs = m.references;
            if (kind === 'all') cc = [m.to, m.cc].filter(Boolean).join(', ').split(',').map(x => x.trim()).filter(x => x && !x.toLowerCase().includes(WM.me.address)).join(', ');
        }
    }
    await wmSigs();
    const defSig = ((WM.sigs.items || []).find(i => kind && kind !== 'fwd' ? i.def_reply : i.def_new) || {}).id || '';
    const atts = [];
    const froms = [WM.me.address, ...(WM.me.aliases || [])];
    modal(`<h3>✏️ ${esc(wmT(kind === 'fwd' ? 'Forward' : kind ? 'Reply' : 'New message'))}</h3>
        <form id="wmForm" class="wm-compose" onsubmit="event.preventDefault()">
            <div class="row"><label for="wcFrom">${esc(wmT('From'))}</label><select id="wcFrom" translate="no">${froms.map(a => `<option value="${esc(a)}">${esc(WM.me.name)} &lt;${esc(a)}&gt;</option>`).join('')}</select></div>
            <div class="row"><label for="wcTo">${esc(wmT('To'))}</label><input type="text" id="wcTo" value="${esc(to)}" placeholder="name@example.org, …" translate="no" autocomplete="off"></div>
            <div class="row"><label for="wcCc">Cc</label><input type="text" id="wcCc" value="${esc(cc)}" translate="no" autocomplete="off"></div>
            <div class="row"><label for="wcBcc">Bcc</label><input type="text" id="wcBcc" translate="no" autocomplete="off"></div>
            <div class="row"><label for="wcSubj">${esc(wmT('Subject'))}</label><input type="text" id="wcSubj" value="${esc(subject)}" translate="no"></div>
            <div id="wcEd"></div>
            <div class="wm-catts" id="wcAtts"></div>
            <div class="actions"><label class="btn">📎 ${esc(wmT('Attach'))}<input type="file" id="wcFile" multiple hidden></label>
                <label class="wm-sigsel">✍️ <select id="wcSig">${wmSigOptions(defSig)}</select></label>${WM.sigs.force ? `<span class="dim" title="${esc(wmT('Added by the server'))}">🏢 ${esc(wmT('+ server signature'))}</span>` : ''}<span class="grow"></span>
                <button type="button" class="btn" onclick="closeModal()">${esc(wmT('Cancel'))}</button><button type="button" class="btn primary" id="wcSend">📤 ${esc(wmT('Send'))}</button></div>
        </form>`, false, true);
    const ed = N8Editor.create($('wcEd'), {
        html: body, minHeight: 280, placeholder: wmT('Your message …'),
        upload: async f => ({ src: await newsShrinkMail(f), alt: f.name }),          // pictures go along inline (cid:) – made small in the browser
        // 🗂️ admins: logos and pictures of the gallery – as PNG, so every mail program shows them (no SVG in mails)
        gallery: S.me && ['admin', 'superadmin'].includes(S.me.role) && window.N8Gallery
            ? async () => { const r = await N8Gallery.pick(); return r && { src: await N8Gallery.asDataUrl(r.src, r.item && r.item.kind === 'logo' ? 1200 : 800), alt: r.alt }; } : null,
    });
    // the signature sits in its own block at the end (or above the quote of a reply) and is swapped when another is chosen
    let sigNode = null;
    const setSig = v => {
        if (sigNode) sigNode.remove();
        sigNode = null;
        const h = wmSigHtml(v); if (!h) return;
        sigNode = document.createElement('div'); sigNode.className = 'wm-sig'; sigNode.innerHTML = '<div><br></div><div>-- </div>' + h;
        const q = ed.el.querySelector('blockquote');
        if (q && kind && kind !== 'fwd') ed.el.insertBefore(sigNode, q.previousElementSibling || q); else ed.el.appendChild(sigNode);
    };
    setSig(defSig);
    $('wcSig').onchange = e => setSig(e.target.value);
    const paintAtts = () => { $('wcAtts').innerHTML = atts.map((a, i) => `<span class="badge">📎 ${esc(a.name)} · ${wmSize(a.size)} <a href="#" data-i="${i}">✕</a></span>`).join(' ');
        $('wcAtts').querySelectorAll('[data-i]').forEach(x => x.onclick = e => { e.preventDefault(); atts.splice(+x.dataset.i, 1); paintAtts(); }); };
    $('wcFile').onchange = async e => {
        for (const f of e.target.files) {
            if (atts.reduce((s, a) => s + a.size, 0) + f.size > 20 * 1048576) { toast(wmT('Attachments larger than 20 MB.'), true); break; }
            const data = await new Promise(r => { const fr = new FileReader(); fr.onload = () => r(String(fr.result).split(',')[1]); fr.readAsDataURL(f); });
            atts.push({ name: f.name, type: f.type || 'application/octet-stream', size: f.size, data });
        }
        e.target.value = ''; paintAtts();
    };
    if (window.wmContactsAutocomplete) ['wcTo', 'wcCc', 'wcBcc'].forEach(id => wmContactsAutocomplete($(id)));
    $('wcSend').onclick = async e => {
        e.target.disabled = true;
        try {
            const r = await api('POST', '/api/mail/send', { from: $('wcFrom').value, to: $('wcTo').value, cc: $('wcCc').value, bcc: $('wcBcc').value, subject: $('wcSubj').value,
                html: ed.html(), text: ed.text(), in_reply_to: irt, references: refs, attachments: atts, ics: preset.ics || null,
                reply_folder: kind && kind !== 'fwd' ? WM.folder : '', reply_uid: kind && kind !== 'fwd' && m ? m.uid : 0 });
            closeModal(); toast('📤 ' + (r.message || 'Sent')); wmRefresh();
        } catch (x) { toast(x.message, true); e.target.disabled = false; }
    };
    if (to) ed.focus('start'); else $('wcTo').focus();
}
// pictures for the mail: made smaller in the browser (like the news, max. 1600 px) – as data URL, the server sends them inline
function newsShrinkMail(file) {
    if (window.newsShrink) return newsShrink(file);
    return new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.onerror = rej; fr.readAsDataURL(file); });
}
// ✍️ manage the signatures (Webmail → ✍️ Signatures)
async function wmSigManager() {
    await wmSigs();
    let cur = null, ed = null;
    const draw = () => {
        const L = WM.sigs.items || [];
        modal(`<h3>✍️ ${esc(wmT('Signatures'))}</h3>
            <div class="wm-sigm"><div class="wm-sigl">${L.map(x => `<button class="wm-sigi ${cur && cur.id === x.id ? 'on' : ''}" data-id="${x.id}"><b>${esc(x.name)}</b>
                    <small>${x.def_new ? esc(wmT('new mails')) : ''}${x.def_new && x.def_reply ? ' · ' : ''}${x.def_reply ? esc(wmT('replies')) : ''}</small></button>`).join('')}
                <button class="btn small" id="sgNew">＋ ${esc(wmT('New signature'))}</button>
                ${WM.sigs.server ? `<div class="wm-sigsrv"><div class="dim">🏢 ${esc(wmT('Server signature'))}${WM.sigs.force ? ' · ' + esc(wmT('always added')) : ''}</div><div class="wm-sigprev">${WM.sigs.server}</div></div>` : ''}</div>
            <div class="wm-sige">${cur ? `<div class="row"><label for="sgName">${esc(wmT('Name'))}</label><input type="text" id="sgName" maxlength="60" value="${esc(cur.name || '')}"></div>
                <div id="sgEd"></div>
                <div class="news-flags"><label class="switch-row"><label class="switch"><input type="checkbox" id="sgNewDef" ${cur.def_new ? 'checked' : ''}><span></span></label> ${esc(wmT('Default for new mails'))}</label>
                    <label class="switch-row"><label class="switch"><input type="checkbox" id="sgRepDef" ${cur.def_reply ? 'checked' : ''}><span></span></label> ${esc(wmT('Default for replies and forwards'))}</label></div>
                <div class="actions">${cur.id ? `<button class="btn danger" id="sgDel">🗑</button>` : ''}<span class="grow"></span>${WM.sigs.server ? `<button class="btn" id="sgFromSrv">🏢 ${esc(wmT('Start from the server signature'))}</button>` : ''}<button class="btn primary" id="sgSave">💾 ${esc(wmT('Save'))}</button></div>`
                : `<div class="dim" style="padding:20px">${esc(wmT('Choose a signature or create a new one. Signatures are kept on the server – they are the same on every device.'))}</div>`}</div></div>
            <div class="actions"><button class="btn" onclick="closeModal()">${esc(wmT('Close'))}</button></div>`, false, true);
        document.querySelectorAll('.wm-sigi').forEach(b => b.onclick = () => { cur = L.find(x => x.id === +b.dataset.id); draw(); });
        $('sgNew').onclick = () => { cur = { name: '', html: '', def_new: !L.length, def_reply: !L.length }; draw(); };
        if (!cur) return;
        ed = N8Editor.create($('sgEd'), { html: cur.html, minHeight: 160, upload: async f => ({ src: await newsShrinkMail(f), alt: f.name }) });
        if ($('sgFromSrv')) $('sgFromSrv').onclick = () => ed.setHtml(WM.sigs.server);
        $('sgSave').onclick = async () => {
            try { const r = await api('POST', '/api/mail/signatures', { id: cur.id, name: $('sgName').value, html: ed.html(), def_new: $('sgNewDef').checked, def_reply: $('sgRepDef').checked });
                await wmSigs(); cur = WM.sigs.items.find(x => x.id === r.item.id); toast('💾'); draw(); } catch (e) { toast(e.message, true); }
        };
        if ($('sgDel')) $('sgDel').onclick = async () => { try { await api('DELETE', `/api/mail/signatures/${cur.id}`); await wmSigs(); cur = null; draw(); } catch (e) { toast(e.message, true); } };
    };
    draw();
}
// 🖱️ right click in the list of messages
function wmListContext(e, uid) {
    e.preventDefault();
    const it = WM.list.items.find(x => x.uid === uid) || {};
    const uids = WM.checked.size && WM.checked.has(uid) ? [...WM.checked] : [uid];
    const role = (WM.me.folders.find(f => f.name === WM.folder) || {}).role;
    const open = async k => { await wmOpen(uid); if (k) wmCompose(k); };
    N8Ctx.show(e.clientX, e.clientY, [
        { icon: '📖', label: 'Open', action: () => wmOpen(uid), hidden: uids.length > 1 },
        { icon: '↩', label: 'Reply', action: () => open('reply'), hidden: uids.length > 1 },
        { icon: '↩↩', label: 'Reply all', action: () => open('all'), hidden: uids.length > 1 },
        { icon: '↪', label: 'Forward', action: () => open('fwd'), hidden: uids.length > 1 },
        { sep: true },
        it.seen ? { icon: '●', label: 'Mark as unread', action: () => wmAct('unseen', uids) } : { icon: '✓', label: 'Mark as read', action: () => wmAct('seen', uids) },
        it.flagged ? { icon: '☆', label: 'Remove star', action: () => wmAct('unflag', uids) } : { icon: '⭐', label: 'Star', action: () => wmAct('flag', uids) },
        { icon: '📁', label: 'Move to', sub: WM.me.folders.filter(f => f.name !== WM.folder).map(f => ({ icon: FOLDER_ICON[f.role] || '📁', label: wmFolderLabel(f),
            action: async () => { try { await api('POST', '/api/mail/act', { folder: WM.folder, uids, action: 'move', to: f.name }); WM.checked.clear(); if (uids.includes(WM.sel)) { WM.sel = null; wmShowEmpty(); } wmRefresh(); } catch (x) { toast(x.message, true); } } })) },
        role === 'junk' ? { icon: '📥', label: 'Not spam', action: () => wmAct('inbox', uids) } : { icon: '🚫', label: 'Spam', action: () => wmAct('spam', uids) },
        { sep: true },
        window.wmAddContact && !it.sent ? { icon: '👤', label: 'Add sender to contacts', action: () => wmAddContact(it.from), hidden: uids.length > 1 } : null,
        { icon: '🗑️', label: role === 'trash' ? 'Delete for good' : 'Delete', action: () => wmAct('delete', uids) },
    ]);
}
window.loadWebmail = loadWebmail;
