const form = document.getElementById("check-form");
const procedureSelect = document.getElementById("cpt");
const diagnosisInput = document.getElementById("icd10");
const diagnosisOptions = document.getElementById("diagnosis-options");
const checklist = document.getElementById("checklist");
const formError = document.getElementById("form-error");
const results = document.getElementById("results");
const submitButton = document.getElementById("submit-button");
const formControls = [procedureSelect, diagnosisInput, submitButton];

function showError(element, message) {
  element.textContent = message;
  element.hidden = false;
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const detail = await response.json().catch(() => null);
    const message = typeof detail?.detail === "string"
      ? detail.detail
      : Array.isArray(detail?.detail)
        ? detail.detail.map((error) => `${error.loc.join(".")}: ${error.msg}`).join("; ")
        : `The request failed (${response.status}).`;
    throw new Error(message);
  }
  return response.json();
}

async function loadRule() {
  const rule = await fetchJson(`/rules/${encodeURIComponent(procedureSelect.value)}`);
  diagnosisOptions.replaceChildren();
  [...rule.covered_dx, ...rule.non_covered_dx].forEach((code) => {
    const option = document.createElement("option");
    option.value = code;
    diagnosisOptions.append(option);
  });
  checklist.replaceChildren();
  rule.required_elements.forEach((element) => {
    const label = document.createElement("label");
    label.className = "check-row";
    const input = document.createElement("input");
    input.type = "checkbox";
    input.value = element.id;
    const text = document.createElement("span");
    text.textContent = element.label;
    label.append(input, text);
    checklist.append(label);
  });
}

function renderResult(data) {
  setBadge("coverage", data.coverage_status);
  setBadge("overall", data.overall_result);
  setBadge("risk", data.risk_level);
  document.getElementById("report-cpt").textContent = data.cpt;
  document.getElementById("report-diagnosis").textContent = data.icd10;
  document.getElementById("policy").textContent = data.policy
    ? data.policy.policy_name
    : "No matching documentation checklist";
  document.getElementById("effective-date").textContent = data.policy?.effective_date || "Not applicable";
  document.getElementById("jurisdiction").textContent = data.policy?.jurisdiction || "Not applicable";
  document.getElementById("explanation").textContent = data.explanation;
  document.getElementById("disclaimer").textContent = data.disclaimer;

  renderElements("provided", data.provided_elements, "None");
  renderElements("missing", data.missing_elements, "None");
  results.hidden = false;
}

function setBadge(id, value) {
  const badge = document.getElementById(id);
  const labels = {
    COVERED: "Matches documentation checklist",
    NOT_COVERED: "Not on documentation checklist",
    UNKNOWN: "Unknown",
    PASS: "Pass",
    CONDITIONAL_PASS: "Some items to check",
    FAIL: "Fail",
    REVIEW_REQUIRED: "Needs review",
    LOW: "Low",
    MODERATE: "Medium",
    HIGH: "High",
    UNDETERMINED: "Not checked",
  };
  badge.textContent = labels[value] || value.replaceAll("_", " ");
  badge.className = `status-badge status-${value.toLowerCase().replaceAll("_", "-")}`;
}

function renderElements(id, elements, emptyMessage) {
  const list = document.getElementById(id);
  list.replaceChildren();
  if (elements.length === 0) {
    const item = document.createElement("li");
    item.textContent = emptyMessage;
    item.className = "empty-item";
    list.append(item);
  } else {
    elements.forEach((element) => {
      const item = document.createElement("li");
      item.textContent = element.label;
      list.append(item);
    });
  }
}

async function initialize() {
  const rules = await fetchJson("/rules");
  if (rules.length === 0) {
    throw new Error("No documentation checklists are available.");
  }
  procedureSelect.replaceChildren();
  rules.forEach((rule) => {
    const option = document.createElement("option");
    option.value = rule.cpt_code;
    option.textContent = `${rule.cpt_code} — ${rule.policy_name}`;
    procedureSelect.append(option);
  });
  await loadRule();
  formControls.forEach((control) => {
    control.disabled = false;
  });
}

procedureSelect.addEventListener("change", () => {
  results.hidden = true;
  formError.hidden = true;
  diagnosisInput.value = "";
  const loadingMessage = document.createElement("p");
  loadingMessage.textContent = "Loading documentation checklist...";
  checklist.replaceChildren(loadingMessage);
  formControls.forEach((control) => {
    control.disabled = true;
  });
  loadRule()
    .then(() => formControls.forEach((control) => {
      control.disabled = false;
    }))
    .catch((error) => {
      showError(formError, error.message);
    });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  formError.hidden = true;
  results.hidden = true;
  const documentation = [...checklist.querySelectorAll("input:checked")].map((item) => item.value);
  submitButton.disabled = true;
  submitButton.textContent = "Checking...";
  try {
    const data = await fetchJson("/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        cpt: procedureSelect.value,
        icd10: diagnosisInput.value,
        documentation,
      }),
    });
    renderResult(data);
  } catch (error) {
    showError(formError, error.message);
  } finally {
    submitButton.disabled = false;
    submitButton.textContent = "Evaluate criteria";
  }
});

function printReport(report) {
  document.body.dataset.printReport = report;
  window.print();
}

window.addEventListener("afterprint", () => { delete document.body.dataset.printReport; });
document.getElementById("print-button").addEventListener("click", () => printReport("manual"));

initialize().catch((error) => {
  showError(document.getElementById("startup-error"), error.message);
});
