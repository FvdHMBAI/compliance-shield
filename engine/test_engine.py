"""Integrationstest fuer die modulare Engine -- alle 10 Laender + Extremfaelle."""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from klassifikation import pruefe
from laender import de, fr, nl, es, it, pl, at, be, pt, se

fehler_gesamt = 0


def test(nr, text, module, erwartete_stufe, erwartete_kat=None):
    global fehler_gesamt
    if not isinstance(module, list):
        module = [module]
    ergebnis = pruefe(text, module)
    ok = ergebnis["stufe"] == erwartete_stufe
    if erwartete_kat and ok:
        alle = ergebnis["sicher"] + ergebnis["pruefen"]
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

# ── Deutschland ──────────────────────────────────────────────────────────────
total += suite("Deutschland", [
    ("DE01", "Herr Mueller hat IBAN DE89370400440532013000", de, "SICHER", "IBAN"),
    ("DE02", "Steuer-ID: 65 929 970 489", de, "SICHER", "STEUER_ID"),
    ("DE03", "Sehr geehrter Herr Dr. Schmidt", de, "SICHER", "PERSON_ANREDE"),
    ("DE04", "Name: Mueller, Hans", de, "SICHER", "PERSON_FELD"),
    ("DE05", "geboren am 15.03.1985", de, "SICHER", "GEBURTSDATUM"),
    ("DE06", "Kennzeichen HH-AB 1234", de, "SICHER", "KFZ_KENNZEICHEN"),
    ("DE07", "Telefon 040 12345678", de, "SICHER", "TELEFON_DE"),
    ("DE08", "+49 40 12345678", de, "SICHER", "TELEFON_INTL"),
    ("DE09", "HRB 12345", de, "SICHER", "HANDELSREGISTER"),
    ("DE10", "Docker Container gestartet auf Port 3000", de, "FREI"),
    ("DE11", "SELECT * FROM profiles WHERE id = 42", de, "FREI"),
    ("DE12", "Version 2.1.0 deployed", de, "FREI"),
    ("DE13", "IBAN DE00000000000000000000", de, "FREI"),
    ("DE14", "Steuer-ID: 00 000 000 000", de, "FREI"),
    ("DE15", "Steuer-ID: 12 345 678 901", de, "FREI"),
    ("DE16", "0000-0000000", de, "FREI"),
    ("DE17", "Liebe Frau Prof. Berger", de, "SICHER", "PERSON_ANREDE"),
    ("DE18", "Vorname: Anna-Maria", de, "SICHER", "PERSON_FELD"),
    ("DE19", "geb. 01.01.2000", de, "SICHER", "GEBURTSDATUM"),
    ("DE20", "Kennzeichen B-XY 999", de, "SICHER", "KFZ_KENNZEICHEN"),
    ("DE21", "Sozialversicherung: 12150385K123", de, "SICHER", "SOZIALVERSICHERUNG"),
    ("DE22", "Personalausweis-Nr: T220001293", de, "SICHER", "AUSWEISNUMMER"),
    ("DE23", "Empfaenger: Weber, Christine", de, "SICHER", "PERSON_FELD"),
    ("DE24", "Geburtstag: 31/12/1999", de, "SICHER", "GEBURTSDATUM"),
    ("DE25", "Hallo Herr Meier", de, "PRUEFEN", "NAME_VERMUTET"),
    ("DE26", "Guten Tag Frau Schneider", de, "PRUEFEN", "NAME_VERMUTET"),
    ("DE27", "npm install webpack vite react", de, "FREI"),
    ("DE28", "git commit -m 'fix auth bug'", de, "FREI"),
    ("DE29", "ERROR: ENOENT /var/log/app.log", de, "FREI"),
    ("DE30", "CREATE TABLE users (id SERIAL PRIMARY KEY)", de, "FREI"),
    ("DE31", "traefik.http.routers.app.rule=Host(`example.com`)", de, "FREI"),
    ("DE32", "abc123def456ghi789jkl012mno345pqr", de, "FREI"),
])

# ── Frankreich ───────────────────────────────────────────────────────────────
total += suite("Frankreich", [
    ("FR01", "IBAN FR7630006000011234567890189", fr, "SICHER", "IBAN"),
    ("FR02", "Monsieur Dupont a un rendez-vous", fr, "SICHER", "PERSON_ANREDE"),
    ("FR03", "Madame Marie-Claire de la Fontaine", fr, "SICHER", "PERSON_ANREDE"),
    ("FR04", "Nom: Dupont, Jean-Pierre", fr, "SICHER", "PERSON_FELD"),
    ("FR05", "ne le 15/03/1985", fr, "SICHER", "GEBURTSDATUM"),
    ("FR06", "Telephone 01 23 45 67 89", fr, "SICHER", "TELEFON_FR"),
    ("FR07", "+33 1 23 45 67 89", fr, "SICHER", "TELEFON_INTL"),
    ("FR08", "SIRET 123 456 789 00012", fr, "SICHER", "SIRET"),
    ("FR09", "Docker Container demarre sur le port 3000", fr, "FREI"),
    ("FR10", "SELECT * FROM profiles WHERE id = 42", fr, "FREI"),
    ("FR11", "IBAN FR0000000000000000000000000", fr, "FREI"),
    ("FR12", "Docteur Lambert prescrit un traitement", fr, "SICHER", "PERSON_ANREDE"),
    ("FR13", "Cher Monsieur Beaumont", fr, "PRUEFEN", "NAME_VERMUTET"),
    ("FR14", "Prenom: Sophie", fr, "SICHER", "PERSON_FELD"),
    ("FR15", "date de naissance: 22/06/1990", fr, "SICHER", "GEBURTSDATUM"),
    ("FR16", "+33 6 12 34 56 78", fr, "SICHER", "TELEFON_INTL"),
    ("FR17", "Rue de Rivoli 55, 75001 Paris", fr, "SICHER", "CODE_POSTAL"),
    ("FR18", "git push origin main --force", fr, "FREI"),
    ("FR19", "nginx reverse proxy configuration", fr, "FREI"),
    ("FR20", "kubectl apply -f deployment.yaml", fr, "FREI"),
    ("FR21", "{{prenom}} {{nom}} inscrit", fr, "FREI"),
    ("FR22", "Author: Bot <bot@github.com>", fr, "FREI"),
])

# ── Niederlande ──────────────────────────────────────────────────────────────
total += suite("Niederlande", [
    ("NL01", "BSN: 111222333", nl, "SICHER", "BSN"),
    ("NL02", "Meneer de Vries heeft een afspraak", nl, "SICHER", "PERSON_ANREDE"),
    ("NL03", "Mevrouw van der Berg", nl, "SICHER", "PERSON_ANREDE"),
    ("NL04", "Naam: Jansen, Willem", nl, "SICHER", "PERSON_FELD"),
    ("NL05", "geboren op 15-03-1985", nl, "SICHER", "GEBURTSDATUM"),
    ("NL06", "Telefoon 020 1234567", nl, "SICHER", "TELEFON_NL"),
    ("NL07", "+31 20 1234567", nl, "SICHER", "TELEFON_INTL"),
    ("NL08", "Postcode 1012 AB Amsterdam", nl, "SICHER", "POSTCODE_NL"),
    ("NL09", "Docker Container gestart op poort 3000", nl, "FREI"),
    ("NL10", "SELECT * FROM profiles WHERE id = 42", nl, "FREI"),
    ("NL11", "BSN: 123456789", nl, "FREI"),
    ("NL12", "Geachte heer Bakker, uw diagnose is gereed", nl, "SICHER", "PERSON_ANREDE"),
    ("NL13", "Beste van den Heuvel", nl, "SICHER", "PERSON_ANREDE"),
    ("NL14", "Achternaam: Visser", nl, "SICHER", "PERSON_FELD"),
    ("NL15", "geboortedatum: 03-11-1978", nl, "SICHER", "GEBURTSDATUM"),
    ("NL16", "Postcode 2511 BT Den Haag", nl, "SICHER", "POSTCODE_NL"),
    ("NL17", "KvK: 12345678", nl, "SICHER", "KVK"),
    ("NL18", "INSERT INTO orders VALUES (1, 'test')", nl, "FREI"),
    ("NL19", "process.env.DATABASE_URL=postgres://...", nl, "FREI"),
    ("NL20", "Licensed under MIT, Copyright 2026", nl, "FREI"),
    ("NL21", "WARN  [pool] idle timeout reached", nl, "FREI"),
])

# ── Spanien ──────────────────────────────────────────────────────────────────
total += suite("Spanien", [
    ("ES01", "DNI: 12345678Z", es, "SICHER", "DNI"),
    ("ES02", "NIE: X1234567L", es, "SICHER", "NIE"),
    ("ES03", "Estimado Garcia tiene cita", es, "SICHER", "PERSON_ANREDE"),
    ("ES04", "Nombre: Lopez, Maria", es, "SICHER", "PERSON_FELD"),
    ("ES05", "nacido el 15/03/1985", es, "SICHER", "GEBURTSDATUM"),
    ("ES06", "Telefono 612 34 56 78", es, "SICHER", "TELEFON_ES"),
    ("ES07", "+34 612 34 56 78", es, "SICHER", "TELEFON_INTL"),
    ("ES08", "Docker Container iniciado en puerto 3000", es, "FREI"),
    ("ES09", "SELECT * FROM profiles WHERE id = 42", es, "FREI"),
    ("ES10", "DNI: 12345678A", es, "FREI"),
    ("ES11", "Calle Mayor 15, 28001 Madrid", es, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("ES12", "Don Rodriguez tiene diagnostico pendiente", es, "SICHER", "PERSON_ANREDE"),
    ("ES13", "Apellido: Fernandez", es, "SICHER", "PERSON_FELD"),
    ("ES14", "fecha de nacimiento: 01/01/2000", es, "SICHER", "GEBURTSDATUM"),
    ("ES15", "IBAN ES9121000418450200051332", es, "SICHER", "IBAN"),
    ("ES16", "NIE: Y1234567X", es, "SICHER", "NIE"),
    ("ES17", "CIF: B12345678", es, "SICHER", "CIF"),
    ("ES18", "Avenida de la Constitucion 3, 41001 Sevilla", es, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("ES19", "git rebase --continue", es, "FREI"),
    ("ES20", "Signed-off-by: Developer <dev@example.com>", es, "FREI"),
    ("ES21", "DEBUG  [auth] token expired at 1720000000", es, "FREI"),
])

# ── Italien ──────────────────────────────────────────────────────────────────
total += suite("Italien", [
    ("IT01", "Codice Fiscale: RSSMRA85M01H501Q", it, "SICHER", "CODICE_FISCALE"),
    ("IT02", "Gentile Rossi, il suo appuntamento", it, "SICHER", "PERSON_ANREDE"),
    ("IT03", "Signora Bianchi ha un colloquio", it, "SICHER", "PERSON_ANREDE"),
    ("IT04", "Nome: Ferrari, Giuseppe", it, "SICHER", "PERSON_FELD"),
    ("IT05", "nato il 15/03/1985", it, "SICHER", "GEBURTSDATUM"),
    ("IT06", "Telefono 02 12345678", it, "SICHER", "TELEFON_IT"),
    ("IT07", "+39 02 12345678", it, "SICHER", "TELEFON_INTL"),
    ("IT08", "Via Roma 42, 00100 Roma", it, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("IT09", "Docker Container avviato sulla porta 3000", it, "FREI"),
    ("IT10", "SELECT * FROM profiles WHERE id = 42", it, "FREI"),
    ("IT11", "CF: RSSMRA85M01H501A", it, "FREI"),
    ("IT12", "Dott. Colombo prescrive un trattamento", it, "SICHER", "PERSON_ANREDE"),
    ("IT13", "Piazza Garibaldi 7, Milano", it, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("IT14", "Cognome: Esposito", it, "SICHER", "PERSON_FELD"),
    ("IT15", "data di nascita: 22/11/1978", it, "SICHER", "GEBURTSDATUM"),
    ("IT16", "IBAN IT60X0542811101000000123456", it, "SICHER", "IBAN"),
    ("IT17", "Telefono +39 333 1234567", it, "SICHER", "TELEFON_INTL"),
    ("IT18", "Viale Europa 100, 00144 Roma", it, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("IT19", "npm run build && npm run deploy", it, "FREI"),
    ("IT20", "{{nome}} {{cognome}} registrato", it, "FREI"),
    ("IT21", "Co-Authored-By: CI Bot <ci@github.com>", it, "FREI"),
])

# ── Polen ────────────────────────────────────────────────────────────────────
total += suite("Polen", [
    ("PL01", "Pan Kowalski jest w biurze", pl, "SICHER", "PERSON_ANREDE"),
    ("PL02", "imie: Jan Nowak", pl, "SICHER", "PERSON_FELD"),
    ("PL03", "data urodzenia: 15.03.1985", pl, "SICHER", "GEBURTSDATUM"),
    ("PL04", "ul. Marszalkowska 12, 00-001 Warszawa", pl, "SICHER", "KOD_POCZTOWY"),
    ("PL05", "PL61109010140000071219812874", pl, "SICHER", "IBAN"),
    ("PL06", "+48 512 345 678", pl, "SICHER", "TELEFON_INTL"),
    ("PL07", "4111111111111111", pl, "SICHER", "KREDITKARTE"),
    ("PL08", "pacjent nr: 12345, diagnoza i leczenie", pl, "SICHER", "GESUNDHEIT_ZU_KENNUNG"),
    ("PL09", "NIP: 123-456-78-19", pl, "SICHER", "NIP"),
    ("PL10", "Docker nginx postgres deployment", pl, "FREI"),
    ("PL11", "Pani Wisniewska ma spotkanie", pl, "SICHER", "PERSON_ANREDE"),
    ("PL12", "nazwisko: Wojciechowski", pl, "SICHER", "PERSON_FELD"),
    ("PL13", "data urodzenia: 01.01.2000", pl, "SICHER", "GEBURTSDATUM"),
    ("PL14", "REGON: 123456785", pl, "SICHER", "REGON"),
    ("PL15", "22-600 Tomaszow Lubelski", pl, "SICHER", "KOD_POCZTOWY"),
    ("PL16", "kubernetes pod restart loop detected", pl, "FREI"),
    ("PL17", "UPDATE profiles SET role = 'admin'", pl, "FREI"),
    ("PL18", "${POSTGRES_PASSWORD} not set", pl, "FREI"),
    ("PL19", "PESEL 44051401458 jest poprawny", pl, "SICHER", "PESEL"),
    ("PL20", "Szanowny Panie Kowalczyk", pl, "SICHER", "PERSON_ANREDE"),
])

# ── Oesterreich ──────────────────────────────────────────────────────────────
total += suite("Oesterreich", [
    ("AT01", "Sehr geehrter Herr Huber", at, "SICHER", "PERSON_ANREDE"),
    ("AT02", "Name: Elisabeth Gruber", at, "SICHER", "PERSON_FELD"),
    ("AT03", "geboren am 22.11.1978", at, "SICHER", "GEBURTSDATUM"),
    ("AT04", "Mozartstrasse 5, 1010 Wien", at, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("AT05", "AT611904300234573201", at, "SICHER", "IBAN"),
    ("AT06", "+43 1 234 56 78", at, "SICHER", "TELEFON_INTL"),
    ("AT07", "ATU12345678", at, "SICHER", "UID"),
    ("AT08", "Patient nr: 98765, Diagnose Behandlung", at, "SICHER", "GESUNDHEIT_ZU_KENNUNG"),
    ("AT09", "Docker traefik coolify kubernetes", at, "FREI"),
    ("AT10", "Liebe Frau Mag. Steiner", at, "SICHER", "PERSON_ANREDE"),
    ("AT11", "Kontoinhaber: Franz Moser", at, "SICHER", "PERSON_FELD"),
    ("AT12", "Geburtsdatum: 05/08/1992", at, "SICHER", "GEBURTSDATUM"),
    ("AT13", "Linzerstrasse 22, 4020 Linz", at, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("AT14", "Steuernummer: 12-345/6789", at, "SICHER", "STEUERNUMMER"),
    ("AT15", "SVNR: 1234 150385", at, "SICHER", "SVNR"),
    ("AT16", "Reisepass: P1234567", at, "SICHER", "REISEPASS"),
    ("AT17", "Herr Dipl.-Ing. Wagner", at, "SICHER", "PERSON_ANREDE"),
    ("AT18", "SELECT count(*) FROM events WHERE type = 'click'", at, "FREI"),
    ("AT19", "redis-cli SET session:abc123 '{}'", at, "FREI"),
    ("AT20", "All rights reserved. Copyright 2026", at, "FREI"),
])

# ── Belgien ──────────────────────────────────────────────────────────────────
total += suite("Belgien", [
    ("BE01", "Meneer Janssens uit Brussel", be, "SICHER", "PERSON_ANREDE"),
    ("BE02", "Monsieur Dupont de Bruxelles", be, "SICHER", "PERSON_ANREDE"),
    ("BE03", "nom: Pierre Lambert", be, "SICHER", "PERSON_FELD"),
    ("BE04", "geboren op 05/08/1992", be, "SICHER", "GEBURTSDATUM"),
    ("BE05", "BE68539007547034", be, "SICHER", "IBAN"),
    ("BE06", "+32 2 345 67 89", be, "SICHER", "TELEFON_INTL"),
    ("BE07", "93.05.18-223.61", be, "SICHER", "RIJKSREGISTER"),
    ("BE08", "patient nr: 77331, diagnose en behandeling", be, "SICHER", "GESUNDHEIT_ZU_KENNUNG"),
    ("BE09", "Docker nginx postgres", be, "FREI"),
    ("BE10", "Mevrouw Peeters heeft een afspraak", be, "SICHER", "PERSON_ANREDE"),
    ("BE11", "naam: Wouter Maes", be, "SICHER", "PERSON_FELD"),
    ("BE12", "ne le 12/04/1990", be, "SICHER", "GEBURTSDATUM"),
    ("BE13", "Ondernemingsnummer: 0123.456.789", be, "SICHER", "ONDERNEMINGSNUMMER"),
    ("BE14", "Identiteitskaart: 123-1234567-12", be, "SICHER", "IDENTITEITSKAART"),
    ("BE15", "Avenue Louise 100, 1050 Bruxelles", be, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("BE16", "Signed-off-by: CI Bot <ci@github.com>", be, "FREI"),
    ("BE17", "ERROR: connection refused 127.0.0.1:5432", be, "FREI"),
    ("BE18", "93.05.18-223.99", be, "FREI"),
    ("BE19", "Geachte heer Claes", be, "SICHER", "PERSON_ANREDE"),
])

# ── Portugal ─────────────────────────────────────────────────────────────────
total += suite("Portugal", [
    ("PT01", "Senhor Silva, bom dia", pt, "SICHER", "PERSON_ANREDE"),
    ("PT02", "nome: Maria Santos", pt, "SICHER", "PERSON_FELD"),
    ("PT03", "data de nascimento: 12/04/1990", pt, "SICHER", "GEBURTSDATUM"),
    ("PT04", "Rua Augusta 234, 1100-053 Lisboa", pt, "SICHER", "CODIGO_POSTAL"),
    ("PT05", "PT50000201231234567890154", pt, "SICHER", "IBAN"),
    ("PT06", "+351 912 345 678", pt, "SICHER", "TELEFON_INTL"),
    ("PT07", "NIF: 123456789", pt, "SICHER", "NIF"),
    ("PT08", "paciente n. 55443, diagnostico e tratamento", pt, "SICHER", "GESUNDHEIT_ZU_KENNUNG"),
    ("PT09", "Docker kubernetes redis", pt, "FREI"),
    ("PT10", "Senhora Ferreira marcou consulta", pt, "SICHER", "PERSON_ANREDE"),
    ("PT11", "apelido: Oliveira", pt, "SICHER", "PERSON_FELD"),
    ("PT12", "nascido em 01/01/2000", pt, "SICHER", "GEBURTSDATUM"),
    ("PT13", "4000-123 Porto", pt, "SICHER", "CODIGO_POSTAL"),
    ("PT14", "Passaporte: AA123456", pt, "SICHER", "PASSAPORTE"),
    ("PT15", "NIF: 123456780", pt, "FREI"),
    ("PT16", "git merge --no-ff feature/auth", pt, "FREI"),
    ("PT17", "DEBUG  [pool] connection reset", pt, "FREI"),
    ("PT18", "{{nome_completo}} registado com sucesso", pt, "FREI"),
    ("PT19", "Doutor Rodrigues prescreveu medicamento", pt, "PRUEFEN", "NAME_VERMUTET"),
])

# ── Schweden ─────────────────────────────────────────────────────────────────
total += suite("Schweden", [
    ("SE01", "Herr Lindqvist, vi har ett moete", se, "SICHER", "PERSON_ANREDE"),
    ("SE02", "namn: Erik Johansson", se, "SICHER", "PERSON_FELD"),
    ("SE03", "fodd 15/03/1985", se, "SICHER", "GEBURTSDATUM"),
    ("SE04", "SE3550000000054910000003", se, "SICHER", "IBAN"),
    ("SE05", "+46 8 123 45 67", se, "SICHER", "TELEFON_INTL"),
    ("SE06", "medlem nr: 12345, diagnos och behandling", se, "SICHER", "GESUNDHEIT_ZU_KENNUNG"),
    ("SE07", "Docker nginx traefik", se, "FREI"),
    ("SE08", "Fru Andersson har bokat tid", se, "SICHER", "PERSON_ANREDE"),
    ("SE09", "efternamn: Karlsson", se, "SICHER", "PERSON_FELD"),
    ("SE10", "fodelsedatum: 22/11/1978", se, "SICHER", "GEBURTSDATUM"),
    ("SE11", "Postnummer 114 55 Stockholm", se, "SICHER", "POSTNUMMER"),
    ("SE12", "Personnummer: 8503150438", se, "SICHER", "PERSONNUMMER"),
    ("SE13", "Organisationsnummer: 5561234567", se, "SICHER", "ORGANISATIONSNUMMER"),
    ("SE14", "Birger Jarlsgatan 10, Stockholm", se, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("SE15", "UPDATE logs SET status = 'done'", se, "FREI"),
    ("SE16", "<username> har loggat in", se, "FREI"),
    ("SE17", "SPDX-License-Identifier: Apache-2.0", se, "FREI"),
    ("SE18", "Doktor Nilsson ordinerar behandling", se, "PRUEFEN", "NAME_VERMUTET"),
])

# ── Multi-Land ───────────────────────────────────────────────────────────────
total += suite("Multi-Land", [
    ("ML01", "Herr Mueller und Monsieur Dupont", [de, fr], "SICHER", "PERSON_ANREDE"),
    ("ML02", "IBAN DE89370400440532013000 und FR7630006000011234567890189", [de, fr], "SICHER", "IBAN"),
    ("ML03", "Docker nginx traefik deployment", [de, fr, nl, es, it], "FREI"),
    ("ML04", "Meneer Jansen, Signore Rossi und Herr Mueller", [de, nl, it], "SICHER", "PERSON_ANREDE"),
    ("ML05", "geboren am 15.03.1985, ne le 20/06/1990, nacido el 01/01/2000", [de, fr, es], "SICHER", "GEBURTSDATUM"),
    ("ML06", "BSN 111222333, DNI 12345678Z", [nl, es], "SICHER", "BSN"),
    ("ML07", "SELECT version(); CREATE TABLE test; INSERT INTO logs", [de, fr, nl, es, it], "FREI"),
    ("ML08", "Pan Kowalski und Herr Mueller", [pl, de], "SICHER", "PERSON_ANREDE"),
    ("ML09", "AT611904300234573201 und BE68539007547034", [at, be], "SICHER", "IBAN"),
    ("ML10", "Docker nginx traefik redis postgres", [de, pl, at, be, pt, se], "FREI"),
    ("ML11", "Senhor Silva, Herr Lindqvist, Pan Nowak", [pt, se, pl], "SICHER", "PERSON_ANREDE"),
    ("ML12", "PESEL 44051401458 und NIF 123456789", [pl, pt], "SICHER", "PESEL"),
    ("ML13", "Personnummer 8503150438 und DNI 12345678Z", [se, es], "SICHER", "PERSONNUMMER"),
    ("ML14", "git push origin develop --force", [de, fr, nl, es, it, pl, at, be, pt, se], "FREI"),
    ("ML15", "Frau Gruber, Signora Bianchi en Mevrouw Peeters", [at, it, be], "SICHER", "PERSON_ANREDE"),
    ("ML16", "kubectl get pods -n production", [de, fr, nl, es, it, pl, at, be, pt, se], "FREI"),
    ("ML17", "IBAN DE89370400440532013000 met NIF 123456789 en BSN 111222333", [de, pt, nl], "SICHER", "IBAN"),
    ("ML18", "Name: Dupont und PESEL 44051401458", [fr, pl], "SICHER", "PESEL"),
])

# ── Engine (sprachuebergreifend) ─────────────────────────────────────────────
total += suite("Engine (sprachuebergreifend)", [
    ("EN01", "user@example.com schickt eine Nachricht", de, "FREI"),
    ("EN02", "hans.mueller@firma.de", de, "SICHER", "EMAIL"),
    ("EN03", "noreply@company.com", de, "FREI"),
    ("EN04", "support@supabase.io", de, "FREI"),
    ("EN05", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U", de, "SICHER", "JWT"),
    ("EN06", "password=s3cur3_p4ssw0rd!", de, "SICHER", "ZUGANGSDATEN"),
    ("EN07", "password=changeme", de, "FREI"),
    ("EN08", "process.env.DATABASE_URL", de, "FREI"),
    ("EN09", "Author: Bot <bot@github.com>", de, "FREI"),
    ("EN10", "{{username}} hat sich angemeldet", de, "FREI"),
    ("EN11", "Licensed under MIT, Copyright 2026", de, "FREI"),
    ("EN12", "Name: M&#252;ller, Hans", de, "SICHER", "PERSON_FELD"),
    ("EN13", "ghp_ABCDEFghijKLMNopqrSTUVwxyz123456", de, "SICHER", "ZUGANGSDATEN"),
    ("EN14", "sk_live_ABCDEFGHIJKLMNOPQRSTUVWX", de, "SICHER", "ZUGANGSDATEN"),
    ("EN15", "do-not-reply@service.com hat geantwortet", de, "FREI"),
    ("EN16", "bot@gitlab.com merged PR #42", de, "FREI"),
    ("EN17", "mailer-daemon@mail.example.com", de, "FREI"),
    ("EN18", "info@mueller-consulting.de", de, "SICHER", "EMAIL"),
    ("EN19", "api_key=placeholder", de, "FREI"),
    ("EN20", "secret=your_secret_here", de, "FREI"),
    ("EN21", "token=abc123def456ghi789jkl", de, "SICHER", "ZUGANGSDATEN"),
    ("EN22", "gho_ABCDEFGHIJKLMNOPQRSTUVWXYZ1234", de, "SICHER", "ZUGANGSDATEN"),
    ("EN23", "pk_test_ABCDEFGHIJKLMNOPQRSTUVWXYZab", de, "SICHER", "ZUGANGSDATEN"),
    ("EN24", "AKIAIOSFODNN7EXAMPLEKEY12345678", de, "SICHER", "ZUGANGSDATEN"),
    ("EN25", "xoxb-123456789012-1234567890123-ABCDEFGHIJKLMNOPQRSTUV", de, "SICHER", "ZUGANGSDATEN"),
    ("EN26", "contact@startup-gmbh.de erreichbar", de, "SICHER", "EMAIL"),
    ("EN27", "admin@localhost ist nicht erreichbar", de, "FREI"),
    ("EN28", "postmaster@example.com bouncte", de, "FREI"),
    ("EN29", "secret=XXXXXXXX", de, "FREI"),
    ("EN30", "pass=dummy", de, "FREI"),
])

# ── Validator-Stress ─────────────────────────────────────────────────────────
total += suite("Validator-Stress", [
    # Luhn
    ("VS01", "4111111111111111", de, "SICHER", "KREDITKARTE"),
    ("VS02", "4111111111111112", de, "FREI"),
    ("VS03", "5500000000000004", de, "SICHER", "KREDITKARTE"),
    ("VS04", "340000000000009", de, "SICHER", "KREDITKARTE"),
    ("VS05", "5500000000000005", de, "FREI"),
    ("VS06", "6011000000000004", de, "SICHER", "KREDITKARTE"),
    ("VS07", "4222222222222220", de, "SICHER", "KREDITKARTE"),
    # IBAN verschiedene Laender
    ("VS08", "NL91ABNA0417164300", nl, "SICHER", "IBAN"),
    ("VS09", "ES9121000418450200051332", es, "SICHER", "IBAN"),
    ("VS10", "IT60X0542811101000000123456", it, "SICHER", "IBAN"),
    ("VS11", "NL00ABNA0000000000", nl, "FREI"),
    ("VS12", "DE00370400440532013000", de, "FREI"),
    ("VS13", "FR0000000000000000000000000", fr, "FREI"),
    ("VS14", "AT000000000000000000", at, "FREI"),
    ("VS15", "BE00000000000000", be, "FREI"),
    ("VS16", "PT50000000000000000000000", pt, "FREI"),
    ("VS17", "SE0000000000000000000000", se, "FREI"),
    ("VS18", "PL00000000000000000000000000", pl, "FREI"),
    # DNI Pruefziffer
    ("VS19", "00000000T", es, "SICHER", "DNI"),
    ("VS20", "00000001R", es, "SICHER", "DNI"),
    ("VS21", "00000001T", es, "FREI"),
    ("VS22", "99999999R", es, "SICHER", "DNI"),
    ("VS23", "99999999A", es, "FREI"),
    ("VS24", "00000022E", es, "SICHER", "DNI"),
    # NIE
    ("VS25", "Y1234567X", es, "SICHER", "NIE"),
    ("VS26", "Z1234567R", es, "SICHER", "NIE"),
    ("VS27", "X0000000T", es, "SICHER", "NIE"),
    ("VS28", "X0000000A", es, "FREI"),
    # BSN Elfproef
    ("VS29", "000000000", nl, "FREI"),
    ("VS30", "999999999", nl, "FREI"),
    ("VS31", "111222333", nl, "SICHER", "BSN"),
    ("VS32", "111222334", nl, "FREI"),
    ("VS33", "247594878", nl, "SICHER", "BSN"),
    ("VS34", "247594879", nl, "FREI"),
    # PESEL Pruefziffer
    ("VS35", "44051401458", pl, "SICHER", "PESEL"),
    ("VS36", "PESEL: 44051401459", pl, "SICHER", "TELEFON_PL"),
    ("VS37", "02270100004", pl, "SICHER", "PESEL"),
    ("VS38", "PESEL: 02270100005", pl, "SICHER", "TELEFON_PL"),
    # NIP
    ("VS39", "NIP: 1234563218", pl, "SICHER", "NIP"),
    ("VS40", "NIP: 1234563219", pl, "FREI"),
    ("VS41", "NIP: 7681284053", pl, "SICHER", "NIP"),
    ("VS42", "NIP: 7681284054", pl, "FREI"),
    # Rijksregister Mod97
    ("VS43", "93.05.18-223.61", be, "SICHER", "RIJKSREGISTER"),
    ("VS44", "93.05.18-223.99", be, "FREI"),
    ("VS45", "85.01.15-001.80", be, "SICHER", "RIJKSREGISTER"),
    ("VS46", "85.01.15-001.81", be, "FREI"),
    # NIF Portugal
    ("VS47", "NIF: 123456789", pt, "SICHER", "NIF"),
    ("VS48", "NIF: 123456780", pt, "FREI"),
    ("VS49", "NIF: 999999990", pt, "SICHER", "NIF"),
    ("VS50", "NIF: 999999991", pt, "FREI"),
    # Personnummer Luhn
    ("VS51", "8503150438", se, "SICHER", "PERSONNUMMER"),
    ("VS52", "8503150439", se, "FREI"),
    ("VS53", "9501011234", se, "SICHER", "PERSONNUMMER"),
    ("VS54", "9501011235", se, "FREI"),
    # Codice Fiscale Italien
    ("VS55", "RSSMRA85M01H501Q", it, "SICHER", "CODICE_FISCALE"),
    ("VS56", "RSSMRA85M01H501A", it, "FREI"),
])

# ── False-Positive-Resistenz ─────────────────────────────────────────────────
total += suite("False-Positive-Resistenz", [
    # Technische Texte die wie PII aussehen koennten
    ("FP01", "server version 15.03.1985 released", de, "FREI"),
    ("FP02", "port 8042 is already in use", de, "FREI"),
    ("FP03", "Container ID abc123def456 running", de, "FREI"),
    ("FP04", "Build #12345 passed in 0.3ms", de, "FREI"),
    ("FP05", "hash: a1b2c3d4e5f6a7b8c9d0e1f2a3b4", de, "FREI"),
    ("FP06", "Timeout after 40123456 nanoseconds", de, "FREI"),
    ("FP07", "WARN  [2026-07-25T10:30:00Z] pool exhausted", de, "FREI"),
    ("FP08", "config.port=8042 config.host=0.0.0.0", de, "FREI"),
    # Template-Variablen und Code
    ("FP09", "Hallo {{vorname}} {{nachname}}", de, "FREI"),
    ("FP10", "$user_name hat sich eingeloggt", de, "FREI"),
    ("FP11", "<Vorname> <Nachname> einsetzen", de, "FREI"),
    ("FP12", "password=${DATABASE_PASSWORD}", de, "FREI"),
    ("FP13", "const name = process.env.USER_NAME", de, "FREI"),
    ("FP14", "os.environ['SECRET_KEY'] = 'test'", de, "FREI"),
    ("FP15", "%username% angemeldet am %date%", de, "FREI"),
    # Git und CI Ausgaben
    ("FP16", "Author: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>", de, "FREI"),
    ("FP17", "Committer: GitHub <noreply@github.com>", de, "FREI"),
    ("FP18", "Signed-off-by: CI Pipeline <ci@company.invalid>", de, "FREI"),
    # Lizenzen
    ("FP19", "Copyright (c) 2026 The Authors. Licensed under Apache-2.0", de, "FREI"),
    ("FP20", "All rights reserved. SPDX-License-Identifier: MIT", de, "FREI"),
    # SQL und Maschinentext
    ("FP21", "INSERT INTO events (user_id, type) VALUES (42, 'click')", de, "FREI"),
    ("FP22", "DELETE FROM sessions WHERE expires_at < NOW()", de, "FREI"),
    ("FP23", "[INFO] 2026-07-25T08:00:00.000Z Server started", de, "FREI"),
    ("FP24", "ERROR: ECONNREFUSED 127.0.0.1:5432", de, "FREI"),
    # Platzhalter-Secrets
    ("FP25", "api_key=replace_with_your_key", de, "FREI"),
    ("FP26", "secret=undefined", de, "FREI"),
    ("FP27", "password=test_secret", de, "FREI"),
    ("FP28", "token=none", de, "FREI"),
    ("FP29", "pass=beispiel", de, "FREI"),
    ("FP30", "pwd=your_password_here", de, "FREI"),
    # Vendor-E-Mails
    ("FP31", "support@docker.com sent a notification", de, "FREI"),
    ("FP32", "alerts@grafana.com dashboard threshold", de, "FREI"),
    ("FP33", "noreply@coolify.io deployment complete", de, "FREI"),
    ("FP34", "abuse@example.com is bouncing", de, "FREI"),
    ("FP35", "postmaster@test.invalid returned error", de, "FREI"),
    # Leere und Edge-Texte
    ("FP36", "", de, "FREI"),
    ("FP37", "   ", de, "FREI"),
    ("FP38", "a", de, "FREI"),
    ("FP39", "12345", de, "FREI"),
    ("FP40", "true", de, "FREI"),
])

# ── Echte Szenarien ──────────────────────────────────────────────────────────
total += suite("Echte Szenarien", [
    ("SZ01", "Sehr geehrter Herr Dr. Mueller, Ihre IBAN DE89370400440532013000 wurde hinterlegt. Vielen Dank.", de, "SICHER", "IBAN"),
    ("SZ02", "Le dossier de Monsieur Dupont, ne le 15/03/1985, a ete transfere.", fr, "SICHER", "PERSON_ANREDE"),
    ("SZ03", "Meneer de Vries (BSN 111222333) heeft recht op toeslag.", nl, "SICHER", "BSN"),
    ("SZ04", "El paciente con DNI 12345678Z necesita cita con el especialista.", es, "SICHER", "DNI"),
    ("SZ05", "Il Codice Fiscale RSSMRA85M01H501Q risulta associato al seguente conto.", it, "SICHER", "CODICE_FISCALE"),
    ("SZ06", "Pan Kowalski (PESEL 44051401458) jest zapisany na wizyte.", pl, "SICHER", "PESEL"),
    ("SZ07", "Frau Gruber, SVNR 1234 150385, ist fuer den 22.11. angemeldet.", at, "SICHER", "SVNR"),
    ("SZ08", "Meneer Janssens (Rijksregisternummer 93.05.18-223.61) wordt verwacht.", be, "SICHER", "RIJKSREGISTER"),
    ("SZ09", "O Senhor Silva (NIF 123456789) esta inscrito no programa.", pt, "SICHER", "NIF"),
    ("SZ10", "Herr Lindqvist, personnummer 8503150438, har en bokning.", se, "SICHER", "PERSONNUMMER"),
    # Laengere realistische Texte die FREI sein muessen
    ("SZ11", "die anwendung nutzt docker container mit traefik als reverse proxy. "
             "postgresql dient als datenbank, redis als cache. "
             "deployment erfolgt ueber coolify auf einem hetzner server.", de, "FREI"),
    ("SZ12", "Le serveur utilise nginx comme proxy inverse. La base de donnees "
             "PostgreSQL est configuree avec des replicas en lecture seule.", fr, "FREI"),
    ("SZ13", "npm install --save-dev jest @types/jest ts-jest && "
             "npx jest --coverage --watchAll=false", de, "FREI"),
    ("SZ14", "FROM python:3.12-slim\nWORKDIR /app\nCOPY requirements.txt .\n"
             "RUN pip install -r requirements.txt", de, "FREI"),
    ("SZ15", "CREATE TABLE users (\n  id SERIAL PRIMARY KEY,\n  "
             "email VARCHAR(255) NOT NULL,\n  created_at TIMESTAMP DEFAULT NOW()\n);", de, "FREI"),
    # Gemischte Sprachen mit PII
    ("SZ16", "Meeting mit Herr Mueller und Signora Bianchi am Donnerstag.", [de, it], "SICHER", "PERSON_ANREDE"),
    ("SZ17", "Factura para Don Rodriguez, NIF 123456789, enviada.", [es, pt], "SICHER", "PERSON_ANREDE"),
    ("SZ18", "Dear customer, your token ghp_ABCDEFghijKLMNopqrSTUVwxyz123456 has been revoked.", de, "SICHER", "ZUGANGSDATEN"),
    ("SZ19", "Kontakt: hans.mueller@firma.de, Steuer-ID 65 929 970 489", de, "SICHER", "EMAIL"),
    ("SZ20", "Log entry: 2026-07-25T08:00:00Z user=admin action=deploy version=2.1.0", de, "FREI"),
])

# ── HTML-Entity-Normalisierung ───────────────────────────────────────────────
total += suite("HTML-Entity", [
    ("HE01", "Name: M&#252;ller, Hans", de, "SICHER", "PERSON_FELD"),
    ("HE02", "Sehr geehrter Herr M&#252;ller", de, "PRUEFEN", "NAME_VERMUTET"),
    ("HE03", "Name: Sch&ouml;nberg, Luise", de, "SICHER", "PERSON_FELD"),
    ("HE04", "Mozartstra&szlig;e 42, Berlin", de, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("HE05", "Hallo Frau Gr&uuml;newald", de, "PRUEFEN", "NAME_VERMUTET"),
    ("HE06", "Nom: Ren&eacute; Bont", fr, "SICHER", "PERSON_FELD"),
    ("HE07", "Se&ntilde;or Garc&iacute;a tiene cita", es, "FREI"),
    ("HE08", "&#60;script&#62;alert('xss')&#60;/script&#62;", de, "FREI"),
])

# ── Grenzwerte und Sonderfaelle ──────────────────────────────────────────────
total += suite("Grenzwerte", [
    ("GW01", "Herr A", de, "FREI"),
    ("GW02", "Herr Ab", de, "FREI"),
    ("GW03", "Herr Abc", de, "SICHER", "PERSON_ANREDE"),
    ("GW04", "DE89 3704 0044 0532 0130 00", de, "SICHER", "IBAN"),
    ("GW05", "DE89370400440532013000", de, "SICHER", "IBAN"),
    ("GW06", "Sehr geehrte Damen und Herren", de, "FREI"),
    ("GW07", "Hallo Team", de, "PRUEFEN", "NAME_VERMUTET"),
    ("GW08", "Lieber Kunde", de, "PRUEFEN", "NAME_VERMUTET"),
    ("GW09", "Liebe Kundin", de, "PRUEFEN", "NAME_VERMUTET"),
    ("GW10", "Telefon 0000-0000000", de, "FREI"),
    ("GW11", "Telefon 0000-0000001", de, "FREI"),
    ("GW12", "IBAN DE89370400440532013000 " * 3, de, "SICHER", "IBAN"),
    ("GW13", "Name: Mustermann, Max; Name: Musterfrau, Erika", de, "SICHER", "PERSON_FELD"),
    ("GW14", "Herr Welt", de, "PRUEFEN", "NAME_VERMUTET"),
    ("GW15", "Frau Leser", de, "PRUEFEN", "NAME_VERMUTET"),
])

print(f"\n{'=' * 50}")
print(f"GESAMT: {total - fehler_gesamt}/{total} bestanden")

if fehler_gesamt:
    print(f"\n{fehler_gesamt} FEHLER!")
    sys.exit(1)
else:
    print("\nAlle Tests bestanden.")
