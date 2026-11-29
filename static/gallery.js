// 🗂️ Gallery of the authoring system (2.39): pictures, icons and logos for the news – with the N8schicht logo set.
//   Admin → 📰 Portal → 🗂️ Gallery          manage: upload (also drag & drop and Ctrl+V), rename, kind, remove, restore logo set
//   N8Gallery.pick({kind}) → {src, alt}     choose one from the editor (own layer above the news editor)
(function () {
    'use strict';
    const T = s => (window.N8Kit && N8Kit.i18n ? N8Kit.i18n.t(s) : s);
    const h = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const KINDS = [['', '🗂️', 'All'], ['logo', '🏷️', 'Logos'], ['icon', '✳️', 'Icons'], ['image', '🖼️', 'Pictures']];
    const KIND1 = { logo: '🏷️ Logo', icon: '✳️ Icon', image: '🖼️ Picture' };
    const kb = n => n > 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
    const G = { kind: '', q: '', items: [], counts: {} };

    async function load() {
        const r = await api('GET', `/api/admin/gallery?kind=${encodeURIComponent(G.kind)}&q=${encodeURIComponent(G.q)}`);
        G.items = r.items; G.counts = r.counts; G.max = r.max_bytes;
        return r;
    }
    // read a file: raster pictures are made smaller in the browser (max. 1600 px, like the news), SVG stays as it is
    function readFile(f) {
        if (/^image\/svg/.test(f.type) || /\.svg$/i.test(f.name) || f.type === 'image/gif')
            return new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(String(fr.result).replace(/^data:[^;]*;/, /\.svg$/i.test(f.name) ? 'data:image/svg+xml;' : '$&')); fr.onerror = rej; fr.readAsDataURL(f); });
        if (window.newsShrink) return newsShrink(f);
        return new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.onerror = rej; fr.readAsDataURL(f); });
    }
    async function upload(files, kind) {
        let n = 0;
        for (const f of files) {
            if (!/^image\//.test(f.type) && !/\.svg$/i.test(f.name)) continue;
            try {
                await api('POST', '/api/admin/gallery', { data: await readFile(f), name: f.name.replace(/\.[a-z0-9]+$/i, '').replace(/[_-]+/g, ' '), kind });
                n++;
            } catch (e) { toast(`${f.name}: ${e.message}`, true); }
        }
        if (n) toast(`🗂️ ${n} ${T(n === 1 ? 'file added' : 'files added')}`);
        return n;
    }
    const tile = (it, pick) => `<div class="gal-tile" data-id="${it.id}" tabindex="0" title="${h(it.name)}">
        <div class="gal-img k-${it.kind}"><img src="${h(it.url)}" alt="${h(it.name)}" loading="lazy"></div>
        <div class="gal-name" translate="no">${h(it.name)}</div>
        <div class="gal-meta"><span>${T(KIND1[it.kind])}</span>${it.builtin ? '<span class="badge">N8schicht</span>' : ''}<span class="dim">${it.width && it.height ? it.width + '×' + it.height + ' · ' : ''}${it.mime === 'image/svg+xml' ? 'SVG' : kb(it.bytes)}</span></div>
        ${pick ? '' : `<div class="gal-acts"><button class="btn small" data-a="copy" title="${h(T('Copy address'))}">📋</button><button class="btn small" data-a="edit" title="${h(T('Rename'))}">✏️</button><button class="btn small danger" data-a="del" title="${h(T('Remove'))}">🗑️</button></div>`}</div>`;
    const filters = () => KINDS.map(([k, ic, l]) => `<button class="gal-f ${G.kind === k ? 'active' : ''}" data-k="${k}">${ic} ${h(T(l))}${k ? ` <span class="dim">${G.counts[k] || 0}</span>` : ''}</button>`).join('');

    // ------------------------------------------------------------ admin pane
    window.loadGalleryAdmin = async function () {
        const el = $('admin-gallery');
        el.innerHTML = '<div class="tile dim">…</div>';
        try { await load(); } catch (e) { el.innerHTML = `<div class="tile notice-box">⚠️ ${h(e.message)}</div>`; return; }
        el.innerHTML = `<div class="tile gal-admin">
            <div class="tile-head"><h3>🗂️ ${h(T('Gallery'))}</h3><span class="dim">${h(T('Pictures, icons and logos for the news – with the N8schicht logo set'))}</span></div>
            <div class="gal-bar"><div class="gal-filters" id="galF">${filters()}</div><input type="search" id="galQ" placeholder="🔎 ${h(T('Search'))}" value="${h(G.q)}">
                <select id="galKind" title="${h(T('Kind of new files'))}"><option value="image">🖼️ ${h(T('Picture'))}</option><option value="icon">✳️ Icon</option><option value="logo">🏷️ Logo</option></select>
                <label class="btn primary">📤 ${h(T('Upload'))}<input type="file" id="galFile" accept="image/png,image/jpeg,image/webp,image/gif,image/svg+xml,.svg" multiple hidden></label>
                ${G.counts.hidden ? `<button class="btn" id="galRestore">♻️ ${h(T('Restore logo set'))} <span class="dim">${G.counts.hidden}</span></button>` : ''}</div>
            <div class="gal-drop" id="galDrop">${h(T('Drop files here or paste a picture (Ctrl+V) – JPEG, PNG, WebP, GIF, SVG, at most 2 MB'))}</div>
            <div class="gal-grid" id="galGrid"></div></div>`;
        const paint = () => {
            $('galF').innerHTML = filters();
            $('galGrid').innerHTML = G.items.length ? G.items.map(it => tile(it, false)).join('') : `<div class="gal-empty dim">${h(T('Nothing here yet'))}</div>`;
            $('galF').querySelectorAll('[data-k]').forEach(b => b.onclick = async () => { G.kind = b.dataset.k; await load(); paint(); });
        };
        paint();
        let t; $('galQ').oninput = e => { clearTimeout(t); t = setTimeout(async () => { G.q = e.target.value.trim(); await load(); paint(); }, 250); };
        const add = async files => { if (await upload(files, $('galKind').value)) { await load(); paint(); } };
        $('galFile').onchange = e => { add([...e.target.files]); e.target.value = ''; };
        const drop = $('galDrop');
        ['dragenter', 'dragover'].forEach(ev => el.addEventListener(ev, e => { if (e.dataTransfer && [...e.dataTransfer.types].includes('Files')) { e.preventDefault(); drop.classList.add('on'); } }));
        el.addEventListener('dragleave', e => { if (!el.contains(e.relatedTarget)) drop.classList.remove('on'); });
        el.addEventListener('drop', e => { e.preventDefault(); drop.classList.remove('on'); add([...e.dataTransfer.files]); });
        el.onpaste = e => { const f = [...(e.clipboardData || {}).files || []]; if (f.length) { e.preventDefault(); add(f); } };
        if ($('galRestore')) $('galRestore').onclick = async () => { const r = await api('POST', '/api/admin/gallery/restore', {}); toast('♻️ ' + r.message); loadGalleryAdmin(); };
        $('galGrid').onclick = async e => {
            const b = e.target.closest('[data-a]'), card = e.target.closest('.gal-tile'); if (!card) return;
            const it = G.items.find(x => x.id === +card.dataset.id); if (!it) return;
            if (!b) return preview(it);
            if (b.dataset.a === 'copy') { const u = location.origin + it.url; navigator.clipboard && navigator.clipboard.writeText(u); toast('📋 ' + u); }
            else if (b.dataset.a === 'edit') edit(it, async () => { await load(); paint(); });
            else if (b.dataset.a === 'del') {
                if (!confirm(T(it.builtin ? 'Remove this logo from the gallery? (comes back with „Restore logo set“)' : 'Remove this file from the gallery? News that use it show nothing there any more.') + '\n' + it.name)) return;
                try { await api('DELETE', '/api/admin/gallery/' + it.id); await load(); loadGalleryAdmin(); } catch (x) { toast(x.message, true); }
            }
        };
        $('galGrid').oncontextmenu = e => {
            const card = e.target.closest('.gal-tile'); if (!card || !window.N8Ctx) return;
            e.preventDefault(); const it = G.items.find(x => x.id === +card.dataset.id);
            N8Ctx.show(e.clientX, e.clientY, [{ icon: '🔍', label: 'Show', action: () => preview(it) },
                { icon: '📋', label: 'Copy address', action: () => { navigator.clipboard && navigator.clipboard.writeText(location.origin + it.url); toast('📋 ' + T('Copied')); } },
                { icon: '⬇️', label: 'Download', action: () => { const a = document.createElement('a'); a.href = it.url; a.download = it.name + (it.mime === 'image/svg+xml' ? '.svg' : ''); a.click(); } },
                { icon: '✏️', label: 'Rename', action: () => edit(it, async () => { await load(); paint(); }) }, { sep: true },
                { icon: '🗑️', label: 'Remove', action: () => card.querySelector('[data-a="del"]').click() }]);
        };
    };
    function preview(it) {
        modal(`<h3>🗂️ <span translate="no">${h(it.name)}</span></h3><div class="gal-preview k-${it.kind}"><img src="${h(it.url)}" alt="${h(it.name)}"></div>
            <div class="kv"><div class="row"><span>${h(T('Address'))}</span><code translate="no">${h(location.origin + it.url)}</code></div>
            <div class="row"><span>${h(T('Kind'))}</span><span>${T(KIND1[it.kind])}${it.builtin ? ' · N8schicht logo set' : ''}</span></div>
            <div class="row"><span>${h(T('Size'))}</span><span>${it.width && it.height ? it.width + ' × ' + it.height + ' · ' : ''}${kb(it.bytes)} · ${h(it.mime)}</span></div></div>
            <div class="actions"><a class="btn" href="${h(it.url)}" download="${h(it.name)}${it.mime === 'image/svg+xml' ? '.svg' : ''}">⬇️ ${h(T('Download'))}</a><span class="grow"></span><button class="btn primary" onclick="closeModal()">${h(T('Close'))}</button></div>`, false, true);
    }
    function edit(it, done) {
        modal(`<h3>✏️ ${h(T('Rename'))}</h3><form class="news-form" onsubmit="event.preventDefault()">
            <div class="row"><label for="gEN">${h(T('Name'))}</label><input type="text" id="gEN" maxlength="120" value="${h(it.name)}"></div>
            <div class="row"><label for="gEK">${h(T('Kind'))}</label><select id="gEK">${Object.entries(KIND1).map(([k, l]) => `<option value="${k}" ${k === it.kind ? 'selected' : ''}>${h(T(l))}</option>`).join('')}</select></div>
            <div class="actions"><button type="button" class="btn" onclick="closeModal()">${h(T('Cancel'))}</button><button class="btn primary" id="gES">💾 ${h(T('Save'))}</button></div></form>`);
        $('gEN').select();
        $('gES').onclick = async () => { try { await api('POST', '/api/admin/gallery/' + it.id, { name: $('gEN').value, kind: $('gEK').value }); closeModal(); done(); } catch (e) { toast(e.message, true); } };
    }

    // ------------------------------------------------------------ picker (from the editor – a layer above the open news editor)
    window.N8Gallery = {
        pick(opts = {}) {
            return new Promise(resolve => {
                const ov = document.createElement('div');
                ov.className = 'overlay gal-pick-ov';
                ov.innerHTML = `<div class="modal wide gal-pick"><h3>🗂️ ${h(T('Choose from the gallery'))}</h3>
                    <div class="gal-bar"><div class="gal-filters"></div><input type="search" placeholder="🔎 ${h(T('Search'))}">
                    <label class="btn">📤 ${h(T('Upload'))}<input type="file" accept="image/png,image/jpeg,image/webp,image/gif,image/svg+xml,.svg" multiple hidden></label></div>
                    <div class="gal-grid"></div>
                    <div class="actions"><span class="dim">${h(T('Click a picture to insert it'))}</span><span class="grow"></span><button class="btn" data-x>${h(T('Cancel'))}</button></div></div>`;
                document.body.appendChild(ov);
                const close = v => { ov.remove(); document.removeEventListener('keydown', esc, true); resolve(v); };
                const esc = e => { if (e.key === 'Escape') { e.stopPropagation(); close(null); } };
                document.addEventListener('keydown', esc, true);
                ov.addEventListener('click', e => { if (e.target === ov || e.target.closest('[data-x]')) close(null); });
                const grid = ov.querySelector('.gal-grid'), fl = ov.querySelector('.gal-filters');
                const paint = () => {
                    fl.innerHTML = filters();
                    fl.querySelectorAll('[data-k]').forEach(b => b.onclick = async () => { G.kind = b.dataset.k; await load(); paint(); });
                    grid.innerHTML = G.items.length ? G.items.map(it => tile(it, true)).join('') : `<div class="gal-empty dim">${h(T('Nothing here yet'))}</div>`;
                };
                grid.onclick = e => { const c = e.target.closest('.gal-tile'); if (!c) return; const it = G.items.find(x => x.id === +c.dataset.id); close({ src: it.url, alt: it.name, item: it }); };
                grid.onkeydown = e => { if (e.key === 'Enter') grid.onclick(e); };
                let t; ov.querySelector('input[type=search]').oninput = e => { clearTimeout(t); t = setTimeout(async () => { G.q = e.target.value.trim(); await load(); paint(); }, 250); };
                ov.querySelector('input[type=file]').onchange = async e => { if (await upload([...e.target.files], 'image')) { await load(); paint(); } e.target.value = ''; };
                G.kind = opts.kind || ''; G.q = '';
                load().then(paint).catch(e => { grid.innerHTML = `<div class="notice-box">⚠️ ${h(e.message)}</div>`; });
            });
        },
        // for a mail: SVG and other pictures of the gallery as PNG data URL (mail programs do not show SVG)
        async asDataUrl(src, maxW = 1200, type = 'image/png') {
            const img = await new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = src; });
            const w = Math.min(maxW, img.naturalWidth || 512), hgt = Math.round(w * ((img.naturalHeight || 512) / (img.naturalWidth || 512)));
            const c = document.createElement('canvas'); c.width = w; c.height = hgt;
            c.getContext('2d').drawImage(img, 0, 0, w, hgt);
            let out = c.toDataURL(type, 0.9);
            if (!out.startsWith('data:' + type)) out = c.toDataURL('image/png');
            return out;
        },
    };
})();
