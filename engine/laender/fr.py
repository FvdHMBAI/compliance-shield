"""France - Patterns PII specifiques."""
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


def nir_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) != 15:
        return False
    corps = int(z[:13])
    cle = int(z[13:15])
    return (97 - (corps % 97)) == cle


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
    ("IBAN", re.compile(r"\bFR\d{2}[ ]?(?:[A-Z0-9]{4}[ ]?){5}[A-Z0-9]{3}\b"), iban_gueltig),
    ("SOCIAL_SECURITY_NUMBER", re.compile(r"\b[12]\s?\d{2}\s?\d{2}\s?\d[0-9AB]\s?\d{3}\s?\d{3}\s?\d{2}\b"), nir_gueltig),
    ("HEALTH_INSURANCE_CARD", re.compile(r"(?i)(?:carte\s+vitale|securite\s+sociale|secu)\s*:?\s*(\d[\d ]{12,16}\d)"), None),
    ("BUSINESS_ESTABLISHMENT_NUMBER", re.compile(r"\b\d{3}[ ]?\d{3}[ ]?\d{3}[ ]?\d{5}\b"), None),
    ("BUSINESS_ENTITY_NUMBER", re.compile(r"(?i)(?:SIREN|RCS)\s*:?\s*(\d{3}[ ]?\d{3}[ ]?\d{3})\b"), None),
    ("POSTAL_CODE", re.compile(r"\b(?:[0-8]\d|9[0-5])\d{3}\b"), None),
    ("PHONE_FR", re.compile(r"(?<![\d.])0[1-9](?:[ .-]?\d{2}){4}\b"), telefon_plausibel),
    ("PHONE_INTL", re.compile(r"\+33[ -]?\d(?:[ .-]?\d{2}){4}\b"), telefon_plausibel),
    ("CREDIT_CARD", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("IDENTITY_CARD", re.compile(r"(?i)(?:carte\s+(?:nationale\s+)?d'?identit[eé]|CNI)\s*:?\s*([A-Z0-9]{9,12})\b"), None),
    ("PASSPORT", re.compile(r"(?i)(?:passeport|passport)\s*:?\s*(\d{2}[A-Z]{2}\d{5})\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:monsieur|madame|mademoiselle|mme|mlle|mr?\.?|cher|ch[eè]re|"
    r"docteur|dr\.?|professeur|prof\.?|ma[iî]tre|me\.?)\s+"
    r"(?:(?:le|la|de|du|des)\s+|d')*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)*)")
ANREDE_AUSNAHMEN = {"monsieur", "madame", "mademoiselle", "client", "cliente", "monde", "lecteur"}

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:nom|pr[eé]nom|nom\s+de\s+famille|contact|destinataire|exp[eé]diteur"
    r"|titulaire|patient|r[eé]sident|demandeur)"
    r"\s*[:=]\s*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:[, -]+[A-ZÀ-Ÿ][a-zà-ÿ]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:n[eé]\(?e?\)?\s+le|date\s+de\s+naissance|DDN)\s*:?\s*(\d{1,2}[./]\d{1,2}[./]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\b")

ANSCHRIFT_MUSTER = re.compile(
    r"\b\d{1,4}\s*(?:,?\s*)?(?:rue|avenue|boulevard|bld|bd|impasse|chemin|place|allée|passage|cours)\s+"
    r"[A-ZÀ-Ÿa-zà-ÿ' -]{3,}\b"
    r"|\b(?:[0-8]\d|9[0-5])\d{3}\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}\b", re.IGNORECASE)

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:adh[eé]rent|client|patient|usager|membre|abonn[eé]|utilisateur|profil|compte)"
    r"(?:\s*n[o°]\.?|s?[- ]?nr\.?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:chimioth[eé]rapie|diagnostic|maladie|th[eé]rapie|r[eé][eé]ducation|op[eé]ration"
    r"|traitement|arr[eê]t\s+(?:de\s+)?(?:travail|maladie)|grossesse|allergie"
    r"|m[eé]dicament|ordonnance|certificat\s+m[eé]dical)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|github|gitlab)\b")

EIGENE_DOMAINS = []
