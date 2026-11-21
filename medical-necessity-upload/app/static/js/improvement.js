const capForm = document.getElementById("cap-form");
const capStart = document.getElementById("cap-start");
const capTarget = document.getElementById("cap-target");
const workspaceError = document.getElementById("workspace-error");
const workspaceMessage = document.getElementById("workspace-message");
let workspaceBusy = false;
const actionDefaults = [
  ["Train providers and review policy sources", "Compliance specialist", 14],
  ["Update the note template", "Wound-care providers and clinic manager", 30],
  ["Plan how to review notes before billing", "Billing department", 45],
  ["Check a few notes each week for the first 30 days", "Compliance specialist", 30],
  ["Review the dashboard each month", "Clinic manager", 30],
  ["Repeat the audit and review results", "Compliance specialist", 90],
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
    [["action", "Action", "text", 200], ["owner", "Person responsible", "text", 100],
      ["deadline", "Deadline", "date"]].forEach(([key, title, type, limit]) => {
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
  baseline.textContent = generatedAudit
    ? `Current audit: ${generatedAudit.compliance_rate}% passed (${generatedAudit.pass_count} of ${generatedAudit.sample_size} visits). ` +
      `Dates: ${generatedAudit.period_start} to ${generatedAudit.period_end}. ` +
      `Distance from goal: ${Math.max(0, Number(capTarget.value) - generatedAudit.compliance_rate).toFixed(2)} percentage points. ` +
      `Improvement and risk have not been measured.`
    : "Create an audit to see the current results. Old results are cleared when the visits change.";
  const list = document.getElementById("cap-deficiencies");
  list.replaceChildren();
  if (generatedAudit) {
    [...generatedAudit.criteria]
      .filter((item) => item.not_met || item.review_required)
      .sort((a, b) => (b.not_met + b.review_required) - (a.not_met + a.review_required))
      .slice(0, 3).forEach((criterion) => {
        const item = document.createElement("li");
        item.textContent = `${criterion.policy_id} / ${criterion.label}: ${criterion.not_met} not met; ` +
          `${criterion.review_required} need review; ${criterion.rate}% met (${criterion.denominator} matching visits).`;
        list.append(item);
      });
  }
  const actions = readCap().actions;
  const completed = actions.filter((action) => action.status === "Completed").length;
  document.getElementById("cap-audit-summary").textContent = generatedAudit
    ? `Current audit: ${generatedAudit.compliance_rate}% passed; ` +
      `${generatedAudit.sample_size} ${generatedAudit.sample_size === 1 ? "visit" : "visits"}, ` +
      `${generatedAudit.period_start} to ${generatedAudit.period_end}.`
    : "Create an audit to connect this plan to your results.";
  const empty = document.getElementById("dashboard-empty");
  empty.hidden = !!generatedAudit;
  document.getElementById("dashboard-rates").hidden = !generatedAudit;
  if (generatedAudit) {
    createAuditTable("dashboard-rates", ["Checklist / Item", "Met", "Not met", "Needs review", "Matching visits", "Met rate"],
      generatedAudit.criteria.map((item) => [
        `${item.policy_id}: ${item.label}`, item.met, item.not_met, item.review_required,
        item.denominator, `${item.rate}%`,
      ]));
  }
  if (generatedAudit?.unmatched_count) {
    const item = document.createElement("li");
    item.textContent = `${generatedAudit.unmatched_count} visit(s) did not match a practice checklist; review the procedure and diagnosis.`;
    list.prepend(item);
  }
  document.getElementById("dashboard-progress").textContent =
    `${completed} of ${actions.length} actions marked complete by you. ` +
    `Target: ${capTarget.value}%. ` +
    (capStart.value && capStart.validity.valid ? `Goal date for another audit: ${offsetDate(capStart.value, 90)} (90 days).` : "Set a plan start date.");
  document.getElementById("cap-goal").textContent = capStart.value && capStart.validity.valid
    ? `Goal: ${capTarget.value}% by ${offsetDate(capStart.value, 90)} (90 days). ` +
      `${completed} of ${actions.length} actions marked complete by you.`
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
document.getElementById("cap-suggest").addEventListener("click", () => {
  if (!capStart.reportValidity()) return;
  const deadlines = document.querySelectorAll('#cap-actions [data-cap-key="deadline"]');
  deadlines.forEach((input, index) => {
    input.value = offsetDate(capStart.value, actionDefaults[index]?.[2] || 90);
  });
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
  link.download = `synthetic-hbot-workspace-${localDate()}.json`;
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
    workspaceMessage.textContent = "Save requested. Check your downloads for the file; it contains full practice notes.";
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
    workspaceMessage.textContent = "Work restored. The audit was calculated again from the saved notes.";
  });
});

const hbotBuilderDefinitions = [
  ["Provider", "text"], ["Diagnosis", "text"], ["Wound location", "text"],
  ["Wound size", "text"], ["Signs of infection", "text"], ["Imaging results", "text"],
  ["Wagner Classification", ["", "Grade 0", "Grade I", "Grade II", "Grade III", "Grade IV", "Grade V"]],
  ["Offloading", "text"], ["Debridement", "text"], ["Dressings", "text"],
  ["Antibiotics", "text"], ["NPWT", "text"], ["Standard therapy duration", "text"],
  ["Standard wound therapy", ["", "Failed", "Improving", "Not tried"]],
  ["Failed therapy narrative", "text"],
  ["HBOT treatment plan", ["", "Documented", "Not recommended", "Not documented"]],
  ["Planned sessions", "text"], ["Treatment frequency", "text"],
  ["Physician supervision", ["", "Documented", "Not documented", "Not applicable"]],
  ["Supervising physician", "text"], ["Session date and time", "text"],
  ["Session ATA", "number"], ["Session duration (minutes)", "number"],
  ["Complications", "text"],
  ["Weekly wound reassessment", ["", "Documented", "Not documented", "Not performed"]],
  ["Wound progress and plan adjustments", "text"],
  ["Billing review", ["", "Verified", "Incorrect", "Not verified"]],
  ["Electronically signed by", "text"], ["Signature date", "date"],
];
const dexaBuilderDefinitions = [
  ["Provider", "text"], ["Diagnosis", "text"],
  ["DEXA indication", ["", "Documented", "Not documented", "Screening without risk factors"]],
  ["Indication details", "text"],
  ["Osteoporosis risk factors", ["", "Documented", "Not documented", "No risk factors"]],
  ["Risk factor details", "text"],
  ["Prior Testing", ["", "No DEXA in the past 2 years", "Repeat DEXA too soon"]],
  ["Provider interpretation", ["", "Documented", "Not documented", "Pending"]],
  ["Interpretation details", "text"], ["Plan", "text"],
  ["Provider Signature", "text"], ["Signature date", "date"],
];
const builderProcedure = document.getElementById("builder-procedure");
const builderDrafts = new Map();
const builderLayouts = {"99183": hbotBuilderDefinitions, "77080": dexaBuilderDefinitions};
let displayedBuilderProcedure = "99183";

function renderBuilder(procedure) {
  const definitions = builderLayouts[procedure];
  if (!definitions) throw new Error("No note template is available for this procedure.");
  const container = document.getElementById("builder-fields");
  container.replaceChildren();
  const draft = builderDrafts.get(procedure) || {};
  definitions.forEach(([title, type], index) => {
    const label = document.createElement("label");
    label.textContent = title;
    const input = document.createElement(Array.isArray(type) ? "select" : "input");
    input.dataset.noteField = title;
    input.id = `builder-${index}`;
    if (Array.isArray(type)) {
      type.forEach((value) => {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = value || "Not entered";
        input.append(option);
      });
    } else {
      input.type = type;
      if (type === "text") input.maxLength = 500;
      if (type === "number") {
        input.min = "0.01";
        input.max = title === "Session ATA" ? "99" : "999";
        input.step = title === "Session ATA" ? "0.01" : "1";
        if (title !== "Session ATA") input.min = "1";
      }
    }
    input.autocomplete = "off";
    input.value = draft[title] || "";
    label.append(input);
    container.append(label);
  });
}

renderBuilder(displayedBuilderProcedure);
notePoliciesReady.then((policies) => {
  policies.forEach((policy) => {
    if (!builderLayouts[policy.procedure]) return;
    const option = document.createElement("option");
    option.value = policy.procedure;
    option.textContent = `${policy.procedure} - ${policy.policy_name}`;
    builderProcedure.append(option);
  });
  builderProcedure.value = displayedBuilderProcedure;
  builderProcedure.disabled = false;
  document.getElementById("builder-submit").disabled = false;
}).catch((error) => showError(document.getElementById("builder-error"), `Could not load the practice checklists: ${error.message}`));

builderProcedure.addEventListener("change", () => {
  builderDrafts.set(displayedBuilderProcedure, Object.fromEntries(
    [...document.querySelectorAll("[data-note-field]")]
      .map((input) => [input.dataset.noteField, input.value])));
  displayedBuilderProcedure = builderProcedure.value;
  renderBuilder(displayedBuilderProcedure);
  document.getElementById("builder-message").textContent = "";
  document.getElementById("builder-error").hidden = true;
});

document.getElementById("builder-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const fields = Object.fromEntries([...document.querySelectorAll("[data-note-field]")]
    .map((input) => [input.dataset.noteField, input.value.trim()]));
  const lines = ["SYNTHETIC CLASSROOM NOTE - NOT A REAL PATIENT", `CPT: ${builderProcedure.value}`];
  for (const [key, value] of Object.entries(fields)) {
    if (!value || key.startsWith("Session ATA") || key === "Session duration (minutes)") continue;
    lines.push(`${key}: ${value}`);
  }
  if (fields["Session ATA"] && fields["Session duration (minutes)"]) {
    lines.push(`Session details: ATA ${fields["Session ATA"]}; duration ${fields["Session duration (minutes)"]} minutes`);
  }
  const note = lines.join("\n");
  const error = document.getElementById("builder-error");
  error.hidden = true;
  if (note.length > 20000) {
    showError(error, "The note is over 20,000 characters. Shorten the text fields.");
    return;
  }
  invalidateNote();
  noteProcedure.value = builderProcedure.value;
  noteInput.value = note;
  document.getElementById("builder-message").textContent =
    "Note sent to the checker. Review it, find the diagnosis, and confirm it to check the note.";
  navigateApp("/checker");
  noteInput.focus();
});

const slides = [
  ["HBOT and DEXA notes: practice training", "These checklists are made up. The presenter is the reviewer named in the current audit. Check official sources before any real care or billing use."],
  ["Why clear notes matter", "Clear notes make review easier. A practice score is not a coverage decision. A 95% target is a goal, not a prediction."],
  ["What this app covers", "The app has two made-up examples: HBOT 99183 / E11.621 and DEXA 77080 / M81.0. NCD 20.29 is a national policy, not a local policy. The app does not fetch or verify real policies. A code alone does not determine whether a policy applies."],
  ["Diabetic wound checklist", "Confirm the diagnosis written in the note. Review the Wagner grade and failed standard treatment. This practice checklist does not include every real coverage, treatment-duration, or coding rule."],
  ["Different checklists", "The HBOT checklist looks for the grade, treatment, plan, supervision, session details, and other fields. DEXA looks for the reason for the scan, risk factors, prior tests, and interpretation. The DEXA two-year rule and weekly HBOT wound checks are not verified real requirements."],
  ["Audit results and missing information", "Use information from each visit's note. MET, NOT MET, and REVIEW REQUIRED mean different things. Missing, conflicting, or unsupported information must not be treated as a pass."],
  ["Practice note template", "Use the note builder without real patient information. Leave unknown facts blank. Never make up a grade, signature, treatment history, or other information just to improve a score."],
  ["Who does what", "Providers review notes for accuracy. Compliance staff coordinate training and checks. Billing staff and managers review local processes. People enter task statuses and must follow up on them."],
  ["Repeat the audit", "Check progress toward the goal after 90 days. Use comparable samples and policy versions before reporting improvement. Ask qualified reviewers about real coverage questions."],
];
slides.forEach(([title, text], index) => {
  const article = document.createElement("article");
  article.className = "education-slide";
  const heading = document.createElement("h3");
  heading.textContent = `${index + 1}. ${title}`;
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  article.append(heading, paragraph);
  document.getElementById("education-slides").append(article);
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
document.getElementById("print-education").addEventListener("click", () => printReport("education"));
