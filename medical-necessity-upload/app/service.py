from app.models import (
    CheckRequest,
    CheckResponse,
    CoverageStatus,
    OverallResult,
    RiskLevel,
    Rule,
    RuleSummary,
)

DISCLAIMER = (
    "For learning only. This result uses made-up rules. It does not determine Medicare coverage "
    "and must not be used for billing or care decisions."
)


def evaluate(request: CheckRequest, rule: Rule | None) -> CheckResponse:
    if rule is None:
        return CheckResponse(
            cpt=request.cpt,
            icd10=request.icd10,
            coverage_status=CoverageStatus.UNKNOWN,
            overall_result=OverallResult.REVIEW_REQUIRED,
            risk_level=RiskLevel.UNDETERMINED,
            required_elements=[],
            provided_elements=[],
            missing_elements=[],
            policy=None,
            explanation=(
                f"There is no practice rule for procedure {request.cpt}. "
                "The result is unknown; this does not mean the service is not covered."
            ),
            disclaimer=DISCLAIMER,
        )

    required_by_id = {element.id: element for element in rule.required_elements}
    provided = [required_by_id[item] for item in request.documentation if item in required_by_id]
    provided_ids = {element.id for element in provided}
    missing = [element for element in rule.required_elements if element.id not in provided_ids]
    policy = RuleSummary(
        cpt_code=rule.cpt_code,
        policy_name=rule.policy_name,
        policy_id=rule.policy_id,
        version=rule.version,
        effective_date=rule.effective_date,
        jurisdiction=rule.jurisdiction,
    )

    if request.icd10 in rule.non_covered_dx:
        coverage = CoverageStatus.NOT_COVERED
        result = OverallResult.FAIL
        risk = RiskLevel.HIGH
        explanation = (
            f"The made-up rule for {request.cpt} lists diagnosis {request.icd10} as not covered. "
            "This result is for practice only."
        )
    elif request.icd10 not in rule.covered_dx:
        coverage = CoverageStatus.UNKNOWN
        result = OverallResult.REVIEW_REQUIRED
        risk = RiskLevel.UNDETERMINED
        explanation = (
            f"The practice rule for {request.cpt} does not list diagnosis {request.icd10}. "
            "The result is unknown; this does not mean the service is not covered."
        )
    else:
        coverage = CoverageStatus.COVERED
        if missing:
            result = OverallResult.CONDITIONAL_PASS
            risk = RiskLevel.MODERATE if len(missing) <= 2 else RiskLevel.HIGH
            missing_labels = ", ".join(element.label for element in missing)
            explanation = (
                f"The diagnosis is included in the practice rule for {request.cpt}, "
                f"but some checklist items were not marked. Missing: {missing_labels}."
            )
        else:
            result = OverallResult.PASS
            risk = RiskLevel.LOW
            explanation = (
                f"The diagnosis is included in the practice rule for {request.cpt}, "
                "and you marked all checklist items as present."
            )

    return CheckResponse(
        cpt=request.cpt,
        icd10=request.icd10,
        coverage_status=coverage,
        overall_result=result,
        risk_level=risk,
        required_elements=rule.required_elements,
        provided_elements=provided,
        missing_elements=missing,
        policy=policy,
        explanation=explanation,
        disclaimer=DISCLAIMER,
    )
