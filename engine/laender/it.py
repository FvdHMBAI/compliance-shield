"""Italia - Pattern PII."""
import re

_CF_UNGERADE = {
    "0": 1, "1": 0, "2": 5, "3": 7, "4": 9, "5": 13, "6": 15, "7": 17, "8": 19, "9": 21,
    "A": 1, "B": 0, "C": 5, "D": 7, "E": 9, "F": 13, "G": 15, "H": 17, "I": 19, "J": 21,
    "K": 2, "L": 4, "M": 18, "N": 20, "O": 11, "P": 3, "Q": 6, "R": 8, "S": 12, "T": 14,
    "U": 16, "V": 10, "W": 22, "X": 25, "Y": 24, "Z": 23,
}
_CF_GERADE = {}
for i in range(10):
    _CF_GERADE[str(i)] = i
for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
    _CF_GERADE[c] = i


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


def codice_fiscale_gueltig(kandidat):
    cf = kandidat.strip().upper()
    if len(cf) != 16:
        return False
    if not re.fullmatch(r"[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]", cf):
        return False
    summe = 0
    for i, c in enumerate(cf[:15]):
        if (i + 1) % 2 == 1:
            summe += _CF_UNGERADE.get(c, 0)
        else:
            summe += _CF_GERADE.get(c, 0)
    check = chr(ord("A") + (summe % 26))
    return check == cf[15]


def partita_iva_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) != 11:
        return False
    s = 0
    for i, d in enumerate(z[:10]):
        n = int(d)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        s += n
    return (10 - (s % 10)) % 10 == int(z[10])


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
    ("IBAN", re.compile(r"\bIT\d{2}[ ]?[A-Z][ ]?\d{5}[ ]?\d{5}[ ]?[A-Z0-9]{12}\b"), iban_gueltig),
    ("CODICE_FISCALE", re.compile(r"\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b"), codice_fiscale_gueltig),
    ("PARTITA_IVA", re.compile(r"(?i)(?:P\.?\s*IVA|partita\s+iva)\s*:?\s*(?:IT)?(\d{11})\b"), partita_iva_gueltig),
    ("CAP", re.compile(r"(?i)(?:CAP|C\.A\.P\.|codice\s+(?:di\s+)?avviamento\s+postale|codice\s+postale)\s*:?\s*(\d{5})\b"), None),
    ("TELEFON_IT", re.compile(r"(?<![\d.])0\d{1,3}(?:[ .-]?\d){5,8}\b"), telefon_plausibel),
    ("TELEFON_MOBILE", re.compile(r"(?<![\d.])3\d{2}(?:[ .-]?\d){6,7}\b"), telefon_plausibel),
    ("TELEFON_INTL", re.compile(r"\+39[ -]?(?:0\d{1,3}|3\d{2})(?:[ .-]?\d){5,8}\b"), telefon_plausibel),
    ("KREDITKARTE", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("PASSAPORTO", re.compile(r"(?i)(?:passaporto|passport)\s*:?\s*([A-Z]{2}\d{7})\b"), None),
    ("CARTA_IDENTITA", re.compile(r"(?i)(?:carta\s+(?:d[i']?\s*)?identit[aà]|CI)\s*:?\s*([A-Z]{2}\d{5}[A-Z]{2})\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:signore|signora|signorina|sig\.?|sig\.?ra|sig\.?na|"
    r"gentile|gentilissimo|gentilissima|egregio|egregia|spettabile|"
    r"dott\.?|prof\.?|ing\.?|avv\.?)\s+"
    r"(?:(?:di|del|della|dei|degli|delle|lo|la)\s+)*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)*)")
ANREDE_AUSNAHMEN = {"signore", "signora", "signorina", "cliente", "mondo", "lettore", "collega"}

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:nome|cognome|nome\s+completo|contatto|destinatario|mittente"
    r"|intestatario|paziente|residente|richiedente)"
    r"\s*[:=]\s*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:[, -]+[A-ZÀ-Ÿ][a-zà-ÿ]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:nato\s+il|nata\s+il|data\s+di\s+nascita|DDN)\s*:?\s*(\d{1,2}[./]\d{1,2}[./]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\b")

ANSCHRIFT_MUSTER = re.compile(
    r"(?i)\b(?:via|viale|v\.le|piazza|p\.zza|corso|c\.so|largo|vicolo|"
    r"strada|stradone|lungotevere|lungarno)\s+[A-ZÀ-Ÿa-zà-ÿ' -]{3,}\s*(?:,?\s*(?:n\.?\s*)?\d{1,4})?"
    r"|\b\d{5}\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}\b")

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:socio|cliente|partecipante|paziente|utente|abbonato|iscritto|profilo|conto)"
    r"(?:\s*n[.°]?|s?[- ]?n[.°]?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:chemioterapia|diagnosi|malattia|patologia|terapia|riabilitazione"
    r"|operazione|intervento|trattamento|inabilit[aà]|gravidanza|allergia"
    r"|farmaco|ricetta|certificato\s+medico)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|github|gitlab)\b")

EIGENE_DOMAINS = []
