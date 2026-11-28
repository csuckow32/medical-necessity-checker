const capForm = document.getElementById("cap-form");
const capStart = document.getElementById("cap-start");
const capTarget = document.getElementById("cap-target");
const workspaceError = document.getElementById("workspace-error");
const workspaceMessage = document.getElementById("workspace-message");
let workspaceBusy = false;
const actionDefaults = [
  ["Conduct provider and coder education on documentation criteria", "Clinical Documentation Lead", 14],
  ["Update EHR templates with documentation prompts", "Clinic / EHR Manager", 30],
  ["Plan a simulated pre-bill chart review", "Revenue Integrity / Billing Lead", 45],
  ["Perform weekly targeted sample audits for 30 days", "Compliance Auditor / Team Lead", 30],
  ["Review the dashboard each month", "Clinic manager", 30],
  ["Run another audit and compare results", "Team lead", 90],
];

function localDate() {
  const today = new Date();
  return `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
}

function offsetDate(value, days) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) throw new Error("Choose a valid plan start date.");
  const date = new Date(`${value}T12:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

function renderActions(actions) {
  const container = document.getElementById("cap-actions");
  container.replaceChildren();
  actions.forEach((action, index) => {
    const fieldset = document.createElement("fieldset");
    const legend = document.createElement("legend");
    legend.textContent = `Action ${index + 1}`;
    fieldset.append(legend);
    [["action", "Action", "text", 200], ["owner", "Action owner", "text", 100],
      ["deadline", "Target completion date", "date"]].forEach(([key, title, type, limit]) => {
      const label = document.createElement("label");
      label.textContent = title;
      const input = document.createElement("input");
      input.dataset.capKey = key;
      input.type = type;
      input.required = true;
      if (limit) input.maxLength = limit;
      input.value = action[key];
      label.append(input);
      fieldset.append(label);
    });
    const label = document.createElement("label");
    label.textContent = "Status";
    const select = document.createElement("select");
    select.dataset.capKey = "status";
    ["Not started", "Scheduled", "In progress", "Completed"].forEach((status) => {
      const option = document.createElement("option");
      option.value = status;
      option.textContent = status;
      select.append(option);
    });
    select.value = action.status;
    label.append(select);
    fieldset.append(label);
    container.append(fieldset);
  });
}

function readCap() {
  return {
    start_date: capStart.value,
    target: Number(capTarget.value),
    actions: [...document.querySelectorAll("#cap-actions fieldset")].map((fieldset) =>
      Object.fromEntries([...fieldset.querySelectorAll("[data-cap-key]")]
        .map((input) => [input.dataset.capKey, input.value.trim()]))),
  };
}

function updateImprovement() {
  const baseline = document.getElementById("cap-baseline");
  const variance = generatedAudit && capTarget.value !== "" && capTarget.validity.valid
    ? `${(generatedAudit.compliance_rate - Number(capTarget.value)).toFixed(2)} percentage points`
    : "Set a valid target";
  baseline.textContent = generatedAudit
    ? `Simulated pass rate: ${generatedAudit.compliance_rate}% (${generatedAudit.pass_count} of ${generatedAudit.sample_size} encounters). ` +
      `Audit period: ${generatedAudit.period_start} to ${generatedAudit.period_end}. ` +
      `Variance from target (rate minus target): ${variance}. ` +
      "This does not measure real compliance or predict future results."
    : "Make an audit to see results. Results clear when you change the visits.";
  const list = document.getElementById("cap-deficiencies");
  list.replaceChildren();
  if (generatedAudit) {
    [...generatedAudit.criteria]
      .filter((item) => item.not_met || item.review_required)
      .sort((a, b) => (b.not_met + b.review_required) - (a.not_met + a.review_required))
      .slice(0, 3).forEach((criterion) => {
        const item = document.createElement("li");
        item.textContent = `${criterion.label}: ${criterion.not_met} not met; ` +
          `${criterion.review_required} need review; ${criterion.rate}% met (${criterion.denominator} visits checked).`;
        list.append(item);
      });
  }
  const actions = readCap().actions;
  const completed = actions.filter((action) => action.status === "Completed").length;
  document.getElementById("cap-audit-summary").textContent = generatedAudit
    ? `Baseline simulated pass rate: ${generatedAudit.compliance_rate}% ` +
      `(${generatedAudit.pass_count} of ${generatedAudit.sample_size} encounters passed). ` +
      `Audit period: ${generatedAudit.period_start} to ${generatedAudit.period_end}.`
    : "Make an audit first to see which items need attention.";
  const empty = document.getElementById("dashboard-empty");
  empty.hidden = !!generatedAudit;
  document.getElementById("dashboard-rates").hidden = !generatedAudit;
  if (generatedAudit) {
    createAuditTable("dashboard-rates", auditCriterionHeaders,
      generatedAudit.criteria.map((item) => [
        item.label, item.met, item.not_met, item.review_required,
        item.denominator, `${item.rate}%`,
      ]));
  }
  if (generatedAudit?.unmatched_count) {
    const item = document.createElement("li");
    item.textContent = `${generatedAudit.unmatched_count} visit(s) did not match a checklist. Check the procedure and diagnosis.`;
    list.prepend(item);
  }
  document.getElementById("dashboard-progress").textContent =
    `Corrective actions completed: ${completed} of ${actions.length}. ` +
    `Target pass rate: ${capTarget.value}%. ` +
    (capStart.value && capStart.validity.valid ? `Suggested re-audit date: ${offsetDate(capStart.value, 90)} (90 days).` : "Set a plan start date.");
  document.getElementById("cap-goal").textContent = capStart.value && capStart.validity.valid
    ? `Target: ${capTarget.value}% simulated pass rate by ${offsetDate(capStart.value, 90)}. ` +
      `Remediation status: ${completed} of ${actions.length} corrective actions completed.`
    : "Set a start date to calculate the 90-day goal date.";
}

capStart.value = localDate();
renderActions(actionDefaults.map(([action, owner, days]) => ({
  action, owner, deadline: offsetDate(capStart.value, days), status: "Not started",
})));
updateImprovement();
document.addEventListener("audit-updated", updateImprovement);
capForm.addEventListener("input", () => {
  document.body.dataset.capEdited = "true";
  updateImprovement();
});
function auditInput() {
  return {
    auditor: document.getElementById("audit-auditor").value,
    period_start: document.getElementById("audit-start").value,
    period_end: document.getElementById("audit-end").value,
    encounters: auditEncounters,
  };
}

function downloadWorkspace(data) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = `practice-workspace-${localDate()}.json`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function workspaceOperation(operation) {
  if (workspaceBusy || auditBusy) return;
  workspaceError.hidden = true;
  workspaceMessage.textContent = "";
  workspaceBusy = true;
  const controls = [...document.querySelectorAll("main input, main button, main select, main textarea")];
  const disabled = controls.map((control) => control.disabled);
  controls.forEach((control) => { control.disabled = true; });
  try {
    await operation();
  } catch (error) {
    showError(workspaceError, error.message);
  } finally {
    controls.forEach((control, index) => { control.disabled = disabled[index]; });
    document.getElementById("add-encounter").disabled = !confirmedNoteForAudit;
    workspaceBusy = false;
    refreshSample();
  }
}

capForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!generatedAudit) {
    showError(workspaceError, "Create an up-to-date audit before saving your work.");
    return;
  }
  const payload = {format: "synthetic-hbot-workspace-v1", audit: auditInput(), cap: readCap()};
  workspaceOperation(async () => {
    const validated = await fetchJson("/workspace/validate", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload),
    });
    downloadWorkspace(validated);
    workspaceMessage.textContent = "Saved. Check your downloads folder. The file includes full practice notes.";
  });
});

document.getElementById("import-workspace").addEventListener("click", () => {
  const file = document.getElementById("workspace-file").files[0];
  if (!file || !document.getElementById("import-confirm").checked) {
    showError(workspaceError, "Choose a saved work file and confirm that it can replace your current work.");
    return;
  }
  if (file.size > 10000000) {
    showError(workspaceError, "Saved work files must be 10 MB or smaller.");
    return;
  }
  workspaceOperation(async () => {
    const validated = await fetchJson("/workspace/validate", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: await file.text(),
    });
    const report = await fetchJson("/audits/report", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(validated.audit),
    });
    // Replace existing work only after both validation and re-analysis succeed.
    auditEncounters.splice(0, auditEncounters.length, ...validated.audit.encounters);
    document.getElementById("audit-auditor").value = validated.audit.auditor;
    document.getElementById("audit-start").value = validated.audit.period_start;
    document.getElementById("audit-end").value = validated.audit.period_end;
    capStart.value = validated.cap.start_date;
    capTarget.value = validated.cap.target;
    renderActions(validated.cap.actions);
    invalidateAudit();
    generatedAudit = report;
    renderAudit(report);
    clearAuditCandidate();
    noteReport.hidden = true;
    diagnosisReview.hidden = true;
    document.getElementById("import-confirm").checked = false;
    workspaceMessage.textContent = "Work restored. The app checked the saved notes again.";
  });
});

document.getElementById("print-cap").addEventListener("click", () => {
  if (capForm.reportValidity()) {
    const plan = readCap();
    if (plan.actions.some((action) => action.deadline < plan.start_date)) {
      showError(workspaceError, "Action deadlines cannot be before the plan start date.");
      return;
    }
    printReport("cap");
  }
});
