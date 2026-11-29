<!-- n8logo -->
<p align="center"><img src="../../images/n8logos/frn-logo.png" alt="ADN-FRN-Server" width="340"></p>
<!-- /n8logo -->

# 📘 ADN FRN Server – Stap voor stap

<sub>Taal: [🇩🇪 Deutsch](../de/README.md) · [🇬🇧 English](../en/README.md) · [🇫🇷 Français](../fr/README.md) · [🇧🇪 Français (Belgique)](../fr-BE/README.md) · [🇭🇺 Magyar](../hu/README.md) · [🇸🇪 Svenska](../sv/README.md) · **🇳🇱 Nederlands** · [🇮🇹 Italiano](../it/README.md) · [🇪🇸 Español](../es/README.md)</sub>

De ADN FRN Server is een FreeRadioNetwork-server met dashboard, beheergedeelte, nieuwsportaal en mailserver. Deze handleiding leidt u door de eerste stappen.

> 💡 De gele cijfers in de afbeeldingen horen bij de cijfers in de tekst.

## Inhoud

1. [Installeren](#1-installeren)
2. [Aanmelden](#2-aanmelden)
3. [Taal kiezen](#3-taal-kiezen)
4. [De FRN-server instellen](#4-de-frn-server-instellen)
5. [Kamers aanmaken](#5-kamers-aanmaken)
6. [Eigen domein met HTTPS](#6-eigen-domein-met-https)
7. [Gebruikers toevoegen](#7-gebruikers-toevoegen)
8. [Bijwerken](#8-bijwerken)
9. [Back-up maken](#9-back-up-maken)
10. [Rollen en de N8-client herkennen](#10-rollen-en-de-n8-client-herkennen)

## 1. Installeren

Op een Debian- of Ubuntu-server als gebruiker met sudo-rechten:

```bash
git clone https://github.com/dhartmann1979/adn-frn-server
cd adn-frn-server
sudo ./scripts/install.sh
```

Het installatieprogramma richt Java, de FRN-server, het dashboard, de diensten en de rechten in en vraagt naar de superadmin. Daarna is het dashboard bereikbaar op `http://<server>:8080`.

## 2. Aanmelden

<p align="center"><img src="../img/nl/login.webp" alt="Aanmelden" width="70%"></p>

Klik rechtsboven op **🔐 Aanmelden**. Voer in het aanmeldvenster ① gebruikersnaam en wachtwoord in; 👁 toont het wachtwoord, „Aangemeld blijven” bespaart de volgende keer het aanmelden. Na vijf verkeerde pogingen wordt de naam 15 minuten geblokkeerd. Aangemeld verschijnen avatar en naam ▾ met account, beheergedeelte en afmelden.

## 3. Taal kiezen

<p align="center"><img src="../img/nl/lang.webp" alt="Taal kiezen" width="70%"></p>

Rechtsboven opent **🌐 NL ▾** ① het taalmenu ② met negen talen. De keuze geldt direct en voor alle N8-interfaces op deze server. Bij het eerste bezoek wordt de taal van de browser gebruikt.

## 4. De FRN-server instellen

<p align="center"><img src="../img/nl/frn.webp" alt="De FRN-server instellen" width="100%"></p>

In het beheergedeelte onder **📡 Bedrijf → ⚙️ Instellingen → 🛰️ FRN-server** ① staan adres, poort en tijdslimieten van de FRN-server ②. Onder **🌐 SystemManager** kiest u of de server bij de SystemManager is geregistreerd of zelfstandig draait. Herstart na het opslaan de FRN-server.

## 5. Kamers aanmaken

<p align="center"><img src="../img/nl/rooms.webp" alt="Kamers aanmaken" width="100%"></p>

Onder **🏠 Kamers** ① maakt u de kamers (nets) aan ②: naam, emoji, eigenaren, wie mag zenden en de papegaai-echotest. De volgorde op het dashboard stelt u in met ▲ ▼. De FRN-server neemt wijzigingen over na een herstart.

## 6. Eigen domein met HTTPS

<p align="center"><img src="../img/nl/domains.webp" alt="Eigen domein met HTTPS" width="100%"></p>

Onder **🌐 Netwerk, poorten en domeinen → 🔒 Domeinen en HTTPS** ① voert u een domein in dat via DNS naar de server wijst, plus een e-mailadres voor Let’s Encrypt ②. Het certificaat wordt automatisch opgehaald en vernieuwd. Poorten 80 en 443 moeten vanaf internet bereikbaar zijn.

## 7. Gebruikers toevoegen

<p align="center"><img src="../img/nl/users.webp" alt="Gebruikers toevoegen" width="100%"></p>

Onder **👥 Gebruikers en toegang → Gebruikers** ① voegt u meer accounts toe en geeft u ze een rol ②. Admins zien IP-adressen en wijzigen instellingen, gebruikers zien alleen het dashboard. Onder **Sessies** beëindigt u aanmeldingen, het **Logboek** toont elke wijziging.

## 8. Bijwerken

<p align="center"><img src="../img/nl/update.webp" alt="Bijwerken" width="100%"></p>

Onder **🖥️ Systeem → ⬆️ Update** ① ziet u de geïnstalleerde versie en of GitHub een nieuwere heeft ②. **⬆️ Update nu installeren** downloadt hem, controleert daarna de webinterface en zet bij een fout automatisch de vorige versie terug. Hiervoor is geen wachtwoord nodig.

## 9. Back-up maken

<p align="center"><img src="../img/nl/backup.webp" alt="Back-up maken" width="100%"></p>

Onder **🖥️ Systeem → 💾 Back-up** ① maakt u een versleutelde back-up van alle gegevens ② en zet u die indien nodig terug – ook op een nieuwe server. Bewaar het wachtwoord van de back-up goed: zonder kan hij niet worden geopend.

## 10. Rollen en de N8-client herkennen

<p align="center"><img src="../../images/station-n8.png" alt="Stationsvenster met rol en N8-client" width="70%"></p>

In de stationslijst van **🎙️ Live** staat de rol vóór de roepnaam: 👑 *Owner* (eigenaar van de server), 👑 *Room owner* (eigenaar van de ruimte) of 🛡️ *Admin*. Een klik op het station toont hem ook in de detailweergave. Stations met de **N8-client** (vanaf 1.22.0) hebben het N8-badge achter de roepnaam; de detailweergave noemt versie, systeem en bedrijfsmodus. De client meldt zich zelf bij het portaal – de FRN-aanmelding blijft ongewijzigd, je hoeft niets in te stellen. Kent de eigenaar adminrechten toe (bijv. in de N8-Client onder *Beheren*), dan verschijnt 🛡️ meteen – het station hoeft niet opnieuw aan te melden.

---

📖 Uitgebreide beschrijving (Duits): [docs/de/installation.md](../../../docs/de/installation.md)

<!-- n8family -->
---
<p align="center"><sub>Onderdeel van de <b>N8schicht</b>-familie</sub><br>
<a href="https://github.com/dhartmann1979/adn-frn-server"><img src="../../images/n8logos/frn-mini.svg" width="34" alt="ADN-FRN-Server" title="ADN-FRN-Server"></a> <a href="https://github.com/dhartmann1979/HBlink4-FreeRadioID"><img src="../../images/n8logos/hblink4-mini.svg" width="34" alt="HBlink4 DMR" title="HBlink4 DMR"></a> <a href="https://github.com/dhartmann1979/N8Crosslink"><img src="../../images/n8logos/crosslink-mini.svg" width="34" alt="N8 Crosslink" title="N8 Crosslink"></a> <a href="https://github.com/dhartmann1979/N8-HotSpot"><img src="../../images/n8logos/hotspot-mini.svg" width="34" alt="N8 Hotspot" title="N8 Hotspot"></a> <a href="https://github.com/dhartmann1979/N8-Client"><img src="../../images/n8logos/client-mini.svg" width="34" alt="N8 Client" title="N8 Client"></a>
</p>
<!-- /n8family -->
