"""Polska - Wzorce PII."""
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


def pesel_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) != 11:
        return False
    gewichte = [1, 3, 7, 9, 1, 3, 7, 9, 1, 3]
    summe = sum(int(d) * g for d, g in zip(z[:10], gewichte))
    return (10 - summe % 10) % 10 == int(z[10])


def nip_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) != 10:
        return False
    gewichte = [6, 5, 7, 2, 3, 4, 5, 6, 7]
    summe = sum(int(d) * g for d, g in zip(z[:9], gewichte))
    return summe % 11 == int(z[9])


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
    ("IBAN", re.compile(r"\bPL\d{2}[ ]?(?:\d{4}[ ]?){6}\b"), iban_gueltig),
    ("PERSONAL_ID_NUMBER", re.compile(r"\b\d{11}\b"), pesel_gueltig),
    ("TAX_ID", re.compile(r"(?i)(?:NIP)\s*:?\s*(\d{3}[ -]?\d{3}[ -]?\d{2}[ -]?\d{2})\b"), nip_gueltig),
    ("BUSINESS_REGISTER_NUMBER", re.compile(r"(?i)(?:REGON)\s*:?\s*(\d{9}(?:\d{5})?)\b"), None),
    ("POSTAL_CODE", re.compile(r"\b\d{2}-\d{3}\b"), None),
    ("PHONE_PL", re.compile(r"(?i)(?<!PESEL: )(?<![\d.])(?:\(?\d{2}\)?\s?)?\d{3}(?:[ -]?\d{3}){2}\b"), telefon_plausibel),
    ("PHONE_INTL", re.compile(r"\+48[ -]?\d{3}(?:[ -]?\d{3}){2}\b"), telefon_plausibel),
    ("CREDIT_CARD", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("IDENTITY_CARD", re.compile(r"(?i)(?:dow[oó]d|dokument\s+to[zż]samo[sś]ci)\s*:?\s*([A-Z]{3}\d{6})\b"), None),
    ("PASSPORT", re.compile(r"(?i)(?:paszport|passport)\s*:?\s*([A-Z]{2}\d{7})\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:pan|pani|szanowny|szanowna|drogi|droga|"
    r"dr\.?|prof\.?|mgr\.?|in[zż]\.?)\s+"
    r"([A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż]{3,}(?:-[A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż]+)*)")
ANREDE_AUSNAHMEN = {"pan", "pani", "klient", "klientka", "kolega", "kolezanka"}

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:imi[eę]|nazwisko|full_name|kontakt|adresat|nadawca"
    r"|posiadacz|pacjent|mieszkaniec|wnioskodawca)"
    r"\s*[:=]\s*"
    r"([A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż]{3,}(?:[, -]+[A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:urodzony|urodzona|data\s+urodzenia|ur\.)\s*:?\s*(\d{1,2}[./]\d{1,2}[./]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZĄĆĘŁŃÓŚŹŻÀÿ][a-ząćęłńóśźżà-ÿ]{2,}(?:-[A-ZĄĆĘŁŃÓŚŹŻÀÿ][a-ząćęłńóśźżà-ÿ]+)?\s+"
    r"[A-ZĄĆĘŁŃÓŚŹŻÀÿ][a-ząćęłńóśźżà-ÿ]{2,}(?:-[A-ZĄĆĘŁŃÓŚŹŻÀÿ][a-ząćęłńóśźżà-ÿ]+)?\b")

ANSCHRIFT_MUSTER = re.compile(
    r"(?i)\b(?:ul(?:ica)?\.?|al(?:eja)?\.?|pl(?:ac)?\.?|os(?:iedle)?\.?)\s+"
    r"[A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż' -]{3,}\s*\d{0,4}"
    r"|\b\d{2}-\d{3}\s+[A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż]{3,}\b")

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:cz[lł]onek|klient|uczestnik|pacjent|u[zż]ytkownik|abonent|profil|konto)"
    r"(?:\s*nr\.?|s?[- ]?nr\.?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:chemioterapia|diagnoza|choroba|schorzenie|terapia|rehabilitacja"
    r"|operacja|leczenie|niezdolno[sś][cć]\s+do\s+pracy|ci[aą][zż]a|alergia"
    r"|lek|recepta|za[sś]wiadczenie\s+lekarskie)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|github|gitlab)\b")

EIGENE_DOMAINS = []
