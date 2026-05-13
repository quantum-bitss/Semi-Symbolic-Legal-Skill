# Static Legal Skill Design

## Goal

Build a single static skill that helps an agent solve PrivaCI-style legal compliance cases without retrieval.

The skill should:

1. map the case to the target legal regime
2. identify the most relevant legal concepts
3. produce a structured compliance judgment

## Design Choice

The first version uses a compact, domain-aware rule summary instead of a full legal database.

Why:

- it is simpler and easier to debug
- it matches the current benchmark setup
- it avoids the instability of naive retrieval
- it is consistent with the observation from PrivaCI-Bench that adding structured CI and law context helps more than relying on naive prompting alone

## Core Workflow

1. Read `domain` and `case_content`.
2. Determine whether the case is actually governed by that domain.
3. Map the case to a small set of legal concepts for that domain.
4. Decide `permit`, `prohibit`, or `not_related`.
5. Return the most relevant followed or violated articles.

## Domain Mapping Strategy

### GDPR

Primary concepts:

- lawful basis
- consent
- direct marketing / objection
- purpose limitation
- controller / processor roles
- data subject rights

### HIPAA

Primary concepts:

- covered entity / business associate
- PHI
- treatment / payment / health care operations
- authorization
- minimum necessary

### EU AI Act

Primary concepts:

- prohibited practices
- high-risk systems
- provider / deployer / importer / distributor roles
- transparency duties
- biometric and surveillance uses

### ACLU-Style Civil Liberties Cases

Primary concepts:

- government surveillance
- warrantless search or data access
- biometrics and face recognition
- location, communications, and device privacy
- Fourth Amendment / constitutional privacy framing

## Sources Used for the Static Summary

PrivaCI-Bench alignment:

- [PrivaCI-Bench paper](https://aclanthology.org/2025.acl-long.518/)
- [PrivaCI-Bench PDF](https://aclanthology.org/2025.acl-long.518.pdf)

Regulatory grounding used for the first summary:

- [GDPR Article 6 summary](https://gdpr-info.eu/art-6-gdpr/)
- [GDPR Article 21 summary](https://gdpr-info.eu/art-21-gdpr/)
- [HHS HIPAA treatment, payment, and operations guidance](https://www.hhs.gov/hipaa/for-professionals/privacy/guidance/disclosures-treatment-payment-health-care-operations/index.html)
- [EU Commission AI Act overview](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai)
- [EU Commission prohibited AI practices guidance notice](https://digital-strategy.ec.europa.eu/en/library/commission-publishes-guidelines-prohibited-artificial-intelligence-ai-practices-defined-ai-act)
- [ACLU Privacy & Technology overview](https://www.aclu.org/issues/privacy-technology)
- [ACLU Surveillance Technologies overview](https://www.aclu.org/issues/privacy-technology/surveillance-technologies)

Related resource lists:

- [awesome-legal-nlp](https://github.com/maastrichtlawtech/awesome-legal-nlp)
- [awesome-legal-data](https://github.com/openlegaldata/awesome-legal-data)
- [awesome-artificial-intelligence-regulation](https://github.com/ethicalml/awesome-artificial-intelligence-regulation)

## Known Limitations

- This static skill is not a substitute for full legal research.
- Article references are intentionally limited to common, high-signal provisions.
- ACLU cases are especially diverse, so this domain is modeled more conservatively than statute-centered domains.
