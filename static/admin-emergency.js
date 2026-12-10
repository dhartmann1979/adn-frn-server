/* adn-frn-server – Admin → Benutzer & Zugang → 🆘 Notzugang (2.69).
 * Ein Admin-Zugang für den Notfall: hier festgelegt, mit dem Portal-Feed (verschlüsselt und signiert mit dem Sync-Schlüssel)
 * an alle N8-Systeme mit Widget verteilt – nur der Hash, nie das Passwort. Zeigt je System, ob der aktuelle Stand angekommen ist,
 * und das Protokoll jeder Nutzung. Uses the helpers of app.js: api, $, esc, toast, confirmBox, fmtDate. */
'use strict';

const AEM = { d: null, busy: false };
const AEM_ICONS = { hblink4: '📡', crosslink: '🔀', hotspot: '📶', gateway: '🛰️', groupware: '✉️' };
const AEM_STATE = {
    current: ['ok', '✅ aktuell'], old: ['warn', '⏳ alter Stand'], unknown: ['', '– noch keine Rückmeldung'],
    refused: ['bad', '🚫 abgelehnt (am System ausgeschaltet)'], off: ['', '–'],
};
const AEM_LOG = { set: '🆘 Festgelegt', revoked: '🗑️ Widerrufen', login: '🔓 Anmeldung', locked: '⛔ Gesperrt' };

async function loadEmergencyAdmin() {
    AEM.d = await api('GET', '/api/admin/emergency');
    renderEmergencyAdmin();
}

function renderEmergencyAdmin() {
    const d = AEM.d, el = $('admin-emergency');
    if (!d || !el) return;
    const sys = d.systems || [];
    const okN = sys.filter(s => s.state === 'current').length;
    el.innerHTML = `<div class="aem">
      <div class="tile"><h3>🆘 Notzugang für alle N8-Systeme</h3>
        <div class="subt">Ein Admin-Zugang für den Notfall – wenn auf einem System die eigenen Konten kaputt, vergessen oder gesperrt sind.
          Das Portal verteilt ihn an alle N8-Systeme mit Widget (HBlink4-FreeRadioID, N8 Crosslink, N8 Hotspot, N8 Gateway) und über
          Master &amp; Backup an den Backup-Server. Übertragen wird <b>nur der Hash</b> des Passworts, verschlüsselt und signiert mit dem
          Sync-Schlüssel des jeweiligen Widgets. Jede Anmeldung damit landet im Protokoll und als 🔔 Sicherheits-Mail bei allen Admins.</div>
        <div class="kpis">
          <div class="kpi"><div class="k">Status</div><div class="v ${d.active ? 'warn' : ''}">${d.active ? '🆘 festgelegt' : 'keiner'}</div>
            <div class="dim" style="font-size:12px">${d.active ? `Konto <b>${esc(d.user)}</b>` : d.rev ? 'widerrufen' : 'noch nie festgelegt'}</div></div>
          <div class="kpi"><div class="k">Angekommen</div><div class="v ${sys.length && okN === sys.length ? 'ok' : 'warn'}">${okN} / ${sys.length}</div>
            <div class="dim" style="font-size:12px">Systeme mit aktuellem Stand</div></div>
          <div class="kpi"><div class="k">Zuletzt geändert</div><div class="v" style="font-size:16px">${d.set_at ? fmtDate(d.set_at) : '–'}</div>
            <div class="dim" style="font-size:12px">${d.by ? 'von ' + esc(d.by) : ''}</div></div>
        </div>
      </div>
      <form class="tile" data-submit="aemSave" data-args="[&quot;@this&quot;]" autocomplete="off"><h3>${d.active ? '✏️ Notzugang ändern' : '➕ Notzugang festlegen'}</h3>
        <div class="row"><label>Name</label><input name="username" value="${esc(d.user || 'n8-notzugang')}" pattern="[A-Za-z0-9._-]{3,32}" required autocomplete="off"></div>
        <div class="row"><label>Passwort</label><input name="password" type="password" minlength="${d.min_password}" required autocomplete="new-password"></div>
        <div class="row"><label>Wiederholen</label><input name="password2" type="password" minlength="${d.min_password}" required autocomplete="new-password"></div>
        <div class="row"><label>Dein Passwort</label><input name="confirm" type="password" placeholder="nur wenn gefragt (Anmeldung älter als 10 min)" autocomplete="current-password"></div>
        <div class="subt">Mindestens ${d.min_password} Zeichen, am besten eine lange Passphrase, sicher aufbewahrt (z. B. ausgedruckt im Tresor).
          Nimm einen eigenen Namen, den es auf keinem System als normales Konto gibt. Der Notzugang hat <b>keinen zweiten Faktor</b>
          (2FA bleibt freiwillig) und gilt auch dann, wenn 2FA für Admins Pflicht ist. 5 falsche Passwörter sperren ihn 15 Minuten.</div>
        <div class="actions"><button class="btn primary" ${AEM.busy ? 'disabled' : ''}>${d.active ? 'Ändern und verteilen' : 'Festlegen und verteilen'}</button>
          ${d.active ? `<button type="button" class="btn danger" data-click="aemRevoke" ${AEM.busy ? 'disabled' : ''}>🗑️ Widerrufen</button>` : ''}</div>
      </form>
      <div class="tile"><h3>🛰️ Systeme</h3>
        ${sys.length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>System</th><th>Stand</th><th class="hide-sm">Rückmeldung</th></tr></thead><tbody>
          ${sys.map(s => { const [c, t] = AEM_STATE[s.state] || ['', s.state]; return `<tr>
            <td>${AEM_ICONS[s.kind] || '🔗'} <b>${esc(s.title)}</b>${s.enabled ? '' : ' <span class="pill">aus</span>'}${s.error ? `<br><span class="dim bad">${esc(s.error)}</span>` : ''}</td>
            <td><span class="pill ${c}">${t}</span></td>
            <td class="hide-sm dim">${s.at ? fmtDate(s.at) : '–'}</td></tr>`; }).join('')}
          </tbody></table></div>
          <div class="actions"><button type="button" class="btn" data-click="aemDeliver" ${AEM.busy ? 'disabled' : ''}>🔄 Jetzt verteilen</button></div>`
        : '<div class="empty">Noch kein N8-System als Widget eingetragen (📰 Portal → 🧩 Widgets). Ohne Widget kein Sync-Schlüssel – und ohne Schlüssel bekommt ein System den Notzugang nicht.</div>'}
        <div class="subt">Ein System übernimmt nur einen neueren Stand – ein alter kann einen Widerruf nicht rückgängig machen. Ältere
          Versionen der Systeme kennen den Notzugang noch nicht und melden nichts zurück.</div>
      </div>
      <div class="tile"><h3>📜 Protokoll</h3>
        ${(d.log || []).length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Zeit</th><th>Ereignis</th><th class="hide-sm">Wer</th><th class="hide-sm">Adresse</th></tr></thead><tbody>
          ${d.log.map(e => `<tr><td>${fmtDate(e.ts)}</td><td>${AEM_LOG[e.kind] || esc(e.kind)}<br><span class="dim">${esc(e.text)}</span></td>
            <td class="hide-sm">${esc(e.who)}</td><td class="hide-sm dim">${esc(e.ip)}</td></tr>`).join('')}
        </tbody></table></div>` : '<div class="empty">Noch keine Ereignisse.</div>'}
      </div></div>`;
}

async function aemRun(fn, done) {
    AEM.busy = true; renderEmergencyAdmin();
    try { AEM.d = await fn(); if (done) toast(done); }
    catch (e) { toast(e.status === 428 ? 'Bitte trage zur Bestätigung dein eigenes Passwort ein.' : e.message, true); }
    AEM.busy = false; renderEmergencyAdmin();
}

async function aemSave(f) {
    const b = { username: f.username.value.trim(), password: f.password.value, password2: f.password2.value, confirm: f.confirm.value };
    if (b.password !== b.password2) { toast('Die beiden Passwörter sind nicht gleich.', true); return; }
    if (AEM.d.active && !await confirmBox({ title: 'Notzugang ändern?', body: 'Das alte Passwort gilt auf allen Systemen nicht mehr, sobald der neue Stand angekommen ist.' }, 'Ändern')) return;
    await aemRun(() => api('POST', '/api/admin/emergency', b), '🆘 Notzugang festgelegt und verteilt');
}

async function aemRevoke() {
    if (!await confirmBox({ title: 'Notzugang widerrufen?', body: `„${AEM.d.user}“ gilt danach auf keinem System mehr. Konten, die er angelegt hat, werden gelöscht.` }, 'Widerrufen')) return;
    const f = document.querySelector('#admin-emergency form');
    await aemRun(() => api('POST', '/api/admin/emergency/revoke', { confirm: f ? f.confirm.value : '' }), '🗑️ Notzugang widerrufen');
}

async function aemDeliver() { await aemRun(() => api('POST', '/api/admin/emergency/deliver', {}), 'Verteilt'); }
