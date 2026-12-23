#!/usr/bin/env python3
"""
Erzeugt die Bitfocus-Companion-Konfiguration (Stream Deck XL, 8x4) für die Fussball-Grafiken.

    python3 companion_konfig.py [--url http://127.0.0.1:3000] [--aus Fussball-BL_generiert.companionconfig]

Format: Export-Version 12 (Companion 5.1.3). Ein Trigger holt /api/state als JSON in die Variable bl_state,
Beschriftungen und Farben der Tasten werden per Ausdruck daraus gelesen. Aufbau der Seiten: siehe LIESMICH.md.
"""
import argparse
import json
import secrets

NAME = "Fussball-BL"  # Name der Verbindung und der Trigger in Companion
KUERZEL = "BL"  # steht vor den Seitennamen
VARIABLE = "bl_state"
VERBINDUNG = "fussballBlGrafikenHttp1"
WEISS = 0xFFFFFF
F = {
    "heim": 0x1E4FA8, "gast": 0x6A2FA0, "befehl": 0x2B3037, "anzeige": 0x101215, "gruen": 0x1F6B3A,
    "weg": 0x4A4A4A, "nav": 0x3A3F47, "navaktiv": 0x8A5A12, "gelb": 0xB89600, "alarm": 0x6B2430,
    "onair": 0xD0213C, "verdeckt": 0xD96B00, "gewaehlt": 0x1FA0C8, "leer": 0x000000,
}
SPIEL, HEIM, HEIM2, GAST, GAST2, BINDEN, GRAFIK = range(1, 8)
TEAM_SEITEN = {"H": (HEIM, HEIM2), "A": (GAST, GAST2)}
NICHTS = "/api/select/label"  # harmloser Aufruf für Tasten ohne Inhalt


def nid():
    return secrets.token_urlsafe(16)[:21]


def wert(v, ausdruck=False):
    return {"isExpression": ausdruck, "value": v}


def j(pfad):
    """Ausdruck: Wert aus dem Serverzustand, z. B. j("score.H")"""
    return f"jsonpath($(custom:{VARIABLE}), '$.{pfad}')"


# ---------------------------------------------------------------- Aktionen
def get(pfad, ausdruck=False, variable="", als_text=True):
    return {"id": nid(), "definitionId": "get", "connectionId": VERBINDUNG, "type": "action", "upgradeIndex": 3,
            "options": {"url": wert(pfad, ausdruck), "header": wert(""), "jsonResultDataVariable": wert(variable),
                        "result_stringify": wert(als_text), "statusCodeVariable": wert("")}}


def seite(nr):
    return {"id": nid(), "definitionId": "set_page", "connectionId": "internal", "type": "action", "children": {},
            "options": {"surfaceId": wert("self"), "page": wert(nr)}}


def warte(ms):
    return {"id": nid(), "definitionId": "wait", "connectionId": "internal", "type": "action", "children": {},
            "options": {"time": wert(str(ms), True)}}


# ---------------------------------------------------------------- Tasten
def farbe_wenn(ausdruck, farbe):
    return {"id": nid(), "definitionId": "check_expression", "connectionId": "internal", "type": "feedback",
            "isInverted": wert(False), "options": {"expression": wert(ausdruck, True)}, "children": {},
            "styleOverrides": [{"overrideId": nid(), "elementId": "box0", "elementProperty": "color",
                                "override": wert(F[farbe])}]}


def ebene(id_, name, typ, **felder):
    basis = {"enabled": True, "opacity": 100, "x": 0, "y": 0, "width": 100, "height": 100, "rotation": 0}
    return {"id": id_, "name": name, "usage": "auto", "type": typ, **{k: wert(v) for k, v in basis.items()}, **felder}


def taste(text, aktionen=(), farbe="befehl", rueckmeldung=(), ausdruck=False, halten=0, groesse=28):
    """halten: Millisekunden, die man die Taste drücken muss (0 = sofort)"""
    sets = {"down": [], "up": [], str(halten): list(aktionen)} if halten else {"down": list(aktionen), "up": []}
    return {
        "type": "button-layered",
        "style": {"layers": [
            {"id": "canvas", "name": "Canvas", "usage": "auto", "type": "canvas",
             "decoration": wert("border"), "showStatusIcons": wert("default")},
            ebene("box0", "Background", "box", pinnedProperties=["color"], color=wert(F[farbe]), cornerRadius=wert(0),
                  borderWidth=wert(0), borderColor=wert(0), borderPosition=wert("inside")),
            ebene("text0", "Text", "text",
                  pinnedProperties=["text", "fontsize", "fontsizeAllowShrink", "color", "halign", "valign"],
                  text=wert(text, ausdruck), color=wert(WEISS), halign=wert("center"), valign=wert("center"),
                  fontsize=wert(groesse), fontsizeAllowShrink=wert(True), font=wert("companion-sans"),
                  weight=wert("normal"), styles=wert([]), outlineColor=wert(4278190080)),
        ]},
        "options": {"stepProgression": "auto", "stepExpression": "", "rotaryActions": False,
                    "canModifyStyleInApis": True, "notes": ""},
        "feedbacks": list(rueckmeldung),
        "steps": {"0": {"action_sets": sets, "options": {"runWhileHeld": [halten] if halten else []}}},
        "localVariables": [],
    }


def api(text, pfad, farbe="befehl", an=None, **kw):
    """Taste mit einem API-Aufruf; an = Ausdruck, bei dem die Taste rot (auf Sendung) wird"""
    return taste(text, [get("/api/" + pfad)], farbe, [farbe_wenn(an, "onair")] if an else [], **kw)


def verbinde(*teile):
    """Ausdruck: Texte verbinden (in Companion rechnet + nur mit Zahlen)"""
    return f"concat({', '.join(teile)})"


def zeigt(pfad):
    return f"bool({j('show.' + pfad)})"


def rot_orange(an, sichtbar):
    return [farbe_wenn(f"{an} && {sichtbar}", "onair"), farbe_wenn(f"{an} && !({sichtbar})", "verdeckt")]


def streifen(text, pfad, feld):
    """Streifen unter dem Spielstand: rot = im Bild, orange = an, aber unsichtbar, weil der Scorebug aus ist"""
    return taste(text, [get("/api/" + pfad)], "befehl", rot_orange(zeigt(feld), zeigt("scorebug")))


def kurz(t):
    return f"({j('data.match.home_short')} || 'HEIM')" if t == "H" else f"({j('data.match.away_short')} || 'GAST')"


def t_ausdruck(text):
    """Template-Ausdruck: Text mit ${...}"""
    return "`" + text + "`"


def team_taste(t, text, pfad, an=None, **kw):
    """Taste in Teamfarbe, {K} im Text wird zum Teamkürzel"""
    return api(t_ausdruck(text.replace("{K}", "${" + kurz(t) + "}")), pfad, "heim" if t == "H" else "gast", an,
               ausdruck=True, **kw)


def nav(aktiv):
    def team(t):
        """Kommt man von einer anderen Seite, ist der erste Spieler gewählt; innerhalb des Teams bleibt die Wahl stehen"""
        erste, zweite = TEAM_SEITEN[t]
        if aktiv == erste:
            return taste("SPIELER\\n17–32 ▶", [seite(zweite)], "navaktiv")
        if aktiv == zweite:
            return taste("◀ SPIELER\\n1–16", [seite(erste)], "navaktiv")
        return team_seite(t, erste)

    def team_seite(t, nr):
        return taste(t_ausdruck("${" + kurz(t) + "}\\nSPIELER"), [get(f"/api/select/team/{t}"), seite(nr)],
                     "heim" if t == "H" else "gast", ausdruck=True)

    def normal(text, nr):
        return taste(f"● {text}", [], "navaktiv") if nr == aktiv else taste(text, [seite(nr)], "nav")

    # Karte und Wechsel gehen nicht von selbst weg, deshalb liegen ihre Aus-Tasten auf jeder Seite
    return [normal("SPIEL", SPIEL), team("H"), team("A"), normal("BINDEN", BINDEN), normal("GRAFIK", GRAFIK),
            api("KARTE\\nAUS", "card/yellow/off", "weg", zeigt("card")),
            api("WECHSEL\\nAUS", "sub/hide", "weg", zeigt("sub")),
            taste("ALLES AUS\\n(halten)", [get("/api/hide-all")], "alarm", halten=600)]


def baue_seite(nr, name, reihen):
    controls = {}
    for r, reihe in enumerate(reihen + [nav(nr)]):
        assert len(reihe) <= 8, (name, r)
        for s, t in enumerate(reihe):
            if t is not None:
                controls.setdefault(str(r), {})[str(s)] = t
    return {"id": nid(), "name": f"{KUERZEL} {name}", "controls": controls, "pageVariables": [],
            "gridSize": {"minColumn": 0, "maxColumn": 7, "minRow": 0, "maxRow": 3}}


# ---------------------------------------------------------------- Seiten
MS = f"({j('clock.ms')} || 0)"
# Minuten selbst rechnen: msToTimestamp beginnt nach 60 Minuten wieder bei 00
UHR = "${" + f"concat({MS} < 600000 ? '0' : '', floor({MS} / 60000), ':', msToTimestamp({MS}, 'ss'))" + "}"
GEWAEHLT = "${" + j("select.label") + " || '–'}"


def seite_spiel():
    def stand(t):
        return taste(t_ausdruck("${" + kurz(t) + "}\\n${" + j(f"score.{t}") + "}"), [], "heim" if t == "H" else "gast",
                     ausdruck=True, groesse=38)

    def korrektur(t, delta):
        return team_taste(t, "{K}\\nKORREKTUR\\n" + ("+1" if delta > 0 else "−1"), f"score/{t}/{delta}")

    # die Nachspielzeit hängt am Scorebug, und der weicht (Design: hide_scorebug_on_card) Karte und Wechsel
    weicht = f"({j('data.design.hide_scorebug_on_card')} || 'J') == 'J' && ({zeigt('card')} || {zeigt('sub')})"
    scorebug_da = f"{zeigt('scorebug')} && !({weicht})"
    nachspiel = f"bool({j('stoppage.visible')})"
    return baue_seite(SPIEL, "Spiel", [
        [stand("H"), korrektur("H", 1), korrektur("H", -1),
         taste(t_ausdruck(UHR + "\\n${" + verbinde(j("clock.half"), repr(". HZ")) + "}"), [], "anzeige",
               [farbe_wenn(f"bool({j('clock.running')})", "gruen")], ausdruck=True, groesse=34),
         taste(t_ausdruck("GEWÄHLT\\n" + GEWAEHLT), [], "anzeige", ausdruck=True),
         korrektur("A", -1), korrektur("A", 1), stand("A")],
        [api("UHR\\nSTART", "clock/start", "gruen"), api("UHR\\nPAUSE", "clock/pause", "alarm"),
         api("UHR\\n−1 s", "clock/adjust/-1"), api("UHR\\n+1 s", "clock/adjust/1"),
         api("UHR\\n−1 min", "clock/adjust/-60"), api("UHR\\n+1 min", "clock/adjust/60"),
         api("1. HZ\\nSETZEN\\n(halten)", "clock/half/1", "weg", halten=1000),
         api("2. HZ\\nSETZEN\\n(halten)", "clock/half/2", "weg", halten=1000)],
        [taste("SCORE-\\nBUG", [get("/api/show/scorebug/toggle")], "befehl", rot_orange(zeigt("scorebug"), scorebug_da)),
         api("NACHSPIEL\\n−1 min", "stoppage/adjust/-1"),
         taste(t_ausdruck("NACHSPIEL\\n+${" + j("stoppage.minutes") + "}\\nZEIGEN"), [get("/api/stoppage/toggle")], "befehl",
               rot_orange(nachspiel, scorebug_da), ausdruck=True),
         api("NACHSPIEL\\n+1 min", "stoppage/adjust/1"),
         team_taste("H", "{K} TOR\\nZURÜCK", "goal/H/undo"), team_taste("A", "{K} TOR\\nZURÜCK", "goal/A/undo"),
         api("WECHSEL\\nABBRUCH", "sub/cancel", "weg"), api("SLOMO-\\nTRENNER", "slomo")],
    ])


def seiten_spieler(t):
    """Zwei Seiten je Team (Spieler 1–16 und 17–32) mit denselben Aktionen in der dritten Reihe"""
    farbe, gegner = ("heim", "A") if t == "H" else ("gast", "H")
    label, raus = j("select.label"), j("pendingOut")
    eigen = f"{j('select.team')} == '{t}'"

    # Liste aller Spieler dieses Teams, i = Position in der Reihenfolge der Daten
    def feld(name, i):
        return f"jsonpath($(custom:{VARIABLE}), '$.data.players[?(@.team==\"{t}\")].{name}')[{i}]"

    def spieler(i):
        nr, last = feld("nr", i), feld("last", i)
        text = t_ausdruck("${" + last + " ? " + verbinde(nr + " || '–'", "'\\n'", last) + " : ''}")
        # über die Position statt über die Nummer: im Kader fehlen Nummern oft
        url = t_ausdruck("${" + f"{last} ? '/api/select/index/{t}/{i}' : '{NICHTS}'" + "}")
        return taste(text, [get(url, True)], "leer", [
            farbe_wenn(f"bool({last})", farbe),
            farbe_wenn(f"bool({last}) && {raus} == {verbinde(nr, repr(' '), last)}", "alarm"),
            farbe_wenn(f"{eigen} && {j('select.index')} == {i} && bool({last})", "gewaehlt")], ausdruck=True)

    def aktion(text, pfad, f="befehl", an=None):
        return api(t_ausdruck(text + "\\n" + GEWAEHLT), pfad, f, an, ausdruck=True)

    def wahl(text, bedingung, ja, nein, f, rueckmeldung):
        """Taste mit zwei möglichen Aufrufen, je nach Zustand"""
        url = t_ausdruck("${" + f"{bedingung} ? '{ja}' : '{nein}'" + "}")
        return taste(t_ausdruck(text), [get(url, True)], f, rueckmeldung, ausdruck=True)

    def aktionen():
        # REIN wirkt erst, wenn nach RAUS ein anderer Spieler gewählt ist
        bereit = f"bool({raus}) && {raus} != {label}"
        # steht die Vorstellung dieses Spielers schon, blendet die Taste aus, sonst zeigt sie den gewählten
        steht = (f"{zeigt('player')} && {j('show.player.team')} == {j('select.team')} && "
                 f"{j('show.player.nr')} == {j('select.player.nr')} && {j('show.player.last')} == {j('select.player.last')}")
        return [
            aktion("TOR", f"goal/{t}", "gruen"),
            # zählt für den Gegner; ohne Namen, weil der Server nur Schützen des Teams einträgt, das das Tor bekommt
            api(t_ausdruck("EIGENTOR\\n${" + kurz(gegner) + "} +1"), f"goal/{gegner}/own", "weg", ausdruck=True),
            aktion("GELB", "card/yellow", "gelb"), aktion("ROT", "card/red", "onair"),
            aktion("BINDE", "lowerthird/spieler", an=f"{j('show.lowerthird.key')} == "
                   + verbinde("'spieler'", j("select.team"), j("select.player.nr"))),
            wahl("VORSTEL-\\nLUNG\\n" + GEWAEHLT, steht, "/api/player/off", "/api/player/on", "befehl",
                 [farbe_wenn(zeigt("player"), "onair")]),
            api(t_ausdruck("WECHSEL\\nRAUS\\n${" + f"{raus} || {label} || '–'" + "}"), "sub/out", ausdruck=True),
            wahl("WECHSEL\\nREIN\\n${" + f"{bereit} ? {label} : '–'" + "}", bereit, "/api/sub/confirm", NICHTS, "weg",
                 [farbe_wenn(bereit, "gruen")]),
        ]

    name = "Heim" if t == "H" else "Gast"
    return [baue_seite(nr, f"{name} {ab + 1}-{ab + 16}",
                       [[spieler(i) for i in range(ab, ab + 8)], [spieler(i) for i in range(ab + 8, ab + 16)], aktionen()])
            for nr, ab in zip(TEAM_SEITEN[t], (0, 16))]


def listentaste(liste, i, pfad, an, text):
    """Taste für Eintrag i einer Datentabelle (leer und schwarz, wenn es ihn nicht gibt)"""
    id_ = j(f"data.{liste}[{i}].id")
    return taste(t_ausdruck("${" + f"{id_} ? {text} : ''" + "}"),
                 [get(t_ausdruck("${" + f"{id_} ? {verbinde(repr(f'/api/{pfad}/'), f'encodeURIComponent({id_})')} : '{NICHTS}'" + "}"), True)],
                 "leer", [farbe_wenn(f"bool({id_})", "befehl"), farbe_wenn(f"bool({id_}) && {an(id_)}", "onair")],
                 ausdruck=True)


def seite_binden():
    def binde(text, art):
        return api(text, f"lowerthird/{art}", an=f"{j('show.lowerthird.key')} == '{art}'")

    def preset(i):
        id_ = j(f"data.presets[{i}].id")
        return listentaste("presets", i, "lowerthird/preset", lambda x: f"{j('show.lowerthird.key')} == {verbinde(repr('preset'), x)}", id_)

    return baue_seite(BINDEN, "Bauchbinden", [
        [binde("KOMMEN-\\nTATOR", "komm"), binde("KOMM +\\nEXPERTE", "komm2"), binde("EXPERTE", "experte"),
         binde("REPORTER", "reporter"), api("SCHIEDS-\\nRICHTER", "show/referees/toggle", an=zeigt("referees")),
         None, None, api("BINDE\\nAUS", "lowerthird-off", "alarm")],
        [preset(i) for i in range(8)],
        [preset(i) for i in range(8, 16)],
    ])


def seite_grafik():
    def liste(i, name, titel):
        id_ = j(f"data.{name}[{i}].id")
        return listentaste(name, i, name, lambda x: f"{j(f'show.{name}.id')} == {x}", verbinde(f"'{titel}\\n'", id_))

    def aufstellung(t):
        # beide Aufstellungen liegen im Bild übereinander, deshalb nimmt jede die andere weg
        k, anderes = t.lower(), "a" if t == "H" else "h"
        return taste(t_ausdruck("AUF-\\nSTELLUNG\\n${" + kurz(t) + "}"),
                     [get(f"/api/show/lineup-{anderes}/off"), get(f"/api/show/lineup-{k}/toggle")],
                     "heim" if t == "H" else "gast", [farbe_wenn(zeigt(f"lineup{t}"), "onair")], ausdruck=True)

    neu = [get("/api/" + p) for p in ("hide-all", "sub/cancel", "score/reset", "clock/half/1")]
    return baue_seite(GRAFIK, "Grafik", [
        [aufstellung("H"), aufstellung("A"),
         api("STAND\\nHALBZEIT", "fulltime/half", an=f"{j('show.fulltime.kind')} == 'half'"),
         api("ENDSTAND", "fulltime/final", an=f"{j('show.fulltime.kind')} == 'final'"), None, None,
         api("DATEN\\nNEU LADEN", "reload", "weg"),
         # löscht Spielstand, Torschützen und Uhr, deshalb lange halten
         taste("NEUES\\nSPIEL\\n(2 s halten)", neu, "alarm", halten=2000)],
        [liste(i, "social", "SOCIAL") for i in range(8)],
        [liste(i, "results", "ERGEBNIS") for i in range(8)],
    ])


def trigger(name, ereignis, aktionen, nr):
    return {"type": "trigger", "options": {"name": name, "enabled": True, "sortOrder": nr}, "actions": aktionen,
            "condition": [], "events": [{"id": nid(), "enabled": True, **ereignis}], "localVariables": []}


def erzeugen(url):
    def zustand():
        return get("/api/state", variable=VARIABLE, als_text=False)

    seiten = [seite_spiel(), *seiten_spieler("H"), *seiten_spieler("A"), seite_binden(), seite_grafik()]
    return {
        "version": 12, "type": "full", "companionBuild": "5.1.3+10036-stable-93ea3fa61c",
        "pages": {str(i + 1): s for i, s in enumerate(seiten)},
        "triggers": {
            nid(): trigger(f"{NAME}: Zustand holen (jede Sekunde)", {"type": "interval", "options": {"seconds": 1}},
                           [zustand()], 0),
            nid(): trigger(f"{NAME}: Zustand holen (nach Tastendruck)", {"type": "button_press", "options": {}},
                           [warte(150), zustand()], 1),
        },
        "triggerCollections": [],
        "custom_variables": {VARIABLE: {"description": f"{NAME}: Zustand vom Grafik-Server (JSON)",
                                          "defaultValue": "", "persistCurrentValue": False, "sortOrder": 0}},
        "customVariablesCollections": [], "expressionVariables": {}, "expressionVariablesCollections": [],
        "instances": {VERBINDUNG: {
            "moduleInstanceType": "connection", "moduleId": "generic-http", "moduleVersionId": "3.2.0",
            "updatePolicy": "stable", "sortOrder": 0, "label": NAME, "isFirstInit": False,
            "config": {"prefix": url.rstrip("/"), "proxyAddress": "", "rejectUnauthorized": True,
                       "insecureHTTPParser": False, "authType": "none"},
            "secrets": {}, "lastUpgradeIndex": 3, "enabled": True}},
        "connectionCollections": [],
    }


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--url", default="http://127.0.0.1:3000", help="Adresse des Grafik-Servers aus Sicht von Companion")
    a.add_argument("--aus", default=f"{NAME}_generiert.companionconfig",
                   help="Achtung: einen eigenen Export aus Companion nicht überschreiben")
    args = a.parse_args()
    with open(args.aus, "w", encoding="utf-8") as f:
        json.dump(erzeugen(args.url), f, ensure_ascii=False, separators=(",", ":"))
    print(f"geschrieben: {args.aus}")
