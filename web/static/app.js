const els = {
  studentId: document.querySelector("#studentId"),
  subject: document.querySelector("#subject"),
  course: document.querySelector("#course"),
  lesson: document.querySelector("#lesson"),
  sentence: document.querySelector("#sentence"),
  annBtn: document.querySelector("#annBtn"),
  gemmaBtn: document.querySelector("#gemmaBtn"),
  clearBtn: document.querySelector("#clearBtn"),
  refreshMaterialsBtn: document.querySelector("#refreshMaterialsBtn"),
  refreshGnnBtn: document.querySelector("#refreshGnnBtn"),
  saveTempBtn: document.querySelector("#saveTempBtn"),
  importMaterialBtn: document.querySelector("#importMaterialBtn"),
  status: document.querySelector("#status"),
  annMeta: document.querySelector("#annMeta"),
  explanation: document.querySelector("#explanation"),
  diagnosis: document.querySelector("#diagnosis"),
  gemma: document.querySelector("#gemma"),
  summary: document.querySelector("#summary"),
  reviewQueue: document.querySelector("#reviewQueue"),
  materialsList: document.querySelector("#materialsList"),
  materialDetail: document.querySelector("#materialDetail"),
  gnnSummary: document.querySelector("#gnnSummary"),
  tempResource: document.querySelector("#tempResource"),
  importPath: document.querySelector("#importPath"),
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
  const confidence = typeof data.confidence === "number" ? data.confidence.toFixed(3) : "-";
  els.annMeta.textContent = `ANN：${data.label || "-"}　｜　置信度：${confidence}`;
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

async function loadGnnSummary() {
  const studentId = els.studentId.value.trim() || "default_student";
  els.gnnSummary.textContent = "正在构建学习图并生成推荐...";
  try {
    const response = await fetch(`/api/graph_summary?student_id=${encodeURIComponent(studentId)}`);
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "GNN 推荐生成失败");
    }
    renderGnnSummary(data);
  } catch (error) {
    els.gnnSummary.textContent = error.message;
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
        <button class="material-item" type="button"
          data-subject="${escapeHtml(item.subject)}"
          data-course="${escapeHtml(item.course)}"
          data-lesson="${escapeHtml(item.lesson)}">
          <strong>${escapeHtml(label)}</strong>
          <span>${item.vocabulary_count} 词汇 · ${item.grammar_count} 语法 · ${item.sentences_count} 句子</span>
        </button>
      `;
    })
    .join("");

  document.querySelectorAll(".material-item").forEach((button) => {
    button.addEventListener("click", () => selectMaterial(button.dataset));
  });
}

async function selectMaterial(dataset) {
  els.subject.value = dataset.subject || "japanese";
  els.course.value = dataset.course || "minna_no_nihongo";
  els.lesson.value = dataset.lesson || "006";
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

async function saveTempResource() {
  const content = els.tempResource.value.trim();
  if (!content) {
    els.status.textContent = "请粘贴材料";
    els.tempResource.focus();
    return;
  }
  setBusy(true, "保存材料");
  try {
    const response = await fetch("/api/save_temp_resource", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        subject: els.subject.value.trim() || "japanese",
        course: els.course.value.trim() || "minna_no_nihongo",
        lesson: els.lesson.value.trim() || "006",
        content,
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "保存失败");
    }
    els.status.textContent = `已保存 ${data.sentence_count || 0} 句`;
    els.tempResource.value = "";
    await loadMaterialDetail(els.subject.value, els.course.value, els.lesson.value);
    await loadMaterials();
  } catch (error) {
    els.status.textContent = "保存失败";
    els.materialDetail.textContent = error.message;
  } finally {
    setBusy(false);
  }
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
      }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "导入失败");
    }
    els.status.textContent = "导入成功";
    await loadMaterials();
    await loadMaterialDetail(els.subject.value, els.course.value, els.lesson.value);
  } catch (error) {
    els.status.textContent = "导入失败";
    els.materialDetail.textContent = error.message;
  } finally {
    setBusy(false);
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
              <strong>${escapeHtml(item.target_label || "")}</strong>
              <div>优先级：${Number(item.priority_score || 0).toFixed(3)}</div>
              <div>推荐理由：${escapeHtml(item.reason || "")}</div>
              <div>下一步：${escapeHtml(item.recommended_action || "")}</div>
              <div>练习：${escapeHtml(item.example_exercise || "")}</div>
            </article>
          `
        )
        .join("")
    : `<div class="metric muted">暂无推荐。</div>`;

  els.gnnSummary.innerHTML = `
    <div class="gnn-metrics">
      <div class="metric"><strong>图节点数</strong><span>${data.node_count || 0}</span></div>
      <div class="metric"><strong>图边数</strong><span>${data.edge_count || 0}</span></div>
      <div class="metric"><strong>知识点节点</strong><span>${data.knowledge_count || 0}</span></div>
      <div class="metric"><strong>错误节点</strong><span>${data.error_count || 0}</span></div>
    </div>
    <div class="metric"><strong>当前风险最高知识点</strong><span>${escapeHtml(riskText)}</span></div>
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

els.annBtn.addEventListener("click", () => analyze(false));
els.gemmaBtn.addEventListener("click", () => analyze(true));
els.clearBtn.addEventListener("click", () => {
  els.sentence.value = "";
  els.annMeta.textContent = "ANN：-　｜　置信度：-";
  els.explanation.textContent = "-";
  els.diagnosis.textContent = "-";
  els.gemma.textContent = "-";
  els.status.textContent = "就绪";
});
els.studentId.addEventListener("change", loadReport);
els.studentId.addEventListener("change", loadGnnSummary);
els.refreshMaterialsBtn.addEventListener("click", loadMaterials);
els.refreshGnnBtn.addEventListener("click", loadGnnSummary);
els.saveTempBtn.addEventListener("click", saveTempResource);
els.importMaterialBtn.addEventListener("click", importMaterialPath);

loadReport();
loadMaterials();
loadGnnSummary();
