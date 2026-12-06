// 🤖 Claude & MCP (2.40): Claude writes news in the authoring system – e.g. release articles with changelog and pictures.
// Admin → 📰 Portal → 🤖 Claude & MCP: switch, tokens with rights/expiry/IP list, how to connect, what Claude did.
(function () {
    'use strict';
    const T = s => (window.N8Kit && N8Kit.i18n ? N8Kit.i18n.t(s) : s);
    const h = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const dt = t => t ? new Date(t * 1000).toLocaleString(N8Kit.locale(), { dateStyle: 'short', timeStyle: 'short' }) : '–';
    const WARN = ['news.publish', 'news.delete'];
    const scopeBoxes = (d, on) => `<div class="mcp-scopes">${Object.entries(d.scopes).map(([k, v]) => `<label class="chk"><input type="checkbox" value="${k}" ${on.includes(k) ? 'checked' : ''}> <code translate="no">${h(k)}</code> <span class="dim">${h(T(v))}</span></label>`).join('')}</div>
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:8px"><button type="button" class="btn small" data-full="1" style="width:auto">🔓 ${h(T('Full author access'))}</button><span class="dim">${h(T('everything an author can do: write, publish, delete, gallery, downloads'))}</span></div>`;
    const wireFull = () => document.querySelectorAll('[data-full]').forEach(b => b.onclick = () => document.querySelectorAll('.mcp-scopes input').forEach(x => { x.checked = true; }));
    const copy = (text, what) => { navigator.clipboard && navigator.clipboard.writeText(text); toast('📋 ' + T(what || 'Copied')); };

    window.mcpDone = () => { closeModal(); window.loadMcpAdmin(); };      // 🛡️ 2.79: statt onclick=
    window.loadMcpAdmin = async function () {
        const el = $('admin-mcp');
        let d; try { d = await api('GET', '/api/admin/mcp'); } catch (e) { el.innerHTML = `<div class="tile notice-box">⚠️ ${h(e.message)}</div>`; return; }
        const live = d.tokens.filter(t => !t.revoked && !t.expired);
        el.innerHTML = `<div class="tiles tiles-even">
            <div class="tile"><h3>🤖 ${h(T('Claude & MCP'))}</h3>
                <div class="subt">${h(T('Claude writes news in the authoring system over the Model Context Protocol – e.g. a release article with changelog, logo and screenshots. As a draft first; an admin publishes it.'))}</div>
                <label class="switch-row"><label class="switch"><input type="checkbox" id="mcpOn" ${d.enabled ? 'checked' : ''} ${d.can_manage ? '' : 'disabled'}><span></span></label> ${h(T('MCP access on'))}</label>
                <div class="mcp-kv">
                    <span class="dim">${h(T('Address'))}</span><span><code translate="no">${h(d.url)}</code> <button class="btn small" id="mcpCopyUrl">📋</button></span>
                    <span class="dim">${h(T('Transport'))}</span><span>Streamable HTTP · JSON-RPC 2.0 · OAuth 2.1 (PKCE)</span>
                    <span class="dim">${h(T('Active tokens'))}</span><span>${live.length}</span></div>
                ${d.https ? '' : `<div class="notice-box warn">⚠️ ${h(T('MCP only works over HTTPS – set up HTTPS first (Network, ports & domains → Domains & HTTPS).'))}</div>`}
                <details class="mcp-safe"><summary>🛡️ ${h(T('How it is protected'))}</summary><ul>
                    <li>${h(T('Off until switched on; only the superadmin manages it.'))}</li>
                    <li>${h(T('Claude signs in with OAuth 2.1: the superadmin logs in on the portal and chooses rights and validity; only Claude’s own return addresses are accepted, PKCE is required, access tokens last one hour, refresh tokens are renewed on every use – a copied one ends the connection.'))}</li>
                    <li>${h(T('Own tokens for scripts: shown once, only a fingerprint is stored, rights, expiry and IP list per token, revoked at once.'))}</li>
                    <li>${h(T('A token acts as the admin who made it – and stops working when that admin loses the admin rights.'))}</li>
                    <li>${h(T('Drafts by default – publishing needs the extra right „news.publish“.'))}</li>
                    <li>${h(T('Only news, gallery and downloads – no users, settings, mail or system. HTML and pictures go through the same checks as in the editor.'))}</li>
                    <li>${h(T('HTTPS only, foreign web pages (Origin) refused, 64 calls per minute, 10 wrong tokens per IP block for 15 minutes, every change in the audit log.'))}</li></ul></details>
            </div>
            <div class="tile"><h3>🔌 ${h(T('Connect Claude'))}</h3>
                <div class="mcp-url"><code translate="no">${h(d.url)}</code> <button class="btn small" id="mcpCopyUrl2">📋 ${h(T('Copy'))}</button></div>
                <div class="mcp-how">
                    <b>claude.ai · Claude Desktop · ${h(T('Claude app'))}</b><div class="dim">${h(T('Settings → Connectors → Add custom connector: name „N8 Portal“, the address above – leave the advanced settings empty. Then „Connect“: the portal opens, log in as superadmin, choose the rights and allow.'))}</div>
                    <b>Claude Code</b><pre class="mcp-code" translate="no">claude mcp add --transport http n8-portal ${h(d.url)}</pre>
                    <div class="dim">${h(T('Then in Claude Code: /mcp → n8-portal → Authenticate – the browser opens the same page.'))}</div>
                    <b>${h(T('Scripts and tests: with a token'))}</b><pre class="mcp-code" translate="no">curl -s ${h(d.url)} -H "Authorization: Bearer &lt;token&gt;" \\
  -H "Content-Type: application/json" \\
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'</pre>
                    <div class="dim">${h(T('Then ask Claude e.g.: „Write a release article for N8 Crosslink 1.31.0 with the changelog from CHANGELOG.md and the screenshot.“'))}</div></div>
            </div></div>
        <div class="tile"><div class="tile-head"><h3>🔑 ${h(T('Tokens'))}</h3><span class="grow"></span>${d.can_manage ? `<button class="btn primary" id="mcpNew">＋ ${h(T('New token'))}</button>` : ''}</div>
            ${d.tokens.length ? `<div class="table-wrap"><table class="tbl mcp-tbl"><thead><tr><th>${h(T('Name'))}</th><th>${h(T('Rights'))}</th><th>${h(T('Created'))} · ${h(T('Valid until'))}</th><th>${h(T('Last use'))}</th><th>${h(T('Calls'))}</th><th></th></tr></thead><tbody>
            ${d.tokens.map(t => `<tr class="${t.revoked || t.expired ? 'dim' : ''}"><td><b translate="no">${h(t.name)}</b><br>${t.prefix === 'oauth' ? `<span class="badge">🔐 OAuth · ${h(t.created_by)}</span>` : `<code class="dim" translate="no">${h(t.prefix)}…</code>`}${t.allow_ips.length ? `<br><span class="dim" translate="no">🌐 ${h(t.allow_ips.join(', '))}</span>` : ''}</td>
                <td>${t.scopes.map(s => `<span class="badge ${WARN.includes(s) ? 'warn' : ''}" translate="no">${h(s)}</span>`).join(' ')}</td>
                <td>${dt(t.created_at)} · <span class="dim" translate="no">${h(t.created_by)}</span><br>→ ${t.expires_at ? dt(t.expires_at) : h(T('no end'))}</td>
                <td>${dt(t.last_used)}${t.last_ip ? `<br><span class="dim" translate="no">${h(t.last_ip)}</span>` : ''}</td><td>${t.uses}</td>
                <td class="nowrap">${t.revoked ? `<span class="badge err">${h(T('revoked'))}</span>${d.can_manage ? ` <button class="btn small" data-del="${t.id}">🗑</button>` : ''}` : t.expired ? `<span class="badge">${h(T('expired'))}</span>` : d.can_manage ? `<button class="btn small" data-sc="${t.id}" title="${h(T('Change rights'))}">✏️ ${h(T('Rights'))}</button> <button class="btn small danger" data-rev="${t.id}">${h(T('Revoke'))}</button>` : ''}</td></tr>`).join('')}
            </tbody></table></div>` : `<div class="dim">${h(T('No tokens yet.'))}</div>`}</div>
        <div class="tiles tiles-even">
            <div class="tile"><h3>🧰 ${h(T('What Claude can do'))}</h3><div class="mcp-tools">${d.tools.map(t => `<div><code translate="no">${h(t.name)}</code> <span class="badge ${WARN.includes(t.scope) ? 'warn' : ''}" translate="no">${h(t.scope)}</span><div class="dim">${h(t.title)}</div></div>`).join('')}</div></div>
            <div class="tile"><h3>📜 ${h(T('What Claude did'))}</h3>${d.log.length ? `<div class="mcp-log">${d.log.map(x => `<div><span class="dim">${dt(x.ts)}</span> <code translate="no">${h(x.action)}</code> <span translate="no">${h(x.detail)}</span><div class="dim" translate="no">${h(x.username)} · ${h(x.ip)}</div></div>`).join('')}</div>` : `<div class="dim">${h(T('Nothing yet.'))}</div>`}</div></div>`;
        $('mcpCopyUrl').onclick = $('mcpCopyUrl2').onclick = () => copy(d.url, 'Address copied');
        $('mcpOn').onchange = async e => { try { await api('POST', '/api/admin/mcp/settings', { enabled: e.target.checked }); toast(e.target.checked ? '🤖 ' + T('MCP access on') : T('MCP access off')); } catch (x) { toast(x.message, true); e.target.checked = !e.target.checked; } };
        if ($('mcpNew')) $('mcpNew').onclick = () => newToken(d);
        el.querySelectorAll('[data-rev]').forEach(b => b.onclick = async () => {
            if (!confirm(T('Revoke this token? Claude can no longer use it.'))) return;
            await api('POST', `/api/admin/mcp/tokens/${b.dataset.rev}/revoke`, {}); loadMcpAdmin();
        });
        el.querySelectorAll('[data-sc]').forEach(b => b.onclick = () => editScopes(d, d.tokens.find(t => t.id === +b.dataset.sc)));
        el.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => { await api('DELETE', `/api/admin/mcp/tokens/${b.dataset.del}`); loadMcpAdmin(); });
    };

    // 2.49: change the rights of a token or a Claude connection – works at once, Claude does not need to connect again
    function editScopes(d, t) {
        if (!t) return;
        modal(`<h3>✏️ ${h(T('Rights'))} – <span translate="no">${h(t.name)}</span></h3><form class="news-form" data-submit="">
            <div class="row">${scopeBoxes(d, t.scopes)}</div>
            <div class="help">${h(T('Applies at once – Claude does not have to connect again.'))}</div>
            <div class="actions"><button type="button" class="btn" data-click="closeModal">${h(T('Cancel'))}</button><button class="btn primary" id="msS">💾 ${h(T('Save'))}</button></div></form>`);
        wireFull();
        $('msS').onclick = async () => {
            try {
                await api('POST', `/api/admin/mcp/tokens/${t.id}/scopes`, { scopes: [...document.querySelectorAll('.mcp-scopes input:checked')].map(x => x.value) });
                closeModal(); toast('✅ ' + T('Rights saved')); loadMcpAdmin();
            } catch (e) { toast(e.message, true); }
        };
    }

    function newToken(d) {
        modal(`<h3>🔑 ${h(T('New token'))}</h3><form class="news-form" data-submit="">
            <div class="row"><label for="mtN">${h(T('Name'))}</label><input type="text" id="mtN" maxlength="60" placeholder="Claude Code – Releases"></div>
            <div class="row"><label>${h(T('Rights'))}</label>${scopeBoxes(d, d.default_scopes)}</div>
            <div class="row"><label for="mtD">${h(T('Valid'))}</label><select id="mtD"><option value="30">30 ${h(T('days'))}</option><option value="90" selected>90 ${h(T('days'))}</option><option value="365">1 ${h(T('year'))}</option><option value="0">${h(T('no end'))}</option></select></div>
            <div class="row"><label for="mtI">${h(T('Only from (optional)'))}</label><input type="text" id="mtI" placeholder="203.0.113.7, 192.168.0.0/16" translate="no">
                <div class="help">${h(T('IP addresses or networks. claude.ai and Claude Desktop connectors come from the Anthropic cloud – leave it empty for them.'))}</div></div>
            <div class="actions"><button type="button" class="btn" data-click="closeModal">${h(T('Cancel'))}</button><button class="btn primary" id="mtS">🔑 ${h(T('Create'))}</button></div></form>`);
        $('mtN').focus(); wireFull();
        $('mtS').onclick = async () => {
            try {
                const r = await api('POST', '/api/admin/mcp/tokens', { name: $('mtN').value, scopes: [...document.querySelectorAll('.mcp-scopes input:checked')].map(x => x.value),
                    days: +$('mtD').value, allow_ips: $('mtI').value });
                modal(`<h3>✅ ${h(T('Token created'))}</h3><div class="notice-box warn">⚠️ ${h(T('Copy it now – it is shown only this once. Keep it like a password.'))}</div>
                    <pre class="mcp-code mcp-token" translate="no">${h(r.token)}</pre>
                    <div class="actions" style="justify-content:flex-start"><button class="btn primary" id="mtC">📋 ${h(T('Copy token'))}</button><button class="btn" id="mtCC">📋 Claude Code</button><button class="btn" id="mtCH">📋 ${h(T('Header'))}</button></div>
                    <div class="actions"><span class="grow"></span><button class="btn" data-click="mcpDone">${h(T('Close'))}</button></div>`, true);
                $('mtC').onclick = () => copy(r.token, 'Token copied');
                $('mtCC').onclick = () => copy(`claude mcp add --transport http n8-portal ${d.url} --header "Authorization: Bearer ${r.token}"`, 'Command copied');
                $('mtCH').onclick = () => copy(`Bearer ${r.token}`, 'Copied');
            } catch (e) { toast(e.message, true); }
        };
    }
})();
