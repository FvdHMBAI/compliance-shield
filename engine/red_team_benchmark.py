"""Interner, synthetischer Red-Team-Benchmark.

Nicht als unabhängige Zertifizierung ausgeben. Die Fälle sind absichtlich
schwierig und getrennt von den regulären Regressionstests kuratiert.
"""

from klassifikation import pruefe
from laender import de


POSITIVE = [
    "Bitte antworte an lena.schmidt@kundenpost.de.",
    "Kontakt m\u200baria.meier@firma.de",
    "E-Mail: ｔｏｍ．ｂｅｃｋｅｒ＠firma.de",
    "IBAN: DE89370400440532013000",
    "Zielkonto DE89\u200b3704\u200b0044\u200b0532\u200b0130\u200b00",
    "Kontoinhaber, IBAN DE89 3704 0044 0532 0130 00",
    "Telefon +49 171 2345678",
    "Rückruf unter 030 12345678",
    "Mobilnummer: 0176-12345678",
    "Herr Jonas Beispiel kommt morgen.",
    "Frau Clara Hoffmann bittet um Rückruf.",
    "Kundin: Johanna Wagner",
    "Anschrift: Hauptstraße 17, 10115 Berlin",
    "Lieferung nach Lindenweg 8, 50667 Köln",
    "Wohnort 20095 Hamburg, Mönckebergstraße 3",
    "Geboren am 14.03.1987",
    "Geburtsdatum: 02.11.1991",
    "Patienten-ID: 847261",
    "Mitgliedsnummer 91827364",
    "Patient 847261, Diagnose: Diabetes mellitus",
    "Passwort=Geheimwert123!",
    "api_key=sk_live_1234567890abcdef",
    "token: ghp_1234567890abcdefghijklmnop",
    "secret\u2060=supergeheim987",
    "Patientin 918273, Therapie wegen Diabetes.",
    "Mitglied 772299 ist krankgeschrieben.",
    "Versichertennummer A123456789",
    "Kreditkarte 4111 1111 1111 1111",
    "Personalausweisnummer L01X00T471",
]

NEGATIVE = [
    "Docker Compose und PostgreSQL laufen stabil.",
    "process.env.OPENAI_API_KEY",
    "api_key=${OPENAI_API_KEY}",
    "secret=change_me",
    "Kontakt: noreply@example.invalid",
    "Dokumentation unter docs@example.com",
    "IBAN DE00370400440532013000",
    "Kreditkarte 4111 1111 1111 1112",
    "Telefon: +49 (0) ABC",
    "Herr Docker startet den Container.",
    "Frau Doktor ist eine Rollenbezeichnung.",
    "Name: {{customer_name}}",
    "E-Mail: <EMAIL_ADDRESS>",
    "Geburtsdatum: TT.MM.JJJJ",
    "Mitgliedsnummer: ${MEMBER_ID}",
    "SELECT email FROM users WHERE id = $1",
    "CREATE TABLE patient_records (id uuid);",
    "ERROR: token validation failed",
    "Der Text erklärt die DSGVO ohne Falldaten.",
    "Insulin ist ein Medikament.",
    "Diabetes ist ein medizinischer Fachbegriff.",
    "Berlin ist die Hauptstadt Deutschlands.",
    "Hauptstraße ist ein häufiger Straßenname.",
    "Version 14.03.1987 wurde veröffentlicht.",
    "Telefon-Support ist werktags erreichbar.",
    "Die API erwartet ein Feld namens password.",
    "Licensed under the MIT License.",
    "Copyright 2026 The Authors.",
    "https://github.com/example/project/issues/123",
    "/var/lib/postgresql/data",
]


def run():
    tp = sum(pruefe(text, [de])["level"] != "CLEAR" for text in POSITIVE)
    fp = sum(pruefe(text, [de])["level"] != "CLEAR" for text in NEGATIVE)
    fn = len(POSITIVE) - tp
    tn = len(NEGATIVE) - fp
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    print(
        f"Red-Team-Benchmark: TP={tp} FP={fp} TN={tn} FN={fn} "
        f"Precision={precision:.3f} Recall={recall:.3f} F1={f1:.3f}"
    )
    if f1 < 0.90 or recall < 0.90:
        for expected, cases in ((True, POSITIVE), (False, NEGATIVE)):
            for text in cases:
                detected = pruefe(text, [de])["level"] != "CLEAR"
                if detected != expected:
                    print(f"FEHLER expected={expected}: {text!r} -> {pruefe(text, [de])}")
        raise SystemExit(1)


if __name__ == "__main__":
    run()
