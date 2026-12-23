# Companion-Konfiguration – Stream Deck XL

`Fussball-BL.companionconfig` ist für Companion ab 5.1.3 und ein Stream Deck XL (8x4).
Anpassen am besten direkt in Companion und danach wieder hierhin exportieren.

`companion_konfig.py` hat die erste Version erzeugt. Er schreibt nach `Fussball-BL_generiert.companionconfig`,
damit ein eigener Export nicht überschrieben wird.

**Stand:** Vorlage aus oGraf-Fussball. Sie braucht einen Server mit denselben Befehlen (`/api/...`), inklusive
`select/index/<Team>/<Position>`. Kommen hier andere Grafiken dazu oder fallen welche weg, die Seiten im Generator anpassen.

## Importieren

**Achtung:** Der Import ersetzt alle Seiten, Trigger, Variablen und Verbindungen in Companion, auch die eines anderen
Projekts (z. B. Handball). Vorher unter *Import / Export* den aktuellen Stand exportieren.

1. *Import / Export → Import*, Datei `Fussball-BL.companionconfig` wählen.
2. *Full Import*: Buttons, Triggers, Custom Variables und Connections importieren,
   Surfaces und Settings unverändert lassen.
3. Grafik-Server starten: `npm start` (Port 3000)

Nur eine einzelne Seite übernehmen (eigene Änderungen auf den anderen Seiten bleiben erhalten): beim Import statt
*Full Import* die Seite auswählen, als Ziel dieselbe Seitennummer nehmen und die Verbindung *Fussball-BL* zuordnen.

Anderer Rechner oder Port: *Connections → Fussball-BL → Base URL* ändern (nur dort).

## Seiten

Die unterste Reihe ist auf jeder Seite gleich: Seitenwechsel, KARTE AUS, WECHSEL AUS und ALLES AUS (0,6 s halten).

| Nr | Seite | Inhalt |
|---|---|---|
| 1 | Spiel | Spielstand mit Korrektur, Uhr, Halbzeit setzen (1 s halten), Scorebug, Nachspielzeit, Tor zurück, Wechsel abbrechen, Slomo-Trenner |
| 2 / 3 | Heim | Spieler 1–16 / 17–32; Tor, Eigentor, Gelb, Rot, Bauchbinde, Vorstellung, Wechsel |
| 4 / 5 | Gast | wie Heim |
| 6 | Bauchbinden | Kommentator, Experte, Reporter, Schiedsrichter, 16 Presets aus den Daten |
| 7 | Grafik | Aufstellungen, Stand Halbzeit, Endstand, Daten neu laden, NEUES SPIEL (2 s halten); aus den Daten: 8 Social, 8 Ergebnisse |

Farben: hellrot = auf Sendung, orange = an, aber unsichtbar (Scorebug aus oder von Karte/Wechsel verdrängt), blau = Heim,
violett = Gast, türkis = gewählter Spieler, dunkelrot = Spieler geht raus, braun = aktuelle Seite.

**Spieler 17–32:** Auf der Teamseite führt die braune Taste SPIELER 17–32 ▶ weiter und wieder zurück. Der gewählte Spieler
bleibt dabei gewählt. Kommt man von einer anderen Seite, ist immer der erste Spieler gewählt.

**Tor mit Schütze:** Teamseite → Spieler → TOR. KORREKTUR +1/−1 auf der Seite Spiel ändert nur die Zahl, TOR ZURÜCK
nimmt auch den letzten Schützen weg.

**Eigentor:** auf der Seite des Teams drücken, das es verursacht hat. Es zählt für den Gegner (steht auf der Taste) und
wird ohne Namen eingetragen. Zurücknehmen mit TOR ZURÜCK des Gegners.

**Karte:** Spieler → GELB oder ROT. Sie bleibt stehen, bis man KARTE AUS drückt.

**Wechsel:** Spieler → WECHSEL RAUS → Einwechsler → WECHSEL REIN. REIN ist erst grün, wenn ein anderer Spieler gewählt ist,
und wirkt nur innerhalb desselben Teams. Weitere Wechsel bei stehender Grafik werden angehängt, WECHSEL AUS blendet aus.

**Vorstellung:** Spieler → VORSTELLUNG. Ein anderer Spieler → VORSTELLUNG wechselt direkt, derselbe nochmal blendet aus.

**Neues Spiel:** blendet alles aus und setzt Spielstand, Torschützen, Nachspielzeit und Uhr zurück.

**Fehlende Nummern:** Spieler ohne Rückennummer erscheinen auf ihrer Taste mit „–“ und lassen sich wählen. In den Grafiken
steht aber „0“, die Nummern also vor dem Spiel in den Daten ergänzen.

Eine Verlängerung kennt der Server nicht, dafür gibt es deshalb keine Tasten.

## Technik

Ein Trigger holt jede Sekunde und nach jedem Tastendruck `/api/state` in die Variable `bl_state`.
Beispiel für eigene Tasten: `jsonpath($(custom:bl_state), '$.score.H')`.
Texte in Ausdrücken mit `concat(...)` verbinden, `+` rechnet nur mit Zahlen.
