"""Integrationstest fuer die modulare Engine -- alle 5 Laender + Extremfaelle."""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from klassifikation import pruefe
from laender import de, fr, nl, es, it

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
    # Validator-Tests: ungueltige Formate muessen FREI sein
    ("DE13", "IBAN DE00000000000000000000", de, "FREI"),  # Mod97 fail
    ("DE14", "Steuer-ID: 00 000 000 000", de, "FREI"),  # fuehrende 0
    ("DE15", "Steuer-ID: 12 345 678 901", de, "FREI"),  # Ziffernhaeufigkeit fail
    ("DE16", "0000-0000000", de, "FREI"),  # Triviale Telefonnummer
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
    ("FR11", "IBAN FR0000000000000000000000000", fr, "FREI"),  # Mod97 fail
    ("FR12", "Docteur Lambert prescrit un traitement", fr, "SICHER", "PERSON_ANREDE"),
])

# ── Niederlande ──────────────────────────────────────────────────────────────
total += suite("Niederlande", [
    # BSN mit gueltigem Elfproef: 111222333 -> 1*9+1*8+1*7+2*6+2*5+2*4+3*3+3*2+3*(-1) = 9+8+7+12+10+8+9+6-3 = 66, 66%11=0 ✓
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
    # BSN Elfproef fail: 123456789 -> 1*9+2*8+3*7+4*6+5*5+6*4+7*3+8*2+9*(-1) = 9+16+21+24+25+24+21+16-9 = 147, 147%11=4 ≠ 0
    ("NL11", "BSN: 123456789", nl, "FREI"),
    ("NL12", "Geachte heer Bakker, uw diagnose is gereed", nl, "SICHER", "PERSON_ANREDE"),
    # Tussenvoegsels: van, de, van der
    ("NL13", "Beste van den Heuvel", nl, "SICHER", "PERSON_ANREDE"),
])

# ── Spanien ──────────────────────────────────────────────────────────────────
total += suite("Spanien", [
    # DNI: 12345678Z -> 12345678 % 23 = 14 -> Z ✓
    ("ES01", "DNI: 12345678Z", es, "SICHER", "DNI"),
    # NIE: X1234567L -> 01234567 % 23 = 1234567%23 = 1234567 - 53*23280 = 1234567-1233840 = 727, 727%23 = 727-31*23 = 727-713 = 14 -> Z? Nein.
    # Lass mich korrekt rechnen: 1234567 % 23: 1234567 / 23 = 53676.8..., 53676*23 = 1234548, 1234567-1234548 = 19 -> L ✓ (L=19 in der Tabelle? TRWAGMYFPDXBNJZSQVHLCKE -> T=0,R=1,...,L=19. Ja!)
    # Aber wait: X -> 0, so number = 01234567 = 1234567. 1234567%23=19, letter at 19 is L. Let me verify: T(0)R(1)W(2)A(3)G(4)M(5)Y(6)F(7)P(8)D(9)X(10)B(11)N(12)J(13)Z(14)S(15)Q(16)V(17)H(18)L(19)C(20)K(21)E(22). Yes, L=19. ✓
    ("ES02", "NIE: X1234567L", es, "SICHER", "NIE"),
    ("ES03", "Estimado Garcia tiene cita", es, "SICHER", "PERSON_ANREDE"),
    ("ES04", "Nombre: Lopez, Maria", es, "SICHER", "PERSON_FELD"),
    ("ES05", "nacido el 15/03/1985", es, "SICHER", "GEBURTSDATUM"),
    ("ES06", "Telefono 612 34 56 78", es, "SICHER", "TELEFON_ES"),
    ("ES07", "+34 612 34 56 78", es, "SICHER", "TELEFON_INTL"),
    ("ES08", "Docker Container iniciado en puerto 3000", es, "FREI"),
    ("ES09", "SELECT * FROM profiles WHERE id = 42", es, "FREI"),
    # DNI mit falscher Pruefziffer
    ("ES10", "DNI: 12345678A", es, "FREI"),  # 12345678%23=14->Z, nicht A
    ("ES11", "Calle Mayor 15, 28001 Madrid", es, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
    ("ES12", "Don Rodriguez tiene diagnostico pendiente", es, "SICHER", "PERSON_ANREDE"),
])

# ── Italien ──────────────────────────────────────────────────────────────────
total += suite("Italien", [
    # Codice Fiscale: RSSMRA85M01H501U (valido di test)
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
    # Codice Fiscale mit falschem Check
    ("IT11", "CF: RSSMRA85M01H501A", it, "FREI"),  # Check A statt Q
    ("IT12", "Dott. Colombo prescrive un trattamento", it, "SICHER", "PERSON_ANREDE"),
    ("IT13", "Piazza Garibaldi 7, Milano", it, "PRUEFEN", "ANSCHRIFT_VERMUTET"),
])

# ── Multi-Land ───────────────────────────────────────────────────────────────
total += suite("Multi-Land (alle 5)", [
    ("ML01", "Herr Mueller und Monsieur Dupont", [de, fr], "SICHER", "PERSON_ANREDE"),
    ("ML02", "IBAN DE89370400440532013000 und FR7630006000011234567890189", [de, fr], "SICHER", "IBAN"),
    ("ML03", "Docker nginx traefik deployment", [de, fr, nl, es, it], "FREI"),
    ("ML04", "Meneer Jansen, Signore Rossi und Herr Mueller", [de, nl, it], "SICHER", "PERSON_ANREDE"),
    ("ML05", "geboren am 15.03.1985, ne le 20/06/1990, nacido el 01/01/2000", [de, fr, es], "SICHER", "GEBURTSDATUM"),
    ("ML06", "BSN 111222333, DNI 12345678Z", [nl, es], "SICHER", "BSN"),
    ("ML07", "SELECT version(); CREATE TABLE test; INSERT INTO logs", [de, fr, nl, es, it], "FREI"),
])

# ── Sprachuebergreifend (Engine-Tests) ───────────────────────────────────────
total += suite("Engine (sprachuebergreifend)", [
    ("EN01", "user@example.com schickt eine Nachricht", de, "FREI"),  # noreply/example domain
    ("EN02", "hans.mueller@firma.de", de, "SICHER", "EMAIL"),
    ("EN03", "noreply@company.com", de, "FREI"),  # noreply
    ("EN04", "support@supabase.io", de, "FREI"),  # vendor domain
    ("EN05", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U", de, "SICHER", "JWT"),
    ("EN06", "password=s3cur3_p4ssw0rd!", de, "SICHER", "ZUGANGSDATEN"),
    ("EN07", "password=changeme", de, "FREI"),  # Platzhalter
    ("EN08", "process.env.DATABASE_URL", de, "FREI"),  # Code-Wert
    ("EN09", "Author: Bot <bot@github.com>", de, "FREI"),  # Git-Meta
    ("EN10", "{{username}} hat sich angemeldet", de, "FREI"),  # Vorlage
    ("EN11", "Licensed under MIT, Copyright 2026", de, "FREI"),  # Lizenz
    # HTML-Entity Normalisierung
    ("EN12", "Name: M&#252;ller, Hans", de, "SICHER", "PERSON_FELD"),
    # Bekannte Secrets
    ("EN13", "ghp_ABCDEFghijKLMNopqrSTUVwxyz123456", de, "SICHER", "ZUGANGSDATEN"),
    ("EN14", "sk_live_ABCDEFGHIJKLMNOPQRSTUVWX", de, "SICHER", "ZUGANGSDATEN"),
])

# ── Validator-Stress ─────────────────────────────────────────────────────────
total += suite("Validator-Stress", [
    # Luhn
    ("VS01", "4111111111111111", de, "SICHER", "KREDITKARTE"),  # Test-Visa, Luhn ok
    ("VS02", "4111111111111112", de, "FREI"),  # Luhn fail
    # IBAN verschiedene Laender
    ("VS03", "NL91ABNA0417164300", nl, "SICHER", "IBAN"),  # Gueltige NL IBAN
    ("VS04", "ES9121000418450200051332", es, "SICHER", "IBAN"),  # Gueltige ES IBAN
    ("VS05", "IT60X0542811101000000123456", it, "SICHER", "IBAN"),  # Gueltige IT IBAN
    ("VS06", "NL00ABNA0000000000", nl, "FREI"),  # Mod97 fail
    # DNI Pruefziffer
    ("VS07", "00000000T", es, "SICHER", "DNI"),  # 0%23=0 -> T ✓
    ("VS08", "00000001R", es, "SICHER", "DNI"),  # 1%23=1 -> R ✓
    ("VS09", "00000001T", es, "FREI"),  # 1%23=1 -> R, nicht T
    # NIE
    ("VS10", "Y1234567X", es, "SICHER", "NIE"),  # Y->1, 11234567%23=... rechnen
    # BSN Elfproef edge cases
    ("VS11", "000000000", nl, "FREI"),  # fuehrende 0
    ("VS12", "999999999", nl, "FREI"),  # 9*9+9*8+...+9*(-1) = 9*(9+8+7+6+5+4+3+2-1) = 9*43 = 387, 387%11=2 ≠ 0
])

print(f"\n{'=' * 50}")
print(f"GESAMT: {total - fehler_gesamt}/{total} bestanden")

if fehler_gesamt:
    print(f"\n{fehler_gesamt} FEHLER!")
    sys.exit(1)
else:
    print("\nAlle Tests bestanden.")
