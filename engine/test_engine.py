"""Integrationstest fuer die modulare Engine mit DE + FR."""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from klassifikation import pruefe
from laender import de, fr


def test(nr, text, module, erwartete_stufe, erwartete_kat=None):
    if not isinstance(module, list):
        module = [module]
    ergebnis = pruefe(text, module)
    ok = ergebnis["stufe"] == erwartete_stufe
    if erwartete_kat and ok:
        alle = ergebnis["sicher"] + ergebnis["pruefen"]
        ok = erwartete_kat in alle
    status = "OK" if ok else "FAIL"
    if not ok:
        print(f"  {status} {nr}: erwartet={erwartete_stufe}/{erwartete_kat} bekommen={ergebnis}")
    return ok


fehler = 0

print("=== Deutschland ===")
tests_de = [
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
]
for nr, text, modul, stufe, *kat in tests_de:
    if not test(nr, text, modul, stufe, kat[0] if kat else None):
        fehler += 1

print(f"  {len(tests_de) - fehler}/{len(tests_de)} bestanden")

fehler_fr = 0
print("\n=== Frankreich ===")
tests_fr = [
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
]
for nr, text, modul, stufe, *kat in tests_fr:
    if not test(nr, text, modul, stufe, kat[0] if kat else None):
        fehler_fr += 1

print(f"  {len(tests_fr) - fehler_fr}/{len(tests_fr)} bestanden")

fehler_multi = 0
print("\n=== Multi-Land (DE + FR gleichzeitig) ===")
tests_multi = [
    ("ML01", "Herr Mueller und Monsieur Dupont", [de, fr], "SICHER", "PERSON_ANREDE"),
    ("ML02", "IBAN DE89370400440532013000 und FR7630006000011234567890189", [de, fr], "SICHER", "IBAN"),
    ("ML03", "Telefon 040 12345678 et 01 23 45 67 89", [de, fr], "SICHER", "TELEFON_DE"),
    ("ML04", "Docker nginx traefik deployment", [de, fr], "FREI"),
    ("ML05", "geboren am 15.03.1985, ne le 20/06/1990", [de, fr], "SICHER", "GEBURTSDATUM"),
]
for nr, text, modul, stufe, *kat in tests_multi:
    if not test(nr, text, modul, stufe, kat[0] if kat else None):
        fehler_multi += 1

print(f"  {len(tests_multi) - fehler_multi}/{len(tests_multi)} bestanden")

gesamt = len(tests_de) + len(tests_fr) + len(tests_multi)
gesamt_fehler = fehler + fehler_fr + fehler_multi
print(f"\n{'=' * 40}")
print(f"GESAMT: {gesamt - gesamt_fehler}/{gesamt} bestanden")

if gesamt_fehler:
    print(f"\n{gesamt_fehler} FEHLER!")
    sys.exit(1)
else:
    print("\nAlle Tests bestanden.")
