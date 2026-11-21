const noteForm = document.getElementById("note-form");
const noteInput = document.getElementById("provider-note");
const noteProcedure = document.getElementById("note-procedure");
const noteError = document.getElementById("note-error");
const diagnosisReview = document.getElementById("diagnosis-review");
const noteReport = document.getElementById("note-report");
const confirmNote = document.getElementById("confirm-note");
const analyzeNote = document.getElementById("analyze-note");
const exampleNote = document.getElementById("example-note");
const exampleDexa = document.getElementById("example-dexa");
const exampleDexaFail = document.getElementById("example-dexa-fail");
const noteExampleButtons = [exampleNote, exampleDexa, exampleDexaFail];
const notePoliciesReady = fetchJson("/note-policies");
notePoliciesReady.then(() => {
  noteExampleButtons.forEach((button) => { button.disabled = false; });
}).catch((error) => showError(noteError, `Could not load the practice checklists: ${error.message}`));
let noteRequestVersion = 0;
let confirmedNoteForAudit = null;

function clearAuditCandidate() {
  confirmedNoteForAudit = null;
  document.getElementById("add-encounter").disabled = true;
  document.getElementById("encounter-message").textContent = "";
  document.getElementById("encounter-error").hidden = true;
}

function invalidateNote() {
  clearAuditCandidate();
  noteRequestVersion += 1;
  diagnosisReview.hidden = true;
  noteReport.hidden = true;
  noteError.hidden = true;
  confirmNote.disabled = true;
}

noteInput.addEventListener("input", invalidateNote);
noteProcedure.addEventListener("input", invalidateNote);

function renderNote(data) {
  document.getElementById("note-report-procedure").textContent = data.procedure;
  document.getElementById("note-report-diagnosis").textContent =
    data.confirmed_diagnosis || "Not confirmed";
  setBadge("note-overall", data.overall_result);
  document.getElementById("note-explanation").textContent = data.explanation;
  document.getElementById("note-policy").textContent = data.policy
    ? `${data.policy.policy_name} (${data.policy.policy_id}, v${data.policy.version}). ` +
      `${data.policy.jurisdiction}. Source: ${data.policy.source}.`
    : "No matching practice checklist.";
  const list = document.getElementById("note-checklist");
  list.replaceChildren();
  data.checklist.forEach((criterion) => {
    const item = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = criterion.label;
    const status = document.createElement("span");
    status.className = `status-badge status-${criterion.status.toLowerCase().replaceAll("_", "-")}`;
    status.textContent = criterion.status.replaceAll("_", " ");
    const explanation = document.createElement("p");
    explanation.textContent = criterion.explanation;
    item.append(title, " ", status, explanation);
    criterion.evidence.forEach((text) => {
      const quote = document.createElement("blockquote");
      quote.textContent = text;
      item.append(quote);
    });
    if (!criterion.evidence.length) {
      const absent = document.createElement("p");
      absent.className = "hint";
      absent.textContent = "No supported information found in the note.";
      item.append(absent);
    }
    list.append(item);
  });
  const warnings = document.getElementById("note-warnings");
  warnings.replaceChildren();
  data.warnings.forEach((text) => {
    const item = document.createElement("li");
    item.textContent = text;
    warnings.append(item);
  });
  noteReport.hidden = false;
}

function renderDiagnoses(data) {
  const list = document.getElementById("note-diagnoses");
  list.replaceChildren();
  data.diagnoses.forEach((diagnosis) => {
    const label = document.createElement("label");
    label.className = "check-row";
    const radio = document.createElement("input");
    radio.type = "radio";
    radio.name = "note-diagnosis";
    radio.value = diagnosis.code;
    radio.addEventListener("change", () => {
      clearAuditCandidate();
      confirmNote.disabled = false;
      noteReport.hidden = true;
    });
    const text = document.createElement("span");
    text.textContent = `${diagnosis.code} - ${diagnosis.label}. Found in note: ${diagnosis.evidence.join(" / ")}`;
    label.append(radio, text);
    list.append(label);
  });
  if (!data.diagnoses.length) {
    const message = document.createElement("p");
    message.textContent = "No diagnosis found. Add a Diagnosis: line to the note and check it again.";
    list.append(message);
  }
  diagnosisReview.hidden = false;
}

async function analyzeProviderNote(confirmedDiagnosis = null) {
  clearAuditCandidate();
  const version = ++noteRequestVersion;
  noteError.hidden = true;
  noteReport.hidden = true;
  analyzeNote.disabled = true;
  confirmNote.disabled = true;
  noteExampleButtons.forEach((button) => { button.disabled = true; });
  noteInput.readOnly = true;
  noteProcedure.readOnly = true;
  document.querySelectorAll('input[name="note-diagnosis"]').forEach((radio) => {
    radio.disabled = true;
  });
  const payload = {
    note: noteInput.value,
    procedure: noteProcedure.value.trim(),
    confirmed_diagnosis: confirmedDiagnosis,
  };
  try {
    const data = await fetchJson("/notes/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (version !== noteRequestVersion) return;
    if (!confirmedDiagnosis) renderDiagnoses(data);
    renderNote(data);
    if (confirmedDiagnosis) {
      confirmedNoteForAudit = {...payload};
      document.getElementById("add-encounter").disabled = false;
    }
  } catch (error) {
    if (version === noteRequestVersion) showError(noteError, error.message);
  } finally {
    analyzeNote.disabled = false;
    noteExampleButtons.forEach((button) => { button.disabled = false; });
    noteInput.readOnly = false;
    noteProcedure.readOnly = false;
    document.querySelectorAll('input[name="note-diagnosis"]').forEach((radio) => {
      radio.disabled = false;
    });
    confirmNote.disabled = diagnosisReview.hidden ||
      !document.querySelector('input[name="note-diagnosis"]:checked');
  }
}

noteForm.addEventListener("submit", (event) => {
  event.preventDefault();
  invalidateNote();
  analyzeProviderNote();
});

confirmNote.addEventListener("click", () => {
  const diagnosis = document.querySelector('input[name="note-diagnosis"]:checked');
  if (diagnosis) analyzeProviderNote(diagnosis.value);
});

async function loadNoteExample(procedure, fail = false) {
  try {
    const policies = await notePoliciesReady;
    const policy = policies.find((item) => item.procedure === procedure);
    if (!policy) throw new Error("No example is available for this procedure.");
    invalidateNote();
    noteProcedure.value = policy.procedure;
    noteInput.value = fail
      ? policy.example_note.replace("No DEXA in the past 2 years", "Repeat DEXA too soon")
      : policy.example_note;
  } catch (error) {
    showError(noteError, error.message);
  }
}

exampleNote.addEventListener("click", () => loadNoteExample("99183"));
exampleDexa.addEventListener("click", () => loadNoteExample("77080"));
exampleDexaFail.addEventListener("click", () => loadNoteExample("77080", true));

document.getElementById("print-note").addEventListener("click", () => printReport("note"));
