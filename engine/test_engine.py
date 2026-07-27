"""Integrationstest fuer die modulare Engine -- alle 10 Laender + Extremfaelle."""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from klassifikation import PUBLIC_CATEGORIES, pruefe
from laender import de, fr, nl, es, it, pl, at, be, pt, se

fehler_gesamt = 0


def test(nr, text, module, erwartete_stufe, erwartete_kat=None):
    global fehler_gesamt
    if not isinstance(module, list):
        module = [module]
    ergebnis = pruefe(text, module)
    ok = ergebnis["level"] == erwartete_stufe
    if erwartete_kat and ok:
        alle = ergebnis["detected"] + ergebnis["review"]
        ok = erwartete_kat in alle
    if not ok:
        print(f"  FAIL {nr}: erwartet={erwartete_stufe}/{erwartete_kat} bekommen={ergebnis}")
        fehler_gesamt += 1
    return ok


def suite(name, tests):
    global fehler_gesamt
    vor = fehler_gesamt
    print(f"\n=== {name} ===")
    for nr, text, modul, stufe, *kat in tests:
        test(nr, text, modul, stufe, kat[0] if kat else None)
    nach = fehler_gesamt
    bestanden = len(tests) - (nach - vor)
    print(f"  {bestanden}/{len(tests)} bestanden")
    return len(tests)


total = 0

module_categories = {
    name
    for module in (de, fr, nl, es, it, pl, at, be, pt, se)
    for name, _pattern, _validator in module.FORMATE
}
assert module_categories <= PUBLIC_CATEGORIES, (
    "Undocumented public categories: "
    f"{sorted(module_categories - PUBLIC_CATEGORIES)}"
)
assert all(
    category.replace("_", "").isascii()
    and category.replace("_", "").isalnum()
    and category == category.upper()
    for category in PUBLIC_CATEGORIES
), "Public category names must use uppercase English ASCII identifiers"

# ── Deutschland ──────────────────────────────────────────────────────────────
total += suite("Deutschland", [
    ("DE01", "Herr Mueller hat IBAN DE89370400440532013000", de, "DETECTED", "IBAN"),
    ("DE02", "Steuer-ID: 65 929 970 489", de, "DETECTED", "TAX_ID"),
    ("DE03", "Sehr geehrter Herr Dr. Schmidt", de, "DETECTED", "PERSON_SALUTATION"),
    ("DE04", "Name: Mueller, Hans", de, "DETECTED", "PERSON_FIELD"),
    ("DE05", "geboren am 15.03.1985", de, "DETECTED", "DATE_OF_BIRTH"),
    ("DE06", "Kennzeichen HH-AB 1234", de, "DETECTED", "VEHICLE_REGISTRATION"),
    ("DE07", "Telefon 040 12345678", de, "DETECTED", "PHONE_DE"),
    ("DE08", "+49 40 12345678", de, "DETECTED", "PHONE_INTL"),
    ("DE09", "HRB 12345", de, "DETECTED", "COMMERCIAL_REGISTER"),
    ("DE10", "Docker Container gestartet auf Port 3000", de, "CLEAR"),
    ("DE11", "SELECT * FROM profiles WHERE id = 42", de, "CLEAR"),
    ("DE12", "Version 2.1.0 deployed", de, "CLEAR"),
    ("DE13", "IBAN DE00000000000000000000", de, "CLEAR"),
    ("DE14", "Steuer-ID: 00 000 000 000", de, "CLEAR"),
    ("DE15", "Steuer-ID: 12 345 678 901", de, "CLEAR"),
    ("DE16", "0000-0000000", de, "CLEAR"),
    ("DE17", "Liebe Frau Prof. Berger", de, "DETECTED", "PERSON_SALUTATION"),
    ("DE18", "Vorname: Anna-Maria", de, "DETECTED", "PERSON_FIELD"),
    ("DE19", "geb. 01.01.2000", de, "DETECTED", "DATE_OF_BIRTH"),
    ("DE20", "Kennzeichen B-XY 999", de, "DETECTED", "VEHICLE_REGISTRATION"),
    ("DE21", "Sozialversicherung: 12150385K123", de, "DETECTED", "SOCIAL_SECURITY_NUMBER"),
    ("DE22", "Personalausweis-Nr: T220001293", de, "DETECTED", "IDENTITY_CARD"),
    ("DE23", "Empfaenger: Weber, Christine", de, "DETECTED", "PERSON_FIELD"),
    ("DE24", "Geburtstag: 31/12/1999", de, "DETECTED", "DATE_OF_BIRTH"),
    ("DE25", "Hallo Herr Meier", de, "DETECTED", "PERSON_SALUTATION"),
    ("DE26", "Guten Tag Frau Schneider", de, "DETECTED", "PERSON_SALUTATION"),
    ("DE27", "npm install webpack vite react", de, "CLEAR"),
    ("DE28", "git commit -m 'fix auth bug'", de, "CLEAR"),
    ("DE29", "ERROR: ENOENT /var/log/app.log", de, "CLEAR"),
    ("DE30", "CREATE TABLE users (id SERIAL PRIMARY KEY)", de, "CLEAR"),
    ("DE31", "traefik.http.routers.app.rule=Host(`example.com`)", de, "CLEAR"),
    ("DE32", "abc123def456ghi789jkl012mno345pqr", de, "CLEAR"),
])

# ── Frankreich ───────────────────────────────────────────────────────────────
total += suite("Frankreich", [
    ("FR01", "IBAN FR7630006000011234567890189", fr, "DETECTED", "IBAN"),
    ("FR02", "Monsieur Dupont a un rendez-vous", fr, "DETECTED", "PERSON_SALUTATION"),
    ("FR03", "Madame Marie-Claire de la Fontaine", fr, "DETECTED", "PERSON_SALUTATION"),
    ("FR04", "Nom: Dupont, Jean-Pierre", fr, "DETECTED", "PERSON_FIELD"),
    ("FR05", "ne le 15/03/1985", fr, "DETECTED", "DATE_OF_BIRTH"),
    ("FR06", "Telephone 01 23 45 67 89", fr, "DETECTED", "PHONE_FR"),
    ("FR07", "+33 1 23 45 67 89", fr, "DETECTED", "PHONE_INTL"),
    ("FR08", "SIRET 123 456 789 00012", fr, "DETECTED", "BUSINESS_ESTABLISHMENT_NUMBER"),
    ("FR09", "Docker Container demarre sur le port 3000", fr, "CLEAR"),
    ("FR10", "SELECT * FROM profiles WHERE id = 42", fr, "CLEAR"),
    ("FR11", "IBAN FR0000000000000000000000000", fr, "CLEAR"),
    ("FR12", "Docteur Lambert prescrit un traitement", fr, "DETECTED", "PERSON_SALUTATION"),
    ("FR13", "Cher Monsieur Beaumont", fr, "REVIEW", "SUSPECTED_NAME"),
    ("FR14", "Prenom: Sophie", fr, "DETECTED", "PERSON_FIELD"),
    ("FR15", "date de naissance: 22/06/1990", fr, "DETECTED", "DATE_OF_BIRTH"),
    ("FR16", "+33 6 12 34 56 78", fr, "DETECTED", "PHONE_INTL"),
    ("FR17", "Rue de Rivoli 55, 75001 Paris", fr, "DETECTED", "POSTAL_CODE"),
    ("FR18", "git push origin main --force", fr, "CLEAR"),
    ("FR19", "nginx reverse proxy configuration", fr, "CLEAR"),
    ("FR20", "kubectl apply -f deployment.yaml", fr, "CLEAR"),
    ("FR21", "{{prenom}} {{nom}} inscrit", fr, "CLEAR"),
    ("FR22", "Author: Bot <bot@github.com>", fr, "CLEAR"),
])

# ── Niederlande ──────────────────────────────────────────────────────────────
total += suite("Niederlande", [
    ("NL01", "BSN: 111222333", nl, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("NL02", "Meneer de Vries heeft een afspraak", nl, "DETECTED", "PERSON_SALUTATION"),
    ("NL03", "Mevrouw van der Berg", nl, "DETECTED", "PERSON_SALUTATION"),
    ("NL04", "Naam: Jansen, Willem", nl, "DETECTED", "PERSON_FIELD"),
    ("NL05", "geboren op 15-03-1985", nl, "DETECTED", "DATE_OF_BIRTH"),
    ("NL06", "Telefoon 020 1234567", nl, "DETECTED", "PHONE_NL"),
    ("NL07", "+31 20 1234567", nl, "DETECTED", "PHONE_INTL"),
    ("NL08", "Postcode 1012 AB Amsterdam", nl, "DETECTED", "POSTAL_CODE"),
    ("NL09", "Docker Container gestart op poort 3000", nl, "CLEAR"),
    ("NL10", "SELECT * FROM profiles WHERE id = 42", nl, "CLEAR"),
    ("NL11", "BSN: 123456789", nl, "CLEAR"),
    ("NL12", "Geachte heer Bakker, uw diagnose is gereed", nl, "DETECTED", "PERSON_SALUTATION"),
    ("NL13", "Beste van den Heuvel", nl, "DETECTED", "PERSON_SALUTATION"),
    ("NL14", "Achternaam: Visser", nl, "DETECTED", "PERSON_FIELD"),
    ("NL15", "geboortedatum: 03-11-1978", nl, "DETECTED", "DATE_OF_BIRTH"),
    ("NL16", "Postcode 2511 BT Den Haag", nl, "DETECTED", "POSTAL_CODE"),
    ("NL17", "KvK: 12345678", nl, "DETECTED", "COMMERCIAL_REGISTER"),
    ("NL18", "INSERT INTO orders VALUES (1, 'test')", nl, "CLEAR"),
    ("NL19", "process.env.DATABASE_URL=postgres://...", nl, "CLEAR"),
    ("NL20", "Licensed under MIT, Copyright 2026", nl, "CLEAR"),
    ("NL21", "WARN  [pool] idle timeout reached", nl, "CLEAR"),
])

# ── Spanien ──────────────────────────────────────────────────────────────────
total += suite("Spanien", [
    ("ES01", "DNI: 12345678Z", es, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("ES02", "NIE: X1234567L", es, "DETECTED", "FOREIGNER_ID_NUMBER"),
    ("ES03", "Estimado Garcia tiene cita", es, "DETECTED", "PERSON_SALUTATION"),
    ("ES04", "Nombre: Lopez, Maria", es, "DETECTED", "PERSON_FIELD"),
    ("ES05", "nacido el 15/03/1985", es, "DETECTED", "DATE_OF_BIRTH"),
    ("ES06", "Telefono 612 34 56 78", es, "DETECTED", "PHONE_ES"),
    ("ES07", "+34 612 34 56 78", es, "DETECTED", "PHONE_INTL"),
    ("ES08", "Docker Container iniciado en puerto 3000", es, "CLEAR"),
    ("ES09", "SELECT * FROM profiles WHERE id = 42", es, "CLEAR"),
    ("ES10", "DNI: 12345678A", es, "CLEAR"),
    ("ES11", "Calle Mayor 15, 28001 Madrid", es, "REVIEW", "SUSPECTED_ADDRESS"),
    ("ES12", "Don Rodriguez tiene diagnostico pendiente", es, "DETECTED", "PERSON_SALUTATION"),
    ("ES13", "Apellido: Fernandez", es, "DETECTED", "PERSON_FIELD"),
    ("ES14", "fecha de nacimiento: 01/01/2000", es, "DETECTED", "DATE_OF_BIRTH"),
    ("ES15", "IBAN ES9121000418450200051332", es, "DETECTED", "IBAN"),
    ("ES16", "NIE: Y1234567X", es, "DETECTED", "FOREIGNER_ID_NUMBER"),
    ("ES17", "CIF: B12345678", es, "DETECTED", "CORPORATE_TAX_ID"),
    ("ES18", "Avenida de la Constitucion 3, 41001 Sevilla", es, "REVIEW", "SUSPECTED_ADDRESS"),
    ("ES19", "git rebase --continue", es, "CLEAR"),
    ("ES20", "Signed-off-by: Developer <dev@example.com>", es, "CLEAR"),
    ("ES21", "DEBUG  [auth] token expired at 1720000000", es, "CLEAR"),
])

# ── Italien ──────────────────────────────────────────────────────────────────
total += suite("Italien", [
    ("IT01", "Codice Fiscale: RSSMRA85M01H501Q", it, "DETECTED", "TAX_CODE"),
    ("IT02", "Gentile Rossi, il suo appuntamento", it, "DETECTED", "PERSON_SALUTATION"),
    ("IT03", "Signora Bianchi ha un colloquio", it, "DETECTED", "PERSON_SALUTATION"),
    ("IT04", "Nome: Ferrari, Giuseppe", it, "DETECTED", "PERSON_FIELD"),
    ("IT05", "nato il 15/03/1985", it, "DETECTED", "DATE_OF_BIRTH"),
    ("IT06", "Telefono 02 12345678", it, "DETECTED", "PHONE_IT"),
    ("IT07", "+39 02 12345678", it, "DETECTED", "PHONE_INTL"),
    ("IT08", "Via Roma 42, 00100 Roma", it, "REVIEW", "SUSPECTED_ADDRESS"),
    ("IT09", "Docker Container avviato sulla porta 3000", it, "CLEAR"),
    ("IT10", "SELECT * FROM profiles WHERE id = 42", it, "CLEAR"),
    ("IT11", "CF: RSSMRA85M01H501A", it, "CLEAR"),
    ("IT12", "Dott. Colombo prescrive un trattamento", it, "DETECTED", "PERSON_SALUTATION"),
    ("IT13", "Piazza Garibaldi 7, Milano", it, "REVIEW", "SUSPECTED_ADDRESS"),
    ("IT14", "Cognome: Esposito", it, "DETECTED", "PERSON_FIELD"),
    ("IT15", "data di nascita: 22/11/1978", it, "DETECTED", "DATE_OF_BIRTH"),
    ("IT16", "IBAN IT60X0542811101000000123456", it, "DETECTED", "IBAN"),
    ("IT17", "Telefono +39 333 1234567", it, "DETECTED", "PHONE_INTL"),
    ("IT18", "Viale Europa 100, 00144 Roma", it, "REVIEW", "SUSPECTED_ADDRESS"),
    ("IT19", "npm run build && npm run deploy", it, "CLEAR"),
    ("IT20", "{{nome}} {{cognome}} registrato", it, "CLEAR"),
    ("IT21", "Co-Authored-By: CI Bot <ci@github.com>", it, "CLEAR"),
])

# ── Polen ────────────────────────────────────────────────────────────────────
total += suite("Polen", [
    ("PL01", "Pan Kowalski jest w biurze", pl, "DETECTED", "PERSON_SALUTATION"),
    ("PL02", "imie: Jan Nowak", pl, "DETECTED", "PERSON_FIELD"),
    ("PL03", "data urodzenia: 15.03.1985", pl, "DETECTED", "DATE_OF_BIRTH"),
    ("PL04", "ul. Marszalkowska 12, 00-001 Warszawa", pl, "DETECTED", "POSTAL_CODE"),
    ("PL05", "PL61109010140000071219812874", pl, "DETECTED", "IBAN"),
    ("PL06", "+48 512 345 678", pl, "DETECTED", "PHONE_INTL"),
    ("PL07", "4111111111111111", pl, "DETECTED", "CREDIT_CARD"),
    ("PL08", "pacjent nr: 12345, diagnoza i leczenie", pl, "DETECTED", "HEALTH_WITH_IDENTIFIER"),
    ("PL09", "NIP: 123-456-78-19", pl, "DETECTED", "TAX_ID"),
    ("PL10", "Docker nginx postgres deployment", pl, "CLEAR"),
    ("PL11", "Pani Wisniewska ma spotkanie", pl, "DETECTED", "PERSON_SALUTATION"),
    ("PL12", "nazwisko: Wojciechowski", pl, "DETECTED", "PERSON_FIELD"),
    ("PL13", "data urodzenia: 01.01.2000", pl, "DETECTED", "DATE_OF_BIRTH"),
    ("PL14", "REGON: 123456785", pl, "DETECTED", "BUSINESS_REGISTER_NUMBER"),
    ("PL15", "22-600 Tomaszow Lubelski", pl, "DETECTED", "POSTAL_CODE"),
    ("PL16", "kubernetes pod restart loop detected", pl, "CLEAR"),
    ("PL17", "UPDATE profiles SET role = 'admin'", pl, "CLEAR"),
    ("PL18", "${POSTGRES_PASSWORD} not set", pl, "CLEAR"),
    ("PL19", "PESEL 44051401458 jest poprawny", pl, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("PL20", "Szanowny Panie Kowalczyk", pl, "DETECTED", "PERSON_SALUTATION"),
])

# ── Oesterreich ──────────────────────────────────────────────────────────────
total += suite("Oesterreich", [
    ("AT01", "Sehr geehrter Herr Huber", at, "DETECTED", "PERSON_SALUTATION"),
    ("AT02", "Name: Elisabeth Gruber", at, "DETECTED", "PERSON_FIELD"),
    ("AT03", "geboren am 22.11.1978", at, "DETECTED", "DATE_OF_BIRTH"),
    ("AT04", "Mozartstrasse 5, 1010 Wien", at, "REVIEW", "SUSPECTED_ADDRESS"),
    ("AT05", "AT611904300234573201", at, "DETECTED", "IBAN"),
    ("AT06", "+43 1 234 56 78", at, "DETECTED", "PHONE_INTL"),
    ("AT07", "ATU12345678", at, "DETECTED", "VAT_ID"),
    ("AT08", "Patient nr: 98765, Diagnose Behandlung", at, "DETECTED", "HEALTH_WITH_IDENTIFIER"),
    ("AT09", "Docker traefik coolify kubernetes", at, "CLEAR"),
    ("AT10", "Liebe Frau Mag. Steiner", at, "DETECTED", "PERSON_SALUTATION"),
    ("AT11", "Kontoinhaber: Franz Moser", at, "DETECTED", "PERSON_FIELD"),
    ("AT12", "Geburtsdatum: 05/08/1992", at, "DETECTED", "DATE_OF_BIRTH"),
    ("AT13", "Linzerstrasse 22, 4020 Linz", at, "REVIEW", "SUSPECTED_ADDRESS"),
    ("AT14", "Steuernummer: 12-345/6789", at, "DETECTED", "TAX_NUMBER"),
    ("AT15", "SVNR: 1234 150385", at, "DETECTED", "SOCIAL_SECURITY_NUMBER"),
    ("AT16", "Reisepass: P1234567", at, "DETECTED", "PASSPORT"),
    ("AT17", "Herr Dipl.-Ing. Wagner", at, "DETECTED", "PERSON_SALUTATION"),
    ("AT18", "SELECT count(*) FROM events WHERE type = 'click'", at, "CLEAR"),
    ("AT19", "redis-cli SET session:abc123 '{}'", at, "CLEAR"),
    ("AT20", "All rights reserved. Copyright 2026", at, "CLEAR"),
])

# ── Belgien ──────────────────────────────────────────────────────────────────
total += suite("Belgien", [
    ("BE01", "Meneer Janssens uit Brussel", be, "DETECTED", "PERSON_SALUTATION"),
    ("BE02", "Monsieur Dupont de Bruxelles", be, "DETECTED", "PERSON_SALUTATION"),
    ("BE03", "nom: Pierre Lambert", be, "DETECTED", "PERSON_FIELD"),
    ("BE04", "geboren op 05/08/1992", be, "DETECTED", "DATE_OF_BIRTH"),
    ("BE05", "BE68539007547034", be, "DETECTED", "IBAN"),
    ("BE06", "+32 2 345 67 89", be, "DETECTED", "PHONE_INTL"),
    ("BE07", "93.05.18-223.61", be, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("BE08", "patient nr: 77331, diagnose en behandeling", be, "DETECTED", "HEALTH_WITH_IDENTIFIER"),
    ("BE09", "Docker nginx postgres", be, "CLEAR"),
    ("BE10", "Mevrouw Peeters heeft een afspraak", be, "DETECTED", "PERSON_SALUTATION"),
    ("BE11", "naam: Wouter Maes", be, "DETECTED", "PERSON_FIELD"),
    ("BE12", "ne le 12/04/1990", be, "DETECTED", "DATE_OF_BIRTH"),
    ("BE13", "Ondernemingsnummer: 0123.456.789", be, "DETECTED", "ENTERPRISE_NUMBER"),
    ("BE14", "Identiteitskaart: 123-1234567-12", be, "DETECTED", "IDENTITY_CARD"),
    ("BE15", "Avenue Louise 100, 1050 Bruxelles", be, "REVIEW", "SUSPECTED_ADDRESS"),
    ("BE16", "Signed-off-by: CI Bot <ci@github.com>", be, "CLEAR"),
    ("BE17", "ERROR: connection refused 127.0.0.1:5432", be, "CLEAR"),
    ("BE18", "93.05.18-223.99", be, "CLEAR"),
    ("BE19", "Geachte heer Claes", be, "DETECTED", "PERSON_SALUTATION"),
])

# ── Portugal ─────────────────────────────────────────────────────────────────
total += suite("Portugal", [
    ("PT01", "Senhor Silva, bom dia", pt, "DETECTED", "PERSON_SALUTATION"),
    ("PT02", "nome: Maria Santos", pt, "DETECTED", "PERSON_FIELD"),
    ("PT03", "data de nascimento: 12/04/1990", pt, "DETECTED", "DATE_OF_BIRTH"),
    ("PT04", "Rua Augusta 234, 1100-053 Lisboa", pt, "DETECTED", "POSTAL_CODE"),
    ("PT05", "PT50000201231234567890154", pt, "DETECTED", "IBAN"),
    ("PT06", "+351 912 345 678", pt, "DETECTED", "PHONE_INTL"),
    ("PT07", "NIF: 123456789", pt, "DETECTED", "TAX_ID"),
    ("PT08", "paciente n. 55443, diagnostico e tratamento", pt, "DETECTED", "HEALTH_WITH_IDENTIFIER"),
    ("PT09", "Docker kubernetes redis", pt, "CLEAR"),
    ("PT10", "Senhora Ferreira marcou consulta", pt, "DETECTED", "PERSON_SALUTATION"),
    ("PT11", "apelido: Oliveira", pt, "DETECTED", "PERSON_FIELD"),
    ("PT12", "nascido em 01/01/2000", pt, "DETECTED", "DATE_OF_BIRTH"),
    ("PT13", "4000-123 Porto", pt, "DETECTED", "POSTAL_CODE"),
    ("PT14", "Passaporte: AA123456", pt, "DETECTED", "PASSPORT"),
    ("PT15", "NIF: 123456780", pt, "CLEAR"),
    ("PT16", "git merge --no-ff feature/auth", pt, "CLEAR"),
    ("PT17", "DEBUG  [pool] connection reset", pt, "CLEAR"),
    ("PT18", "{{nome_completo}} registado com sucesso", pt, "CLEAR"),
    ("PT19", "Doutor Rodrigues prescreveu medicamento", pt, "REVIEW", "SUSPECTED_NAME"),
])

# ── Schweden ─────────────────────────────────────────────────────────────────
total += suite("Schweden", [
    ("SE01", "Herr Lindqvist, vi har ett moete", se, "DETECTED", "PERSON_SALUTATION"),
    ("SE02", "namn: Erik Johansson", se, "DETECTED", "PERSON_FIELD"),
    ("SE03", "fodd 15/03/1985", se, "DETECTED", "DATE_OF_BIRTH"),
    ("SE04", "SE3550000000054910000003", se, "DETECTED", "IBAN"),
    ("SE05", "+46 8 123 45 67", se, "DETECTED", "PHONE_INTL"),
    ("SE06", "medlem nr: 12345, diagnos och behandling", se, "DETECTED", "HEALTH_WITH_IDENTIFIER"),
    ("SE07", "Docker nginx traefik", se, "CLEAR"),
    ("SE08", "Fru Andersson har bokat tid", se, "DETECTED", "PERSON_SALUTATION"),
    ("SE09", "efternamn: Karlsson", se, "DETECTED", "PERSON_FIELD"),
    ("SE10", "fodelsedatum: 22/11/1978", se, "DETECTED", "DATE_OF_BIRTH"),
    ("SE11", "Postnummer 114 55 Stockholm", se, "DETECTED", "POSTAL_CODE"),
    ("SE12", "Personnummer: 8503150438", se, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("SE13", "Organisationsnummer: 5561234567", se, "DETECTED", "ORGANIZATION_NUMBER"),
    ("SE14", "Birger Jarlsgatan 10, Stockholm", se, "REVIEW", "SUSPECTED_ADDRESS"),
    ("SE15", "UPDATE logs SET status = 'done'", se, "CLEAR"),
    ("SE16", "<username> har loggat in", se, "CLEAR"),
    ("SE17", "SPDX-License-Identifier: Apache-2.0", se, "CLEAR"),
    ("SE18", "Doktor Nilsson ordinerar behandling", se, "REVIEW", "SUSPECTED_NAME"),
])

# ── Multi-Land ───────────────────────────────────────────────────────────────
total += suite("Multi-Land", [
    ("ML01", "Herr Mueller und Monsieur Dupont", [de, fr], "DETECTED", "PERSON_SALUTATION"),
    ("ML02", "IBAN DE89370400440532013000 und FR7630006000011234567890189", [de, fr], "DETECTED", "IBAN"),
    ("ML03", "Docker nginx traefik deployment", [de, fr, nl, es, it], "CLEAR"),
    ("ML04", "Meneer Jansen, Signore Rossi und Herr Mueller", [de, nl, it], "DETECTED", "PERSON_SALUTATION"),
    ("ML05", "geboren am 15.03.1985, ne le 20/06/1990, nacido el 01/01/2000", [de, fr, es], "DETECTED", "DATE_OF_BIRTH"),
    ("ML06", "BSN 111222333, DNI 12345678Z", [nl, es], "DETECTED", "PERSONAL_ID_NUMBER"),
    ("ML07", "SELECT version(); CREATE TABLE test; INSERT INTO logs", [de, fr, nl, es, it], "CLEAR"),
    ("ML08", "Pan Kowalski und Herr Mueller", [pl, de], "DETECTED", "PERSON_SALUTATION"),
    ("ML09", "AT611904300234573201 und BE68539007547034", [at, be], "DETECTED", "IBAN"),
    ("ML10", "Docker nginx traefik redis postgres", [de, pl, at, be, pt, se], "CLEAR"),
    ("ML11", "Senhor Silva, Herr Lindqvist, Pan Nowak", [pt, se, pl], "DETECTED", "PERSON_SALUTATION"),
    ("ML12", "PESEL 44051401458 und NIF 123456789", [pl, pt], "DETECTED", "PERSONAL_ID_NUMBER"),
    ("ML13", "Personnummer 8503150438 und DNI 12345678Z", [se, es], "DETECTED", "PERSONAL_ID_NUMBER"),
    ("ML14", "git push origin develop --force", [de, fr, nl, es, it, pl, at, be, pt, se], "CLEAR"),
    ("ML15", "Frau Gruber, Signora Bianchi en Mevrouw Peeters", [at, it, be], "DETECTED", "PERSON_SALUTATION"),
    ("ML16", "kubectl get pods -n production", [de, fr, nl, es, it, pl, at, be, pt, se], "CLEAR"),
    ("ML17", "IBAN DE89370400440532013000 met NIF 123456789 en BSN 111222333", [de, pt, nl], "DETECTED", "IBAN"),
    ("ML18", "Name: Dupont und PESEL 44051401458", [fr, pl], "DETECTED", "PERSONAL_ID_NUMBER"),
])

# ── Engine (sprachuebergreifend) ─────────────────────────────────────────────
total += suite("Engine (sprachuebergreifend)", [
    ("EN01", "user@example.com schickt eine Nachricht", de, "CLEAR"),
    ("EN02", "hans.mueller@firma.de", de, "DETECTED", "EMAIL"),
    ("EN03", "noreply@company.com", de, "CLEAR"),
    ("EN04", "support@supabase.io", de, "CLEAR"),
    ("EN05", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U", de, "DETECTED", "JWT"),
    ("EN06", "password=s3cur3_p4ssw0rd!", de, "DETECTED", "CREDENTIALS"),
    ("EN07", "password=changeme", de, "CLEAR"),
    ("EN08", "process.env.DATABASE_URL", de, "CLEAR"),
    ("EN09", "Author: Bot <bot@github.com>", de, "CLEAR"),
    ("EN10", "{{username}} hat sich angemeldet", de, "CLEAR"),
    ("EN11", "Licensed under MIT, Copyright 2026", de, "CLEAR"),
    ("EN12", "Name: M&#252;ller, Hans", de, "DETECTED", "PERSON_FIELD"),
    ("EN13", "ghp_ABCDEFghijKLMNopqrSTUVwxyz123456", de, "DETECTED", "CREDENTIALS"),
    ("EN14", "sk_live_ABCDEFGHIJKLMNOPQRSTUVWX", de, "DETECTED", "CREDENTIALS"),
    ("EN15", "do-not-reply@service.com hat geantwortet", de, "CLEAR"),
    ("EN16", "bot@gitlab.com merged PR #42", de, "CLEAR"),
    ("EN17", "mailer-daemon@mail.example.com", de, "CLEAR"),
    ("EN18", "info@mueller-consulting.de", de, "DETECTED", "EMAIL"),
    ("EN19", "api_key=placeholder", de, "CLEAR"),
    ("EN20", "secret=your_secret_here", de, "CLEAR"),
    ("EN21", "token=abc123def456ghi789jkl", de, "DETECTED", "CREDENTIALS"),
    ("EN22", "gho_ABCDEFGHIJKLMNOPQRSTUVWXYZ1234", de, "DETECTED", "CREDENTIALS"),
    ("EN23", "pk_test_ABCDEFGHIJKLMNOPQRSTUVWXYZab", de, "DETECTED", "CREDENTIALS"),
    ("EN24", "AKIAIOSFODNN7EXAMPLEKEY12345678", de, "DETECTED", "CREDENTIALS"),
    ("EN25", "xoxb-123456789012-1234567890123-ABCDEFGHIJKLMNOPQRSTUV", de, "DETECTED", "CREDENTIALS"),
    ("EN26", "contact@startup-gmbh.de erreichbar", de, "DETECTED", "EMAIL"),
    ("EN27", "admin@localhost ist nicht erreichbar", de, "CLEAR"),
    ("EN28", "postmaster@example.com bouncte", de, "CLEAR"),
    ("EN29", "secret=XXXXXXXX", de, "CLEAR"),
    ("EN30", "pass=dummy", de, "CLEAR"),
])

# ── Validator-Stress ─────────────────────────────────────────────────────────
total += suite("Validator-Stress", [
    # Luhn
    ("VS01", "4111111111111111", de, "DETECTED", "CREDIT_CARD"),
    ("VS02", "4111111111111112", de, "CLEAR"),
    ("VS03", "5500000000000004", de, "DETECTED", "CREDIT_CARD"),
    ("VS04", "340000000000009", de, "DETECTED", "CREDIT_CARD"),
    ("VS05", "5500000000000005", de, "CLEAR"),
    ("VS06", "6011000000000004", de, "DETECTED", "CREDIT_CARD"),
    ("VS07", "4222222222222220", de, "DETECTED", "CREDIT_CARD"),
    # IBAN verschiedene Laender
    ("VS08", "NL91ABNA0417164300", nl, "DETECTED", "IBAN"),
    ("VS09", "ES9121000418450200051332", es, "DETECTED", "IBAN"),
    ("VS10", "IT60X0542811101000000123456", it, "DETECTED", "IBAN"),
    ("VS11", "NL00ABNA0000000000", nl, "CLEAR"),
    ("VS12", "DE00370400440532013000", de, "CLEAR"),
    ("VS13", "FR0000000000000000000000000", fr, "CLEAR"),
    ("VS14", "AT000000000000000000", at, "CLEAR"),
    ("VS15", "BE00000000000000", be, "CLEAR"),
    ("VS16", "PT50000000000000000000000", pt, "CLEAR"),
    ("VS17", "SE0000000000000000000000", se, "CLEAR"),
    ("VS18", "PL00000000000000000000000000", pl, "CLEAR"),
    # PERSONAL_ID_NUMBER Pruefziffer
    ("VS19", "00000000T", es, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS20", "00000001R", es, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS21", "00000001T", es, "CLEAR"),
    ("VS22", "99999999R", es, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS23", "99999999A", es, "CLEAR"),
    ("VS24", "00000022E", es, "DETECTED", "PERSONAL_ID_NUMBER"),
    # FOREIGNER_ID_NUMBER
    ("VS25", "Y1234567X", es, "DETECTED", "FOREIGNER_ID_NUMBER"),
    ("VS26", "Z1234567R", es, "DETECTED", "FOREIGNER_ID_NUMBER"),
    ("VS27", "X0000000T", es, "DETECTED", "FOREIGNER_ID_NUMBER"),
    ("VS28", "X0000000A", es, "CLEAR"),
    # PERSONAL_ID_NUMBER Elfproef
    ("VS29", "000000000", nl, "CLEAR"),
    ("VS30", "999999999", nl, "CLEAR"),
    ("VS31", "111222333", nl, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS32", "111222334", nl, "CLEAR"),
    ("VS33", "247594878", nl, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS34", "247594879", nl, "CLEAR"),
    # PERSONAL_ID_NUMBER Pruefziffer
    ("VS35", "44051401458", pl, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS36", "PESEL: 44051401459", pl, "CLEAR"),
    ("VS37", "02270100004", pl, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS38", "PESEL: 02270100005", pl, "CLEAR"),
    # TAX_ID
    ("VS39", "NIP: 1234563218", pl, "DETECTED", "TAX_ID"),
    ("VS40", "NIP: 1234563219", pl, "CLEAR"),
    ("VS41", "NIP: 7681284053", pl, "DETECTED", "TAX_ID"),
    ("VS42", "NIP: 7681284054", pl, "CLEAR"),
    # Rijksregister Mod97
    ("VS43", "93.05.18-223.61", be, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS44", "93.05.18-223.99", be, "CLEAR"),
    ("VS45", "85.01.15-001.80", be, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS46", "85.01.15-001.81", be, "CLEAR"),
    # TAX_ID Portugal
    ("VS47", "NIF: 123456789", pt, "DETECTED", "TAX_ID"),
    ("VS48", "NIF: 123456780", pt, "CLEAR"),
    ("VS49", "NIF: 999999990", pt, "DETECTED", "TAX_ID"),
    ("VS50", "NIF: 999999991", pt, "CLEAR"),
    # Personnummer Luhn
    ("VS51", "8503150438", se, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS52", "8503150439", se, "CLEAR"),
    ("VS53", "9501011234", se, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("VS54", "9501011235", se, "CLEAR"),
    # Codice Fiscale Italien
    ("VS55", "RSSMRA85M01H501Q", it, "DETECTED", "TAX_CODE"),
    ("VS56", "RSSMRA85M01H501A", it, "CLEAR"),
])

# ── False-Positive-Resistenz ─────────────────────────────────────────────────
total += suite("False-Positive-Resistenz", [
    # Technische Texte die wie PII aussehen koennten
    ("FP01", "server version 15.03.1985 released", de, "CLEAR"),
    ("FP02", "port 8042 is already in use", de, "CLEAR"),
    ("FP03", "Container ID abc123def456 running", de, "CLEAR"),
    ("FP04", "Build #12345 passed in 0.3ms", de, "CLEAR"),
    ("FP05", "hash: a1b2c3d4e5f6a7b8c9d0e1f2a3b4", de, "CLEAR"),
    ("FP06", "Timeout after 40123456 nanoseconds", de, "CLEAR"),
    ("FP07", "WARN  [2026-07-25T10:30:00Z] pool exhausted", de, "CLEAR"),
    ("FP08", "config.port=8042 config.host=0.0.0.0", de, "CLEAR"),
    # Template-Variablen und Code
    ("FP09", "Hallo {{vorname}} {{nachname}}", de, "CLEAR"),
    ("FP10", "$user_name hat sich eingeloggt", de, "CLEAR"),
    ("FP11", "<Vorname> <Nachname> einsetzen", de, "CLEAR"),
    ("FP12", "password=${DATABASE_PASSWORD}", de, "CLEAR"),
    ("FP13", "const name = process.env.USER_NAME", de, "CLEAR"),
    ("FP14", "os.environ['SECRET_KEY'] = 'test'", de, "CLEAR"),
    ("FP15", "%username% angemeldet am %date%", de, "CLEAR"),
    # Git und CI Ausgaben
    ("FP16", "Author: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>", de, "CLEAR"),
    ("FP17", "Committer: GitHub <noreply@github.com>", de, "CLEAR"),
    ("FP18", "Signed-off-by: CI Pipeline <ci@company.invalid>", de, "CLEAR"),
    # Lizenzen
    ("FP19", "Copyright (c) 2026 The Authors. Licensed under Apache-2.0", de, "CLEAR"),
    ("FP20", "All rights reserved. SPDX-License-Identifier: MIT", de, "CLEAR"),
    # SQL und Maschinentext
    ("FP21", "INSERT INTO events (user_id, type) VALUES (42, 'click')", de, "CLEAR"),
    ("FP22", "DELETE FROM sessions WHERE expires_at < NOW()", de, "CLEAR"),
    ("FP23", "[INFO] 2026-07-25T08:00:00.000Z Server started", de, "CLEAR"),
    ("FP24", "ERROR: ECONNREFUSED 127.0.0.1:5432", de, "CLEAR"),
    # Platzhalter-Secrets
    ("FP25", "api_key=replace_with_your_key", de, "CLEAR"),
    ("FP26", "secret=undefined", de, "CLEAR"),
    ("FP27", "password=test_secret", de, "CLEAR"),
    ("FP28", "token=none", de, "CLEAR"),
    ("FP29", "pass=beispiel", de, "CLEAR"),
    ("FP30", "pwd=your_password_here", de, "CLEAR"),
    # Vendor-E-Mails
    ("FP31", "support@docker.com sent a notification", de, "CLEAR"),
    ("FP32", "alerts@grafana.com dashboard threshold", de, "CLEAR"),
    ("FP33", "noreply@coolify.io deployment complete", de, "CLEAR"),
    ("FP34", "abuse@example.com is bouncing", de, "CLEAR"),
    ("FP35", "postmaster@test.invalid returned error", de, "CLEAR"),
    # Leere und Edge-Texte
    ("FP36", "", de, "CLEAR"),
    ("FP37", "   ", de, "CLEAR"),
    ("FP38", "a", de, "CLEAR"),
    ("FP39", "12345", de, "CLEAR"),
    ("FP40", "true", de, "CLEAR"),
])

# ── Echte Szenarien ──────────────────────────────────────────────────────────
total += suite("Echte Szenarien", [
    ("SZ01", "Sehr geehrter Herr Dr. Mueller, Ihre IBAN DE89370400440532013000 wurde hinterlegt. Vielen Dank.", de, "DETECTED", "IBAN"),
    ("SZ02", "Le dossier de Monsieur Dupont, ne le 15/03/1985, a ete transfere.", fr, "DETECTED", "PERSON_SALUTATION"),
    ("SZ03", "Meneer de Vries (BSN 111222333) heeft recht op toeslag.", nl, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("SZ04", "El paciente con DNI 12345678Z necesita cita con el especialista.", es, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("SZ05", "Il Codice Fiscale RSSMRA85M01H501Q risulta associato al seguente conto.", it, "DETECTED", "TAX_CODE"),
    ("SZ06", "Pan Kowalski (PESEL 44051401458) jest zapisany na wizyte.", pl, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("SZ07", "Frau Gruber, SVNR 1234 150385, ist fuer den 22.11. angemeldet.", at, "DETECTED", "SOCIAL_SECURITY_NUMBER"),
    ("SZ08", "Meneer Janssens (Rijksregisternummer 93.05.18-223.61) wordt verwacht.", be, "DETECTED", "PERSONAL_ID_NUMBER"),
    ("SZ09", "O Senhor Silva (NIF 123456789) esta inscrito no programa.", pt, "DETECTED", "TAX_ID"),
    ("SZ10", "Herr Lindqvist, personnummer 8503150438, har en bokning.", se, "DETECTED", "PERSONAL_ID_NUMBER"),
    # Laengere realistische Texte die CLEAR sein muessen
    ("SZ11", "die anwendung nutzt docker container mit traefik als reverse proxy. "
             "postgresql dient als datenbank, redis als cache. "
             "deployment erfolgt ueber coolify auf einem hetzner server.", de, "CLEAR"),
    ("SZ12", "Le serveur utilise nginx comme proxy inverse. La base de donnees "
             "PostgreSQL est configuree avec des replicas en lecture seule.", fr, "CLEAR"),
    ("SZ13", "npm install --save-dev jest @types/jest ts-jest && "
             "npx jest --coverage --watchAll=false", de, "CLEAR"),
    ("SZ14", "FROM python:3.12-slim\nWORKDIR /app\nCOPY requirements.txt .\n"
             "RUN pip install -r requirements.txt", de, "CLEAR"),
    ("SZ15", "CREATE TABLE users (\n  id SERIAL PRIMARY KEY,\n  "
             "email VARCHAR(255) NOT NULL,\n  created_at TIMESTAMP DEFAULT NOW()\n);", de, "CLEAR"),
    # Gemischte Sprachen mit PII
    ("SZ16", "Meeting mit Herr Mueller und Signora Bianchi am Donnerstag.", [de, it], "DETECTED", "PERSON_SALUTATION"),
    ("SZ17", "Factura para Don Rodriguez, NIF 123456789, enviada.", [es, pt], "DETECTED", "PERSON_SALUTATION"),
    ("SZ18", "Dear customer, your token ghp_ABCDEFghijKLMNopqrSTUVwxyz123456 has been revoked.", de, "DETECTED", "CREDENTIALS"),
    ("SZ19", "Kontakt: hans.mueller@firma.de, Steuer-ID 65 929 970 489", de, "DETECTED", "EMAIL"),
    ("SZ20", "Log entry: 2026-07-25T08:00:00Z user=admin action=deploy version=2.1.0", de, "CLEAR"),
])

# ── HTML-Entity-Normalisierung ───────────────────────────────────────────────
total += suite("HTML-Entity", [
    ("HE01", "Name: M&#252;ller, Hans", de, "DETECTED", "PERSON_FIELD"),
    ("HE02", "Sehr geehrter Herr M&#252;ller", de, "DETECTED", "PERSON_SALUTATION"),
    ("HE03", "Name: Sch&ouml;nberg, Luise", de, "DETECTED", "PERSON_FIELD"),
    ("HE04", "Mozartstra&szlig;e 42, Berlin", de, "REVIEW", "SUSPECTED_ADDRESS"),
    ("HE05", "Hallo Frau Gr&uuml;newald", de, "DETECTED", "PERSON_SALUTATION"),
    ("HE06", "Nom: Ren&eacute; Bont", fr, "DETECTED", "PERSON_FIELD"),
    ("HE07", "Se&ntilde;or Garc&iacute;a tiene cita", es, "CLEAR"),
    ("HE08", "&#60;script&#62;alert('xss')&#60;/script&#62;", de, "CLEAR"),
])

# ── Grenzwerte und Sonderfaelle ──────────────────────────────────────────────
total += suite("Grenzwerte", [
    ("GW01", "Herr A", de, "CLEAR"),
    ("GW02", "Herr Ab", de, "CLEAR"),
    ("GW03", "Herr Abc", de, "DETECTED", "PERSON_SALUTATION"),
    ("GW04", "DE89 3704 0044 0532 0130 00", de, "DETECTED", "IBAN"),
    ("GW05", "DE89370400440532013000", de, "DETECTED", "IBAN"),
    ("GW06", "Sehr geehrte Damen und Herren", de, "CLEAR"),
    ("GW07", "Hallo Team", de, "CLEAR"),
    ("GW08", "Lieber Kunde", de, "CLEAR"),
    ("GW09", "Liebe Kundin", de, "CLEAR"),
    ("GW10", "Telefon 0000-0000000", de, "CLEAR"),
    ("GW11", "Telefon 0000-0000001", de, "CLEAR"),
    ("GW12", "IBAN DE89370400440532013000 " * 3, de, "DETECTED", "IBAN"),
    ("GW13", "Name: Mustermann, Max; Name: Musterfrau, Erika", de, "DETECTED", "PERSON_FIELD"),
    ("GW14", "Herr Welt", de, "REVIEW", "SUSPECTED_NAME"),
    ("GW15", "Frau Leser", de, "REVIEW", "SUSPECTED_NAME"),
])

print(f"\n{'=' * 50}")
print(f"GESAMT: {total - fehler_gesamt}/{total} bestanden")

if fehler_gesamt:
    print(f"\n{fehler_gesamt} FEHLER!")
    sys.exit(1)
else:
    print("\nAlle Tests bestanden.")
