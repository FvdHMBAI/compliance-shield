"""Sverige - PII-moenstrer."""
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


def personnummer_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) == 12:
        z = z[2:]
    if len(z) != 10:
        return False
    summe = 0
    for i, d in enumerate(z[:9]):
        n = int(d) * (2 if i % 2 == 0 else 1)
        summe += n // 10 + n % 10
    return (10 - summe % 10) % 10 == int(z[9])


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
    ("IBAN", re.compile(r"\bSE\d{2}[ ]?(?:\d{4}[ ]?){5}\b"), iban_gueltig),
    ("PERSONAL_ID_NUMBER", re.compile(r"\b(?:\d{2})?\d{6}[- ]?\d{4}\b"), personnummer_gueltig),
    ("ORGANIZATION_NUMBER", re.compile(r"(?i)(?:org\.?\s*nr\.?|organisationsnummer)\s*:?\s*(\d{6}[- ]?\d{4})\b"), None),
    ("POSTAL_CODE", re.compile(r"(?i)(?:postnummer|postnr\.?)\s*:?\s*(\d{3}\s?\d{2})\b"), None),
    ("PHONE_SE", re.compile(r"(?<![\d.])0\d{1,3}[- ]?\d{2,3}(?:[ -]?\d{2}){1,3}\b"), telefon_plausibel),
    ("PHONE_INTL", re.compile(r"\+46[ -]?\d{1,3}[- ]?\d{2,3}(?:[ -]?\d{2}){1,3}\b"), telefon_plausibel),
    ("CREDIT_CARD", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("PASSPORT", re.compile(r"(?i)(?:pass(?:nummer)?|passport)\s*:?\s*(\d{8})\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:herr|fru|k[aä]ra|b[aä]ste|[aä]rade|"
    r"dr\.?|prof\.?)\s+"
    r"([A-ZÅÄÖÀÿ][a-zåäöà-ÿ]{2,}(?:-[A-ZÅÄÖÀÿ][a-zåäöà-ÿ]+)*)")
ANREDE_AUSNAHMEN = {
    "herr", "fru", "kund", "laesare", "vaen", "kollega",
    "kollegor", "vänner", "medlemmar", "deltagare", "alla",
    "gäster", "åhörare", "medarbetare",
}

KEINE_NAMEN = {
    "god", "morgon", "kära", "kara", "bästa", "baste", "ärade",
    "hej", "hallå", "tack", "mycket", "alla", "hela",
    "den", "det", "denna", "detta", "dessa",
    "min", "mitt", "mina", "din", "ditt", "dina",
    "sin", "sitt", "sina", "vår", "vårt", "våra",
    "inte", "också", "bara", "redan", "ganska", "mycket",
    "stor", "stora", "liten", "lilla", "små",
    "ny", "nya", "nytt", "gammal", "gamla", "gammalt",
    "första", "andra", "tredje", "sista", "nästa", "förra",
    "stockholm", "göteborg", "malmö", "uppsala", "linköping",
    "västerås", "örebro", "norrköping", "helsingborg", "jönköping",
    "januari", "februari", "mars", "april", "maj", "juni",
    "juli", "augusti", "september", "oktober", "november", "december",
    "måndag", "tisdag", "onsdag", "torsdag", "fredag", "lördag", "söndag",
    "projekt", "system", "kontor", "möte", "rapport", "plan",
    "grupp", "avdelning", "företag", "organisation",
    "vanliga", "vänliga", "hälsningar",
}

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:namn|f[oö]rnamn|efternamn|full_name|kontakt|mottagare|avs[aä]ndare"
    r"|kontoinnehavare|patient|boende|s[oö]kande)"
    r"\s*[:=]\s*"
    r"([A-ZÅÄÖÀÿ][a-zåäöà-ÿ]{2,}(?:[, -]+[A-ZÅÄÖÀÿ][a-zåäöà-ÿ]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:f[oö]dd|f[oö]delsedatum|f[oö]delsedag)\s*:?\s*(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZÅÄÖÀÿ][a-zåäöà-ÿ]{2,}(?:-[A-ZÅÄÖÀÿ][a-zåäöà-ÿ]+)?\s+"
    r"[A-ZÅÄÖÀÿ][a-zåäöà-ÿ]{2,}(?:-[A-ZÅÄÖÀÿ][a-zåäöà-ÿ]+)?\b")

ANSCHRIFT_MUSTER = re.compile(
    r"(?i)\b[A-ZÅÄÖÀÿ][a-zåäöà-ÿ]+(?:gatan|v[aä]gen|platsen|torget|gr[aä]nd|allén|stigen)\s*\d{0,4}[a-z]?\b"
    r"|\b\d{3}\s?\d{2}\s+[A-ZÅÄÖÀÿ][a-zåäöà-ÿ]{2,}\b")

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:medlem|kund|deltagare|patient|anv[aä]ndare|abonn[eé]|profil|konto)"
    r"(?:snummer|s?[- ]?nr\.?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:kemoterapi|diagnos|sjukdom|terapi|rehabilitering|operation"
    r"|behandling|sjukskriven|gravid|allergi|l[aä]kemedel|recept|l[aä]karintyg)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|github|gitlab)\b")

EIGENE_DOMAINS = []
