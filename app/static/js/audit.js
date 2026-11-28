const auditEncounters = [];
const auditForm = document.getElementById("audit-form");
const auditReport = document.getElementById("audit-report");
const auditError = document.getElementById("audit-error");
const generateAudit = document.getElementById("generate-audit");
let generatedAudit = null;
let auditVersion = 0;
let auditBusy = false;
const auditCriterionHeaders = ["Audit criterion", "Met", "Not met", "Requires manual review", "Encounters audited", "Met rate (simulation)"];

function invalidateAudit() {
  auditVersion += 1;
  generatedAudit = null;
  auditReport.hidden = true;
  auditError.hidden = true;
  document.dispatchEvent(new Event("audit-updated"));
}

function refreshSample() {
  const list = document.getElementById("audit-encounters");
  list.replaceChildren();
  auditEncounters.forEach((encounter, index) => {
    const item = document.createElement("li");
    item.textContent = `${encounter.encounter_id} / ${encounter.service_date} / CPT ${encounter.procedure} `;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "secondary-button";
    remove.textContent = `Remove ${encounter.encounter_id}`;
    remove.disabled = auditBusy;
    remove.addEventListener("click", () => {
      auditEncounters.splice(index, 1);
      invalidateAudit();
      refreshSample();
    });
    item.append(remove);
    list.append(item);
  });
  document.getElementById("audit-sample").textContent =
    `${auditEncounters.length} ${auditEncounters.length === 1 ? "encounter" : "encounters"} in audit sample (maximum 100).`;
  generateAudit.disabled = auditBusy || !auditEncounters.length;
}

document.getElementById("add-encounter-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const error = document.getElementById("encounter-error");
  error.hidden = true;
  if (!confirmedNoteForAudit) {
    showError(error, "First, confirm a diagnosis and check the current note.");
    return;
  }
  const encounterId = document.getElementById("encounter-id").value.trim();
  if (auditEncounters.some((item) => item.encounter_id.toUpperCase() === encounterId.toUpperCase())) {
    showError(error, "This visit ID is already in the audit. Remove it before adding a replacement.");
    return;
  }
  if (auditEncounters.length >= 100) {
    showError(error, "You can add up to 100 visits to a practice audit.");
    return;
  }
  auditEncounters.push({
    ...confirmedNoteForAudit,
    encounter_id: encounterId,
    service_date: document.getElementById("encounter-date").value,
  });
  invalidateAudit();
  refreshSample();
  document.getElementById("encounter-message").textContent = `${encounterId} added to the audit.`;
  document.getElementById("encounter-id").value = "";
});

auditForm.addEventListener("input", invalidateAudit);

function createAuditTable(id, headers, rows) {
  const table = document.getElementById(id);
  table.replaceChildren();
  const head = table.createTHead().insertRow();
  headers.forEach((text) => {
    const cell = document.createElement("th");
    cell.scope = "col";
    cell.textContent = text;
    head.append(cell);
  });
  const body = table.createTBody();
  rows.forEach((values) => {
    const row = body.insertRow();
    values.forEach((text, index) => {
      const cell = document.createElement(index === 0 ? "th" : "td");
      if (index === 0) cell.scope = "row";
      cell.textContent = text;
      row.append(cell);
    });
  });
}

function renderAudit(data) {
  document.getElementById("audit-metadata").textContent =
    `Lead auditor: ${data.auditor} | Audit period: ${data.period_start} to ${data.period_end} | ` +
    `Report date: ${data.report_date} | Audit criteria applied: ` +
    `${data.rubrics.map((policy) => `${policy.policy_name} (v${policy.version})`).join("; ") || "None matched"}`;
  document.getElementById("audit-summary").textContent = data.executive_summary;
  createAuditTable("audit-matrix",
    ["Encounter ID", "Date of service", "Applied audit criteria", ...data.criteria.map((item) => item.label), "Audit determination"],
    data.rows.map((row) => [
      row.encounter_id, row.service_date, row.analysis.policy?.policy_name || "No match",
      ...data.criteria.map((criterion) => {
        if (!row.analysis.policy) return "No match";
        if (row.analysis.policy.policy_id !== criterion.policy_id) return "Different checklist";
        const status = row.analysis.checklist.find((item) => item.id === criterion.id).status;
        return status === "REVIEW_REQUIRED" ? "Needs review" : status.replaceAll("_", " ");
      }),
      row.analysis.overall_result === "REVIEW_REQUIRED"
        ? "Needs review"
        : row.analysis.overall_result.replaceAll("_", " "),
    ]));
  createAuditTable("audit-rates",
    auditCriterionHeaders,
    data.criteria.map((item) => [
      item.label, item.met, item.not_met, item.review_required, item.denominator, `${item.rate}%`,
    ]));
  const findings = document.getElementById("audit-findings");
  findings.replaceChildren();
  data.findings.forEach((finding) => {
    const item = document.createElement("li");
    item.textContent = `${finding.label}. Not met in: ${finding.not_met_encounters.join(", ") || "none"}. ` +
      `Need review in: ${finding.review_encounters.join(", ") || "none"}. ${finding.recommendation}`;
    findings.append(item);
  });
  if (data.unmatched_count) {
    const item = document.createElement("li");
    item.textContent = `${data.unmatched_count} visit(s) did not match a checklist. ` +
      "Check the procedure and diagnosis. These visits still count in the total.";
    findings.append(item);
  }
  if (!data.findings.length && !data.unmatched_count) {
    const item = document.createElement("li");
    item.textContent = "No checklist items need attention in this simulated sample. This does not determine coverage, reimbursement, or medical necessity.";
    findings.append(item);
  }
  const evidence = document.getElementById("audit-evidence");
  evidence.replaceChildren();
  data.rows.forEach((row) => {
    const heading = document.createElement("h4");
    heading.textContent = row.encounter_id;
    const explanation = document.createElement("p");
    explanation.textContent = row.analysis.explanation;
    evidence.append(heading, explanation);
    row.analysis.checklist.forEach((criterion) => {
      const line = document.createElement("p");
      const status = criterion.status === "REVIEW_REQUIRED"
        ? "Needs review"
        : criterion.status.replaceAll("_", " ");
      line.textContent = `${criterion.label}: ${status}. Found in note: ` +
        `${criterion.evidence.join(" / ") || "No matching information"}. ${criterion.explanation}`;
      evidence.append(line);
    });
  });
  const warnings = document.getElementById("audit-warnings");
  warnings.replaceChildren();
  data.warnings.forEach((text) => {
    const item = document.createElement("li");
    item.textContent = text;
    warnings.append(item);
  });
  auditReport.hidden = false;
  document.dispatchEvent(new Event("audit-updated"));
}

auditForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  invalidateAudit();
  const version = auditVersion;
  auditBusy = true;
  refreshSample();
  try {
    const data = await fetchJson("/audits/report", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        auditor: document.getElementById("audit-auditor").value,
        period_start: document.getElementById("audit-start").value,
        period_end: document.getElementById("audit-end").value,
        encounters: auditEncounters,
      }),
    });
    if (version !== auditVersion) return;
    generatedAudit = data;
    renderAudit(data);
  } catch (error) {
    if (version === auditVersion) showError(auditError, error.message);
  } finally {
    auditBusy = false;
    refreshSample();
  }
});

document.getElementById("print-audit").addEventListener("click", () => {
  document.getElementById("audit-methodology").open = true;
  printReport("audit");
});

document.getElementById("download-audit").addEventListener("click", () => {
  if (!generatedAudit) {
    showError(auditError, "Create an up-to-date audit report before downloading.");
    return;
  }
  const blob = new Blob([JSON.stringify(generatedAudit, null, 2)], {type: "application/json"});
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `practice-policy-audit-${generatedAudit.report_date}.json`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

window.addEventListener("beforeunload", (event) => {
  if (auditEncounters.length || document.body.dataset.capEdited === "true") {
    event.preventDefault();
    event.returnValue = "";
  }
});
