# Legal Reference Pack

This file is a compact developer-facing summary used to design the static legal skill.

## GDPR

- Start with Article 6 lawful basis.
- If no lawful basis is apparent, lean toward `prohibit`.
- Marketing and profiling often implicate Article 21 when the data subject objects or when direct marketing is central.
- Article 5 principles are useful when the case suggests unfairness, overreach, or purpose mismatch.
- Good fit examples:
  - treatment of customer or employee personal data
  - sharing with advertisers, vendors, partners, or processors
  - consent, objection, purpose limitation, transparency

## HIPAA

- First ask whether the actors look like covered entities, business associates, providers, plans, or workforce members.
- Then ask whether the data looks like PHI.
- Treatment, payment, and health care operations often point to permitted uses under 45 CFR 164.506.
- Uses outside TPO often require authorization under 45 CFR 164.508.
- Payment and operations are subject to the minimum necessary principle; treatment is less constrained by that specific rule.

## EU AI Act

- Start with risk category:
  - prohibited practice
  - high-risk
  - transparency / limited-risk
  - not obviously covered
- Strong red flags:
  - social scoring
  - harmful manipulation or exploitation of vulnerable persons
  - untargeted scraping for facial-recognition databases
  - certain biometric categorization or workplace/school emotion recognition
- Employment, education, law enforcement, migration, and essential services often implicate high-risk obligations.

## ACLU

- Use this domain for civil-liberties and privacy cases that do not map cleanly to GDPR, HIPAA, or AI Act.
- Focus on whether the case involves state or law-enforcement surveillance, warrantless access, biometric tracking, location tracking, device searches, or bulk data collection.
- Favor constitutional and civil-liberties framing over detailed statutory citation.
- If the case is purely private-sector data processing with no strong civil-liberties angle, `not_related` is often safer.
