/* adn-frn-server – 📦 2.73: N8-Software. Installationsanleitungen für N8 Client, N8 Hotspot, N8 Gateway und N8 WalkiTalki
 * je System (DEB, RPM, Arch, TAR.GZ, Windows, macOS, Android, iOS), die N8-Paketquelle (apt/dnf/pacman) und die
 * Image-Builder Schritt für Schritt. Die Daten kommen fertig vom Server (/api/portal/software, n8software.py). */
'use strict';
window.N8Software = (() => {
    const esc = s => PortalMD.esc(s == null ? '' : String(s));
    const md = s => PortalMD.render(s || '');
    const t = s => (window.N8Kit && N8Kit.i18n ? N8Kit.i18n.t(s) : s);
    const fmtSize = n => !n ? '' : n >= 1048576 ? (n / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
    const S = { data: null, fam: '' };
    try { S.fam = localStorage.getItem('n8.sw.fam') || ''; } catch (e) { }

    // Welches System hat der Besucher? (nur als Vorschlag – der Reiter merkt sich die Wahl)
    function guessFam(p) {
        const ua = navigator.userAgent || '', h = (location.hash || '').slice(1);
        const want = [h, S.fam,
            /Android/i.test(ua) ? 'android' : /iPhone|iPad|iPod/i.test(ua) ? 'ios' : /Windows/i.test(ua) ? 'windows'
                : /Macintosh|Mac OS X/i.test(ua) ? 'macos' : /Fedora|Red Hat|openSUSE|SUSE/i.test(ua) ? 'rpm'
                    : /Arch|Manjaro|CachyOS/i.test(ua) ? 'arch' : /Linux|X11|CrOS/i.test(ua) ? 'deb' : ''];
        for (const f of want) if (f && p.families.includes(f)) return f;
        return p.families[0];
    }
    const code = c => `<div class="sw-code"><pre translate="no"><code>${esc(c)}</code></pre><button type="button" class="sw-copy" data-copy="${esc(c)}" title="${esc(t('Copy'))}">⧉ ${esc(t('Copy'))}</button></div>`;
    // 🍓 2.75: zu jedem Knopf gibt es ggf. die ARM64-Datei („<knopf>@arm64“) – der passende Knopf wird hervorgehoben
    const uaArm = /aarch64|arm64|armv8/i.test(navigator.userAgent || '');
    const archOf = n => /(arm64|aarch64)/i.test(n) ? 'arm' : /(amd64|x86_64|x64)/i.test(n) ? 'x86' : '';
    function dlBtns(p, key) {
        const arm = (p.files || {})[key + '@arm64'];
        if (!arm) return dlBtn(p, key);
        const pcFirst = !uaArm;
        const a = dlBtn(p, key, false, pcFirst ? 'primary' : 'ghost'), b = dlBtn(p, key + '@arm64', false, pcFirst ? 'ghost' : 'primary');
        return pcFirst ? a + b : b + a;
    }
    function dlBtn(p, key, small, cls) {
        const f = (p.files || {})[key];
        if (!f) return `<a class="btn sw-dl sw-dl-wait${small ? ' small' : ''}" href="${esc(p.release_url)}" target="_blank" rel="noopener">🔗 ${esc(t('Release page'))}<small>${esc(t('the file comes with the next release'))}</small></a>`;
        const ext = f.name.match(/\.(deb|rpm|pkg\.tar\.zst|tar\.gz|zip|apk|ipa|exe|bin|pdf)$/i), lock = f.locked;
        const ar = archOf(f.name), arTag = ar === 'arm' ? `<em class="sw-arch arm">🍓 ARM64</em>` : ar === 'x86' ? `<em class="sw-arch">🖥️ x86_64</em>` : '';
        return `<a class="btn ${small ? 'small' : cls || 'primary'} sw-dl" href="${esc(f.href)}" ${lock ? `data-dl-login="${esc(f.href)}"` : f.source === 'github' ? 'rel="noopener"' : ''}>
            ${arTag}<span translate="no">${lock ? '🔒' : '⬇️'} ${esc(f.name)}</span><small>${[f.version && 'v' + f.version, fmtSize(f.size), ext && ext[1].toUpperCase(), f.source === 'portal' ? t('download center') : 'GitHub'].filter(Boolean).map(esc).join(' · ')}</small></a>`;
    }
    function step(p, s, i) {
        const pic = s.img ? `<figure class="sw-shot${/icon\.webp$/.test(s.img) ? ' sw-icon' : ''}"><img src="${esc(s.img)}" alt="${esc(s.alt || s.title)}" loading="lazy"></figure>` : '';
        return `<li class="sw-step${s.img ? ' has-img' : ''}"><span class="sw-num">${i + 1}</span><div class="sw-body">
            <h4>${esc(s.title)}</h4>${s.text ? `<div class="md">${md(s.text)}</div>` : ''}${s.dl ? `<div class="sw-dls">${dlBtns(p, s.dl)}</div>` : ''}
            ${s.code ? code(s.code) : ''}${s.note ? `<p class="dim">${esc(s.note)}</p>` : ''}</div>${pic}</li>`;
    }
    const steps = (p, list) => `<ol class="sw-steps">${(list || []).map((s, i) => step(p, s, i)).join('')}</ol>`;

    function famTabs(d, p, fam) {
        const lin = p.families.filter(f => d.linux.includes(f)), other = p.families.filter(f => !d.linux.includes(f));
        const b = f => { const F = d.families[f]; return `<button type="button" role="tab" class="sw-fam fam-${esc(f)}${f === fam ? ' on' : ''}" data-fam="${esc(f)}" aria-selected="${f === fam}">
            <span class="sw-fam-ic">${F.icon}</span><b translate="no">${esc(F.label)}</b><small>${esc(F.title)}</small></button>`; };
        return `<div class="sw-fams" role="tablist">${lin.length ? `<div class="sw-fam-group"><span class="sw-fam-h">🐧 Linux</span>${lin.map(b).join('')}</div>` : ''}
            ${other.length ? `<div class="sw-fam-group"><span class="sw-fam-h">${esc(t(p.id === 'walkitalki' ? 'Without installing' : 'Other systems'))}</span>${other.map(b).join('')}</div>` : ''}</div>`;
    }
    function repoBox(d, r) {
        if (!r || !r.steps) return '';
        return `<section class="sw-repo"><h3>${esc(r.title)}</h3><p class="sw-lead">${esc(r.lead)}</p>
            ${d.repo.fingerprint ? `<p class="sw-fpr">🔑 ${esc(t('Key fingerprint'))} <code translate="no">${esc(d.repo.fingerprint.replace(/(.{4})/g, '$1 ').trim())}</code> · <a href="${esc(d.repo.key)}">n8schicht.asc</a></p>` : ''}
            <ol class="sw-steps sw-steps-tight">${r.steps.map((s, i) => step({}, s, i)).join('')}</ol>
            <details class="sw-remove"><summary>🗑️ ${esc(t('Remove again'))}</summary>${code(r.remove)}</details>
            <p class="dim sw-repo-also">${esc(t('In the source as well:'))} ${d.repo.packages.map(x => `<code translate="no">${esc(x)}</code>`).join(' · ')}</p></section>`;
    }
    function guide(d, p, fam) {
        const g = p.guides[fam] || {}, F = d.families[fam];
        const distros = (F.distros || []).length ? `<div class="sw-distros">${F.distros.map(x => `<span translate="no">${esc(x)}</span>`).join('')}</div>` : '';
        const twoWays = g.repo && g.repo.steps;
        return `<section class="sw-guide fam-${esc(fam)}" id="sw-guide">
            <header class="sw-guide-h"><span class="sw-fam-big">${F.icon}</span><div><h3>${esc(F.title)}</h3>${distros}</div></header>
            ${twoWays ? `<div class="sw-ways"><a href="#sw-repo" class="sw-way rec">🔁 <b>${esc(t('Package source'))}</b><small>${esc(t('install once, updates come with the system'))}</small></a>
                <a href="#sw-single" class="sw-way">⬇️ <b>${esc(t('Single package'))}</b><small>${esc(t('download and install by hand'))}</small></a></div>
                <div id="sw-repo">${repoBox(d, g.repo)}</div><h3 id="sw-single" class="sw-sub">⬇️ ${esc(t('Or: install the package by hand'))}</h3>` : ''}
            ${steps(p, g.steps)}</section>`;
    }
    function devices(p) {
        if (!p.devices) return '';
        const b = f => f ? `<a class="btn small sw-dl" href="${esc(f.href)}" rel="noopener"><span translate="no">⬇️ ${esc(f.name)}</span></a>` : '–';
        return `<section class="sw-devs" id="geraete"><h3>📟 ${esc(t('Devices and firmware'))}</h3>
            <div class="sw-table"><table><thead><tr><th>${esc(t('Device'))}</th><th>${esc(t('First installation (0x0)'))}</th><th>${esc(t('Update without data loss (0x10000)'))}</th><th>${esc(t('Download mode'))}</th></tr></thead>
            <tbody>${p.devices.map(x => `<tr><td><b translate="no">${esc(x.title)}</b><br><span class="dim" translate="no">${esc(x.chip.toUpperCase())}</span></td><td>${b(x.full)}</td><td>${b(x.ota)}</td><td class="dim">${esc(x.boot)}</td></tr>`).join('')}</tbody></table></div>
            <div class="sw-dls">${(p.files || {}).manual ? dlBtn(p, 'manual', true) : ''}${(p.files || {}).guide ? dlBtn(p, 'guide', true) : ''}</div></section>`;
    }
    function builder(p) {
        const ib = p.imagebuilder;
        if (!ib || !ib.steps) return '';
        // Bilder abwechselnd links und rechts – wie in einer Zeitschrift
        return `<section class="sw-ib" id="imagebuilder"><img class="sw-ib-logo" src="${esc(ib.logo)}" alt="${esc(ib.title)}">
            <h3>${esc(ib.title)}</h3><div class="md sw-lead">${md(ib.lead)}</div>
            <ol class="sw-steps sw-zigzag">${ib.steps.map((s, i) => step(p, s, i)).join('')}</ol></section>`;
    }
    function server(p) {
        const sv = p.server;
        if (!sv || !sv.steps) return '';
        return `<details class="sw-server"><summary>${esc(sv.title)}</summary><p class="sw-lead">${esc(sv.lead)}</p>${steps(p, sv.steps)}</details>`;
    }
    function tiles(d, cur) {
        return `<nav class="sw-tiles">${d.products.map(p => `<a href="/software/${esc(p.id)}" class="sw-tile${p.id === cur ? ' on' : ''}" data-sw="${esc(p.id)}">
            <img src="${esc(p.logo)}" alt=""><span><b translate="no">${esc(p.title)}</b><small>${esc(p.tagline)}</small>
            ${p.version ? `<em class="sw-ver" translate="no">v${esc(p.version)}</em>` : ''}</span></a>`).join('')}</nav>`;
    }
    function overview(d) {
        return `<div class="sw-over">${d.products.map(p => `<a class="sw-card" href="/software/${esc(p.id)}">
            <div class="sw-card-img"><img src="${esc(p.hero)}" alt="" loading="lazy"></div>
            <div class="sw-card-tx"><h3><img src="${esc(p.logo)}" alt=""> <span translate="no">${esc(p.title)}</span>${p.version ? ` <em class="sw-ver" translate="no">v${esc(p.version)}</em>` : ''}</h3>
            <div class="md">${md(p.intro)}</div><div class="sw-fam-mini">${p.families.map(f => `<span title="${esc(d.families[f].title)}">${d.families[f].icon} ${esc(d.families[f].label)}</span>`).join('')}${p.arm64 ? `<span class="arm" title="${esc(t('Linux and Windows also for ARM64 (Raspberry Pi 4/5, ARM notebooks)'))}">🍓 ARM64</span>` : ''}</div>
            <span class="btn small primary">📖 ${esc(t(p.imagebuilder ? 'Guide and image builder' : 'Open the guide'))}</span></div></a>`).join('')}</div>
            <section class="sw-repo sw-repo-over"><h3>🔁 ${esc(t('N8 package source for Linux'))}</h3>
            <p class="sw-lead">${esc(t('Signed repositories for apt (Debian, Ubuntu, Mint), dnf (Fedora, openSUSE) and pacman (Arch, CachyOS, Manjaro): include once, then the N8 Client and the image builders update together with the system.'))}</p>
            <p>${d.repo.packages.map(x => `<code translate="no">${esc(x)}</code>`).join(' · ')} · <a href="${esc(d.repo.url)}/" target="_blank" rel="noopener">${esc(d.repo.url.replace(/^https:\/\//, ''))}</a></p>
            ${d.repo.fingerprint ? `<p class="sw-fpr">🔑 <code translate="no">${esc(d.repo.fingerprint.replace(/(.{4})/g, '$1 ').trim())}</code></p>` : ''}
            <p class="dim">${esc(t('How to include it is in every guide under DEB, RPM and Arch.'))}</p></section>`;
    }
    function productView(d, p) {
        const fam = guessFam(p);
        const facts = [p.version && `<span>🏷️ ${esc(t('Version'))} <b translate="no">${esc(p.version)}</b></span>`,
            p.released && `<span>📅 ${esc(new Date(p.released).toLocaleDateString(N8Kit.locale(), { day: '2-digit', month: 'long', year: 'numeric' }))}</span>`,
            `<a href="${esc(p.docs)}" target="_blank" rel="noopener">📘 ${esc(t('Manual'))}</a>`,
            `<a href="${esc(p.downloads_url)}">⬇️ ${esc(t('Download center'))}</a>`,
            `<a href="${esc(p.github)}" target="_blank" rel="noopener">🐙 GitHub</a>`].filter(Boolean).join('');
        return `<header class="sw-hero"><div class="sw-hero-tx"><h3><img src="${esc(p.logo)}" alt=""> <span translate="no">${esc(p.title)}</span></h3>
                <div class="md">${md(p.intro)}</div><div class="sw-facts">${facts}</div>
                ${p.imagebuilder ? `<a class="btn small sw-jump" href="#imagebuilder">💿 ${esc(t('Straight to the image builder'))}</a>` : ''}</div>
                <figure class="sw-hero-img"><img src="${esc(p.hero)}" alt="${esc(p.title)}"></figure></header>
            <h3 class="sw-sub">🧭 ${esc(t('Which system do you use?'))}</h3>${famTabs(d, p, fam)}
            <div id="sw-guide-wrap">${guide(d, p, fam)}</div>${devices(p)}${builder(p)}${server(p)}`;
    }
    function render(el, d, pid, newsUrl) {
        S.data = d;
        const p = d.products.find(x => x.id === pid);
        el.innerHTML = `<article class="card news-full sw"><a class="btn small back" href="${esc(pid ? '/software' : newsUrl || '/portal')}">← ${esc(t(pid ? 'All N8 software' : 'All news'))}</a>
            <h2>📦 N8-Software</h2>
            <p class="sw-intro">${esc(t('Install the programs of Die N8schicht step by step – for your Linux distribution, Windows, macOS or the phone. Every button leads straight to the right package.'))}</p>
            ${tiles(d, pid)}${p ? productView(d, p) : overview(d)}</article>`;
        if (p) document.title = `${p.title} – N8-Software`;
        if (p && location.hash && document.getElementById(location.hash.slice(1))) setTimeout(() => document.getElementById(location.hash.slice(1)).scrollIntoView(), 50);
    }
    // Reiter wechseln, Befehle kopieren
    document.addEventListener('click', e => {
        const f = e.target.closest('.sw-fam');
        if (f && S.data) {
            const pid = (location.pathname.match(/^\/software\/([a-z0-9]+)/) || [])[1], p = S.data.products.find(x => x.id === pid);
            if (!p) return;
            S.fam = f.dataset.fam; try { localStorage.setItem('n8.sw.fam', S.fam); } catch (x) { }
            history.replaceState(null, '', '#' + S.fam);
            document.querySelectorAll('.sw-fam').forEach(b => { const on = b === f; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
            document.getElementById('sw-guide-wrap').innerHTML = guide(S.data, p, S.fam);
            return;
        }
        const shot = e.target.closest('.sw-shot img, .sw-hero-img img');   // Bild groß ansehen (wie in den News)
        if (shot) {
            const box = document.createElement('div');
            box.className = 'md-lightbox';
            box.innerHTML = `<div><img src="${esc(shot.src)}" alt="${esc(shot.alt)}">${shot.alt ? `<div class="cap">${esc(shot.alt)}</div>` : ''}</div>`;
            const key = ev => { if (ev.key === 'Escape') close(); };
            const close = () => { box.remove(); document.removeEventListener('keydown', key); };
            box.addEventListener('click', close); document.addEventListener('keydown', key);
            document.body.appendChild(box);
            return;
        }
        const c = e.target.closest('.sw-copy');
        if (c) {
            const done = () => { c.textContent = '✓ ' + t('Copied'); setTimeout(() => { c.textContent = '⧉ ' + t('Copy'); }, 1500); };
            try { navigator.clipboard.writeText(c.dataset.copy).then(done, () => { }); } catch (x) { }
        }
    });
    return { render, guessFam };
})();

N8Kit.i18n.add({ base: 'en', de: {
    'N8-Software': 'N8-Software', 'All N8 software': 'Alle N8-Software', 'Copy': 'Kopieren', 'Copied': 'Kopiert',
    'Release page': 'Release-Seite', 'the file comes with the next release': 'die Datei kommt mit der nächsten Version', 'download center': 'Download-Center',
    'Without installing': 'Ohne Installation', 'Other systems': 'Weitere Systeme', 'Key fingerprint': 'Fingerabdruck des Schlüssels',
    'Remove again': 'Wieder entfernen', 'In the source as well:': 'Ebenfalls in der Quelle:', 'Package source': 'Paketquelle',
    'install once, updates come with the system': 'einmal einbinden, Updates kommen mit dem System', 'Single package': 'Einzelnes Paket',
    'download and install by hand': 'laden und von Hand installieren', 'Or: install the package by hand': 'Oder: Paket von Hand installieren',
    'Devices and firmware': 'Geräte und Firmware', 'Device': 'Gerät', 'First installation (0x0)': 'Erstinstallation (0x0)',
    'Update without data loss (0x10000)': 'Update ohne Datenverlust (0x10000)', 'Download mode': 'Download-Modus',
    'Guide and image builder': 'Anleitung und Image-Builder', 'Open the guide': 'Anleitung öffnen', 'N8 package source for Linux': 'N8-Paketquelle für Linux',
    'Signed repositories for apt (Debian, Ubuntu, Mint), dnf (Fedora, openSUSE) and pacman (Arch, CachyOS, Manjaro): include once, then the N8 Client and the image builders update together with the system.':
        'Signierte Repositories für apt (Debian, Ubuntu, Mint), dnf (Fedora, openSUSE) und pacman (Arch, CachyOS, Manjaro): einmal einbinden, dann kommen N8 Client und Image-Builder mit den System-Updates.',
    'How to include it is in every guide under DEB, RPM and Arch.': 'Wie man sie einbindet, steht in jeder Anleitung unter DEB, RPM und Arch.',
    'Linux and Windows also for ARM64 (Raspberry Pi 4/5, ARM notebooks)': 'Linux und Windows auch für ARM64 (Raspberry Pi 4/5, ARM-Notebooks)',
    'Version': 'Version', 'Manual': 'Handbuch', 'Download center': 'Download-Center', 'Straight to the image builder': 'Direkt zum Image-Builder',
    'Which system do you use?': 'Welches System nutzt du?', 'All news': 'Alle News',
    'Install the programs of Die N8schicht step by step – for your Linux distribution, Windows, macOS or the phone. Every button leads straight to the right package.':
        'Die Programme der N8schicht Schritt für Schritt installieren – für deine Linux-Distribution, Windows, macOS oder das Handy. Jeder Knopf führt direkt zum passenden Paket.',
} });
