"""Espana - Patrones PII."""
import re

_DNI_LETRAS = "TRWAGMYFPDXBNJZSQVHLCKE"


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


def dni_gueltig(kandidat):
    kandidat = kandidat.strip().upper()
    m = re.fullmatch(r"(\d{8})([A-Z])", kandidat)
    if m:
        return _DNI_LETRAS[int(m.group(1)) % 23] == m.group(2)
    m = re.fullmatch(r"([XYZ])(\d{7})([A-Z])", kandidat)
    if m:
        prefix_map = {"X": "0", "Y": "1", "Z": "2"}
        nummer = int(prefix_map[m.group(1)] + m.group(2))
        return _DNI_LETRAS[nummer % 23] == m.group(3)
    return False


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
    ("IBAN", re.compile(r"\bES\d{2}[ ]?(?:\d{4}[ ]?){5}\b"), iban_gueltig),
    ("PERSONAL_ID_NUMBER", re.compile(r"\b\d{8}[A-Z]\b"), dni_gueltig),
    ("FOREIGNER_ID_NUMBER", re.compile(r"\b[XYZ]\d{7}[A-Z]\b"), dni_gueltig),
    ("CORPORATE_TAX_ID", re.compile(r"\b[A-HJNP-SUVW]\d{7}[A-J0-9]\b"), None),
    ("SOCIAL_SECURITY_NUMBER", re.compile(r"(?i)(?:n[uú]mero\s+(?:de\s+)?(?:seguridad\s+social|afiliaci[oó]n)|NSS)\s*:?\s*(\d{2}[ /]?\d{8}[ /]?\d{2})\b"), None),
    ("POSTAL_CODE", re.compile(r"(?i)(?:c[oó]digo\s+postal|C\.?\s*P\.?|cp)\s*:?\s*((?:0[1-9]|[1-4]\d|5[0-2])\d{3})\b"), None),
    ("PHONE_ES", re.compile(r"(?<![\d.])[6-9]\d{2}(?:[ .]?\d{2}){3}\b"), telefon_plausibel),
    ("PHONE_INTL", re.compile(r"\+34[ -]?[6-9]\d{2}(?:[ .]?\d{2}){3}\b"), telefon_plausibel),
    ("CREDIT_CARD", re.compile(r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2}|6(?:011|5\d{2}))(?:[ -]?\d){8,15}\b"), kreditkarte_gueltig),
    ("PASSPORT", re.compile(r"(?i)(?:pasaporte|passport)\s*:?\s*([A-Z]{2,3}\d{6,7})\b"), None),
]

ANREDE_MUSTER = re.compile(
    r"(?i)\b(?:se[nñ]or|se[nñ]ora|se[nñ]orita|sr\.?|sra\.?|srta\.?|don|do[nñ]a|"
    r"estimado|estimada|querido|querida|"
    r"dr\.?|prof\.?|licenciado|licenciada|ingeniero|ingeniera)\s+"
    r"(?:(?:de|del|la|los|las)\s+)*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)*)")
ANREDE_AUSNAHMEN = {"senor", "señor", "senora", "señora", "cliente", "mundo", "lector", "amigo", "amiga"}

FELD_MUSTER = re.compile(
    r"(?i)(?:^|[|,;])\s*(?:nombre|apellido|apellidos|nombre\s+completo|contacto|destinatario|remitente"
    r"|titular|paciente|residente|solicitante)"
    r"\s*[:=]\s*"
    r"([A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:[, -]+[A-ZÀ-Ÿ][a-zà-ÿ]+)*)", re.MULTILINE)

GEBURT_MUSTER = re.compile(
    r"(?i)\b(?:nacido\s+el|nacida\s+el|fecha\s+de\s+nacimiento|FDN)\s*:?\s*(\d{1,2}[./]\d{1,2}[./]\d{2,4})")

NAME_PAAR = re.compile(
    r"\b[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}(?:-[A-ZÀ-Ÿ][a-zà-ÿ]+)?\b")

ANSCHRIFT_MUSTER = re.compile(
    r"(?i)\b(?:calle|c/|avenida|avda\.?|av\.?|plaza|pza\.?|paseo|camino|carretera|"
    r"ronda|travesía|urbanizaci[oó]n)\s+[A-ZÀ-Ÿa-zà-ÿ' -]{3,}\s*(?:,?\s*(?:n[oº°.]?\s*)?\d{1,4})?"
    r"|\b(?:0[1-9]|[1-4]\d|5[0-2])\d{3}\s+[A-ZÀ-Ÿ][a-zà-ÿ]{2,}\b")

KENNUNG_PERSON = re.compile(
    r"(?i)\b(?:socio|cliente|participante|paciente|usuario|abonado|afiliado|cuenta)"
    r"(?:\s*n[oº°.]?|s?[- ]?n[oº°.]?)?\s*:?\s*#?(\d{3,})")

GESUNDHEIT = re.compile(
    r"(?i)\b(?:quimioterapia|diagn[oó]stico|enfermedad|dolencia|terapia|rehabilitaci[oó]n"
    r"|operaci[oó]n|tratamiento|baja\s+(?:m[eé]dica|laboral)|embarazo|alergia"
    r"|medicamento|receta|certificado\s+m[eé]dico)\w*\b")

TECHNIK = re.compile(
    r"(?i)\b(?:traefik|kong|nginx|docker|postgres|postgresql|gotrue|supabase|coolify|"
    r"kubernetes|redis|ollama|presidio|spacy|webpack|vite|github|gitlab)\b")

EIGENE_DOMAINS = []
