"""
GDPR Shield - Dreistufige PII-Klassifikation.

Die Engine ist sprachunabhaengig. Laenderspezifische Muster kommen aus
Plugins in engine/laender/. Each plugin provides:

  FORMATE          Liste von (name, regex, prueffunktion_oder_None)
  ANREDE_MUSTER    Regex fuer Anrede + Name (Kontext loest Mehrdeutigkeit)
  ANREDE_AUSNAHMEN Set von Woertern die trotz Anrede kein Name sind
  FELD_MUSTER      Regex fuer Feldbezeichner ("Name:", "Nom:" etc.)
  GEBURT_MUSTER    Regex fuer Geburtsdatum-Kontext
  NAME_PAAR        Regex fuer zwei aufeinanderfolgende Grossbuchstaben-Woerter
  ANSCHRIFT_MUSTER Regex fuer Strassenname + Hausnummer oder PLZ + Ort
  KENNUNG_PERSON   Regex fuer personenbezogene Kennung (Mitglied, Patient)
  GESUNDHEIT       Regex fuer Gesundheitsbegriffe
  TECHNIK          Regex fuer anbieterspezifische Fachbegriffe (Unterdrueckung)
"""
import re
import unicodedata

PUBLIC_CATEGORIES = frozenset({
    "BUSINESS_ENTITY_NUMBER", "BUSINESS_ESTABLISHMENT_NUMBER",
    "BUSINESS_REGISTER_NUMBER", "CITIZEN_CARD", "COMMERCIAL_REGISTER",
    "CORPORATE_TAX_ID", "CREDENTIALS", "CREDIT_CARD", "DATE_OF_BIRTH",
    "DRIVING_LICENSE", "EMAIL", "ENTERPRISE_NUMBER", "FOREIGNER_ID_NUMBER",
    "HEALTH_INSURANCE_CARD", "HEALTH_INSURANCE_NUMBER",
    "HEALTH_WITH_IDENTIFIER", "IBAN", "IDENTITY_CARD", "JWT",
    "MOBILE_PHONE", "ORGANIZATION_NUMBER", "PASSPORT",
    "PERSONAL_ID_NUMBER", "PERSON_FIELD", "PERSON_IDENTIFIER",
    "PERSON_SALUTATION", "PHONE_AT", "PHONE_BE", "PHONE_DE", "PHONE_ES",
    "PHONE_FR", "PHONE_INTL", "PHONE_IT", "PHONE_NL", "PHONE_PL",
    "PHONE_PT", "PHONE_SE", "POSTAL_CODE", "SOCIAL_SECURITY_NUMBER",
    "SUSPECTED_ADDRESS", "SUSPECTED_NAME", "TAX_CODE", "TAX_ID",
    "TAX_NUMBER", "VAT_ID", "VAT_NUMBER", "VEHICLE_REGISTRATION",
})

# ── Sprachuebergreifende Muster ──────────────────────────────────────────────

EMAIL = re.compile(r"[\w.%+-]+@[\w.-]+\.[A-Za-zÀ-ɏ]{2,}", re.UNICODE)
JWT = re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")
CREDENTIALS = re.compile(
    r"(?i)[A-Za-z_]*(pass|pwd|passwort|password|passwd|secret|api[_-]?key|token|key|cle|mot_de_passe|contrase[nñ]a)"
    r"[\"']?\s*[=:]\s*[\"']?([^\s\"',;]{8,})")
BEKANNTE_SECRETS = re.compile(
    r"\b(?:whsec_|sk_live_|sk_test_|pk_live_|pk_test_|rk_live_|rk_test_|"
    r"ghp_|gho_|ghu_|ghs_|ghr_|glpat-|xoxb-|xoxp-|xoxa-|xoxr-|"
    r"AKIA[A-Z0-9]{16}|shpat_|shpss_|shppa_)"
    r"[A-Za-z0-9_\-]{8,}\b")

VENDOR_DOMAINS = re.compile(
    r"(?i)@(?:[\w-]+\.)*(?:konghq|docker|supabase|traefik|nginx|postgresql|postgrest|debian|"
    r"ubuntu|alpinelinux|letsencrypt|coollabs|coolify|grafana|prometheus|nodejs|npmjs|"
    r"anthropic|claude|github|gitlab|example|test|localhost|invalid)\.")
NOREPLY = re.compile(r"(?i)^(?:noreply|no-reply|donotreply|do-not-reply|postmaster|abuse|mailer-daemon)@")

GIT_META = re.compile(r"(?im)^\s*(?:Author|Co-Authored-By|Signed-off-by|From|Committer):")
GIT_BLAME = re.compile(r"^[0-9a-f]{6,40}\s+\(.*\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}", re.MULTILINE)
VORLAGE = re.compile(r"(\{\{[^}]{1,40}\}\}|<[A-Za-z_]{2,20}>|\$\{[^}]+\}|%[a-z_]+%)")
CODE_WERT = re.compile(r"(?i)(process\.env|getenv|import\.meta|config\.|os\.environ|\$\{|<%)")
PLATZHALTER = re.compile(
    r"(?i)^(?:change_?me|placeholder|replace|redacted|undefined|null|none|"
    r"test[-_]?secret|xxx+|\*+|beispiel|example|dummy|your[_-]?\w+)")
LIZENZ = re.compile(r"(?i)\b(?:licensed under|copyright|all rights reserved|the authors|SPDX)\b")
MASCHINENTEXT = re.compile(
    r"(?:\w+=\S+\s+\w+=|^\s*\[[A-Z]{3,}\]|\b(?:CREATE TABLE|SELECT |INSERT INTO|UPDATE |ENOENT|"
    r"ERROR:|WARN |DEBUG )|/[\w.-]+/[\w.-]+/|\b[0-9a-f]{16,}\b|^\s*[{\[])")

HTML_ENTITY = re.compile(r"&#(\d{1,4});")
HTML_NAMED = {"&auml;": "ae", "&ouml;": "oe", "&uuml;": "ue", "&szlig;": "ss",
              "&Auml;": "Ae", "&Ouml;": "Oe", "&Uuml;": "Ue",
              "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"',
              "&eacute;": "e", "&egrave;": "e", "&ecirc;": "e",
              "&agrave;": "a", "&acirc;": "a", "&ocirc;": "o",
              "&ugrave;": "u", "&ucirc;": "u", "&ccedil;": "c",
              "&ntilde;": "n", "&iacute;": "i", "&oacute;": "o", "&uacute;": "u"}


def _normalisiere(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Cf")
    text = text.replace("\u00a0", " ")
    if "&#" in text or "&a" in text or "&o" in text or "&u" in text or "&s" in text:
        for entity, ersatz in HTML_NAMED.items():
            text = text.replace(entity, ersatz)
        text = HTML_ENTITY.sub(lambda m: chr(int(m.group(1))), text)
    return text


def _unterdrueckt(text):
    return bool(GIT_META.search(text) or GIT_BLAME.search(text) or VORLAGE.search(text) or LIZENZ.search(text))


def pruefe(text, laender_module):
    """Klassifiziert einen Text mit einem oder mehreren Laendermodulen.

    laender_module: ein Modul oder eine Liste von Modulen. Jedes Modul
    liefert die oben beschriebenen Attribute.

    Rueckgabe: {"level": "DETECTED"|"REVIEW"|"CLEAR", "detected": [...], "review": [...]}
    """
    if not text or not text.strip():
        return {"level": "CLEAR", "detected": [], "review": []}

    text = _normalisiere(text)

    if not isinstance(laender_module, (list, tuple)):
        laender_module = [laender_module]

    detected, review = [], []
    unterdrueckt = _unterdrueckt(text)
    maschinentext = bool(MASCHINENTEXT.search(text))

    if not unterdrueckt:
        # Laenderspezifische Formate (IBAN, Steuer-ID, etc.)
        for modul in laender_module:
            for name, muster, prueffn in getattr(modul, "FORMATE", []):
                for treffer in muster.finditer(text):
                    wert = treffer.group(1) if treffer.groups() else treffer.group(0)
                    if prueffn is None or prueffn(wert):
                        detected.append(name)
                        break

        # E-Mail (sprachuebergreifend)
        eigene_domains = re.compile("|".join(
            getattr(m, "EIGENE_DOMAINS", []) for m in laender_module
        ) or "(?!)", re.IGNORECASE) if any(getattr(m, "EIGENE_DOMAINS", []) for m in laender_module) else None

        for treffer in EMAIL.finditer(text):
            adresse = treffer.group(0)
            domain_teil = "@" + adresse.split("@")[-1]
            if VENDOR_DOMAINS.search(domain_teil) or NOREPLY.match(adresse):
                continue
            if eigene_domains and eigene_domains.search(domain_teil):
                continue
            detected.append("EMAIL")
            break

        if JWT.search(text):
            detected.append("JWT")

        if BEKANNTE_SECRETS.search(text):
            detected.append("CREDENTIALS")

        for treffer in CREDENTIALS.finditer(text):
            wert = treffer.group(2)
            if CODE_WERT.search(wert) or PLATZHALTER.match(wert.strip()):
                continue
            detected.append("CREDENTIALS")
            break

        # Laenderspezifische Kontextregeln
        for modul in laender_module:
            anrede = getattr(modul, "ANREDE_MUSTER", None)
            ausnahmen = getattr(modul, "ANREDE_AUSNAHMEN", set())
            technik = getattr(modul, "TECHNIK", None)
            if anrede:
                for treffer in anrede.finditer(text):
                    kandidat = treffer.group(1)
                    if kandidat.lower() not in ausnahmen and not (technik and technik.search(kandidat)):
                        detected.append("PERSON_SALUTATION")
                        break

            feld = getattr(modul, "FELD_MUSTER", None)
            if feld:
                for treffer in feld.finditer(text):
                    if text[treffer.end():].lstrip().startswith("@"):
                        continue
                    detected.append("PERSON_FIELD")
                    break

            geburt = getattr(modul, "GEBURT_MUSTER", None)
            if geburt and geburt.search(text):
                detected.append("DATE_OF_BIRTH")

            kennung = getattr(modul, "KENNUNG_PERSON", None)
            gesundheit = getattr(modul, "GESUNDHEIT", None)
            kennung_treffer = kennung.search(text) if kennung else None
            if kennung_treffer:
                detected.append("PERSON_IDENTIFIER")
                if gesundheit and gesundheit.search(text):
                    detected.append("HEALTH_WITH_IDENTIFIER")

    # Schwache Signale
    if not unterdrueckt:
        technik_gesamt = [getattr(m, "TECHNIK", None) for m in laender_module]
        keine_namen_gesamt = set()
        for m in laender_module:
            keine_namen_gesamt |= getattr(m, "KEINE_NAMEN", set())
        for modul in laender_module:
            name_paar = getattr(modul, "NAME_PAAR", None)
            if name_paar:
                for treffer in name_paar.finditer(text):
                    kandidat = treffer.group(0)
                    if any(t and t.search(kandidat) for t in technik_gesamt):
                        continue
                    if maschinentext:
                        continue
                    woerter = kandidat.lower().split()
                    if any(w in keine_namen_gesamt for w in woerter):
                        continue
                    review.append("SUSPECTED_NAME")
                    break

            anschrift = getattr(modul, "ANSCHRIFT_MUSTER", None)
            if anschrift and not maschinentext and anschrift.search(text):
                review.append("SUSPECTED_ADDRESS")

    detected = sorted(set(detected))
    review = sorted(set(review))
    level = "DETECTED" if detected else ("REVIEW" if review else "CLEAR")
    return {"level": level, "detected": detected, "review": review}
