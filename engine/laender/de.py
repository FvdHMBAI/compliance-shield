"""Deutschland / Oesterreich / Schweiz (DACH)."""
import re


def iban_gueltig(kandidat):
    s = re.sub(r"[^A-Z0-9]", "", kandidat.upper())
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", s):
        return False
    umgestellt = s[4:] + s[:4]
    try:
        zahl = int("".join(str(int(z, 36)) for z in umgestellt))
    except ValueError:
        return False
    return zahl % 97 == 1


def telefon_plausibel(kandidat):
    nur_ziffern = re.sub(r"\D", "", kandidat)
    if len(nur_ziffern) < 4:
        return False
    if len(set(nur_ziffern)) <= 2:
        return False
    return True


def kreditkarte_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) < 13 or len(z) > 19 or "*" in kandidat:
        return False
    summe = 0
    for i, d in enumerate(reversed(z)):
        n = int(d)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        summe += n
    return summe % 10 == 0


def steuer_id_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) != 11 or z[0] == "0":
        return False
    haeufigkeit = {d: z[:10].count(d) for d in set(z[:10])}
    mehrfach = [d for d, n in haeufigkeit.items() if n > 1]
    return len(mehrfach) == 1 and haeufigkeit[mehrfach[0]] in (2, 3)


FORMATE = [
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}[ ]?(?:[A-Z0-9]{4}[ ]?){2,7}[A-Z0-9]{1,4}\b"), iban_gueltig),
    ("TAX_ID", re.compile(r"\b\d{2}[ ]?\d{3}[ ]?\d{3}[ ]?\d{3}\b"), steuer_id_gueltig),
    ("TAX_NUMBER", re.compile(r"\b\d{2,3}/\d{3}/\d{4,5}\b"), None),
    ("SOCIAL_SECURITY_NUMBER", re.compile(r"\b\d{8}[A-Z]\d{3}\b"), None),
    ("HEALTH_INSURANCE_NUMBER", re.compile(r"\b[A-Z]\d{9}\b"), None),
    ("VEHICLE_REGISTRATION", re.compile(r"\b[A-ZÄÖÜ]{1,3}-[A-Z]{1,2} ?\d{1,4}\b"), None),
    ("PHONE_DE", re.compile(r"(?<![\d.])(?:\(0\d{2,5}\)|0\d{2,5})[ /-]?\d[\d \-/]{4,12}\b"), telefon_plausibel),
    ("PHONE_INTL", re.compile(r"\+\d{1,3}[ -]?\d{2,5}[ -]?[\d \-]{5,12}\b"), telefon_plausibel),
    ("IDENTITY_CARD", re.compile(r"(?i)(?:ausweis|personalausweis)\S*\s+([A-Z0-9]{9,10})\b"), None),
    ("CREDIT_CARD", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("PASSPORT", re.compile(r"(?i)(?:reisepass|passport)\S*\s+([A-Z0-9]{9,10})\b"), None),
    ("COMMERCIAL_REGISTER", re.compile(r"\b(?:HRA|HRB)\s*\d{3,6}\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:herr|frau|hr\.|fr\.|sehr geehrte[rs]?|liebe[rs]?|hallo|guten tag|"
    r"dr\.|prof\.|ansprechpartner(?:in)?|z\.?\s?hd\.?)\s+"
    r"(?:(?:herr|frau|hr\.|fr\.)\s+)?"
    r"(?:(?:dr|prof)\.\s+)?"
    r"([A-ZÄÖÜ][a-zäöüß]{2,}(?:-[A-ZÄÖÜ][a-zäöüß]+)*)")
ANREDE_AUSNAHMEN = {
    "herr", "frau", "damen", "herren", "kunde", "kundin", "welt", "leser", "team",
    "kollegen", "kolleginnen", "freunde", "freundinnen", "mitglieder",
    "gaeste", "gäste", "teilnehmer", "teilnehmerinnen", "zuschauer",
    "leute", "alle", "zusammen", "miteinander",
    "grüße", "gruesse", "wuensche", "wünsche", "doktor",
}

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:name|vorname|nachname|full_name|kontakt|empf(?:ae|ä)nger|absender"
    r"|kontoinhaber|karteninhaber|patient|bewohner|antragsteller)"
    r"\s*[:=]\s*"
    r"([A-ZÄÖÜ][a-zäöüß]{2,}(?:[, -]+[A-ZÄÖÜ][a-zäöüß]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:geboren am|geb\.|geburtsdatum|geburtstag)\s*:?\s*(\d{1,2}[./]\d{1,2}[./]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZÄÖÜ][a-zäöüß]{2,}(?:-[A-ZÄÖÜ][a-zäöüß]+)?\s+[A-ZÄÖÜ][a-zäöüß]{2,}(?:-[A-ZÄÖÜ][a-zäöüß]+)?\b")

KEINE_NAMEN = {
    "das", "der", "die", "den", "dem", "des", "ein", "eine", "einer", "eines", "einem", "einen",
    "ist", "sind", "war", "hat", "haben", "wird", "werden", "kann", "muss", "soll", "darf",
    "bei", "auf", "aus", "von", "mit", "nach", "vor", "bis", "seit", "über", "unter", "zwischen",
    "für", "gegen", "ohne", "durch", "wegen", "trotz", "während", "gemäß",
    "ich", "wir", "sie", "ihr", "uns", "ihm", "ihn", "mir",
    "nicht", "auch", "nur", "noch", "schon", "sehr", "hier", "dort", "heute", "morgen", "gestern",
    "alle", "viele", "diese", "dieser", "dieses", "diesem", "diesen",
    "jede", "jeder", "jedes", "jedem", "jeden",
    "mein", "meine", "meiner", "meinem", "meinen", "meines",
    "sein", "seine", "seiner", "seinem", "seinen", "seines",
    "ihre", "ihrer", "ihrem", "ihren", "ihres",
    "unser", "unsere", "unserem", "unseren", "unserer", "unseres",
    "euer", "eure", "eurem", "euren", "eurer", "eures",
    "aber", "oder", "und", "wenn", "weil", "dass", "obwohl", "damit", "als", "wie",
    "bitte", "danke", "vielen", "dank", "herzlich", "herzlichen", "herzliche",
    "hallo", "guten", "gute", "guter", "gutes", "gutem", "guten",
    "schoen", "schoene", "schoener", "schoenes",
    "schöne", "schöner", "schönes",
    "gruesse", "grüße", "gruss", "gruß",
    "neue", "neuer", "neues", "neuem", "neuen",
    "alten", "alter", "altes", "altem",
    "erste", "erster", "erstes", "zweite", "zweiter", "drittes",
    "grosse", "große", "grosser", "großer", "grosses", "großes",
    "kleine", "kleiner", "kleines",
    "weitere", "weiterer", "weiteres",
    "letzte", "letzter", "letztes",
    "naechste", "nächste", "nächster", "nächstes",
    "berlin", "hamburg", "münchen", "köln", "frankfurt", "stuttgart", "düsseldorf",
    "dortmund", "essen", "leipzig", "bremen", "dresden", "hannover", "nürnberg",
    "wien", "zürich", "bern", "basel", "genf", "graz", "linz", "salzburg",
    "januar", "februar", "märz", "april", "juni", "juli", "august",
    "september", "oktober", "november", "dezember",
    "montag", "dienstag", "mittwoch", "donnerstag", "freitag", "samstag", "sonntag",
    "projekt", "system", "server", "daten", "datenbank", "service", "version",
    "buero", "büro", "firma", "unternehmen", "abteilung", "standort", "filiale",
    "gruppe", "verein", "verband", "stiftung", "institut", "agentur",
    "angebot", "auftrag", "vertrag", "rechnung", "bestellung", "lieferung",
    "termin", "sitzung", "besprechung", "meeting", "workshop", "webinar",
    "bericht", "analyse", "konzept", "entwurf", "planung", "umsetzung",
    "ergebnis", "bewertung", "pruefung", "kontrolle", "freigabe",
    "liebe", "lieber", "lieben", "team", "kunde", "kundin",
    "kollege", "kollegin", "leiter", "leiterin", "chef", "chefin",
    "inhaber", "inhaberin", "geschaeftsfuehrer", "vorstand",
}

ANSCHRIFT_MUSTER = re.compile(
    r"\b[A-ZÄÖÜ][a-zäöüß]+(?:[Ss]tra(?:ß|ss)e|[Ss]tr\.|[Ww]eg|[Aa]llee|[Pp]latz|[Gg]asse"
    r"|[Rr]ing|[Dd]amm|[Uu]fer|[Tt]eich)\s*\d{0,4}[a-z]?\b"
    r"|\b\d{5}\s+[A-ZÄÖÜ][a-zäöüß]{2,}\b")

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:mitglied|kunde|kundin|teilnehmer(?:in)?|schueler(?:in)?|schüler(?:in)?|"
    r"patient(?:in)?|nutzer(?:in)?|profil|account)(?:snummer|s?[- ]?nr\.?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:chemotherapie|diagnose|krankheit|erkrankung|therapie|reha|bandscheiben|"
    r"operation|behandlung|arbeitsunfaehig|krankgeschrieben|schwanger|allergie|"
    r"medikament|attest|befund)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|bruno|github|gitlab)\b")

EIGENE_DOMAINS = []
