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
    "For learning only. This result uses simulated rules. It does not decide Medicare coverage "
    "or guide care or billing."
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
                f"The demo has no rule for procedure {request.cpt}. "
                "Check the code. No match does not mean the service is not covered."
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
            f"The example rule does not include diagnosis {request.icd10}. This is only a practice result."
        )
    elif request.icd10 not in rule.covered_dx:
        coverage = CoverageStatus.UNKNOWN
        result = OverallResult.REVIEW_REQUIRED
        risk = RiskLevel.UNDETERMINED
        explanation = (
            f"The example rule does not list diagnosis {request.icd10}. "
            "Check the code. No match does not mean the service is not covered."
        )
    else:
        coverage = CoverageStatus.COVERED
        if missing:
            result = OverallResult.CONDITIONAL_PASS
            risk = RiskLevel.MODERATE if len(missing) <= 2 else RiskLevel.HIGH
            missing_labels = ", ".join(element.label for element in missing)
            explanation = (
                f"The example rule includes this diagnosis, but some checklist items were not checked. "
                f"Missing: {missing_labels}."
            )
        else:
            result = OverallResult.PASS
            risk = RiskLevel.LOW
            explanation = (
                "The example rule includes this diagnosis, and you checked every checklist item."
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
