const els = {
  tabButtons: document.querySelectorAll(".tab-button"),
  tabPanels: document.querySelectorAll(".tab-panel"),
  studentId: document.querySelector("#studentId"),
  subject: document.querySelector("#subject"),
  course: document.querySelector("#course"),
  lesson: document.querySelector("#lesson"),
  sentence: document.querySelector("#sentence"),
  annBtn: document.querySelector("#annBtn"),
  gemmaBtn: document.querySelector("#gemmaBtn"),
  teachingModel: document.querySelector("#teachingModel"),
  clearBtn: document.querySelector("#clearBtn"),
  refreshMaterialsBtn: document.querySelector("#refreshMaterialsBtn"),
  generateExerciseBtn: document.querySelector("#generateExerciseBtn"),
  nextExerciseBtn: document.querySelector("#nextExerciseBtn"),
  generateFromSelectedMaterialsBtn: document.querySelector("#generateFromSelectedMaterialsBtn"),
  refreshGnnBtn: document.querySelector("#refreshGnnBtn"),
  importMaterialBtn: document.querySelector("#importMaterialBtn"),
  refreshCandidatesBtn: document.querySelector("#refreshCandidatesBtn"),
  approveSelectedBtn: document.querySelector("#approveSelectedBtn"),
  ignoreSelectedBtn: document.querySelector("#ignoreSelectedBtn"),
  approveAllBtn: document.querySelector("#approveAllBtn"),
  applyApprovedBtn: document.querySelector("#applyApprovedBtn"),
  retrainBtn: document.querySelector("#retrainBtn"),
  refreshConflictsBtn: document.querySelector("#refreshConflictsBtn"),
  normalizeSampleBtn: document.querySelector("#normalizeSampleBtn"),
  addCandidateBtn: document.querySelector("#addCandidateBtn"),
  clearSampleBtn: document.querySelector("#clearSampleBtn"),
  refreshLabelsBtn: document.querySelector("#refreshLabelsBtn"),
  saveLabelBtn: document.querySelector("#saveLabelBtn"),
  status: document.querySelector("#status"),
  annMeta: document.querySelector("#annMeta"),
  archiveMeta: document.querySelector("#archiveMeta"),
  archiveWarning: document.querySelector("#archiveWarning"),
  archiveWarningText: document.querySelector("#archiveWarningText"),
  goConflictReviewBtn: document.querySelector("#goConflictReviewBtn"),
  analyzedSentence: document.querySelector("#analyzedSentence"),
  explanation: document.querySelector("#explanation"),
  diagnosisBox: document.querySelector("#diagnosisBox"),
  diagnosisIcon: document.querySelector("#diagnosisIcon"),
  diagnosis: document.querySelector("#diagnosis"),
  diagnosisPanel: document.querySelector("#diagnosisPanel"),
  teachingModelUsed: document.querySelector("#teachingModelUsed"),
  gemma: document.querySelector("#gemma"),
  exerciseCard: document.querySelector("#exerciseCard"),
  exerciseType: document.querySelector("#exerciseType"),
  exercisePrompt: document.querySelector("#exercisePrompt"),
  exerciseLesson: document.querySelector("#exerciseLesson"),
  exerciseTarget: document.querySelector("#exerciseTarget"),
  exerciseHint: document.querySelector("#exerciseHint"),
  exerciseMessage: document.querySelector("#exerciseMessage"),
  exerciseAnswer: document.querySelector("#exerciseAnswer"),
  showExerciseAnswerBtn: document.querySelector("#showExerciseAnswerBtn"),
  nextExerciseCardBtn: document.querySelector("#nextExerciseCardBtn"),
  exerciseResult: document.querySelector("#exerciseResult"),
  exerciseContextWarning: document.querySelector("#exerciseContextWarning"),
  exerciseResultMode: document.querySelector("#exerciseResultMode"),
  exerciseResultPrompt: document.querySelector("#exerciseResultPrompt"),
  exerciseResultAnswer: document.querySelector("#exerciseResultAnswer"),
  exerciseResultReconstructed: document.querySelector("#exerciseResultReconstructed"),
  exerciseResultExpected: document.querySelector("#exerciseResultExpected"),
  exerciseResultExpectedSentence: document.querySelector("#exerciseResultExpectedSentence"),
  exerciseResultTarget: document.querySelector("#exerciseResultTarget"),
  exerciseResultMatch: document.querySelector("#exerciseResultMatch"),
  exerciseDiff: document.querySelector("#exerciseDiff"),
  exerciseDiffStudent: document.querySelector("#exerciseDiffStudent"),
  exerciseDiffExpected: document.querySelector("#exerciseDiffExpected"),
  exerciseDiffHint: document.querySelector("#exerciseDiffHint"),
  exerciseDiagnosisSupplement: document.querySelector("#exerciseDiagnosisSupplement"),
  grammarExplanationCard: document.querySelector("#grammarExplanationCard"),
  grammarLabel: document.querySelector("#grammarLabel"),
  grammarPattern: document.querySelector("#grammarPattern"),
  grammarExamples: document.querySelector("#grammarExamples"),
  moreGrammarExamplesBtn: document.querySelector("#moreGrammarExamplesBtn"),
  summary: document.querySelector("#summary"),
  masterySummary: document.querySelector("#masterySummary"),
  recentErrors: document.querySelector("#recentErrors"),
  reviewQueue: document.querySelector("#reviewQueue"),
  archiveCurrentStudent: document.querySelector("#archiveCurrentStudent"),
  archiveRoot: document.querySelector("#archiveRoot"),
  archiveName: document.querySelector("#archiveName"),
  saveArchiveBtn: document.querySelector("#saveArchiveBtn"),
  loadArchiveBtn: document.querySelector("#loadArchiveBtn"),
  resetStudentBtn: document.querySelector("#resetStudentBtn"),
  refreshArchivesBtn: document.querySelector("#refreshArchivesBtn"),
  archiveMessage: document.querySelector("#archiveMessage"),
  archiveList: document.querySelector("#archiveList"),
  materialsList: document.querySelector("#materialsList"),
  materialDetail: document.querySelector("#materialDetail"),
  gnnSummary: document.querySelector("#gnnSummary"),
  importPath: document.querySelector("#importPath"),
  importAction: document.querySelector("#importAction"),
  importActionHelp: document.querySelector("#importActionHelp"),
  importReport: document.querySelector("#importReport"),
  candidateRows: document.querySelector("#candidateRows"),
  candidateMessage: document.querySelector("#candidateMessage"),
  conflictRows: document.querySelector("#conflictRows"),
  conflictMessage: document.querySelector("#conflictMessage"),
  conflictStatusFilter: document.querySelector("#conflictStatusFilter"),
  conflictPageSize: document.querySelector("#conflictPageSize"),
  conflictPager: document.querySelector("#conflictPager"),
  candidateSearch: document.querySelector("#candidateSearch"),
  candidateStatusFilter: document.querySelector("#candidateStatusFilter"),
  candidatePageSize: document.querySelector("#candidatePageSize"),
  candidatePager: document.querySelector("#candidatePager"),
  candidateText: document.querySelector("#candidateText"),
  candidateLabel: document.querySelector("#candidateLabel"),
  candidatePattern: document.querySelector("#candidatePattern"),
  candidateExplanation: document.querySelector("#candidateExplanation"),
  candidateSubject: document.querySelector("#candidateSubject"),
  candidateCourse: document.querySelector("#candidateCourse"),
  candidateLesson: document.querySelector("#candidateLesson"),
  coverageSubject: document.querySelector("#coverageSubject"),
  coverageCourse: document.querySelector("#coverageCourse"),
  coverageLesson: document.querySelector("#coverageLesson"),
  checkCoverageBtn: document.querySelector("#checkCoverageBtn"),
  checkAllCoverageBtn: document.querySelector("#checkAllCoverageBtn"),
  coverageResult: document.querySelector("#coverageResult"),
  checkPipelineStatusBtn: document.querySelector("#checkPipelineStatusBtn"),
  pipelineStatus: document.querySelector("#pipelineStatus"),
  labelOptions: document.querySelector("#labelOptions"),
  labelSearch: document.querySelector("#labelSearch"),
  labelDictionaryList: document.querySelector("#labelDictionaryList"),
  labelRegistryList: document.querySelector("#labelRegistryList"),
  registryLabel: document.querySelector("#registryLabel"),
  registryPattern: document.querySelector("#registryPattern"),
  registryDescription: document.querySelector("#registryDescription"),
  registryExamples: document.querySelector("#registryExamples"),
};

let labelRegistry = [];
let labelDictionary = [];
let allCandidates = [];
let allConflicts = [];
let currentExercise = null;
let recentExerciseKeys = [];
let currentGrammarExamples = [];
let grammarExampleVisibleCount = 2;
let candidatePage = 1;
let candidatePageSize = 10;
let conflictPage = 1;
let conflictPageSize = 5;
let gemmaShouldStickToBottom = true;
let gemmaGenerationActive = false;

function activateTab(tabName) {
  const target = tabName || "analysis";
  els.tabButtons.forEach((button) => {
    button.classList.toggle("active", button.dataset.tab === target);
  });
  els.tabPanels.forEach((panel) => {
    panel.classList.toggle("active", panel.dataset.tabPanel === target);
  });
  localStorage.setItem("its-active-tab", target);
}

function formPayload(useOllama) {
  const payload = {
    student_id: els.studentId.value.trim() || "default_student",
    subject: els.subject.value.trim() || "japanese",
    course: els.course.value.trim() || "minna_no_nihongo",
    lesson: els.lesson.value.trim() || "006",
    sentence: els.sentence.value.trim(),
    use_ollama: useOllama,
  };
  if (useOllama && els.teachingModel) {
    payload.teaching_model = els.teachingModel.value || "gemma4:e4b";
  }
  if (currentExercise && selectedExerciseMode() !== "free_input") {
    Object.assign(payload, {
      exercise_key: currentExercise.exercise_key || "",
      exercise_mode: currentExercise.mode || "",
      exercise_prompt: currentExercise.prompt || "",
      expected_answer: currentExercise.expected_answer || "",
      source_sentence: currentExercise.source_sentence || "",
      source_lesson: currentExercise.lesson || "",
      target_label: currentExercise.label || "",
      target_pattern: currentExercise.pattern || "",
    });
  }
  return payload;
}

function setBusy(isBusy, text = "处理中") {
  els.status.textContent = isBusy ? text : "就绪";
  els.annBtn.disabled = isBusy;
  els.gemmaBtn.disabled = isBusy;
  if (els.generateExerciseBtn) {
    els.generateExerciseBtn.disabled = isBusy;
  }
  if (els.generateFromSelectedMaterialsBtn) {
    els.generateFromSelectedMaterialsBtn.disabled = isBusy;
  }
  updateExerciseModeUi();
  if (isBusy) {
    [els.nextExerciseBtn, els.nextExerciseCardBtn].forEach((button) => {
      if (button) {
        button.disabled = true;
      }
    });
  }
}

function setCandidateMessage(message, kind = "muted") {
  els.candidateMessage.className = `message ${kind}`;
  els.candidateMessage.textContent = message;
}

function setConflictMessage(message, kind = "muted") {
  els.conflictMessage.className = `message ${kind}`;
  els.conflictMessage.textContent = message;
}

function isCleanDiagnosis(value) {
  const normalized = String(value || "").trim();
  return !normalized || normalized === "-" || normalized === "未发现明显基础错误。" || normalized === "未发现明显基础错误";
}

function highlightGrammarPoints(value) {
  const terms = ["何を", "じゃありません", "ませんか", "ましょう", "ました", "を", "へ", "に"];
  const pattern = new RegExp(`(${terms.map(escapeRegExp).join("|")})`, "g");
  return escapeHtml(value).replace(pattern, '<span class="grammar-highlight">$1</span>');
}

const DIFF_TOKENS = [
  "じゃありません",
  "ありません",
  "ませんでした",
  "ませんか",
  "ましょう",
  "ました",
  "ません",
  "ます",
  "この",
  "その",
  "あの",
  "これ",
  "それ",
  "あれ",
  "から",
  "まで",
  "よ",
  "ね",
  "か",
  "は",
  "が",
  "を",
  "へ",
  "に",
  "で",
  "と",
];

function tokenCount(value, token) {
  return (String(value || "").match(new RegExp(escapeRegExp(token), "g")) || []).length;
}

function diffTokens(studentAnswer, expectedAnswer) {
  const studentTokens = [];
  const expectedTokens = [];
  DIFF_TOKENS.forEach((token) => {
    const studentCount = tokenCount(studentAnswer, token);
    const expectedCount = tokenCount(expectedAnswer, token);
    if (studentCount !== expectedCount) {
      if (studentCount > expectedCount) {
        studentTokens.push(token);
      }
      if (expectedCount > studentCount) {
        expectedTokens.push(token);
      }
    }
  });
  return { studentTokens, expectedTokens };
}

function highlightDiffTokens(value, tokens, kind) {
  let html = escapeHtml(value || "-");
  tokens
    .slice()
    .sort((a, b) => b.length - a.length)
    .forEach((token) => {
      const pattern = new RegExp(escapeRegExp(token), "g");
      html = html.replace(pattern, `<span class="diff-token ${kind}">$&</span>`);
    });
  return html;
}

function diffHint(studentTokens, expectedTokens) {
  const studentHas = (token) => studentTokens.includes(token);
  const expectedHas = (token) => expectedTokens.includes(token);
  if (studentHas("ね") && expectedHas("よ")) {
    return "句末表达不同：「よ」偏提醒、告知或强调；「ね」偏确认、共感或寻求认同。";
  }
  if (studentHas("よ") && expectedHas("ね")) {
    return "句末表达不同：「ね」偏确认、共感或寻求认同；「よ」偏提醒、告知或强调。";
  }
  if (studentHas("ます") && expectedHas("ました")) {
    return "学生使用了「ます」，但根据「きのう」等过去时间，应使用过去式「ました」。";
  }
  if (studentHas("ました") && expectedHas("ます")) {
    return "学生使用了过去式「ました」，但参考答案使用「ます」表示现在、习惯或将来。";
  }
  const demonstratives = ["この", "その", "あの", "これ", "それ", "あれ"];
  if (studentTokens.concat(expectedTokens).some((token) => demonstratives.includes(token))) {
    return "指示词不同，请确认是指说话人附近、听话人附近，还是双方都较远的事物。";
  }
  const particles = ["は", "が", "を", "へ", "に", "で", "と"];
  if (studentTokens.concat(expectedTokens).some((token) => particles.includes(token))) {
    return "助词不同，请重点比较高亮的助词和它前后的词语关系。";
  }
  return "学生答案和参考答案不完全一致，请重点比较高亮词语。";
}

function renderDiagnosis(diagnosis) {
  if (isCleanDiagnosis(diagnosis)) {
    els.diagnosisBox.className = "diagnosis-box good-state";
    els.diagnosisIcon.textContent = "✅";
    els.diagnosis.textContent = "未发现明显基础错误";
    return;
  }
  els.diagnosisBox.className = "diagnosis-box warn-state";
  els.diagnosisIcon.textContent = "⚠️";
  els.diagnosis.innerHTML = highlightGrammarPoints(diagnosis);
}

function selectedExerciseMode() {
  return document.querySelector('input[name="exerciseMode"]:checked')?.value || "free_input";
}

function exerciseModeLabel(mode) {
  const labels = {
    free_input: "自主输入",
    translate_zh_to_ja: "中译日",
    correction: "纠错重写",
    fill_blank: "填空练习",
  };
  return labels[mode] || mode || "-";
}

function selectedMaterialLessons() {
  return Array.from(document.querySelectorAll(".material-select:checked")).map((input) => input.dataset.lesson);
}

function updateExerciseModeUi() {
  const mode = selectedExerciseMode();
  document.querySelectorAll(".exercise-mode-option").forEach((option) => {
    const input = option.querySelector('input[name="exerciseMode"]');
    option.classList.toggle("active", input?.checked);
  });
  const isFreeInput = mode === "free_input";
  [els.nextExerciseBtn, els.nextExerciseCardBtn].forEach((button) => {
    if (button) {
      button.disabled = isFreeInput;
    }
  });
}

function clearExercise() {
  currentExercise = null;
  els.exerciseCard.hidden = true;
  els.exerciseAnswer.hidden = true;
  els.exerciseAnswer.textContent = "参考答案：-";
  if (els.exerciseMessage) {
    els.exerciseMessage.hidden = true;
    els.exerciseMessage.textContent = "";
  }
  clearExerciseFeedback();
}

function safeExerciseHint(exercise) {
  if (exercise.mode === "fill_blank") {
    return "可以只填写括号中的关键语法，也可以写完整句。";
  }
  const hint = String(exercise.hint || "先作答，再查看参考答案。");
  const answer = String(exercise.expected_answer || "");
  if (answer && hint.includes(answer)) {
    return "先作答，再查看参考答案。";
  }
  return hint;
}

function answerRevealText(exercise) {
  const answer = exercise.expected_answer || "-";
  if (exercise.mode === "fill_blank") {
    const fullSentence = exercise.source_sentence ? `\n完整句也可以：${exercise.source_sentence}` : "";
    return `参考答案：${answer}\n可接受答案形式：可以只写：${answer}${fullSentence}`;
  }
  return `参考答案：${answer}`;
}

function clearExerciseFeedback(message = "") {
  els.exerciseResult.hidden = true;
  els.exerciseContextWarning.hidden = true;
  els.exerciseContextWarning.textContent = message || "练习上下文已过期，请重新分析当前题。";
  els.exerciseDiff.hidden = true;
  els.exerciseDiagnosisSupplement.hidden = true;
  els.exerciseResultMode.textContent = "-";
  els.exerciseResultPrompt.textContent = "-";
  els.exerciseResultAnswer.textContent = "-";
  els.exerciseResultReconstructed.textContent = "-";
  els.exerciseResultExpected.textContent = "-";
  els.exerciseResultExpectedSentence.textContent = "-";
  els.exerciseResultTarget.textContent = "-";
  els.exerciseResultMatch.className = "match-badge";
  els.exerciseResultMatch.textContent = "-";
}

function renderExerciseCard(exercise) {
  currentExercise = { ...exercise };
  els.exerciseCard.hidden = false;
  els.exerciseCard.classList.remove("muted");
  els.exerciseType.textContent = exerciseModeLabel(exercise.mode);
  els.exercisePrompt.textContent = exercise.prompt || "-";
  els.exerciseLesson.textContent = exercise.lesson ? `lesson ${exercise.lesson}` : "-";
  els.exerciseTarget.textContent = exercise.label || exercise.pattern || "-";
  els.exerciseHint.textContent = safeExerciseHint(exercise);
  els.exerciseAnswer.hidden = true;
  els.exerciseAnswer.textContent = answerRevealText(exercise);
  if (els.exerciseMessage) {
    const message = exercise.repeated ? (exercise.message || "当前所选教材题目已轮换完，开始重复。") : "";
    els.exerciseMessage.hidden = !message;
    els.exerciseMessage.textContent = message;
  }
}

function renderExerciseResult(data) {
  const context = data.exercise_context;
  if (!context || !context.exercise_mode) {
    clearExerciseFeedback();
    return;
  }
  els.exerciseResult.hidden = false;
  const currentKey = currentExercise?.exercise_key || "";
  const resultKey = context.exercise_key || "";
  if (!currentExercise || !resultKey || currentKey !== resultKey) {
    clearExerciseFeedback("练习上下文已过期，请重新分析当前题。");
    els.exerciseResult.hidden = false;
    els.exerciseContextWarning.hidden = false;
    return;
  }
  els.exerciseContextWarning.hidden = true;
  els.exerciseResultMode.textContent = exerciseModeLabel(context.exercise_mode);
  els.exerciseResultPrompt.textContent = context.exercise_prompt || "-";
  els.exerciseResultAnswer.textContent = context.raw_student_answer || data.sentence || "-";
  els.exerciseResultReconstructed.textContent = context.reconstructed_student_sentence || data.sentence || "-";
  els.exerciseResultExpected.textContent = context.expected_answer || "-";
  els.exerciseResultExpectedSentence.textContent = context.reconstructed_expected_sentence || context.source_sentence || "-";
  els.exerciseResultTarget.textContent = context.target_label || context.target_pattern || "-";
  els.exerciseResultMatch.className = "match-badge";
  if (context.answer_exact_match === true) {
    els.exerciseResultMatch.textContent = "✅ 与参考答案一致";
    els.exerciseResultMatch.classList.add("match-good");
    els.exerciseDiff.hidden = true;
  } else if (context.answer_exact_match === false) {
    els.exerciseResultMatch.textContent = "⚠️ 与参考答案不完全一致";
    els.exerciseResultMatch.classList.add("match-warn");
    const studentForDiff = context.reconstructed_student_sentence || data.sentence || "";
    const expectedForDiff = context.reconstructed_expected_sentence || context.expected_answer || "";
    const differences = diffTokens(studentForDiff, expectedForDiff);
    els.exerciseDiff.hidden = false;
    els.exerciseDiffStudent.innerHTML = highlightDiffTokens(studentForDiff || "-", differences.studentTokens, "student");
    els.exerciseDiffExpected.innerHTML = highlightDiffTokens(expectedForDiff || "-", differences.expectedTokens, "expected");
    els.exerciseDiffHint.textContent = diffHint(differences.studentTokens, differences.expectedTokens);
  } else {
    els.exerciseResultMatch.textContent = "未进行参考答案比对";
    els.exerciseResultMatch.classList.add("match-neutral");
    els.exerciseDiff.hidden = true;
  }
  const diagnosis = data.final_diagnosis || data.diagnosis || "";
  if (!isCleanDiagnosis(diagnosis)) {
    els.exerciseDiagnosisSupplement.hidden = false;
    els.exerciseDiagnosisSupplement.innerHTML = `补充诊断：${highlightGrammarPoints(diagnosis)}`;
  } else {
    els.exerciseDiagnosisSupplement.hidden = true;
    els.exerciseDiagnosisSupplement.textContent = "";
  }
}

function renderGrammarExamples() {
  const items = currentGrammarExamples.slice(0, grammarExampleVisibleCount);
  els.grammarExamples.innerHTML = items.length
    ? items.map((item) => {
      const ja = escapeHtml(item.ja || item.sentence || item.text || "");
      const zh = escapeHtml(item.zh || item.meaning || "");
      return `
        <li>
          <span class="grammar-example-ja">${ja}</span>
          ${zh ? `<span class="grammar-example-zh">${zh}</span>` : ""}
        </li>
      `;
    }).join("")
    : "<li class=\"muted\">暂无例句</li>";
  els.moreGrammarExamplesBtn.hidden = currentGrammarExamples.length <= grammarExampleVisibleCount;
}

function renderGrammarInfo(data) {
  const info = data.grammar_info || {};
  currentGrammarExamples = Array.isArray(info.examples) ? info.examples : [];
  grammarExampleVisibleCount = Math.min(2, Math.max(currentGrammarExamples.length, 0)) || 2;
  els.grammarLabel.textContent = info.label || data.final_label || data.label || "-";
  els.grammarPattern.textContent = info.pattern || "-";
  els.explanation.textContent = info.description || data.explanation || "-";
  renderGrammarExamples();
}

function scrollGemmaToBottom(force = false) {
  if (!els.gemma) return;
  if (force || gemmaShouldStickToBottom || gemmaGenerationActive) {
    els.gemma.scrollTop = els.gemma.scrollHeight;
  }
}

function setResult(data) {
  const confidence = typeof data.ann_confidence === "number"
    ? data.ann_confidence.toFixed(3)
    : typeof data.confidence === "number" ? data.confidence.toFixed(3) : "-";
  const archiveStatus = data.archive_status || "safe";
  els.analyzedSentence.textContent = data.sentence || "-";
  els.annMeta.textContent = `ANN：${data.ann_label || data.label || "-"}　｜　置信度：${confidence}`;
  els.archiveMeta.className = `archive-line archive-${archiveStatus}`;
  els.archiveMeta.innerHTML = `
    <span>最终标签：${escapeHtml(data.final_label || data.label || "-")}</span>
    <span>归档状态：${escapeHtml(archiveStatus)}</span>
    ${data.arbitration_reason ? `<span>原因：${escapeHtml(data.arbitration_reason)}</span>` : ""}
  `;
  els.archiveWarningText.textContent = archiveStatus === "needs_review"
    ? "ANN 置信度较低，本次结果已进入教师审核区，不会自动进入错误复习队列。"
    : "本次结果存在模型分歧，已进入教师审核区，不会自动进入错误复习队列。";
  els.archiveWarning.hidden = archiveStatus === "safe";
  renderGrammarInfo(data);
  renderExerciseResult(data);
  const isExercise = Boolean(data.exercise_context?.exercise_mode);
  els.diagnosisPanel.hidden = isExercise;
  if (!els.diagnosisPanel.hidden) {
    renderDiagnosis(data.final_diagnosis || data.diagnosis);
  }
  els.gemma.textContent = data.gemma || "ANN-only 模式未调用 Gemma。";
  if (els.teachingModelUsed) {
    els.teachingModelUsed.textContent = `本次教学解释模型：${data.teaching_model_used || "-"}`;
  }
  scrollGemmaToBottom(true);
}

async function loadTeachingModels() {
  if (!els.teachingModel) return;
  try {
    const response = await fetch("/api/teaching_models");
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "模型列表加载失败");
    }
    const defaultModel = data.default_model || "gemma4:e4b";
    els.teachingModel.innerHTML = (data.models || []).map((model) => {
      const isDefault = model.id === defaultModel ? " selected" : "";
      return `<option value="${escapeHtml(model.id)}"${isDefault}>${escapeHtml(model.name || model.id)}</option>`;
    }).join("");
    if (!els.teachingModel.innerHTML) {
      els.teachingModel.innerHTML = '<option value="gemma4:e4b">Gemma4 E4B（稳定）</option>';
    }
  } catch (error) {
    els.teachingModel.innerHTML = '<option value="gemma4:e4b">Gemma4 E4B（稳定）</option>';
    console.warn(error);
  }
}

async function analyze(useOllama) {
  const payload = formPayload(useOllama);
  if (!payload.sentence) {
    els.status.textContent = "请输入句子";
    els.sentence.focus();
    return;
  }

  setBusy(true, useOllama ? "Gemma 生成中" : "ANN 诊断中");
  gemmaGenerationActive = true;
  gemmaShouldStickToBottom = true;
  els.gemma.textContent = useOllama ? "Gemma 正在生成，请稍候..." : "ANN-only 模式未调用 Gemma。";
  scrollGemmaToBottom(true);

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "分析失败");
    }
    setResult(data);
    renderReport(data.student_report);
  } catch (error) {
    els.status.textContent = "出错";
    els.gemma.textContent = error.message;
  } finally {
    gemmaGenerationActive = false;
    setBusy(false);
  }
}

async function loadReport() {
  const studentId = els.studentId.value.trim() || "default_student";
  els.archiveCurrentStudent.textContent = studentId;
  try {
    const response = await fetch(`/api/student_report?student_id=${encodeURIComponent(studentId)}`);
    const data = await response.json();
    renderReport(data);
  } catch (error) {
    els.summary.textContent = "学情读取失败";
    els.reviewQueue.textContent = error.message;
  }
}

function setArchiveMessage(message, kind = "muted") {
  els.archiveMessage.className = `message ${kind}`;
  els.archiveMessage.textContent = message;
}

async function refreshStudentStateViews() {
  await loadReport();
  await loadGnnSummary(false);
  await loadStudentArchives();
}

async function loadStudentArchives() {
  try {
    const response = await fetch("/api/student_archives");
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "档案列表读取失败");
    }
    els.archiveRoot.textContent = data.archive_root || "data/student_archives";
    const archives = data.archives || [];
    els.archiveList.innerHTML = archives.length
      ? archives.map((archive) => `
          <article class="archive-item">
            <div>
              <strong>${escapeHtml(archive.archive_name || "")}</strong>
              <span>保存时间：${escapeHtml(archive.saved_at || "—")} ｜ 学生：${escapeHtml(archive.student_id || "—")}</span>
            </div>
            <button type="button" class="secondary small archive-load-item" data-archive="${escapeHtml(archive.archive_name || "")}">载入</button>
          </article>
        `).join("")
      : `<div class="metric muted">暂无学生档案。</div>`;
    document.querySelectorAll(".archive-load-item").forEach((button) => {
      button.addEventListener("click", () => {
        els.archiveName.value = button.dataset.archive || "";
        loadStudentArchive();
      });
    });
  } catch (error) {
    els.archiveList.innerHTML = `<div class="message warn">${escapeHtml(error.message)}</div>`;
  }
}

function archivePayload() {
  return {
    student_id: els.studentId.value.trim() || "default_student",
    archive_name: els.archiveName.value.trim(),
  };
}

async function saveStudentArchive() {
  const payload = archivePayload();
  if (!payload.archive_name) {
    setArchiveMessage("请输入档案名称。", "warn");
    els.archiveName.focus();
    return;
  }
  setArchiveMessage("正在保存当前学生数据...");
  try {
    const data = await apiPost("/api/save_student_archive", payload);
    setArchiveMessage(`${data.message || "已保存当前学生数据"}：${data.archive_path || ""}`, "good");
    await refreshStudentStateViews();
  } catch (error) {
    setArchiveMessage(error.message, "warn");
  }
}

async function loadStudentArchive() {
  const payload = archivePayload();
  if (!payload.archive_name) {
    setArchiveMessage("请输入或选择档案名称。", "warn");
    els.archiveName.focus();
    return;
  }
  const confirmed = window.confirm("载入档案会先备份当前学生学情，然后用所选档案覆盖当前学生记录。不会影响教材、训练数据和模型。是否继续？");
  if (!confirmed) return;
  setArchiveMessage("正在载入学生档案...");
  try {
    const data = await apiPost("/api/load_student_archive", payload);
    const warnings = (data.warnings || []).length ? `；提示：${data.warnings.join("；")}` : "";
    setArchiveMessage(`已载入 ${data.loaded_archive}，自动备份：${data.backup_path}${warnings}`, "good");
    await refreshStudentStateViews();
  } catch (error) {
    setArchiveMessage(error.message, "warn");
  }
}

async function resetStudentStateAction() {
  const confirmed = window.confirm("此操作会备份并清空当前学生的交互记录、错误记录、复习队列、掌握度和 GNN 图数据，但不会删除教材、训练数据和模型。是否继续？");
  if (!confirmed) return;
  setArchiveMessage("正在初始化当前学生学情...");
  try {
    const data = await apiPost("/api/reset_student_state", {
      student_id: els.studentId.value.trim() || "default_student",
    });
    setArchiveMessage(`${data.message || "已初始化当前学生学情"}，自动备份：${data.backup_path}`, "good");
    await refreshStudentStateViews();
  } catch (error) {
    setArchiveMessage(error.message, "warn");
  }
}

async function loadGnnSummary(refresh = false) {
  const studentId = els.studentId.value.trim() || "default_student";
  els.gnnSummary.textContent = "正在构建学习图并生成推荐...";
  try {
    const response = refresh
      ? await fetch("/api/refresh_gnn", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ student_id: studentId }),
        })
      : await fetch(`/api/graph_summary?student_id=${encodeURIComponent(studentId)}`);
    const data = await response.json();
    if (!response.ok) {
      throw new Error(`${data.error || "GNN 推荐生成失败"}${data.stderr ? `\n${data.stderr}` : ""}`);
    }
    renderGnnSummary(data);
  } catch (error) {
    els.gnnSummary.innerHTML = `
      <div class="message warn"><strong>GNN 构建失败</strong><pre>${escapeHtml(error.message)}</pre></div>
    `;
  }
}

async function loadMaterials() {
  try {
    const response = await fetch("/api/materials");
    const materials = await response.json();
    renderMaterials(materials);
  } catch (error) {
    els.materialsList.textContent = "教材资源读取失败";
    els.materialDetail.textContent = error.message;
  }
}

function renderMaterials(materials) {
  if (!Array.isArray(materials) || !materials.length) {
    els.materialsList.innerHTML = `<div class="metric muted">暂无教材资源。可输入本机目录路径导入。</div>`;
    return;
  }

  els.materialsList.innerHTML = materials
    .map((item) => {
      const label = `${item.subject} / ${item.course} / lesson_${item.lesson}`;
      return `
        <article class="material-item-row">
          <label class="material-check">
            <input class="material-select" type="checkbox"
              data-subject="${escapeHtml(item.subject)}"
              data-course="${escapeHtml(item.course)}"
              data-lesson="${escapeHtml(item.lesson)}" />
            <span>用于练习</span>
          </label>
          <button class="material-item" type="button"
            data-subject="${escapeHtml(item.subject)}"
            data-course="${escapeHtml(item.course)}"
            data-lesson="${escapeHtml(item.lesson)}">
            <strong>${escapeHtml(label)}</strong>
            <span>${item.vocabulary_count} 词汇 · ${item.grammar_count} 语法 · ${item.sentences_count} 句子</span>
          </button>
        </article>
      `;
    })
    .join("");

  document.querySelectorAll(".material-item").forEach((button) => {
    button.addEventListener("click", () => selectMaterial(button.dataset));
  });
}

function rememberExerciseKey(exercise) {
  const key = exercise?.exercise_key;
  if (key && !recentExerciseKeys.includes(key)) {
    recentExerciseKeys.push(key);
    if (recentExerciseKeys.length > 80) {
      recentExerciseKeys = recentExerciseKeys.slice(-80);
    }
  }
}

async function generateExercise(options = {}) {
  const keepRecent = Boolean(options.keepRecent);
  const mode = selectedExerciseMode();
  if (mode === "free_input") {
    clearExercise();
    recentExerciseKeys = [];
    els.status.textContent = "自主输入模式无需生成练习";
    return;
  }
  const lessons = selectedMaterialLessons();
  if (!lessons.length) {
    els.status.textContent = "请先选择至少一个教材资源";
    return;
  }
  if (!keepRecent) {
    recentExerciseKeys = [];
  }
  setBusy(true, keepRecent ? "换一道题" : "生成练习");
  try {
    const data = await apiPost("/api/generate_exercise", {
      mode,
      subject: els.subject.value.trim() || "japanese",
      course: els.course.value.trim() || "minna_no_nihongo",
      lessons,
      count: 1,
      exclude_keys: keepRecent ? recentExerciseKeys : [],
    });
    if (data.debug) {
      console.debug("exercise generation debug", data.debug);
    }
    renderExerciseCard(data);
    rememberExerciseKey(data);
    els.sentence.value = "";
    clearExerciseFeedback();
    els.status.textContent = data.repeated ? (data.message || "当前所选教材题目已轮换完，开始重复。") : (keepRecent ? "已换一道题" : "练习已生成");
  } catch (error) {
    els.status.textContent = error.message;
  } finally {
    setBusy(false);
  }
}

async function nextExercise() {
  await generateExercise({ keepRecent: true });
}

async function selectMaterial(dataset) {
  els.subject.value = dataset.subject || "japanese";
  els.course.value = dataset.course || "minna_no_nihongo";
  els.lesson.value = dataset.lesson || "006";
  syncCandidateContext(true);
  await loadMaterialDetail(els.subject.value, els.course.value, els.lesson.value);
}

async function loadMaterialDetail(subject, course, lesson) {
  els.materialDetail.textContent = "正在读取课程摘要...";
  const params = new URLSearchParams({ subject, course, lesson });
  try {
    const response = await fetch(`/api/material_detail?${params.toString()}`);
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "课程摘要读取失败");
    }
    renderMaterialDetail(data);
  } catch (error) {
    els.materialDetail.textContent = error.message;
  }
}

function renderMaterialDetail(data) {
  els.materialDetail.innerHTML = `
    <div class="material-counts">
      <span>词汇：${data.vocabulary_count || 0}</span>
      <span>语法：${data.grammar_count || 0}</span>
      <span>句子：${data.sentences_count || 0}</span>
    </div>
    <pre>${escapeHtml(data.source_excerpt || "暂无 source.md 摘要。")}</pre>
  `;
}

function updateImportActionHelp() {
  const descriptions = {
    pending_only: "最安全，适合 OCR 原始文本。",
    auto_approve: "适合已整理好的规范 MD/CSV，导入后进入 approved_training_samples.csv，但不写入 training.csv。",
    apply_and_train: "适合教师确认无误的规范 MD/CSV，导入后直接追加到 training.csv 并重新训练 ANN。",
  };
  els.importActionHelp.textContent = descriptions[els.importAction.value] || descriptions.pending_only;
}

function renderImportReport(report) {
  if (!report) {
    els.importReport.textContent = "导入完成后会显示批次、候选样本、备份和训练结果。";
    return;
  }
  const fields = [
    ["import_batch_id", "import_batch_id"],
    ["import_action", "import_action"],
    ["vocabulary_count", "vocabulary_count"],
    ["grammar_count", "grammar_count"],
    ["examples_count", "examples_count"],
    ["training_candidates_count", "training_candidates_count"],
    ["new_candidates_added", "new_candidates_added"],
    ["approved_added", "approved_added"],
    ["training_added", "training_added"],
    ["duplicates_skipped", "duplicates_skipped"],
    ["retrain_triggered", "retrain_triggered"],
    ["retrain_success", "retrain_success"],
    ["new_labels_detected", "new_labels_detected"],
    ["backup_path", "backup_path"],
    ["structured_path", "structured_path"],
    ["materials_path", "materials_path"],
  ];
  els.importReport.innerHTML = fields
    .map(([label, key]) => `<div class="metric"><strong>${label}</strong><span>${escapeHtml(Array.isArray(report[key]) ? report[key].join("，") : report[key] ?? "")}</span></div>`)
    .join("");
}

async function importMaterialPath() {
  const sourcePath = els.importPath.value.trim();
  if (!sourcePath) {
    els.status.textContent = "请输入路径";
    els.importPath.focus();
    return;
  }
  setBusy(true, "导入资源");
  try {
    const response = await fetch("/api/import_material_path", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        source_path: sourcePath,
        subject: els.subject.value.trim() || "japanese",
        course: els.course.value.trim() || "minna_no_nihongo",
        lesson: els.lesson.value.trim() || "006",
        import_action: els.importAction.value || "pending_only",
        import_type: "auto",
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "导入失败");
    }
    els.status.textContent = "导入成功";
    renderImportReport(data.report);
    await loadMaterials();
    await loadMaterialDetail(els.subject.value, els.course.value, els.lesson.value);
    await loadCandidates();
  } catch (error) {
    els.status.textContent = "导入失败";
    els.materialDetail.textContent = error.message;
  } finally {
    setBusy(false);
  }
}

async function apiPost(url, payload = {}) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || "操作失败");
  }
  return data;
}

async function loadCandidates() {
  setCandidateMessage("正在读取候选样本...");
  try {
    const response = await fetch("/api/training_candidates");
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "候选样本读取失败");
    }
    labelRegistry = data.label_registry || labelRegistry;
    renderLabelOptions();
    allCandidates = data.candidates || [];
    candidatePage = 1;
    renderCandidates();
    setCandidateMessage(`已读取 ${(data.candidates || []).length} 条候选样本。`);
  } catch (error) {
    els.candidateRows.innerHTML = `<tr><td colspan="7">${escapeHtml(error.message)}</td></tr>`;
    setCandidateMessage("候选样本读取失败", "warn");
  }
}

async function loadDiagnosisConflicts() {
  setConflictMessage("正在读取诊断冲突...");
  try {
    const response = await fetch("/api/diagnosis_conflicts");
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "诊断冲突读取失败");
    }
    allConflicts = data.conflicts || [];
    conflictPage = 1;
    renderDiagnosisConflicts();
    const pendingCount = allConflicts.filter((row) => (row.status || "pending") === "pending").length;
    setConflictMessage(pendingCount ? `当前有 ${pendingCount} 条 pending 诊断冲突。` : "当前没有待处理诊断冲突。");
  } catch (error) {
    els.conflictRows.innerHTML = `<tr><td colspan="9">${escapeHtml(error.message)}</td></tr>`;
    setConflictMessage("诊断冲突读取失败", "warn");
  }
}

function filteredConflicts() {
  const statusFilter = els.conflictStatusFilter.value || "pending";
  return allConflicts.filter((row) => statusFilter === "all" || (row.status || "pending") === statusFilter);
}

function renderDiagnosisConflicts(conflicts) {
  if (Array.isArray(conflicts)) {
    allConflicts = conflicts;
  }
  const filtered = filteredConflicts();
  const totalPages = Math.max(1, Math.ceil(filtered.length / conflictPageSize));
  conflictPage = Math.min(Math.max(1, conflictPage), totalPages);
  const start = (conflictPage - 1) * conflictPageSize;
  const pageRows = filtered.slice(start, start + conflictPageSize);

  if (!pageRows.length) {
    const message = (els.conflictStatusFilter.value || "pending") === "pending"
      ? "当前没有待处理诊断冲突。"
      : "暂无匹配的诊断冲突记录。";
    els.conflictRows.innerHTML = `<tr><td colspan="9">${message}</td></tr>`;
    renderConflictPager(filtered.length, totalPages);
    return;
  }

  els.conflictRows.innerHTML = pageRows
    .map((row) => {
      const status = row.status || "pending";
      const confidence = row.ann_confidence ? Number(row.ann_confidence).toFixed(3) : "-";
      return `
        <tr class="conflict-row status-row-${escapeHtml(status)}" data-row-id="${escapeHtml(row.row_id || "")}">
          <td class="time-cell">${escapeHtml(row.timestamp || "—")}</td>
          <td class="sample-text">
            <strong>${escapeHtml(row.sentence || "")}</strong>
          </td>
          <td>${escapeHtml(row.ann_label || "")}</td>
          <td>${escapeHtml(confidence)}</td>
          <td>${escapeHtml(row.gemma_suggested_label || "暂无")}</td>
          <td>
            <input class="conflict-final-label" value="${escapeHtml(row.final_label || "")}" autocomplete="off" />
          </td>
          <td class="sample-explanation">${escapeHtml(row.reason || "")}</td>
          <td><span class="status-badge status-${escapeHtml(status)}">${escapeHtml(status)}</span></td>
          <td>
            <div class="row-actions vertical-actions">
              <textarea class="conflict-final-diagnosis" rows="2" placeholder="最终诊断">${escapeHtml(row.final_diagnosis || row.rule_diagnosis || "")}</textarea>
              <button type="button" class="secondary small conflict-approve-btn">批准修正</button>
              <button type="button" class="secondary small conflict-ignore-btn">忽略</button>
              <button type="button" class="secondary small conflict-more-btn">继续观察</button>
            </div>
          </td>
        </tr>
      `;
    })
    .join("");

  document.querySelectorAll(".conflict-approve-btn").forEach((button) => {
    button.addEventListener("click", () => updateDiagnosisConflict(button.closest("tr"), "approved"));
  });
  document.querySelectorAll(".conflict-ignore-btn").forEach((button) => {
    button.addEventListener("click", () => updateDiagnosisConflict(button.closest("tr"), "ignored"));
  });
  document.querySelectorAll(".conflict-more-btn").forEach((button) => {
    button.addEventListener("click", () => updateDiagnosisConflict(button.closest("tr"), "needs_more_review"));
  });
  renderConflictPager(filtered.length, totalPages);
}

function renderConflictPager(totalCount, totalPages) {
  const start = totalCount ? (conflictPage - 1) * conflictPageSize + 1 : 0;
  const end = Math.min(conflictPage * conflictPageSize, totalCount);
  els.conflictPager.innerHTML = `
    <span>${start}-${end} / ${totalCount} 条</span>
    <button id="prevConflictPage" type="button" class="secondary small" ${conflictPage <= 1 ? "disabled" : ""}>上一页</button>
    <span>第 ${conflictPage} / ${totalPages} 页</span>
    <button id="nextConflictPage" type="button" class="secondary small" ${conflictPage >= totalPages ? "disabled" : ""}>下一页</button>
  `;
  document.querySelector("#prevConflictPage")?.addEventListener("click", () => {
    conflictPage -= 1;
    renderDiagnosisConflicts();
  });
  document.querySelector("#nextConflictPage")?.addEventListener("click", () => {
    conflictPage += 1;
    renderDiagnosisConflicts();
  });
}

async function updateDiagnosisConflict(row, status) {
  const payload = {
    row_id: Number(row.dataset.rowId),
    final_label: row.querySelector(".conflict-final-label").value.trim(),
    final_diagnosis: row.querySelector(".conflict-final-diagnosis").value.trim(),
    status,
  };
  try {
    const data = await apiPost("/api/update_diagnosis_conflict", payload);
    renderDiagnosisConflicts(data.conflicts || []);
    if (Array.isArray(data.candidates)) {
      renderCandidates(data.candidates);
    }
    const candidateResult = data.candidate_result || {};
    const suffix = status === "approved"
      ? candidateResult.created
        ? "已生成 pending 候选训练样本。"
        : `未生成候选样本：${candidateResult.reason || "字段不完整或已存在。"}`
      : "";
    setConflictMessage(`诊断冲突已更新为 ${status}。${suffix}`, status === "ignored" ? "muted" : "good");
  } catch (error) {
    setConflictMessage(error.message, "warn");
  }
}

async function loadLabelRegistry() {
  try {
    const response = await fetch("/api/label_registry");
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "标签字典读取失败");
    }
    labelRegistry = data.labels || [];
    renderLabelOptions();
    renderLabelRegistry();
    await loadLabelDictionary();
  } catch (error) {
    els.labelRegistryList.textContent = error.message;
  }
}

async function loadLabelDictionary() {
  try {
    const response = await fetch("/api/label_dictionary");
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "标签字典读取失败");
    }
    labelDictionary = data.labels || [];
    renderLabelDictionary();
  } catch (error) {
    els.labelDictionaryList.textContent = error.message;
  }
}

function renderLabelOptions() {
  els.labelOptions.innerHTML = labelRegistry
    .map((item) => `<option value="${escapeHtml(item.label || "")}"></option>`)
    .join("");
}

function filteredCandidates() {
  const query = (els.candidateSearch.value || "").trim().toLowerCase();
  const statusFilter = els.candidateStatusFilter.value || "all";
  return allCandidates.filter((row) => {
    const statusMatches = statusFilter === "all" || (row.status || "pending") === statusFilter;
    const text = `${row.text || ""} ${row.label || ""}`.toLowerCase();
    return statusMatches && (!query || text.includes(query));
  });
}

function renderCandidates(candidates) {
  if (Array.isArray(candidates)) {
    allCandidates = candidates;
  }
  const filtered = filteredCandidates();
  const totalPages = Math.max(1, Math.ceil(filtered.length / candidatePageSize));
  candidatePage = Math.min(Math.max(1, candidatePage), totalPages);
  const start = (candidatePage - 1) * candidatePageSize;
  const pageRows = filtered.slice(start, start + candidatePageSize);

  if (!pageRows.length) {
    els.candidateRows.innerHTML = `<tr><td colspan="7">暂无候选样本。</td></tr>`;
    renderCandidatePager(filtered.length, totalPages);
    return;
  }
  els.candidateRows.innerHTML = pageRows
    .map((row) => {
      const index = Number(row._index || 0);
      const status = row.status || "pending";
      return `
        <tr data-index="${index}">
          <td class="time-cell">${escapeHtml(row.timestamp || "—")}</td>
          <td class="sample-text">${escapeHtml(row.text || "")}</td>
          <td>${escapeHtml(row.label || "")}</td>
          <td>${escapeHtml(row.pattern || "")}</td>
          <td class="sample-explanation">${escapeHtml(row.explanation || "")}</td>
          <td><span class="status-badge status-${escapeHtml(status)}">${escapeHtml(status)}</span></td>
          <td>
            <div class="row-actions">
              <label class="select-inline"><input class="candidate-select" type="checkbox" data-index="${index}" /> 选中</label>
              <button type="button" class="secondary small approve-row-btn">批准</button>
              <button type="button" class="secondary small ignore-row-btn">忽略</button>
            </div>
          </td>
        </tr>
      `;
    })
    .join("");

  document.querySelectorAll(".approve-row-btn").forEach((button) => {
    button.addEventListener("click", () => approveCandidate(button.closest("tr").dataset.index));
  });
  document.querySelectorAll(".ignore-row-btn").forEach((button) => {
    button.addEventListener("click", () => ignoreCandidate(button.closest("tr").dataset.index));
  });
  renderCandidatePager(filtered.length, totalPages);
}

function renderCandidatePager(totalCount, totalPages) {
  const start = totalCount ? (candidatePage - 1) * candidatePageSize + 1 : 0;
  const end = Math.min(candidatePage * candidatePageSize, totalCount);
  els.candidatePager.innerHTML = `
    <span>${start}-${end} / ${totalCount} 条</span>
    <button id="prevCandidatePage" type="button" class="secondary small" ${candidatePage <= 1 ? "disabled" : ""}>上一页</button>
    <span>第 ${candidatePage} / ${totalPages} 页</span>
    <button id="nextCandidatePage" type="button" class="secondary small" ${candidatePage >= totalPages ? "disabled" : ""}>下一页</button>
  `;
  document.querySelector("#prevCandidatePage")?.addEventListener("click", () => {
    candidatePage -= 1;
    renderCandidates();
  });
  document.querySelector("#nextCandidatePage")?.addEventListener("click", () => {
    candidatePage += 1;
    renderCandidates();
  });
}

function rowPayload(row) {
  return {
    index: Number(row.dataset.index),
    text: row.querySelector(".row-text").value.trim(),
    label: row.querySelector(".row-label").value.trim(),
    pattern: row.querySelector(".row-pattern").value.trim(),
    explanation: row.querySelector(".row-explanation").value.trim(),
    lesson: row.querySelector(".row-lesson").value.trim(),
    subject: row.querySelector(".row-subject").value.trim(),
    course: row.querySelector(".row-course").value.trim(),
  };
}

function selectedCandidateIndexes() {
  return Array.from(document.querySelectorAll(".candidate-select:checked")).map((input) => input.dataset.index);
}

function goToConflictReview() {
  activateTab("training");
  loadDiagnosisConflicts();
  window.setTimeout(() => {
    document.querySelector("#diagnosisConflictReview")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, 80);
}

function syncCandidateContext(force = false) {
  if (!els.candidateSubject || !els.candidateCourse || !els.candidateLesson) return;
  if (force || !els.candidateSubject.value.trim()) {
    els.candidateSubject.value = els.subject.value.trim() || "japanese";
  }
  if (force || !els.candidateCourse.value.trim()) {
    els.candidateCourse.value = els.course.value.trim() || "minna_no_nihongo";
  }
  if (force || !els.candidateLesson.value.trim()) {
    els.candidateLesson.value = els.lesson.value.trim() || "006";
  }
}

function candidatePayload() {
  syncCandidateContext();
  return {
    text: els.candidateText.value.trim(),
    label: els.candidateLabel.value.trim(),
    pattern: els.candidatePattern.value.trim(),
    explanation: els.candidateExplanation.value.trim(),
    subject: els.candidateSubject.value.trim() || "japanese",
    course: els.candidateCourse.value.trim() || "minna_no_nihongo",
    lesson: els.candidateLesson.value.trim() || els.lesson.value.trim() || "006",
    status: "pending",
  };
}

function applyNormalizedSample(sample) {
  els.candidateText.value = sample.text || "";
  els.candidateLabel.value = sample.label || "";
  els.candidatePattern.value = sample.pattern || "";
  els.candidateExplanation.value = sample.explanation || "";
  els.candidateSubject.value = sample.subject || "japanese";
  els.candidateCourse.value = sample.course || "minna_no_nihongo";
  els.candidateLesson.value = sample.lesson || "006";
}

async function normalizeSample() {
  try {
    const data = await apiPost("/api/normalize_training_sample", candidatePayload());
    const sample = data.normalized_sample || {};
    applyNormalizedSample(sample);
    const warnings = sample.warnings || [];
    setCandidateMessage(
      warnings.length ? `已规范化。${warnings.join("；")}` : "已自动规范化样本，可加入候选池。",
      warnings.length ? "warn" : "good"
    );
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  }
}

async function addCandidate() {
  try {
    const data = await apiPost("/api/training_candidate", candidatePayload());
    if (data.normalized_sample) {
      applyNormalizedSample(data.normalized_sample);
    }
    renderCandidates(data.candidates || []);
    setCandidateMessage(data.warning || "已加入候选样本，状态为 pending。", data.warning ? "warn" : "good");
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  }
}

function clearSampleForm() {
  els.candidateText.value = "";
  els.candidateLabel.value = "";
  els.candidatePattern.value = "";
  els.candidateExplanation.value = "";
  syncCandidateContext(true);
  setCandidateMessage("结构化样本表单已清空。");
}

async function updateCandidate(payload) {
  try {
    const data = await apiPost("/api/update_training_candidate", payload);
    renderCandidates(data.candidates || []);
    setCandidateMessage("候选样本已更新。", "good");
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  }
}

async function approveCandidate(index) {
  try {
    const data = await apiPost("/api/approve_training_candidate", { index: Number(index) });
    renderCandidates(data.candidates || []);
    setCandidateMessage("样本已批准，已写入 approved_training_samples.csv。", "good");
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  }
}

async function ignoreCandidate(index) {
  try {
    const data = await apiPost("/api/ignore_training_candidate", { index: Number(index) });
    renderCandidates(data.candidates || []);
    setCandidateMessage("样本已标记为 ignored。", "good");
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  }
}

async function deleteCandidate(index) {
  try {
    const data = await apiPost("/api/delete_training_candidate", { index: Number(index) });
    renderCandidates(data.candidates || []);
    setCandidateMessage("样本已从候选池删除。", "good");
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  }
}

async function approveSelectedCandidates() {
  const indexes = selectedCandidateIndexes();
  if (!indexes.length) {
    setCandidateMessage("请先选中样本。", "warn");
    return;
  }
  for (const index of indexes.sort((a, b) => Number(b) - Number(a))) {
    await apiPost("/api/approve_training_candidate", { index: Number(index) });
  }
  await loadCandidates();
  setCandidateMessage(`已批准 ${indexes.length} 条选中样本。`, "good");
}

async function ignoreSelectedCandidates() {
  const indexes = selectedCandidateIndexes();
  if (!indexes.length) {
    setCandidateMessage("请先选中样本。", "warn");
    return;
  }
  for (const index of indexes.sort((a, b) => Number(b) - Number(a))) {
    await apiPost("/api/ignore_training_candidate", { index: Number(index) });
  }
  await loadCandidates();
  setCandidateMessage(`已忽略 ${indexes.length} 条选中样本。`, "good");
}

async function approveAllCandidates() {
  try {
    const data = await apiPost("/api/approve_all_candidates");
    renderCandidates(data.candidates || []);
    setCandidateMessage(`已批准 ${data.approved_count || 0} 条 pending 样本。`, "good");
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  }
}

async function applyApprovedTraining() {
  setCandidateMessage("正在追加 approved 样本到 training.csv...");
  try {
    const data = await apiPost("/api/apply_approved_training");
    renderCandidates(data.candidates || []);
    const result = data.result || {};
    setCandidateMessage(`已应用：新增 ${result.added || 0} 条，重复或无效 ${result.duplicates || 0} 条。`, "good");
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  }
}

async function retrainAnn() {
  setCandidateMessage("ANN 重新训练中，请稍候...");
  els.retrainBtn.disabled = true;
  try {
    const data = await apiPost("/api/retrain_ann");
    const result = data.result || {};
    setCandidateMessage(`训练完成：样本 ${result.samples || 0}，标签 ${result.labels || 0}，accuracy ${Number(result.accuracy || 0).toFixed(4)}。`, "good");
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  } finally {
    els.retrainBtn.disabled = false;
  }
}

function metricCards(items, className) {
  return `<div class="${className}">${items.map(([label, value]) => `
    <div class="metric"><strong>${escapeHtml(label)}</strong><span>${escapeHtml(String(value ?? "-"))}</span></div>
  `).join("")}</div>`;
}

function renderMissingRules(items) {
  if (!items || !items.length) {
    return "<div class=\"metric good\">暂无缺失规则。</div>";
  }
  return `<ul class="coverage-missing">${items.slice(0, 12).map((item) => `
    <li><strong>${escapeHtml(item.label || "unknown")}</strong> / ${escapeHtml(item.pattern || "-")}<br />
      <span class="muted">${escapeHtml((item.examples || []).join("；"))}</span>
    </li>
  `).join("")}</ul>`;
}

function renderCoverageReport(report) {
  if (!report) {
    els.coverageResult.textContent = "暂无报告。";
    return;
  }
  els.coverageResult.className = "coverage-result message";
  els.coverageResult.innerHTML = `
    <strong>${escapeHtml(report.subject || "")} / ${escapeHtml(report.course || "")} / lesson ${escapeHtml(report.lesson || "")}</strong>
    ${metricCards([
      ["语法点数量", report.grammar_count || 0],
      ["例句数量", report.example_count || 0],
      ["训练候选数量", report.training_candidate_count || 0],
      ["可生成中译日", report.translate_zh_to_ja_count || 0],
      ["可生成填空", report.fill_blank_count || 0],
      ["可生成纠错", report.correction_count || 0],
    ], "coverage-metrics")}
    <div><strong>缺少填空规则</strong>${renderMissingRules(report.missing_fill_blank_rules || [])}</div>
    <div><strong>缺少纠错规则</strong>${renderMissingRules(report.missing_correction_rules || [])}</div>
    <div><strong>建议</strong>${(report.recommendations || []).length ? `<ul class="coverage-missing">${report.recommendations.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>` : "<div class=\"metric good\">暂无建议。</div>"}</div>
  `;
}

async function checkExerciseCoverage() {
  const params = new URLSearchParams({
    subject: els.coverageSubject.value.trim() || "japanese",
    course: els.coverageCourse.value.trim() || "minna_no_nihongo",
    lesson: els.coverageLesson.value.trim() || "004",
  });
  els.coverageResult.className = "coverage-result message muted";
  els.coverageResult.textContent = "正在检查当前课练习覆盖率...";
  try {
    const response = await fetch(`/api/exercise_coverage?${params.toString()}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "覆盖率检查失败");
    renderCoverageReport(data);
  } catch (error) {
    els.coverageResult.className = "coverage-result message warn";
    els.coverageResult.textContent = error.message;
  }
}

async function checkAllExerciseCoverage() {
  els.coverageResult.className = "coverage-result message muted";
  els.coverageResult.textContent = "正在检查全部课练习覆盖率...";
  try {
    const data = await apiPost("/api/exercise_coverage_all", {
      subject: els.coverageSubject.value.trim() || "japanese",
      course: els.coverageCourse.value.trim() || "minna_no_nihongo",
    });
    const lessons = data.lessons || [];
    els.coverageResult.className = "coverage-result message";
    els.coverageResult.innerHTML = lessons.length
      ? lessons.map((report) => `
          <details class="review-item">
            <summary><strong>lesson ${escapeHtml(report.lesson || "")}</strong><span>填空 ${report.fill_blank_count || 0} / 中译日 ${report.translate_zh_to_ja_count || 0} / 纠错 ${report.correction_count || 0}</span></summary>
            <div>语法点：${report.grammar_count || 0} ｜ 例句：${report.example_count || 0} ｜ 训练候选：${report.training_candidate_count || 0}</div>
          </details>
        `).join("")
      : "未找到可检查的课次。";
  } catch (error) {
    els.coverageResult.className = "coverage-result message warn";
    els.coverageResult.textContent = error.message;
  }
}

async function checkTrainingPipelineStatus() {
  els.pipelineStatus.className = "pipeline-status message muted";
  els.pipelineStatus.textContent = "正在检查训练样本状态链...";
  try {
    const response = await fetch("/api/training_pipeline_status");
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "训练状态检查失败");
    const shouldRetrain = (data.warnings || []).some((item) => item.includes("重新训练"));
    els.pipelineStatus.className = `pipeline-status message ${data.warnings?.length ? "warn" : "good"}`;
    els.pipelineStatus.innerHTML = `
      ${metricCards([
        ["候选样本数", data.candidate_count || 0],
        ["已批准样本数", data.approved_count || 0],
        ["正式训练样本数", data.training_count || 0],
        ["approved 未 applied", data.approved_not_applied_count || 0],
        ["applied 数量", data.applied_count || 0],
        ["可能未训练样本", data.possibly_untrained_samples || 0],
      ], "pipeline-metrics")}
      <div class="metric"><strong>training.csv 最近修改时间</strong><span>${escapeHtml(data.training_csv_last_modified || "-")}</span></div>
      <div class="metric"><strong>ANN 模型最近训练时间</strong><span>${escapeHtml(data.model_last_modified || "-")}</span></div>
      <div class="metric"><strong>是否建议重新训练 ANN</strong><span>${shouldRetrain ? "是" : "否"}</span></div>
      ${(data.warnings || []).length ? `<ul class="coverage-missing">${data.warnings.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>` : "<div class=\"metric good\">状态链未发现明显问题。</div>"}
    `;
  } catch (error) {
    els.pipelineStatus.className = "pipeline-status message warn";
    els.pipelineStatus.textContent = error.message;
  }
}

function renderLabelRegistry() {
  if (!labelRegistry.length) {
    els.labelRegistryList.innerHTML = `<div class="metric muted">暂无标签。</div>`;
    return;
  }
  els.labelRegistryList.innerHTML = labelRegistry
    .map(
      (item, index) => `
        <button class="label-item" type="button" data-index="${index}">
          <strong>${escapeHtml(item.label || "")}</strong>
          <span>${escapeHtml(item.pattern || "")}</span>
          <small>${escapeHtml(item.description || "")}</small>
        </button>
      `
    )
    .join("");
  document.querySelectorAll(".label-item").forEach((button) => {
    button.addEventListener("click", () => fillRegistryForm(labelRegistry[Number(button.dataset.index)]));
  });
}

function fillRegistryForm(item) {
  els.registryLabel.value = item.label || "";
  els.registryPattern.value = item.pattern || "";
  els.registryDescription.value = item.description || "";
  els.registryExamples.value = (item.examples || []).join("\n");
}

function autofillCandidateFromLabel() {
  const item = labelRegistry.find((entry) => entry.label === els.candidateLabel.value.trim());
  if (!item) {
    setCandidateMessage("这是新标签，建议先加入标签字典。", "warn");
    return;
  }
  if (!els.candidatePattern.value.trim()) els.candidatePattern.value = item.pattern || "";
  if (!els.candidateExplanation.value.trim()) els.candidateExplanation.value = item.description || "";
}

async function saveLabelRegistry() {
  try {
    const data = await apiPost("/api/label_registry", {
      label: els.registryLabel.value.trim(),
      pattern: els.registryPattern.value.trim(),
      description: els.registryDescription.value.trim(),
      subject: els.subject.value.trim() || "japanese",
      course: els.course.value.trim() || "minna_no_nihongo",
      examples: els.registryExamples.value,
    });
    labelRegistry = data.labels || [];
    renderLabelOptions();
    renderLabelRegistry();
    await loadLabelDictionary();
    setCandidateMessage(data.updated ? "标签已更新。" : "新标签已加入标签字典。", "good");
  } catch (error) {
    setCandidateMessage(error.message, "warn");
  }
}

function renderLabelDictionary() {
  const query = (els.labelSearch.value || "").trim().toLowerCase();
  const rows = labelDictionary.filter((item) => {
    const text = `${item.label || ""} ${item.pattern || ""}`.toLowerCase();
    return !query || text.includes(query);
  });
  if (!rows.length) {
    els.labelDictionaryList.innerHTML = `<div class="metric muted">暂无匹配标签。</div>`;
    return;
  }
  els.labelDictionaryList.innerHTML = rows
    .map((item) => {
      const examples = (item.examples || []).map((example) => `<li>${escapeHtml(example)}</li>`).join("");
      const errors = (item.related_errors || []).map((error) => `<li>${escapeHtml(error)}</li>`).join("");
      const prereqs = (item.prerequisites || []).length ? item.prerequisites.join("，") : "暂无";
      const unlocks = (item.unlocks || []).length ? item.unlocks.join("，") : "暂无";
      const lessons = (item.lessons || []).length ? item.lessons.join("，") : "暂无";
      return `
        <details class="label-card">
          <summary>
            <span>
              <strong>${escapeHtml(item.label || "")}</strong>
              <small>${escapeHtml(item.pattern || "暂无 pattern")}</small>
            </span>
            <span>${Number(item.example_count || 0)} examples · ${escapeHtml(lessons)}</span>
          </summary>
          <div class="label-card-body">
            <div><strong>例句</strong><ul>${examples || "<li>暂无</li>"}</ul></div>
            <div><strong>相关错误</strong><ul>${errors || "<li>暂无</li>"}</ul></div>
            <div><strong>prerequisite</strong><span>${escapeHtml(prereqs)}</span></div>
            <div><strong>unlocks</strong><span>${escapeHtml(unlocks)}</span></div>
          </div>
        </details>
      `;
    })
    .join("");
}

function renderReport(report) {
  if (!report) return;
  const progress = report.progress || {};
  const summary = report.mastery_summary || {};
  const highErrors = summary.high_frequency_errors || [];
  const current = `${progress.current_subject || "-"} / ${progress.current_course || "-"} / lesson ${progress.current_lesson || "-"}`;
  const highErrorText = highErrors.length
    ? highErrors.map((item) => `${item.label}: ${item.count}`).join("；")
    : "暂无";

  els.summary.innerHTML = `
    <div class="metric"><strong>当前学习进度</strong><span>${escapeHtml(current)}</span></div>
    <div class="metric"><strong>总交互次数</strong><span>${summary.total_interactions || 0}</span></div>
    <div class="metric"><strong>高频错误</strong><span>${escapeHtml(highErrorText)}</span></div>
    <div class="metric ${summary.active_error_count ? "high-risk-card" : ""}"><strong>未掌握错误数量</strong><span class="${summary.active_error_count ? "high-risk" : "good"}">${summary.active_error_count || 0}</span></div>
    <div class="metric"><strong>下一步建议</strong><span>${escapeHtml(summary.next_suggestion || "继续当前课")}</span></div>
  `;

  const masteryEntries = Object.entries(summary.labels || {}).sort(
    ([, a], [, b]) => Number(b.error_count || 0) - Number(a.error_count || 0)
  );
  els.masterySummary.innerHTML = masteryEntries.length
    ? masteryEntries
        .map(([label, item]) => {
          const level = Number(item.mastery_level || 0);
          const riskClass = Number(item.error_count || 0) > 0 && level < 4 ? "high-risk-card" : "";
          return `
            <article class="mastery-item ${riskClass}">
              <strong>${escapeHtml(label)}</strong>
              <div>mastery_level：${level}</div>
              <div>正确：${Number(item.correct_count || 0)} ｜ 错误：${Number(item.error_count || 0)} ｜ 复习：${Number(item.review_count || 0)}</div>
              <div>平均置信度：${Number(item.avg_confidence || 0).toFixed(3)}</div>
            </article>
          `;
        })
        .join("")
    : `<div class="metric muted">暂无 mastery 记录。</div>`;

  const recentErrors = report.recent_errors || [];
  els.recentErrors.innerHTML = recentErrors.length
    ? recentErrors
        .slice()
        .reverse()
        .map(
          (item) => `
            <details class="review-item high-risk-card">
              <summary>
                <strong>${escapeHtml(item.sentence || "")}</strong>
                <span class="status-badge high-risk">high risk</span>
              </summary>
              <div>标签：${escapeHtml(item.predicted_label || "")}</div>
              <div>诊断：${escapeHtml(item.diagnosis || "")}</div>
              <div>时间：${escapeHtml(item.timestamp || "")}</div>
            </details>
          `
        )
        .join("")
    : `<div class="metric muted">暂无最近错误。</div>`;

  const queue = (report.review_queue || []).filter((item) =>
    ["new", "reviewing", "mastered"].includes(item.status)
  );
  if (!queue.length) {
    els.reviewQueue.innerHTML = `<div class="metric muted">暂无复习错误。</div>`;
    return;
  }
  els.reviewQueue.innerHTML = queue
    .map((item) => {
      const mastered = item.status === "mastered" ? "是" : "否";
      const statusClass = item.status === "mastered" ? "status-mastered" : item.status === "new" ? "status-new" : "status-reviewing";
      return `
        <details class="review-item">
          <summary>
            <strong>${escapeHtml(item.sentence || "")}</strong>
            <span class="status-badge ${statusClass}">${escapeHtml(item.status || "")}</span>
          </summary>
          <div>诊断：${escapeHtml(item.diagnosis || "")}</div>
          <div>复习次数：${Number(item.review_count || 0)}</div>
          <div>是否 mastered：${mastered}</div>
        </details>
      `;
    })
    .join("");
}

function renderGnnSummary(data) {
  const topRisk = data.top_risk_knowledge || [];
  const recommendations = data.recommendations || [];
  const riskText = topRisk.length
    ? topRisk
        .slice(0, 3)
        .map((item) => `${item.label}: ${Number(item.risk_score || 0).toFixed(3)}`)
        .join("；")
    : "暂无";
  const recommendationHtml = recommendations.length
    ? recommendations
        .map(
          (item) => `
            <article class="recommendation-item">
              <div><span>目标知识点</span><strong>${escapeHtml(item.target_label || "")}</strong></div>
              <div><span>风险</span><strong>${Number(item.priority_score || 0).toFixed(3)}</strong></div>
              <div><span>原因</span>${escapeHtml(item.reason || "")}</div>
              <div><span>建议</span>${escapeHtml(item.recommended_action || "")}</div>
              <div><span>例题</span>${escapeHtml(item.example_exercise || "")}</div>
            </article>
          `
        )
        .join("")
    : `<div class="metric muted">暂无推荐。</div>`;
  const prerequisiteHtml = (data.prerequisite_chain || []).length
    ? (data.prerequisite_chain || [])
        .map((item) => `<span class="chain-chip">${escapeHtml(item.prerequisite)} → ${escapeHtml(item.target)}</span>`)
        .join("")
    : `<span class="muted">暂无 prerequisite chain。</span>`;

  els.gnnSummary.innerHTML = `
    <div class="gnn-metrics">
      <div class="metric"><strong>图节点数</strong><span>${data.node_count || 0}</span></div>
      <div class="metric"><strong>图边数</strong><span>${data.edge_count || 0}</span></div>
      <div class="metric"><strong>知识点节点</strong><span>${data.knowledge_count || 0}</span></div>
      <div class="metric"><strong>错误节点</strong><span>${data.error_count || 0}</span></div>
    </div>
    <div class="metric"><strong>当前风险最高知识点</strong><span>${escapeHtml(riskText)}</span></div>
    <div class="metric"><strong>prerequisite chain</strong><div class="chain-list">${prerequisiteHtml}</div></div>
    <div class="recommendation-list">${recommendationHtml}</div>
  `;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function escapeRegExp(value) {
  return String(value).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

els.annBtn.addEventListener("click", () => analyze(false));
els.gemmaBtn.addEventListener("click", () => analyze(true));
els.clearBtn.addEventListener("click", () => {
  els.sentence.value = "";
  els.analyzedSentence.textContent = "-";
  els.annMeta.textContent = "ANN：-　｜　置信度：-";
  els.archiveMeta.className = "archive-line";
  els.archiveMeta.innerHTML = "<span>最终标签：-</span><span>归档状态：-</span>";
  els.archiveWarning.hidden = true;
  if (els.teachingModelUsed) {
    els.teachingModelUsed.textContent = "本次教学解释模型：-";
  }
  els.grammarLabel.textContent = "-";
  els.grammarPattern.textContent = "-";
  els.explanation.textContent = "-";
  currentGrammarExamples = [];
  renderGrammarExamples();
  els.diagnosisPanel.hidden = false;
  els.diagnosisBox.className = "diagnosis-box neutral";
  els.diagnosisIcon.textContent = "-";
  els.diagnosis.textContent = "-";
  els.gemma.textContent = "-";
  clearExercise();
  els.status.textContent = "就绪";
});
els.studentId.addEventListener("change", loadReport);
els.studentId.addEventListener("change", () => loadGnnSummary(false));
els.studentId.addEventListener("change", loadStudentArchives);
els.subject.addEventListener("change", () => syncCandidateContext(true));
els.course.addEventListener("change", () => syncCandidateContext(true));
els.lesson.addEventListener("change", () => syncCandidateContext(true));
els.refreshMaterialsBtn.addEventListener("click", loadMaterials);
els.generateExerciseBtn.addEventListener("click", generateExercise);
els.generateFromSelectedMaterialsBtn.addEventListener("click", generateExercise);
els.nextExerciseBtn.addEventListener("click", nextExercise);
els.nextExerciseCardBtn.addEventListener("click", nextExercise);
els.refreshGnnBtn.addEventListener("click", () => loadGnnSummary(true));
els.refreshArchivesBtn.addEventListener("click", loadStudentArchives);
els.saveArchiveBtn.addEventListener("click", saveStudentArchive);
els.loadArchiveBtn.addEventListener("click", loadStudentArchive);
els.resetStudentBtn.addEventListener("click", resetStudentStateAction);
els.importMaterialBtn.addEventListener("click", importMaterialPath);
els.importAction.addEventListener("change", updateImportActionHelp);
els.refreshCandidatesBtn.addEventListener("click", loadCandidates);
els.candidateSearch.addEventListener("input", () => {
  candidatePage = 1;
  renderCandidates();
});
els.candidateStatusFilter.addEventListener("change", () => {
  candidatePage = 1;
  renderCandidates();
});
els.candidatePageSize.addEventListener("change", () => {
  candidatePageSize = Number(els.candidatePageSize.value || 10);
  candidatePage = 1;
  renderCandidates();
});
els.conflictStatusFilter.addEventListener("change", () => {
  conflictPage = 1;
  renderDiagnosisConflicts();
});
els.conflictPageSize.addEventListener("change", () => {
  conflictPageSize = Number(els.conflictPageSize.value || 5);
  conflictPage = 1;
  renderDiagnosisConflicts();
});
els.approveSelectedBtn.addEventListener("click", approveSelectedCandidates);
els.ignoreSelectedBtn.addEventListener("click", ignoreSelectedCandidates);
els.approveAllBtn.addEventListener("click", approveAllCandidates);
els.applyApprovedBtn.addEventListener("click", applyApprovedTraining);
els.retrainBtn.addEventListener("click", retrainAnn);
els.checkCoverageBtn.addEventListener("click", checkExerciseCoverage);
els.checkAllCoverageBtn.addEventListener("click", checkAllExerciseCoverage);
els.checkPipelineStatusBtn.addEventListener("click", checkTrainingPipelineStatus);
els.refreshConflictsBtn.addEventListener("click", loadDiagnosisConflicts);
els.normalizeSampleBtn.addEventListener("click", normalizeSample);
els.addCandidateBtn.addEventListener("click", addCandidate);
els.clearSampleBtn.addEventListener("click", clearSampleForm);
els.refreshLabelsBtn.addEventListener("click", loadLabelRegistry);
els.saveLabelBtn.addEventListener("click", saveLabelRegistry);
els.goConflictReviewBtn.addEventListener("click", goToConflictReview);
els.labelSearch.addEventListener("input", renderLabelDictionary);
els.candidateLabel.addEventListener("change", autofillCandidateFromLabel);
document.querySelectorAll('input[name="exerciseMode"]').forEach((input) => {
  input.addEventListener("change", () => {
    updateExerciseModeUi();
    clearExercise();
    recentExerciseKeys = [];
  });
});
els.showExerciseAnswerBtn.addEventListener("click", () => {
  els.exerciseAnswer.hidden = false;
});
els.moreGrammarExamplesBtn.addEventListener("click", () => {
  grammarExampleVisibleCount += 1;
  renderGrammarExamples();
});
els.gemma.addEventListener("scroll", () => {
  const remaining = els.gemma.scrollHeight - els.gemma.scrollTop - els.gemma.clientHeight;
  gemmaShouldStickToBottom = remaining < 24;
});

loadReport();
loadStudentArchives();
loadTeachingModels();
loadMaterials();
updateExerciseModeUi();
els.tabButtons.forEach((button) => button.addEventListener("click", () => activateTab(button.dataset.tab)));
activateTab(localStorage.getItem("its-active-tab") || "analysis");
loadGnnSummary(false);
loadLabelRegistry();
loadCandidates();
loadDiagnosisConflicts();
syncCandidateContext(true);
updateImportActionHelp();
