/* ADN FRN Server – Start des Portals (2.79: vorher Inline-<script> in portal.html, jetzt CSP ohne 'unsafe-inline') */
'use strict';
N8Kit.langSwitch(document.querySelector('header .chips'), { before: document.getElementById('userArea') });
