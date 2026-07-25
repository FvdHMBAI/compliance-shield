"""Belgie / Belgique - PII-patronen / Patterns PII."""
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


def rijksregister_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) != 11:
        return False
    corps = int(z[:9])
    check = int(z[9:11])
    if 97 - (corps % 97) == check:
        return True
    corps_2000 = int("2" + z[:9])
    return 97 - (corps_2000 % 97) == check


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
    ("IBAN", re.compile(r"\bBE\d{2}[ ]?\d{4}[ ]?\d{4}[ ]?\d{4}\b"), iban_gueltig),
    ("RIJKSREGISTER", re.compile(r"\b\d{2}[. ]?\d{2}[. ]?\d{2}[- ]?\d{3}[. ]?\d{2}\b"), rijksregister_gueltig),
    ("ONDERNEMINGSNUMMER", re.compile(r"(?i)(?:ondernemingsnummer|BCE|KBO|BTW)\s*:?\s*(?:BE)?([01]\d{3}[. ]?\d{3}[. ]?\d{3})\b"), None),
    ("POSTCODE_BE", re.compile(r"(?i)(?:postcode|code\s+postal)\s*:?\s*([1-9]\d{3})\b"), None),
    ("TELEFON_BE", re.compile(r"(?<![\d.])0[1-9]\d(?:[ .-]?\d){5,6}\b"), telefon_plausibel),
    ("TELEFON_INTL", re.compile(r"\+32[ -]?\d{1,2}(?:[ .-]?\d){6,7}\b"), telefon_plausibel),
    ("KREDITKARTE", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("IDENTITEITSKAART", re.compile(r"(?i)(?:identiteitskaart|carte\s+d'?identit[eé]|eID)\s*:?\s*(\d{3}[ -]?\d{7}[ -]?\d{2})\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:meneer|mevrouw|mevr\.|dhr\.|heer|geachte\s+(?:heer|mevrouw|mevr\.|dhr\.)|"
    r"monsieur|madame|mme|mr?\.?|cher|ch[eè]re|beste|"
    r"dr\.|prof\.)\s+"
    r"(?:(?:de|van|van de|van der|van den|ten|ter|le|la|du|des)\s+|d')*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)*)")
ANREDE_AUSNAHMEN = {"meneer", "mevrouw", "heer", "dame", "monsieur", "madame", "klant", "client", "monde", "wereld"}

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:naam|nom|voornaam|pr[eé]nom|achternaam|nom\s+de\s+famille|"
    r"full_name|contactpersoon|contact|destinataire|ontvanger)"
    r"\s*[:=]\s*"
    r"(?:(?:de|van|van de|van der|van den)\s+)*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:[, -]+[A-ZÀ-Ÿ][a-zà-ÿ]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:geboren\s+op|geboortedatum|geb\.?\s*datum|n[eé]\(?e?\)?\s+le|date\s+de\s+naissance)"
    r"\s*:?\s*(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\b")

ANSCHRIFT_MUSTER = re.compile(
    r"(?i)\b(?:straat|laan|weg|plein|steenweg|rue|avenue|boulevard|place|chaussée)\s+"
    r"[A-ZÀ-Ÿa-zà-ÿ' -]{3,}\s*\d{0,4}"
    r"|\b[1-9]\d{3}\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}\b")

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:lid|klant|client|deelnemer|participant|pati[eë]nt|patient|gebruiker|utilisateur|profiel|profil|compte|account)"
    r"(?:snummer|s?[- ]?nr\.?|s?[- ]?n[o°]\.?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:chemotherapie|chimioth[eé]rapie|diagnose|diagnostic|ziekte|maladie|therapie|th[eé]rapie"
    r"|operatie|op[eé]ration|behandeling|traitement|arbeidsongeschikt|arr[eê]t\s+maladie"
    r"|zwanger|grossesse|allergie|medicijn|m[eé]dicament)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|github|gitlab)\b")

EIGENE_DOMAINS = []
