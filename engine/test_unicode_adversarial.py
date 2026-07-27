"""Unicode-Evasion und Normalisierungs-Gegenproben."""

from klassifikation import pruefe
from laender import de


def assert_detected(text: str, category: str):
    result = pruefe(text, [de])
    found = result["detected"] + result["review"]
    assert category in found, (text, result)


def assert_clear(text: str):
    result = pruefe(text, [de])
    assert result["level"] == "CLEAR", (text, result)


def run():
    assert_detected("max\u200b.mustermann@kundenmail.de", "EMAIL")
    assert_detected("max.mustermann@\u2060kundenmail.de", "EMAIL")
    assert_detected("ｍａｘ．ｍｕｓｔｅｒｍａｎｎ＠kundenmail.de", "EMAIL")
    assert_detected("IBAN DE89\u200b3704\u200b0044\u200b0532\u200b0130\u200b00", "IBAN")
    assert_detected("IBAN DE89\u00a03704\u00a00044\u00a00532\u00a00130\u00a000", "IBAN")
    assert_detected("Herr\u2060 Mustermann hat einen Termin", "PERSON_SALUTATION")
    assert_detected("api_key=sk_live_\u200b1234567890abcdef", "CREDENTIALS")
    assert_detected("Kontakt: max.mustermann@kundenmail.de\u202e", "EMAIL")

    assert_clear("max.mustermann@example.invalid")
    assert_clear("IBAN DE00370400440532013000")
    assert_clear("process.env.OPENAI_API_KEY")
    assert_clear("api_key=${OPENAI_API_KEY}")
    assert_clear("Docker Compose und PostgreSQL laufen stabil")
    print("Unicode-Adversarial-Tests: 13/13 bestanden.")


if __name__ == "__main__":
    run()
