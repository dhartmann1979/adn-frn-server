/* ADN FRN Server – Start der Hauptseite (2.79: vorher zwei Inline-<script> in index.html, jetzt CSP ohne 'unsafe-inline') */
'use strict';
// N8 Kit: DE | EN next to Links and the login (the same switch in all N8schicht pages)
N8Kit.langSwitch(document.querySelector('header .chips'), { before: document.getElementById('userArea') });
N8Kit.ticker();   /* 📰 2.63: the newest headlines of the portal under the header */
