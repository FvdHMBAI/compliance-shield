"""Oesterreich - PII-Muster (DACH-Erweiterung zu de.py)."""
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
    return len(nur_ziffern) >= 4 and len(set(nur_ziffern)) > 2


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


FORMATE = [
    ("IBAN", re.compile(r"\bAT\d{2}[ ]?\d{4}[ ]?\d{4}[ ]?\d{4}[ ]?\d{4}\b"), iban_gueltig),
    ("SOCIAL_SECURITY_NUMBER", re.compile(r"(?i)(?:Sozialversicherung|SV[ -]?Nr\.?|SVNR)\s*:?\s*(\d{4}\s?\d{6})\b"), None),
    ("VAT_ID", re.compile(r"\bATU\d{8}\b"), None),
    ("TAX_NUMBER", re.compile(r"(?i)(?:Steuernummer|St[ .-]?Nr\.?)\s*:?\s*(\d{2,3}-?\d{3,4})\b"), None),
    ("POSTAL_CODE", re.compile(r"(?i)(?:PLZ|Postleitzahl)\s*:?\s*([1-9]\d{3})\b"), None),
    ("PHONE_AT", re.compile(r"(?<![\d.])0\d{1,4}(?:[ /-]?\d){4,10}\b"), telefon_plausibel),
    ("PHONE_INTL", re.compile(r"\+43[ -]?\d{1,4}(?:[ /-]?\d){4,10}\b"), telefon_plausibel),
    ("CREDIT_CARD", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("PASSPORT", re.compile(r"(?i)(?:reisepass|passport)\s*:?\s*([A-Z]\d{7})\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:sehr geehrte[rs]?|liebe[rs]?|hallo|guten tag|"
    r"herr|frau|hr\.|fr\.|"
    r"dr\.|prof\.|mag\.|dipl[ .-]?ing\.?)\s+"
    r"(?:(?:herr|frau|hr\.|fr\.)\s+)?"
    r"(?:(?:dr|prof|mag)\.\s+)?"
    r"([A-ZÄÖÜ][a-zäöüß]{2,}(?:-[A-ZÄÖÜ][a-zäöüß]+)*)")
ANREDE_AUSNAHMEN = {
    "herr", "frau", "damen", "herren", "kunde", "kundin", "welt", "leser", "team",
    "kollegen", "kolleginnen", "freunde", "freundinnen", "mitglieder",
    "gaeste", "gäste", "teilnehmer", "teilnehmerinnen", "zuschauer",
    "leute", "alle", "zusammen", "miteinander",
    "grüße", "gruesse", "wuensche", "wünsche",
}

from laender.de import KEINE_NAMEN

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:name|vorname|nachname|full_name|kontakt|empf(?:ae|ä)nger|absender"
    r"|kontoinhaber|karteninhaber|patient|bewohner|antragsteller)"
    r"\s*[:=]\s*"
    r"([A-ZÄÖÜ][a-zäöüß]{2,}(?:[, -]+[A-ZÄÖÜ][a-zäöüß]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:geboren am|geb\.|geburtsdatum|geburtstag)\s*:?\s*(\d{1,2}[./]\d{1,2}[./]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZÄÖÜ][a-zäöüß]{2,}(?:-[A-ZÄÖÜ][a-zäöüß]+)?\s+[A-ZÄÖÜ][a-zäöüß]{2,}(?:-[A-ZÄÖÜ][a-zäöüß]+)?\b")

ANSCHRIFT_MUSTER = re.compile(
    r"\b[A-ZÄÖÜ][a-zäöüß]+(?:[Ss]tra(?:ß|ss)e|[Ss]tr\.|[Ww]eg|[Aa]llee|[Pp]latz|[Gg]asse"
    r"|[Rr]ing)\s*\d{0,4}[a-z]?\b"
    r"|\b[1-9]\d{3}\s+[A-ZÄÖÜ][a-zäöüß]{2,}\b")

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:mitglied|kunde|kundin|teilnehmer(?:in)?|patient(?:in)?|nutzer(?:in)?|profil|account)"
    r"(?:snummer|s?[- ]?nr\.?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:chemotherapie|diagnose|krankheit|erkrankung|therapie|reha|"
    r"operation|behandlung|arbeitsunfaehig|krankgeschrieben|schwanger|allergie|"
    r"medikament|attest|befund)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|github|gitlab)\b")

EIGENE_DOMAINS = []
