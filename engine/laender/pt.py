"""Portugal - Padroes PII."""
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


def nif_gueltig(kandidat):
    z = re.sub(r"\D", "", kandidat)
    if len(z) != 9 or z[0] not in "123456789":
        return False
    gewichte = [9, 8, 7, 6, 5, 4, 3, 2]
    summe = sum(int(d) * g for d, g in zip(z[:8], gewichte))
    rest = summe % 11
    check = 0 if rest < 2 else 11 - rest
    return check == int(z[8])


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
    ("IBAN", re.compile(r"\bPT50[ ]?\d{4}[ ]?\d{4}[ ]?\d{4}[ ]?\d{4}[ ]?\d{4}[ ]?\d{1}\b"), iban_gueltig),
    ("TAX_ID", re.compile(r"(?i)(?:NIF|contribuinte|n[uú]mero\s+fiscal)\s*:?\s*(\d{9})\b"), nif_gueltig),
    ("CITIZEN_CARD", re.compile(r"(?i)(?:cart[aã]o\s+(?:de\s+)?cidad[aã]o|CC|BI)\s*:?\s*(\d{8}\s?\d\s?[A-Z]{2}\d)\b"), None),
    ("SOCIAL_SECURITY_NUMBER", re.compile(r"(?i)(?:NISS|seguran[cç]a\s+social)\s*:?\s*(\d{11})\b"), None),
    ("POSTAL_CODE", re.compile(r"\b\d{4}[- ]\d{3}\b"), None),
    ("PHONE_PT", re.compile(r"(?<![\d.])(?:2\d|9[1-6])\d(?:[ -]?\d){6}\b"), telefon_plausibel),
    ("PHONE_INTL", re.compile(r"\+351[ -]?(?:2\d|9[1-6])\d(?:[ -]?\d){6}\b"), telefon_plausibel),
    ("CREDIT_CARD", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("PASSPORT", re.compile(r"(?i)(?:passaporte|passport)\s*:?\s*([A-Z]{1,2}\d{6})\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:senhor|senhora|sr\.?|sra\.?|exmo\.?|exma\.?|caro|cara|"
    r"dr\.?|prof\.?|eng\.?)\s+"
    r"(?:(?:de|do|da|dos|das)\s+)*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)*)")
ANREDE_AUSNAHMEN = {"senhor", "senhora", "cliente", "leitor", "mundo", "amigo", "amiga"}

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:nome|apelido|nome\s+completo|contacto|destinat[aá]rio|remetente"
    r"|titular|paciente|residente|requerente)"
    r"\s*[:=]\s*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:[, -]+[A-ZÀ-Ÿ][a-zà-ÿ]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:nascido\s+(?:a|em)|nascida\s+(?:a|em)|data\s+de\s+nascimento|DN)\s*:?\s*(\d{1,2}[./]\d{1,2}[./]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\b")

ANSCHRIFT_MUSTER = re.compile(
    r"(?i)\b(?:rua|avenida|av\.?|travessa|largo|pra[cç]a|alameda|estrada)\s+"
    r"[A-ZÀ-Ÿa-zà-ÿ' -]{3,}\s*(?:,?\s*(?:n[.º°]?\s*)?\d{1,4})?"
    r"|\b\d{4}[- ]\d{3}\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}\b")

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:s[oó]cio|cliente|participante|paciente|utilizador|assinante|perfil|conta)"
    r"(?:\s*n[.º°]?|s?[- ]?n[.º°]?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:quimioterapia|diagn[oó]stico|doen[cç]a|patologia|terapia|reabilita[cç][aã]o"
    r"|opera[cç][aã]o|tratamento|baixa\s+m[eé]dica|gravidez|alergia"
    r"|medicamento|receita|atestado\s+m[eé]dico)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|github|gitlab)\b")

EIGENE_DOMAINS = []
