/* adn-frn-server – small Markdown subset for the 📰 portal news (portal page and admin preview).
 * Everything is HTML-escaped first; only the formatting below is turned into tags, so no author HTML ever reaches a visitor.
 *   # / ## / ### headings · **bold** · *italic* · `code` · [text](https://…) · - lists · 1. lists · > quotes · --- rule
 *   empty line = new paragraph · URLs (https://…) become links
 *   2.34: pictures ![description](bild:ID) – optional „links“, „rechts“, „klein“ (bild:ID links); a line with several pictures
 *   is a gallery. Only pictures of this server (/api/portal/images/ID) – no foreign addresses.
 *   2.36: picture sizes klein · mittel · groß · voll or a percentage (bild:ID 40%), position links · rechts · mitte –
 *   e.g. ![Mast](bild:12 mittel rechts). Text sizes {klein}…{/klein} · {groß}…{/groß} · {riesig}…{/riesig}. */
(function () {
    const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const safeUrl = u => /^(https?:\/\/|mailto:|\/(?!\/))/i.test(u) ? u : '';
    const OPT = '(?:links|rechts|mitte|left|right|center|klein|mittel|gro(?:ß|ss)|voll|small|medium|large|full|\\d{1,3}%)';
    const IMG = new RegExp(`!\\[([^\\]\\n]*)\\]\\((?:bild|img):(\\d+)((?:\\s+${OPT})*)\\s*\\)`, 'gi');
    const IMG_LINE = new RegExp(`^\\s*(?:!\\[[^\\]\\n]*\\]\\((?:bild|img):\\d+(?:\\s+${OPT})*\\s*\\)\\s*)+$`, 'i');
    const POS = { links: 'left', left: 'left', rechts: 'right', right: 'right', mitte: 'center', center: 'center' };
    const SIZE = { klein: 35, small: 35, mittel: 55, medium: 55, 'groß': 80, gross: 80, large: 80, voll: 100, full: 100 };
    function opts(s) {             // "mittel rechts" → {pos: 'right', width: 55}
        let pos = '', width = 0;
        String(s || '').toLowerCase().split(/\s+/).filter(Boolean).forEach(w => {
            if (POS[w]) pos = POS[w];
            else if (SIZE[w]) width = SIZE[w];
            else if (/^\d{1,3}%$/.test(w)) width = Math.max(10, Math.min(100, parseInt(w, 10)));
        });
        if ((pos === 'left' || pos === 'right') && !width) width = 45;
        return { pos, width };
    }
    function figure(alt, id, o, inGallery) {
        const a = esc(alt);
        o = typeof o === 'object' ? o : opts(o);
        const st = o.width && !inGallery ? ` style="width:${o.width}%"` : '';
        return `<figure class="md-fig${o.pos ? ' md-' + o.pos : ''}${o.width && o.width < 100 && !o.pos ? ' md-center' : ''}"${st}><a href="/api/portal/images/${id}" target="_blank" rel="noopener" data-md-img="${id}">`
            + `<img src="/api/portal/images/${id}" alt="${a}" loading="lazy" decoding="async"></a>${a && !inGallery ? `<figcaption>${a}</figcaption>` : ''}</figure>`;
    }
    function images(line) {
        const all = [...line.matchAll(IMG)];
        if (all.length === 1) return figure(all[0][1], all[0][2], all[0][3], false);
        return `<div class="md-gallery n${Math.min(all.length, 4)}">${all.map(m => figure(m[1], m[2], {}, true)).join('')}</div>`;
    }
    function inline(t) {
        t = String(t ?? '').replace(IMG, (m, alt, id) => `\u0001${id}\u0002${alt}\u0003`);
        let s = esc(t);
        s = s.replace(/\u0001(\d+)\u0002([^\u0003]*)\u0003/g, (m, id, alt) => `<img class="md-inline" src="/api/portal/images/${id}" alt="${alt}" loading="lazy">`);
        const codes = [];
        s = s.replace(/`([^`]+)`/g, (m, c) => { codes.push(c); return `\u0000${codes.length - 1}\u0000`; });
        s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, txt, url) => {
            const u = safeUrl(url.replace(/&amp;/g, '&'));
            return u ? `<a href="${esc(u)}"${/^https?:/i.test(u) ? ' target="_blank" rel="noopener noreferrer"' : ''}>${txt}</a>` : m;
        });
        s = s.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, (m, pre, url) => `${pre}<a href="${url}" target="_blank" rel="noopener noreferrer">${url}</a>`);
        // 2.36: text sizes – {klein}…{/klein} · {groß}…{/groß} · {riesig}…{/riesig}
        s = s.replace(/\{(klein|gro(?:ß|ss)|riesig|small|large|huge)\}(.+?)\{\/\1\}/gi, (m, k, txt) =>
            `<span class="md-size md-${({ klein: 's', small: 's', 'groß': 'l', gross: 'l', large: 'l', riesig: 'xl', huge: 'xl' })[k.toLowerCase()]}">${txt}</span>`);
        s = s.replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/(^|[^*])\*([^*\s][^*]*)\*/g, '$1<i>$2</i>');
        return s.replace(/\u0000(\d+)\u0000/g, (m, i) => `<code>${codes[i]}</code>`);
    }
    function render(src) {
        const lines = String(src || '').replace(/\r\n?/g, '\n').split('\n');
        const out = [];
        let para = [], list = null;
        const flushPara = () => { if (para.length) { out.push(`<p>${para.map(inline).join('<br>')}</p>`); para = []; } };
        const flushList = () => { if (list) { out.push(`<${list.tag}>${list.items.map(i => `<li>${inline(i)}</li>`).join('')}</${list.tag}>`); list = null; } };
        for (const raw of lines) {
            const l = raw.trimEnd();
            let m;
            if (!l.trim()) { flushPara(); flushList(); continue; }
            if (IMG_LINE.test(l)) { flushPara(); flushList(); out.push(images(l)); continue; }
            if ((m = l.match(/^(#{1,3})\s+(.*)$/))) { flushPara(); flushList(); const n = m[1].length + 2; out.push(`<h${n}>${inline(m[2])}</h${n}>`); continue; }
            if (/^\s*(---|\*\*\*)\s*$/.test(l)) { flushPara(); flushList(); out.push('<hr>'); continue; }
            if ((m = l.match(/^>\s?(.*)$/))) { flushPara(); flushList(); out.push(`<blockquote>${inline(m[1])}</blockquote>`); continue; }
            if ((m = l.match(/^\s*[-*•]\s+(.*)$/)) || (m = l.match(/^\s*\d+[.)]\s+(.*)$/))) {
                flushPara();
                const tag = /^\s*\d/.test(l) ? 'ol' : 'ul';
                if (!list || list.tag !== tag) { flushList(); list = { tag, items: [] }; }
                list.items.push(m[1]); continue;
            }
            flushList(); para.push(l);
        }
        flushPara(); flushList();
        return out.join('');
    }
    window.PortalMD = { render, esc };
})();
