"""Nederland - PII-patronen."""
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


def bsn_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) != 9 or z[0] == "0":
        return False
    gewichte = [9, 8, 7, 6, 5, 4, 3, 2, -1]
    summe = sum(int(d) * g for d, g in zip(z, gewichte))
    return summe % 11 == 0 and summe != 0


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


FORMATE = [
    ("IBAN", re.compile(r"\bNL\d{2}[ ]?[A-Z]{4}[ ]?\d{4}[ ]?\d{4}[ ]?\d{2}\b"), iban_gueltig),
    ("PERSONAL_ID_NUMBER", re.compile(r"\b\d{3}[\. ]?\d{3}[\. ]?\d{3}\b"), bsn_gueltig),
    ("COMMERCIAL_REGISTER", re.compile(r"(?i)(?:KvK|handelsregister)\s*(?:nr\.?|nummer)?\s*:?\s*(\d{8})\b"), None),
    ("POSTAL_CODE", re.compile(r"\b[1-9]\d{3}\s?[A-Z]{2}\b"), None),
    ("PHONE_NL", re.compile(r"(?<![\d.])0[1-9]\d(?:[ -]?\d){6,7}\b"), telefon_plausibel),
    ("PHONE_INTL", re.compile(r"\+31[ -]?\d{1,2}(?:[ -]?\d){7,8}\b"), telefon_plausibel),
    ("CREDIT_CARD", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("DRIVING_LICENSE", re.compile(r"(?i)(?:rijbewijs|driving\s+licen[cs]e)\s*(?:nr\.?)?\s*:?\s*(\d{10})\b"), None),
    ("PASSPORT", re.compile(r"(?i)(?:paspoort|passport)\s*(?:nr\.?)?\s*:?\s*([A-Z]{2}\d{6,7})\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:geachte\s+(?:heer|mevrouw|mevr\.|dhr\.)|meneer|mevrouw|mevr\.|dhr\.|heer|"
    r"beste|weledelgestrenge|dr\.|prof\.|mr\.|ir\.)\s+"
    r"(?:(?:de|van|van de|van der|van den|ten|ter)\s+)*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)*)")
ANREDE_AUSNAHMEN = {"meneer", "mevrouw", "heer", "dame", "klant", "lezer", "collega", "wereld"}

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:naam|voornaam|achternaam|full_name|contactpersoon|ontvanger|afzender"
    r"|rekeninghouder|kaarthouder|pati[eë]nt|bewoner|aanvrager)"
    r"\s*[:=]\s*"
    r"(?:(?:de|van|van de|van der|van den|ten|ter)\s+)*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:[, -]+[A-ZÀ-Ÿ][a-zà-ÿ]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:geboren\s+op|geboortedatum|geb\.?\s*datum)\s*:?\s*(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\b")

ANSCHRIFT_MUSTER = re.compile(
    r"\b[A-ZÀ-Ÿ][a-zà-ÿ]+(?:straat|laan|weg|plein|gracht|kade|singel|dijk|dreef|hof|pad)\s*\d{0,4}[a-z]?\b"
    r"|\b[1-9]\d{3}\s?[A-Z]{2}\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}\b", re.IGNORECASE)

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:lid|klant|deelnemer|pati[eë]nt|gebruiker|abonnee|profiel|account)"
    r"(?:snummer|s?[- ]?nr\.?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:chemotherapie|diagnose|ziekte|aandoening|therapie|revalidatie|operatie"
    r"|behandeling|arbeidsongeschikt|ziek(?:gemeld)?|zwanger|allergie"
    r"|medicijn|recept|medisch\s+attest|huisarts)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|github|gitlab)\b")

EIGENE_DOMAINS = []
