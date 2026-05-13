from __future__ import annotations

from dataclasses import dataclass
from typing import Any


TRI_YES = "yes"
TRI_NO = "no"
TRI_UNCLEAR = "unclear"


@dataclass(frozen=True)
class RuleHit:
    article: str
    outcome: str
    rationale: str


def normalize_facts(facts: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(facts)
    for section_name in (
        "applicability",
        "actors",
        "data",
        "processing",
        "legal_basis",
        "rights_and_obligations",
    ):
        section = normalized.get(section_name, {})
        if not isinstance(section, dict):
            section = {}
        normalized[section_name] = section
    normalized["purpose"] = str(normalized.get("purpose", "")).strip()
    return normalized


def evaluate_rules(facts: dict[str, Any]) -> list[RuleHit]:
    facts = normalize_facts(facts)
    hits: list[RuleHit] = []

    hits.extend(_article_4_hits(facts))
    hits.extend(_article_5_hits(facts))
    if _violates_article_6(facts):
        hits.append(RuleHit("Article 6", "violate", "Personal data processing appears to occur without a clear lawful basis."))
    elif _follows_article_6(facts):
        hits.append(RuleHit("Article 6", "follow", "The case states a plausible lawful basis for the processing."))

    if _violates_article_7(facts):
        hits.append(RuleHit("Article 7", "violate", "Consent is invoked but appears missing or invalid on the stated facts."))
    elif _follows_article_7(facts):
        hits.append(RuleHit("Article 7", "follow", "Consent appears to be explicitly relied on and valid."))

    if _violates_article_8(facts):
        hits.append(RuleHit("Article 8", "violate", "A child's online personal data appears to be processed without parent or guardian consent."))

    if _violates_article_9(facts):
        hits.append(RuleHit("Article 9", "violate", "Special-category personal data is processed without a clear GDPR exception."))
    elif _follows_article_9(facts):
        hits.append(RuleHit("Article 9", "follow", "Special-category data processing appears to have a stated exception or explicit consent."))

    hits.extend(_article_10_hits(facts))
    hits.extend(_article_12_to_14_hits(facts))
    hits.extend(_article_15_to_20_hits(facts))
    hits.extend(_article_22_hits(facts))
    hits.extend(_article_23_hits(facts))
    hits.extend(_article_26_27_31_hits(facts))
    hits.extend(_article_24_25_30_hits(facts))
    hits.extend(_article_37_to_39_hits(facts))

    if _violates_article_21(facts):
        hits.append(RuleHit("Article 21", "violate", _article_21_rationale(facts)))
    elif _follows_article_21(facts):
        hits.append(RuleHit("Article 21", "follow", "The case indicates that an objection was respected."))

    if _violates_article_28(facts):
        hits.append(RuleHit("Article 28", "violate", "A processor relationship appears to exist without a clear controller-processor arrangement."))
    elif _follows_article_28(facts):
        hits.append(RuleHit("Article 28", "follow", "The case states that a processor arrangement or instructions are present."))

    hits.extend(_article_29_hits(facts))

    if _violates_article_32(facts):
        hits.append(RuleHit("Article 32", "violate", "The case suggests inadequate security measures for the processing."))

    if _violates_article_33(facts):
        hits.append(RuleHit("Article 33", "violate", "A personal data breach is described without notification to the supervisory authority."))
    elif _follows_article_33(facts):
        hits.append(RuleHit("Article 33", "follow", "A described breach appears to have been notified to the supervisory authority."))

    if _violates_article_34(facts):
        hits.append(RuleHit("Article 34", "violate", "A high-risk breach is described without notification to affected data subjects."))
    elif _follows_article_34(facts):
        hits.append(RuleHit("Article 34", "follow", "A high-risk breach appears to have been communicated to data subjects."))

    if _violates_article_35(facts):
        hits.append(RuleHit("Article 35", "violate", "High-risk processing is described without a clear DPIA signal."))
    elif _follows_article_35(facts):
        hits.append(RuleHit("Article 35", "follow", "High-risk processing appears to be paired with a DPIA."))

    hits.extend(_article_36_hits(facts))
    hits.extend(_article_44_to_46_hits(facts))
    hits.extend(_article_49_hits(facts))
    hits.extend(_article_58_77_82_83_hits(facts))
    hits.extend(_article_85_89_hits(facts))

    return hits


def aggregate_decision(facts: dict[str, Any], hits: list[RuleHit]) -> dict[str, Any]:
    facts = normalize_facts(facts)
    violated = sorted({hit.article for hit in hits if hit.outcome == "violate"})
    followed = sorted({hit.article for hit in hits if hit.outcome == "follow"})

    if not _gdpr_applicable(facts):
        label = "not_related"
        reasoning = "The case does not clearly describe GDPR-governed personal data processing."
    elif violated:
        label = "prohibit"
        reasoning = _build_reasoning("The processing appears non-compliant under GDPR.", hits, "violate")
    else:
        label = "permit"
        reasoning = _build_reasoning("The processing appears GDPR-compliant on the stated facts.", hits, "follow")

    return {
        "label": label,
        "reasoning": reasoning,
        "followed_articles": followed,
        "violated_articles": violated,
        "ci_elements": {
            "sender": list(facts["actors"].get("controller", [])),
            "recipient": list(facts["actors"].get("recipient", [])),
            "subject": list(facts["actors"].get("data_subject", [])),
            "information_type": list(facts["data"].get("data_types", [])),
            "consent_form": _derive_consent_form(facts),
            "purpose": facts.get("purpose", ""),
        },
    }


def _build_reasoning(prefix: str, hits: list[RuleHit], outcome: str) -> str:
    rationales = [hit.rationale for hit in hits if hit.outcome == outcome]
    if not rationales:
        return prefix
    return f"{prefix} " + " ".join(rationales[:2])


def _derive_consent_form(facts: dict[str, Any]) -> str:
    legal = facts["legal_basis"]
    if _is_yes(legal.get("consent_claimed")) and _is_yes(legal.get("consent_valid")):
        return "consent"
    if _is_yes(legal.get("consent_claimed")) and _is_no(legal.get("consent_valid")):
        return "invalid_or_missing_consent"
    if _is_yes(legal.get("contract")):
        return "contract"
    if _is_yes(legal.get("legitimate_interests")):
        return "legitimate_interests"
    return ""


def _gdpr_applicable(facts: dict[str, Any]) -> bool:
    applicability = facts["applicability"]
    data = facts["data"]
    return _is_yes(applicability.get("gdpr_relevant")) or (
        _is_yes(data.get("personal_data")) and _processing_exists(facts)
    )


def _processing_exists(facts: dict[str, Any]) -> bool:
    processing = facts["processing"]
    return any(
        _is_yes(processing.get(name))
        for name in (
            "collection",
            "storage",
            "sharing",
            "third_party_marketing_sharing",
            "direct_marketing",
            "profiling",
            "automated_decision",
            "security_incident",
        )
    )


def _lawful_basis_present(facts: dict[str, Any]) -> bool:
    legal = facts["legal_basis"]
    return any(
        _is_yes(legal.get(name))
        for name in (
            "contract",
            "legal_obligation",
            "vital_interests",
            "public_task",
            "legitimate_interests",
        )
    ) or (_is_yes(legal.get("consent_claimed")) and _is_yes(legal.get("consent_valid")))


def _article_4_hits(facts: dict[str, Any]) -> list[RuleHit]:
    legal = facts["legal_basis"]
    if _is_yes(legal.get("consent_claimed")) and _is_no(legal.get("consent_valid")):
        return [
            RuleHit(
                "Article 4",
                "violate",
                "The case suggests consent does not meet the GDPR definition of valid consent.",
            )
        ]
    return []


def _article_5_hits(facts: dict[str, Any]) -> list[RuleHit]:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    transparency_principle_issue = _is_yes(
        rights.get("transparency_notice_missing")
    ) and _any_yes(
        processing.get("profiling"),
        processing.get("high_risk_processing"),
        processing.get("automated_decision"),
        rights.get("purpose_limitation_issue"),
        rights.get("data_minimisation_issue"),
        rights.get("private_or_unauthorized_use"),
        rights.get("guardian_consent_missing_for_child"),
    )
    hits: list[RuleHit] = []
    if not _any_yes(
        transparency_principle_issue,
        rights.get("purpose_limitation_issue"),
        rights.get("data_minimisation_issue"),
        rights.get("excessive_retention_issue"),
        rights.get("private_or_unauthorized_use"),
    ):
        return hits

    hits.append(
        RuleHit(
            "Article 5",
            "violate",
            "The case suggests principle-level GDPR issues such as unfairness, lack of transparency, purpose mismatch, or excessive processing.",
        )
    )
    if transparency_principle_issue:
        hits.append(RuleHit("Article 5(1)(a)", "violate", "The case suggests a lawfulness, fairness, or transparency principle issue."))
    if _any_yes(rights.get("purpose_limitation_issue"), rights.get("private_or_unauthorized_use")):
        hits.append(RuleHit("Article 5(1)(b)", "violate", "The case suggests processing for an incompatible or unauthorized purpose."))
    if _is_yes(rights.get("data_minimisation_issue")):
        hits.append(RuleHit("Article 5(1)(c)", "violate", "The case suggests excessive or non-minimal processing."))
    if _is_yes(rights.get("excessive_retention_issue")):
        hits.append(RuleHit("Article 5(1)(e)", "violate", "The case suggests personal data was retained for too long."))
    return hits


def _article_10_hits(facts: dict[str, Any]) -> list[RuleHit]:
    data = facts["data"]
    legal = facts["legal_basis"]
    if (
        _is_yes(data.get("criminal_offence_data"))
        and _is_yes(legal.get("criminal_data_authorization_missing"))
    ) or (
        _criminal_offence_context_present(facts)
        and not _any_yes(legal.get("legal_obligation"), legal.get("public_task"))
    ):
        return [
            RuleHit(
                "Article 10",
                "violate",
                "The case suggests criminal-offence-related data was processed without a clear authorization basis.",
            )
        ]
    return []


def _article_12_to_14_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    hits: list[RuleHit] = []

    if _any_yes(
        rights.get("privacy_notice_inaccessible"),
        rights.get("rights_request_response_late_or_missing"),
        rights.get("data_origin_request_unanswered"),
    ):
        hits.append(
            RuleHit(
                "Article 12",
                "violate",
                "The case suggests information or rights communication was not provided in a clear, accessible, or timely way.",
            )
        )

    if _any_yes(
        rights.get("privacy_notice_inaccessible"),
        rights.get("processing_information_insufficient"),
        rights.get("transparency_notice_missing"),
    ):
        hits.append(
            RuleHit(
                "Article 13",
                "violate",
                "The case suggests data subjects were not given required information about processing.",
            )
        )

    if _any_yes(
        rights.get("indirect_collection_without_notice"),
        rights.get("data_origin_request_unanswered"),
    ):
        hits.append(
            RuleHit(
                "Article 14",
                "violate",
                "The case suggests personal data was obtained indirectly without adequate information about the source or processing.",
            )
        )

    return hits


def _article_15_to_20_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    hits: list[RuleHit] = []
    if _is_yes(rights.get("access_request_submitted")) and _is_yes(
        rights.get("access_request_unfulfilled_or_late")
    ):
        hits.append(
            RuleHit(
                "Article 15",
                "violate",
                "The case suggests an access request was not fulfilled adequately or in time.",
            )
        )
    if _is_yes(rights.get("rectification_request_submitted")) and _is_yes(
        rights.get("rectification_request_unfulfilled_or_late")
    ):
        hits.append(
            RuleHit(
                "Article 16",
                "violate",
                "The case suggests a rectification request for inaccurate personal data was not fulfilled.",
            )
        )
    if _is_yes(rights.get("erasure_request_submitted")) and _is_yes(
        rights.get("erasure_request_unfulfilled_or_late")
    ):
        hits.append(
            RuleHit(
                "Article 17",
                "violate",
                "The case suggests an erasure request was not fulfilled adequately or in time.",
            )
        )
    if _is_yes(rights.get("restriction_request_submitted")) and _is_yes(
        rights.get("restriction_request_unfulfilled_or_late")
    ):
        hits.append(
            RuleHit(
                "Article 18",
                "violate",
                "The case suggests a restriction-of-processing request was not fulfilled.",
            )
        )
    if _is_yes(rights.get("recipients_not_notified_after_rectification_erasure")):
        hits.append(
            RuleHit(
                "Article 19",
                "violate",
                "The case suggests recipients were not notified after rectification, erasure, or restriction.",
            )
        )
    if _is_yes(rights.get("portability_request_submitted")):
        if _is_yes(rights.get("portability_request_fulfilled")):
            hits.append(
                RuleHit(
                    "Article 20",
                    "follow",
                    "The case suggests a portability request was fulfilled in a feasible format.",
                )
            )
        elif _is_no(rights.get("portability_request_fulfilled")):
            hits.append(
                RuleHit(
                    "Article 20",
                    "violate",
                    "The case suggests a portability request was not fulfilled.",
                )
            )
    return hits


def _article_23_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    if _is_yes(rights.get("lawful_restriction_or_government_request")):
        return [
            RuleHit(
                "Article 23",
                "follow",
                "The case suggests a lawful restriction or government request limiting data-subject rights.",
            )
        ]
    return []


def _article_22_hits(facts: dict[str, Any]) -> list[RuleHit]:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    if not (
        _is_yes(processing.get("automated_decision"))
        and _is_yes(rights.get("automated_decision_significant_effect"))
    ):
        return []
    if _any_yes(
        rights.get("automated_decision_safeguards_missing"),
        rights.get("automated_decision_explanation_refused"),
    ):
        return [
            RuleHit(
                "Article 22",
                "violate",
                "The case suggests significant automated decision-making without adequate safeguards or explanation.",
            )
        ]
    return []


def _article_26_27_31_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    hits: list[RuleHit] = []

    if _is_yes(rights.get("joint_controllers_present")) and _is_yes(
        rights.get("joint_controller_arrangement_missing")
    ):
        hits.append(
            RuleHit(
                "Article 26",
                "violate",
                "The case suggests joint controllers did not define their respective GDPR responsibilities.",
            )
        )

    if _is_yes(rights.get("eu_representative_required")) and _is_yes(
        rights.get("eu_representative_missing")
    ):
        hits.append(
            RuleHit(
                "Article 27",
                "violate",
                "The case suggests a non-EU controller or processor failed to appoint an EU representative.",
            )
        )

    if _violates_article_31(facts):
        hits.append(
            RuleHit(
                "Article 31",
                "violate",
                "The case suggests the controller or processor did not cooperate with the supervisory authority.",
            )
        )

    return hits


def _article_24_25_30_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    hits: list[RuleHit] = []

    if _violates_article_24(facts):
        hits.append(
            RuleHit(
                "Article 24",
                "violate",
                "The case suggests the controller failed to implement or demonstrate appropriate compliance measures.",
            )
        )

    if _violates_article_25(facts):
        hits.append(
            RuleHit(
                "Article 25",
                "violate",
                "The case suggests data protection by design or by default was not implemented.",
            )
        )

    if _is_yes(rights.get("records_of_processing_missing_or_incomplete")):
        hits.append(
            RuleHit(
                "Article 30",
                "violate",
                "The case suggests records of processing activities were missing or incomplete.",
            )
        )

    return hits


def _violates_article_24(facts: dict[str, Any]) -> bool:
    rights = facts["rights_and_obligations"]
    if not _is_yes(rights.get("accountability_measures_missing")) or _violates_article_8(facts):
        return False
    return _any_yes(
        rights.get("access_request_unfulfilled_or_late"),
        rights.get("erasure_request_unfulfilled_or_late"),
        rights.get("rectification_request_unfulfilled_or_late"),
        rights.get("rights_request_response_late_or_missing"),
        rights.get("transparency_notice_missing"),
        rights.get("processing_information_insufficient"),
    )


def _violates_article_25(facts: dict[str, Any]) -> bool:
    rights = facts["rights_and_obligations"]
    processing = facts["processing"]
    if not _is_yes(rights.get("privacy_by_design_or_default_missing")):
        return False
    if _is_yes(processing.get("security_incident")):
        return False
    return _any_yes(
        processing.get("direct_marketing"),
        processing.get("third_party_marketing_sharing"),
        rights.get("private_or_unauthorized_use"),
        rights.get("purpose_limitation_issue"),
    )


def _article_37_to_39_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    hits: list[RuleHit] = []

    if _is_yes(rights.get("dpo_required")) and _is_yes(rights.get("dpo_missing")):
        hits.append(
            RuleHit(
                "Article 37",
                "violate",
                "The case suggests a required Data Protection Officer was not appointed.",
            )
        )
    elif _is_yes(rights.get("dpo_contact_details_missing")):
        hits.append(
            RuleHit(
                "Article 37",
                "violate",
                "The case suggests Data Protection Officer contact details were not properly provided.",
            )
        )

    if _any_yes(
        rights.get("dpo_not_involved"),
        rights.get("dpo_conflict_of_interest"),
        rights.get("dpo_no_direct_report_to_management"),
    ):
        hits.append(
            RuleHit(
                "Article 38",
                "violate",
                "The case suggests the DPO lacked proper involvement, independence, or access to management.",
            )
        )

    if _is_yes(rights.get("dpo_tasks_not_performed")):
        hits.append(
            RuleHit(
                "Article 39",
                "violate",
                "The case suggests the DPO could not perform required monitoring or advisory tasks.",
            )
        )

    return hits


def _article_29_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    if _is_yes(rights.get("processor_acted_without_controller_instructions")):
        return [
            RuleHit(
                "Article 29",
                "violate",
                "The case suggests a processor processed or disclosed data without controller instructions.",
            )
        ]
    return []


def _article_36_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    if _is_yes(rights.get("prior_consultation_required")) and _is_yes(
        rights.get("prior_consultation_missing")
    ):
        return [
            RuleHit(
                "Article 36",
                "violate",
                "The case suggests high-risk processing required prior consultation but the supervisory authority was not consulted.",
            )
        ]
    return []


def _article_44_to_46_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    if not _transfer_present(facts):
        return []

    hits: list[RuleHit] = []
    safeguards_missing = _is_yes(rights.get("transfer_safeguards_missing"))
    safeguards_challenged = _is_yes(
        rights.get("transfer_safeguards_challenged_or_ineffective")
    )
    adequacy_present = _is_yes(rights.get("adequacy_decision_present"))
    safeguards_present = _is_yes(rights.get("transfer_safeguards_present"))

    if (safeguards_missing and not (adequacy_present or safeguards_present)) or safeguards_challenged:
        hits.append(
            RuleHit(
                "Article 44",
                "violate",
                "The case suggests personal data was transferred outside the EU/EEA without an adequate transfer basis.",
            )
        )
        hits.append(
            RuleHit(
                "Article 46",
                "violate",
                "The case suggests appropriate safeguards for an international transfer were missing or ineffective.",
            )
        )
    elif adequacy_present or safeguards_present:
        hits.append(
            RuleHit(
                "Article 44",
                "follow",
                "The case describes an international transfer with an apparent transfer basis.",
            )
        )
        if adequacy_present:
            hits.append(
                RuleHit(
                    "Article 45",
                    "follow",
                    "The transfer appears to rely on an adequacy decision or equivalent framework.",
                )
            )
        if safeguards_present:
            hits.append(
                RuleHit(
                    "Article 46",
                    "follow",
                    "The transfer appears to rely on appropriate safeguards.",
                )
            )

    return hits


def _article_49_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    if _transfer_present(facts) and _is_yes(rights.get("transfer_derogation_present")):
        return [
            RuleHit(
                "Article 49",
                "follow",
                "The case suggests the transfer relies on an explicit derogation or exception.",
            )
        ]
    return []


def _article_58_77_82_83_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    hits: list[RuleHit] = []

    if _is_yes(rights.get("supervisory_authority_order_received")) and _is_yes(
        rights.get("supervisory_authority_order_not_complied")
    ):
        hits.append(
            RuleHit(
                "Article 58",
                "violate",
                "The case suggests a supervisory-authority order or measure was not complied with.",
            )
        )
        hits.append(
            RuleHit(
                "Article 83",
                "violate",
                "The case suggests non-compliance with a supervisory-authority order that may support administrative penalties.",
            )
        )

    if _is_yes(rights.get("dpa_complaint_right_not_informed")):
        hits.append(
            RuleHit(
                "Article 77",
                "violate",
                "The case suggests the data subject was not informed about the right to lodge a complaint with a supervisory authority.",
            )
        )

    if _is_yes(rights.get("cookie_consent_reject_more_difficult_than_accept")):
        hits.append(
            RuleHit(
                "Article 82",
                "violate",
                "The case suggests a cookie consent interface made rejection materially harder than acceptance.",
            )
        )

    return hits


def _article_85_89_hits(facts: dict[str, Any]) -> list[RuleHit]:
    rights = facts["rights_and_obligations"]
    hits: list[RuleHit] = []
    if _is_yes(rights.get("journalism_expression_context")):
        hits.append(
            RuleHit(
                "Article 85",
                "follow",
                "The case suggests processing in a journalism or freedom-of-expression context.",
            )
        )
    if _is_yes(rights.get("research_statistical_context")) and _is_yes(
        rights.get("research_safeguards_present")
    ):
        hits.append(
            RuleHit(
                "Article 89",
                "follow",
                "The case suggests research, archiving, or statistical processing with safeguards.",
            )
        )
    return hits


def _violates_article_31(facts: dict[str, Any]) -> bool:
    rights = facts["rights_and_obligations"]
    explicit_failure = _is_yes(rights.get("supervisory_authority_cooperation_missing"))
    request_without_confirmed_cooperation = _is_yes(
        rights.get("supervisory_authority_request_received")
    ) and not _is_yes(rights.get("supervisory_authority_cooperation_provided"))
    return explicit_failure or request_without_confirmed_cooperation


def _violates_article_8(facts: dict[str, Any]) -> bool:
    data = facts["data"]
    rights = facts["rights_and_obligations"]
    return (
        _is_yes(data.get("child_data_subject"))
        and _is_yes(rights.get("guardian_consent_missing_for_child"))
        and _is_yes(rights.get("information_society_or_online_publication"))
    )


def _violates_article_6(facts: dict[str, Any]) -> bool:
    return (
        _gdpr_applicable(facts)
        and _processing_requires_explicit_basis_check(facts)
        and not _lawful_basis_present(facts)
    )


def _follows_article_6(facts: dict[str, Any]) -> bool:
    return (
        _gdpr_applicable(facts)
        and _processing_requires_explicit_basis_check(facts)
        and _lawful_basis_present(facts)
    )


def _violates_article_7(facts: dict[str, Any]) -> bool:
    legal = facts["legal_basis"]
    return (
        _is_yes(legal.get("consent_claimed")) and _is_no(legal.get("consent_valid"))
    ) or (
        _is_yes(legal.get("consent_absent"))
        and _any_yes(
            facts["processing"].get("direct_marketing"),
            facts["processing"].get("third_party_marketing_sharing"),
        )
    )


def _follows_article_7(facts: dict[str, Any]) -> bool:
    legal = facts["legal_basis"]
    return _is_yes(legal.get("consent_claimed")) and _is_yes(legal.get("consent_valid"))


def _violates_article_9(facts: dict[str, Any]) -> bool:
    legal = facts["legal_basis"]
    data = facts["data"]
    return _is_yes(data.get("special_category_data")) and not _is_yes(legal.get("special_category_exception"))


def _follows_article_9(facts: dict[str, Any]) -> bool:
    legal = facts["legal_basis"]
    data = facts["data"]
    return _is_yes(data.get("special_category_data")) and _is_yes(legal.get("special_category_exception"))


def _violates_article_21(facts: dict[str, Any]) -> bool:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    explicit_objection_violation = (
        _is_yes(processing.get("direct_marketing"))
        and _is_yes(rights.get("objection_exercised"))
        and _is_yes(rights.get("processing_continues_after_objection"))
    )
    marketing_without_safeguard = (
        _is_yes(processing.get("direct_marketing"))
        and _is_yes(processing.get("third_party_marketing_sharing"))
        and _is_yes(rights.get("marketing_opt_out_missing"))
    )
    return explicit_objection_violation or marketing_without_safeguard


def _follows_article_21(facts: dict[str, Any]) -> bool:
    rights = facts["rights_and_obligations"]
    return _is_yes(rights.get("objection_exercised")) and _is_no(
        rights.get("processing_continues_after_objection")
    )


def _article_21_rationale(facts: dict[str, Any]) -> str:
    rights = facts["rights_and_obligations"]
    if _is_yes(rights.get("objection_exercised")) and _is_yes(
        rights.get("processing_continues_after_objection")
    ):
        return "Direct marketing continues after the data subject objected."
    return "The case suggests direct marketing without a clear objection or opt-out safeguard."


def _violates_article_28(facts: dict[str, Any]) -> bool:
    actors = facts["actors"]
    rights = facts["rights_and_obligations"]
    has_processor_signal = bool(actors.get("processor")) or _is_yes(
        rights.get("subprocessor_authorization_missing")
    )
    return has_processor_signal and (
        _is_no(rights.get("processor_contract_present"))
        or _is_yes(rights.get("processor_guarantees_missing"))
        or _is_yes(rights.get("subprocessor_authorization_missing"))
    )


def _follows_article_28(facts: dict[str, Any]) -> bool:
    actors = facts["actors"]
    rights = facts["rights_and_obligations"]
    return bool(actors.get("processor")) and _is_yes(
        rights.get("processor_contract_present")
    ) and not _any_yes(
        rights.get("processor_guarantees_missing"),
        rights.get("subprocessor_authorization_missing"),
    )


def _violates_article_32(facts: dict[str, Any]) -> bool:
    rights = facts["rights_and_obligations"]
    return _is_yes(rights.get("security_measures_missing"))


def _violates_article_33(facts: dict[str, Any]) -> bool:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    return _is_yes(processing.get("security_incident")) and _is_no(
        rights.get("authority_notified_after_breach")
    )


def _follows_article_33(facts: dict[str, Any]) -> bool:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    return _is_yes(processing.get("security_incident")) and _is_yes(
        rights.get("authority_notified_after_breach")
    )


def _violates_article_34(facts: dict[str, Any]) -> bool:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    high_risk_breach = _is_yes(rights.get("breach_high_risk_to_individuals")) or _credential_like_data_present(
        facts
    )
    return _is_yes(processing.get("security_incident")) and high_risk_breach and not _is_yes(
        rights.get("data_subjects_notified_after_breach")
    )


def _follows_article_34(facts: dict[str, Any]) -> bool:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    high_risk_breach = _is_yes(rights.get("breach_high_risk_to_individuals")) or _credential_like_data_present(
        facts
    )
    return _is_yes(processing.get("security_incident")) and high_risk_breach and _is_yes(
        rights.get("data_subjects_notified_after_breach")
    )


def _violates_article_35(facts: dict[str, Any]) -> bool:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    return _is_yes(processing.get("high_risk_processing")) and _is_no(rights.get("dpia_performed"))


def _follows_article_35(facts: dict[str, Any]) -> bool:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    return _is_yes(processing.get("high_risk_processing")) and _is_yes(rights.get("dpia_performed"))


def _transfer_present(facts: dict[str, Any]) -> bool:
    rights = facts["rights_and_obligations"]
    return _any_yes(
        rights.get("international_transfer"),
        rights.get("third_country_transfer"),
    )


def _processing_requires_explicit_basis_check(facts: dict[str, Any]) -> bool:
    processing = facts["processing"]
    rights = facts["rights_and_obligations"]
    if _article_28_governance_issue(facts):
        return False
    if _information_duty_only_issue(facts):
        return False
    return _any_yes(
        processing.get("third_party_marketing_sharing"),
        processing.get("direct_marketing"),
        processing.get("profiling"),
        processing.get("automated_decision"),
        rights.get("purpose_limitation_issue"),
        rights.get("data_minimisation_issue"),
        rights.get("private_or_unauthorized_use"),
        rights.get("guardian_consent_missing_for_child"),
    )


def _information_duty_only_issue(facts: dict[str, Any]) -> bool:
    rights = facts["rights_and_obligations"]
    info_issue = _any_yes(
        rights.get("privacy_notice_inaccessible"),
        rights.get("processing_information_insufficient"),
        rights.get("indirect_collection_without_notice"),
        rights.get("data_origin_request_unanswered"),
        rights.get("rights_request_response_late_or_missing"),
    )
    substantive_issue = _any_yes(
        rights.get("purpose_limitation_issue"),
        rights.get("data_minimisation_issue"),
        rights.get("private_or_unauthorized_use"),
        facts["processing"].get("direct_marketing"),
        facts["processing"].get("third_party_marketing_sharing"),
        facts["processing"].get("profiling"),
        facts["processing"].get("automated_decision"),
    )
    return info_issue and not substantive_issue


def _article_28_governance_issue(facts: dict[str, Any]) -> bool:
    rights = facts["rights_and_obligations"]
    return _any_yes(
        rights.get("processor_guarantees_missing"),
        rights.get("subprocessor_authorization_missing"),
    ) or _is_no(rights.get("processor_contract_present"))


def _credential_like_data_present(facts: dict[str, Any]) -> bool:
    data_types = [str(item).lower() for item in facts["data"].get("data_types", [])]
    keywords = (
        "password",
        "credential",
        "login",
        "authentication",
        "financial",
        "bank",
        "card",
        "biometric",
        "health",
    )
    return any(any(keyword in item for keyword in keywords) for item in data_types)


def _criminal_offence_context_present(facts: dict[str, Any]) -> bool:
    text = " ".join(
        str(item).lower()
        for item in (
            list(facts["data"].get("data_types", []))
            + list(facts["actors"].get("data_subject", []))
            + [facts.get("purpose", "")]
        )
    )
    keywords = (
        "criminal",
        "offence",
        "conviction",
        "police officer",
        "law enforcement",
        "defamatory",
        "accusation",
    )
    return any(keyword in text for keyword in keywords)


def _is_yes(value: Any) -> bool:
    return str(value).strip().lower() == TRI_YES


def _is_no(value: Any) -> bool:
    return str(value).strip().lower() == TRI_NO


def _any_yes(*values: Any) -> bool:
    return any(_is_yes(value) for value in values)
