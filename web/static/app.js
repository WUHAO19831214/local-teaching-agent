const els = {
  studentId: document.querySelector("#studentId"),
  subject: document.querySelector("#subject"),
  course: document.querySelector("#course"),
  lesson: document.querySelector("#lesson"),
  sentence: document.querySelector("#sentence"),
  annBtn: document.querySelector("#annBtn"),
  gemmaBtn: document.querySelector("#gemmaBtn"),
  clearBtn: document.querySelector("#clearBtn"),
  status: document.querySelector("#status"),
  label: document.querySelector("#label"),
  confidence: document.querySelector("#confidence"),
  explanation: document.querySelector("#explanation"),
  diagnosis: document.querySelector("#diagnosis"),
  gemma: document.querySelector("#gemma"),
  summary: document.querySelector("#summary"),
  reviewQueue: document.querySelector("#reviewQueue"),
};

function formPayload(useOllama) {
  return {
    student_id: els.studentId.value.trim() || "default_student",
    subject: els.subject.value.trim() || "japanese",
    course: els.course.value.trim() || "minna_no_nihongo",
    lesson: els.lesson.value.trim() || "006",
    sentence: els.sentence.value.trim(),
    use_ollama: useOllama,
  };
}

function setBusy(isBusy, text = "处理中") {
  els.status.textContent = isBusy ? text : "就绪";
  els.annBtn.disabled = isBusy;
  els.gemmaBtn.disabled = isBusy;
}

function setResult(data) {
  els.label.textContent = data.label || "-";
  els.confidence.textContent =
    typeof data.confidence === "number" ? data.confidence.toFixed(3) : "-";
  els.explanation.textContent = data.explanation || "-";
  els.diagnosis.textContent = data.diagnosis || "-";
  els.gemma.textContent = data.gemma || "ANN-only 模式未调用 Gemma。";
}

async function analyze(useOllama) {
  const payload = formPayload(useOllama);
  if (!payload.sentence) {
    els.status.textContent = "请输入句子";
    els.sentence.focus();
    return;
  }

  setBusy(true, useOllama ? "Gemma 生成中" : "ANN 诊断中");
  els.gemma.textContent = useOllama ? "Gemma 正在生成，请稍候..." : "ANN-only 模式未调用 Gemma。";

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
    setBusy(false);
  }
}

async function loadReport() {
  const studentId = els.studentId.value.trim() || "default_student";
  try {
    const response = await fetch(`/api/student_report?student_id=${encodeURIComponent(studentId)}`);
    const data = await response.json();
    renderReport(data);
  } catch (error) {
    els.summary.textContent = "学情读取失败";
    els.reviewQueue.textContent = error.message;
  }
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
    <div class="metric"><strong>未掌握错误数量</strong><span class="${summary.active_error_count ? "warn" : "good"}">${summary.active_error_count || 0}</span></div>
    <div class="metric"><strong>下一步建议</strong><span>${escapeHtml(summary.next_suggestion || "继续当前课")}</span></div>
  `;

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
      return `
        <article class="review-item">
          <strong>${escapeHtml(item.sentence || "")}</strong>
          <div>诊断：${escapeHtml(item.diagnosis || "")}</div>
          <div>状态：${escapeHtml(item.status || "")}</div>
          <div>复习次数：${Number(item.review_count || 0)}</div>
          <div>是否 mastered：${mastered}</div>
        </article>
      `;
    })
    .join("");
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

els.annBtn.addEventListener("click", () => analyze(false));
els.gemmaBtn.addEventListener("click", () => analyze(true));
els.clearBtn.addEventListener("click", () => {
  els.sentence.value = "";
  els.label.textContent = "-";
  els.confidence.textContent = "-";
  els.explanation.textContent = "-";
  els.diagnosis.textContent = "-";
  els.gemma.textContent = "-";
  els.status.textContent = "就绪";
});
els.studentId.addEventListener("change", loadReport);

loadReport();
