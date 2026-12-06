const state = {
  meta: null,
  saveState: null,
  tacticsCatalog: [],
  currentTactic: null,
  analysis: null,
  phase: "combined",       // "combined" | "ip" | "oop"
  tab1Mode: "current",     // Tab 1 always shows actual starting XI from the save
  squadPhase: "combined", // "combined" | "ip" | "oop"
  squadPitchMode: "strict", // "strict" | "retrain" | "current"
  squadOverrides: {},      // { [slotNumber]: playerUid } for live interactive swaps on Tab 2
  swapPopoverSlot: null,   // open swap picker slot number on Tab 2 pitch
  scoutPhase: "combined", // "combined" | "ip" | "oop"
  scoutSubtab: "all",     // "all" | "recs"
  selectedSlot: 1,
  scoutSlot: 1,
  useHidden: true,
  showHidden: false,
  weightModel: "hybrid",
  includeYouth: false,
  lastScoutResponse: null,
  scoutDisplayedResults: [],
  scoutTableSort: { key: null, dir: "desc" },
  lastPriorityRecs: null,
  compareSelection: new Set(),
  shortlistKeys: new Set(),
  shortlistItems: [],
  jobMarket: null,
  jobFilters: { mode: "vacant", arch: "ALL", country: "ALL", query: "", sort: "story" },
  activeRoleKey: "OCB",
  rolesOnlyInTactic: true,
  roleCatFilter: "ALL",
  editRoleDraft: null,
  lastFilterCard: null,
  playerModal: {
    mode: "profile", // "profile" | "compare" | "multi"
    profileData: null,
    compareRightUid: null,
    compareRightPlayer: null,
    multiData: null,
    criteriaExpanded: false,
    careerMode: "stints", // "stints" | "seasons"
    context: null, // { roleKey, ipPos, oopPos, starterGd, peerUids }
  },
};

const $ = (id) => document.getElementById(id);

// Russian FM27 localization maps for positions, roles, categories, and familiarity
const POS_RU = {
  GK: "ВР",
  SW: "ЛБ",
  DC: "ЗЦ",
  DL: "ЗЛ",
  DR: "ЗП",
  WBL: "КЗЛ",
  WBR: "КЗП",
  DM: "ОП",
  ML: "ПЛ",
  MC: "ПЦ",
  MR: "ПП",
  AML: "АПЛ",
  AMC: "АПЦ",
  AMR: "АПП",
  ST: "НП",
  STC: "НП",
};

const ROLE_SHORT_RU = {
  GK: "ВР",
  BPGK: "ВР-П",
  NNGK: "НВР",
  CB: "ЦЗ",
  BPD: "СЗ",
  OCB: "ФЦЗ",
  ACB: "ПЦЗ",
  NCB: "НЦЗ",
  FB: "КЗ",
  WB: "ФЗ",
  AWB: "АФЗ",
  PWB: "СФЗ",
  IWB: "ИФЗ",
  W_HYBRID: "ГФ",
  DM: "ОП",
  ANC: "ЯОП",
  BWM: "ОП-Р",
  DLP: "ОПЛ",
  CM: "ЦП",
  BBM: "БТБ",
  MPM: "МПЛ",
  WCM: "Мец",
  W_ATT: "КП",
  IW: "ИКП",
  IF: "ИНС",
  WF: "ФФ",
  AM: "АП",
  AP: "ВПЛ",
  SS: "ТФ",
  CF: "ЦФ",
  ChF: "КФ",
  POA: "ХИЩ",
  TF: "ТМ",
  DLF: "ОФ",
};

const ROLE_PITCH_RU = {
  GK: "Вратарь",
  BPGK: "Играющий ВР",
  NNGK: "Надёжный ВР",
  CB: "Центр. защ.",
  BPD: "Созид. ЦЗ",
  OCB: "Фланговый ЦЗ",
  ACB: "Продвиг. ЦЗ",
  NCB: "Надёжный ЦЗ",
  FB: "Крайний защ.",
  WB: "Вингбэк",
  AWB: "Атак. вингбэк",
  PWB: "Созид. вингбэк",
  IWB: "Инверт. ФЗ",
  W_HYBRID: "Гибрид. фланг",
  DM: "Опорник",
  ANC: "Якорный ОП",
  BWM: "Разрушитель",
  DLP: "Оттянутый ПМ",
  CM: "Центр. ПЗ",
  BBM: "Бокс-ту-бокс",
  MPM: "Мобильный ПМ",
  WCM: "Меццала",
  W_ATT: "Вингер",
  IW: "Инверт. вингер",
  IF: "Инсайд",
  WF: "Фланг. форв.",
  AM: "Атак. ПЗ",
  AP: "Выдвинутый ПМ",
  SS: "Теневой форв.",
  CF: "Центр. форв.",
  ChF: "Форв. в корид.",
  POA: "Хищник",
  TF: "Таргетмен",
  DLF: "Оттянутый Ф",
};

const CAT_RU = {
  GK: "ВР",
  DEF: "ЦЗ",
  WIDE: "Фланг",
  MID: "Центр",
  ATT: "Атака",
};

const CAT_EN = {
  GK: "GK",
  DEF: "CB",
  WIDE: "Wide",
  MID: "Mid",
  ATT: "Att",
};

const FAM_RU = {
  Natural: "Родная",
  Accomplished: "Освоенная",
  Competent: "Приемлемая",
  Retrain: "Переуч.",
  "Out of Pos": "Не на поз.",
};

function isEn() {
  return Boolean(window.FM_I18N && window.FM_I18N.getLang() === "en");
}

function T(key) {
  return window.FM_I18N ? window.FM_I18N.t(key) : key;
}

function fmtCat(cat) {
  return (isEn() ? CAT_EN[cat] : CAT_RU[cat]) || cat;
}

function fmtAttrLbl(attrKey) {
  if (window.FM_I18N) return window.FM_I18N.fmtAttr(attrKey, state.meta?.attr_labels);
  return state.meta?.attr_labels?.[attrKey] || attrKey;
}

function getFmGroups(isGk) {
  if (isEn() && window.FM_I18N) {
    return isGk ? window.FM_I18N.FM_GROUPS_GK_EN : window.FM_I18N.FM_GROUPS_OUTFIELD_EN;
  }
  return isGk ? FM_GROUPS_GK : FM_GROUPS_OUTFIELD;
}

function getFmHiddenGroup() {
  return isEn() && window.FM_I18N ? window.FM_I18N.FM_HIDDEN_GROUP_EN : FM_HIDDEN_GROUP;
}

function translateThrFailed(arr) {
  if (!arr || !arr.length) return [];
  if (!isEn() || !state.meta?.attr_labels) return arr;
  // Replace Russian attribute names in backend threshold strings ("Скорость 11 < 13") with English names
  const ruToEn = [];
  for (const [k, ruLbl] of Object.entries(state.meta.attr_labels)) {
    if (ruLbl) ruToEn.push([ruLbl, fmtAttrLbl(k)]);
  }
  ruToEn.sort((a, b) => b[0].length - a[0].length);
  return arr.map((s) => {
    let out = String(s);
    for (const [ru, en] of ruToEn) {
      if (out.includes(ru)) out = out.split(ru).join(en);
    }
    return out;
  });
}

function renderHelpTab() {
  const el = $("helpContent");
  if (el && window.FM_I18N) {
    el.innerHTML = window.FM_I18N.renderHelpHtml();
  }
}

function applyI18n() {
  if (!window.FM_I18N) return;
  const lang = window.FM_I18N.getLang();
  document.documentElement.lang = lang;

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (key) el.textContent = T(key);
  });
  document.querySelectorAll("[data-i18n-html]").forEach((el) => {
    const key = el.getAttribute("data-i18n-html");
    if (key) el.innerHTML = T(key);
  });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
    const key = el.getAttribute("data-i18n-ph");
    if (key) el.placeholder = T(key);
  });
  document.querySelectorAll("#langSwitch .lang-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.lang === lang);
  });
  renderHelpTab();
}

async function setAppLang(lang) {
  if (!window.FM_I18N) return;
  if (window.FM_I18N.getLang() === lang) return;
  window.FM_I18N.setLang(lang);
  applyI18n();

  if (state.saveState) renderClubInfoBar(state.saveState);
  if (state.currentTactic) renderTacticSwitcher();
  if (state.meta) {
    populateRoleAttrSelects();
    renderRoleExplorerList(false);
    renderRoleEditorForm();
  }
  if (state.shortlistItems) renderShortlistTable();
  if (state.lastScoutResponse) renderScoutTable(state.lastScoutResponse);
  if (state.lastPriorityRecs) renderPriorityRecs(state.lastPriorityRecs);
  if ($("compareModal").classList.contains("open")) {
    if (state.playerModal.mode === "multi" && state.playerModal.multiData) {
      renderMultiCompareBody(state.playerModal.multiData);
    } else if (state.playerModal.profileData) {
      const prof = state.playerModal.profileData;
      $("modalRoleBadge").innerHTML = `${isEn() ? "Role" : "Роль"}: <strong>${fmtRoleCleanRu(prof.role_key, prof.role_name_ru)}</strong> (${fmtPosRu(prof.ip_pos)})`;
      updateModalShortlistBtn();
      updateModalReplaceBtn();
      renderActivePlayerModalTab(true);
    }
  }
  updateCompareBtn();

  // Re-fetch localized backend payloads cleanly (fast, cached in RAM)
  const savedOverrides = { ...state.squadOverrides };
  if (state.saveState && state.currentTactic) {
    await runAnalyzeTactic(true);
    state.squadOverrides = savedOverrides;
    if (Object.keys(savedOverrides).length) renderSquadTab();
  }
  if (state.jobMarket && state.saveState) {
    loadJobMarket(false);
  }
}

function fmtPosRu(pos) {
  if (!pos) return "-";
  const key = String(pos).toUpperCase();
  if (window.FM_I18N) return window.FM_I18N.fmtPos(key);
  return POS_RU[key] || pos;
}

function fmtPositionsRu(arr) {
  if (!arr || !arr.length) return "-";
  return arr.map((p) => fmtPosRu(p)).join(", ");
}

function fmtSlotLabelRu(lbl) {
  if (!lbl) return "-";
  if (isEn()) {
    return String(lbl).replace(/\bSTC\b/g, "ST");
  }
  return String(lbl)
    .replace(/\b(GK|SW|DC|DL|DR|WBL|WBR|DM|ML|MC|MR|AML|AMC|AMR|STC|ST)\b/g, (m) => POS_RU[m] || m)
    .replace(/\(L\)/g, "(Л)")
    .replace(/\(R\)/g, "(П)")
    .replace(/\(C\)/g, "(Ц)");
}

function fmtRoleShortRu(roleKey) {
  if (window.FM_I18N) return window.FM_I18N.fmtRoleShort(roleKey);
  return ROLE_SHORT_RU[roleKey] || roleKey;
}

function fmtRolePitchRu(roleKey) {
  if (window.FM_I18N) return window.FM_I18N.fmtRolePitch(roleKey);
  if (ROLE_PITCH_RU[roleKey]) return ROLE_PITCH_RU[roleKey];
  const prof = state.meta?.role_profiles?.[roleKey];
  if (prof?.name_ru) return prof.name_ru.replace(/\s*\([^)]*\)\s*/g, "").trim();
  return roleKey;
}

function fmtRoleCleanRu(roleKey, fallbackRu = "") {
  if (isEn()) {
    const prof = state.meta?.role_profiles?.[roleKey];
    if (prof?.name) return prof.name;
    return fmtRolePitchRu(roleKey);
  }
  const raw = fallbackRu || state.meta?.role_profiles?.[roleKey]?.name_ru || roleKey;
  return String(raw).replace(/\s*\([A-Za-z0-9\s\-/&+]+\)\s*$/g, "").trim() || raw;
}

function fmtFamRu(fam) {
  if (window.FM_I18N) return window.FM_I18N.fmtFam(fam);
  return FAM_RU[fam] || fam || "-";
}

function fmtMoney(v) {
  if (v === null || v === undefined) return "-";
  if (v === 0) return "€0";
  const abs = Math.abs(v);
  if (abs >= 1_000_000) return `€${(v / 1_000_000).toFixed(1)}M`;
  if (abs >= 1_000) return `€${Math.round(v / 1_000)}K`;
  return `€${v}`;
}

function fmtWage(v) {
  if (v === null || v === undefined) return "-";
  if (v >= 1_000) return `€${(v / 1_000).toFixed(1)}K`;
  return `€${v}`;
}

function ratingClass(r) {
  if (r >= 72) return "r-high";
  if (r >= 60) return "r-mid";
  return "r-low";
}

function attrCell(val, inverse = false) {
  if (val === null || val === undefined) return `<span class="av av-weak">-</span>`;
  let cls = "av-avg";
  if (inverse) {
    if (val >= 15) cls = "av-bad";
    else if (val <= 8) cls = "av-good";
  } else {
    if (val >= 16) cls = "av-elite";
    else if (val >= 13) cls = "av-good";
    else if (val <= 8) cls = "av-bad";
    else if (val <= 10) cls = "av-weak";
  }
  return `<span class="av ${cls}">${val}</span>`;
}

function renderTags(tags) {
  if (!tags || !tags.length) return "";
  const visible = tags.filter((t) => state.showHidden || !t.hidden);
  if (!visible.length) return "";
  return `<div class="tags">${visible
    .map((t) => `<span class="tag tag-${t.type}">${window.FM_I18N ? window.FM_I18N.trTag(t.text) : t.text}</span>`)
    .join("")}</div>`;
}

function eaTierInfo(val) {
  if (isEn()) {
    if (val >= 85) return { key: "elite", surface: "ea-tier-elite", label: "Gold ★" };
    if (val >= 75) return { key: "gold", surface: "ea-tier-gold", label: "Gold" };
    if (val >= 65) return { key: "silver", surface: "ea-tier-silver", label: "Silver" };
    return { key: "bronze", surface: "ea-tier-bronze", label: "Bronze" };
  }
  if (val >= 85) return { key: "elite", surface: "ea-tier-elite", label: "Золото ★" };
  if (val >= 75) return { key: "gold", surface: "ea-tier-gold", label: "Золото" };
  if (val >= 65) return { key: "silver", surface: "ea-tier-silver", label: "Серебро" };
  return { key: "bronze", surface: "ea-tier-bronze", label: "Бронза" };
}

function renderEaFcBadge(p, small = false) {
  if (!state.showHidden || !p || p.ea_ovr === null || p.ea_ovr === undefined) return "";
  const ovr = p.ea_ovr;
  const pot = p.ea_pot ?? ovr;
  const tOvr = eaTierInfo(ovr);
  const tPot = eaTierInfo(pot);
  const tip = `EA FC (1–99): OVR ${ovr} (${tOvr.label}) / POT ${pot} (${tPot.label}) · FM CA ${p.ca ?? "?"} / PA ${p.pa ?? "?"}`;
  return `
    <span class="eafc-badge ea-${tOvr.key} ${small ? "eafc-badge-sm" : ""}" title="${tip}">
      <span class="eafc-cell ${tOvr.surface}">
        <span class="eafc-lbl">OVR</span>
        <span class="eafc-num">${ovr}</span>
      </span>
      <span class="eafc-cell ${tPot.surface}">
        <span class="eafc-lbl">POT</span>
        <span class="eafc-num">${pot}</span>
      </span>
    </span>`;
}

function renderEaFcHero(p) {
  if (!p) return "";
  if (!state.showHidden || p.ea_ovr === null || p.ea_ovr === undefined) {
    return `
      <div class="eafc-hero ea-hidden" onclick="setShowHidden(true)" title="${isEn() ? "CA/PA & hidden attributes are hidden. Click to reveal." : "Показ CA/PA и скрытых характеристик выключен. Нажмите, чтобы показать OVR / POT и скрытые атрибуты."}">
        <div class="eafc-hero-cell">
          <span class="eafc-hero-lbl">OVR</span>
          <span class="eafc-hero-num">-</span>
          <span class="eafc-hero-sub">${isEn() ? "Hidden" : "Скрыто"}</span>
        </div>
        <div class="eafc-hero-cell">
          <span class="eafc-hero-lbl">POT</span>
          <span class="eafc-hero-num">-</span>
          <span class="eafc-hero-sub">${isEn() ? "Reveal" : "Нажмите"}</span>
        </div>
      </div>`;
  }
  const ovr = p.ea_ovr;
  const pot = p.ea_pot ?? ovr;
  const tOvr = eaTierInfo(ovr);
  const tPot = eaTierInfo(pot);
  const gainStr = pot > ovr ? ` (+${pot - ovr})` : "";
  const tip = `EA FC (1–99): OVR ${ovr} (${tOvr.label}), POT ${pot} (${tPot.label}) · FM CA ${p.ca ?? "?"} / PA ${p.pa ?? "?"}`;
  return `
    <div class="eafc-hero ea-${tOvr.key}" title="${tip}">
      <div class="eafc-hero-cell ${tOvr.surface}">
        <span class="eafc-hero-lbl">OVR · ${tOvr.label}</span>
        <span class="eafc-hero-num">${ovr}</span>
        <span class="eafc-hero-sub">CA ${p.ca ?? "?"}</span>
      </div>
      <div class="eafc-hero-cell ${tPot.surface}">
        <span class="eafc-hero-lbl">POT · ${tPot.label}</span>
        <span class="eafc-hero-num">${pot}</span>
        <span class="eafc-hero-sub">PA ${p.pa ?? "?"}${gainStr}</span>
      </div>
    </div>`;
}

function fmtContractShort(str) {
  if (!str) return "-";
  const parts = String(str).split("-");
  if (parts.length >= 2) {
    return `${parts[1]}.${parts[0].slice(-2)}`;
  }
  return str;
}

function renderInterestCompact(intr) {
  if (!intr) return "-";
  const map = isEn()
    ? { high: "High", medium: "Med", low: "Low", unlikely: "Unlik." }
    : { high: "Выс.", medium: "Сред.", low: "Низк.", unlikely: "Мал." };
  const shortLbl = map[intr.level] || (window.FM_I18N ? window.FM_I18N.trTag(intr.label) : intr.label);
  const tip = `${shortLbl} (${intr.score})${intr.reasons?.length ? " - " + intr.reasons.join(" · ") : ""}`;
  return `<span class="pill int-${intr.level}" title="${tip}">${shortLbl} ${intr.score}</span>`;
}

function renderInterestCard(intr) {
  if (!intr) return "-";
  const map = isEn()
    ? { high: "High Interest", medium: "Medium Interest", low: "Low Interest", unlikely: "Unlikely Interest" }
    : { high: "Высокий интерес", medium: "Средний интерес", low: "Низкий интерес", unlikely: "Маловероятный интерес" };
  const lbl = map[intr.level] || `${intr.label}`;
  return `<span class="pill int-${intr.level}" title="${(intr.reasons || []).join(" · ")}">${lbl} (${intr.score})</span>`;
}

function renderAffordabilityCompact(aff) {
  if (!aff) return "-";
  const map = isEn()
    ? { easy: "Easy", ok: "In Budget", tight: "Tight", over: "Over" }
    : { easy: "Легко", ok: "Бюджет", tight: "Предел", over: "Дорого" };
  const shortLbl = map[aff.level] || (window.FM_I18N ? window.FM_I18N.trTag(aff.label) : aff.label);
  const tip = [
    shortLbl,
    aff.fee_pct_budget !== null ? `${isEn() ? "Fee" : "Цена"}: ${aff.fee_pct_budget}% ${isEn() ? "of budget" : "бюджета"}` : null,
    aff.wage_pct_free !== null ? `${isEn() ? "Wage" : "З/П"}: ${aff.wage_pct_free}% ${isEn() ? "of free wage" : "своб. фонда"}` : null,
  ].filter(Boolean).join(" · ");
  return `<span class="pill aff-${aff.level}" title="${tip}">${shortLbl}</span>`;
}

function setShowHidden(val) {
  state.showHidden = Boolean(val);
  if ($("chkHidden")) $("chkHidden").checked = state.showHidden;
  if ($("fShowHidden")) $("fShowHidden").checked = state.showHidden;
  if ($("chkModalHidden")) $("chkModalHidden").checked = state.showHidden;

  // Instant re-render of all loaded views without any network requests or page reloads
  if (state.analysis) {
    renderSelectedSlot();
    renderSquadTab();
  }
  if (state.lastScoutResponse) {
    renderScoutTable(state.lastScoutResponse);
  }
  if (state.lastPriorityRecs) {
    renderPriorityRecs(state.lastPriorityRecs);
  }
  if ($("compareModal").classList.contains("open")) {
    if (state.playerModal.mode === "multi" && state.playerModal.multiData) {
      renderMultiCompareBody(state.playerModal.multiData);
    } else if (state.playerModal.profileData) {
      renderActivePlayerModalTab(true);
    }
  }
}

function thresholdSeverityInfo(thr) {
  if (!thr || thr.passed) {
    return { sev: "ok", cls: "thr-ok", icon: "✓", label: isEn() ? "All met" : "Все выполнены" };
  }
  const sev = thr.severity || (thr.max_deficit === 1 ? "minor" : thr.max_deficit === 2 ? "moderate" : "severe");
  if (sev === "minor") return { sev, cls: "thr-minor", icon: "~", label: isEn() ? "Minor gap (−1)" : "Незнач. откл. (−1)" };
  if (sev === "moderate") return { sev, cls: "thr-moderate", icon: "⚠", label: isEn() ? "Moderate gap (−2)" : "Заметн. откл. (−2)" };
  return { sev: "severe", cls: "thr-severe", icon: "✕", label: isEn() ? `Critical gap (−${thr.max_deficit || "3+"})` : `Критич. откл. (−${thr.max_deficit || "3+"})` };
}

function renderThresholds(thr) {
  if (!thr || thr.total_count === 0) return `<span class="muted">-</span>`;
  const info = thresholdSeverityInfo(thr);
  if (thr.passed) {
    return `<span class="thr-ok" title="${isEn() ? `Meets all role criteria (${thr.passed_count}/${thr.total_count})` : `Соответствует всем обязательным требованиям роли (${thr.passed_count} из ${thr.total_count})`}">✓ ${thr.passed_count}/${thr.total_count}</span>`;
  }
  const failed = translateThrFailed(thr.failed);
  return `<span class="${info.cls}" title="${info.label}: ${failed.join(", ")}">${info.icon} ${thr.passed_count}/${thr.total_count}</span>`;
}

function renderThresholdsDetailed(thr) {
  if (!thr || thr.total_count === 0) return `<span class="muted">${isEn() ? "none" : "не заданы"}</span>`;
  const info = thresholdSeverityInfo(thr);
  if (thr.passed) {
    return `<span class="thr-ok">✓ ${isEn() ? "All met" : "Все выполнены"} (${thr.passed_count}/${thr.total_count})</span>`;
  }
  const failed = translateThrFailed(thr.failed);
  return `<span class="${info.cls}" title="${info.label}">${info.icon} ${thr.passed_count}/${thr.total_count} · ${info.label}: ${failed.join(", ")}</span>`;
}

function renderInterest(intr) {
  if (!intr) return "-";
  const lbl = isEn() ? (window.FM_I18N ? window.FM_I18N.trTag(intr.label) : intr.label) : intr.label;
  return `<span class="pill int-${intr.level}" title="${(intr.reasons || []).join(" · ")}">${lbl} (${intr.score})</span>`;
}

function renderAffordability(aff) {
  if (!aff) return "-";
  const lbl = isEn() ? (window.FM_I18N ? window.FM_I18N.trTag(aff.label) : aff.label) : aff.label;
  const tip = [
    aff.fee_pct_budget !== null ? `${isEn() ? "Fee" : "Цена"}: ${aff.fee_pct_budget}% ${isEn() ? "of budget" : "бюджета"}` : null,
    aff.wage_pct_free !== null ? `${isEn() ? "Wage" : "З/П"}: ${aff.wage_pct_free}% ${isEn() ? "of free wage" : "своб. фонда"}` : null,
  ].filter(Boolean).join(" · ");
  return `<span class="pill aff-${aff.level}" title="${tip}">${lbl}</span>`;
}

function renderLeagueRule(lr) {
  if (!lr) return "-";
  const badge = isEn() && window.FM_I18N ? window.FM_I18N.trTag(lr.badge) : lr.badge;
  return `<span class="pill lr-${lr.status}" title="${lr.detail || ""}">${badge}</span>`;
}

function setBanner(msg, show = true) {
  const el = $("statusBanner");
  if (!show || !msg) {
    el.classList.add("hidden");
    return;
  }
  el.innerHTML = msg;
  el.classList.remove("hidden");
}

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    let err = res.statusText;
    try {
      const j = await res.json();
      err = j.detail || err;
    } catch {}
    throw new Error(err);
  }
  return res.json();
}

async function init() {
  try {
    applyI18n();
    if ($("chkHidden")) $("chkHidden").checked = state.showHidden;
    if ($("fShowHidden")) $("fShowHidden").checked = state.showHidden;
    if ($("chkModalHidden")) $("chkModalHidden").checked = state.showHidden;
    if ($("chkRolesInTactic")) $("chkRolesInTactic").checked = state.rolesOnlyInTactic;

    state.meta = await api("/api/meta");
    state.shortlistKeys = new Set(state.meta.shortlist_keys || []);
    updateShortlistBadge();
    populateSaves();
    rebuildTacticsCatalog();
    initRoleExplorer();

    if (state.meta.state && state.meta.state.loaded) {
      applySaveState(state.meta.state);
    } else if (state.meta.saves.length > 0) {
      await loadSelectedSave();
    } else {
      setBanner(isEn() ? "No .fm save files found in FM27/games folder." : "Файлы .fm не найдены в папке FM27/games. Проверьте путь к сейвам.");
    }
  } catch (e) {
    setBanner(`${isEn() ? "Initialization error" : "Ошибка инициализации"}: ${e.message}`);
  }
}

function updateShortlistBadge() {
  $("shortlistCountBadge").textContent = String(state.shortlistKeys.size);
}

function populateSaves() {
  const sel = $("saveSelect");
  sel.innerHTML = "";
  const saves = state.meta.saves || [];
  if (!saves.length) {
    sel.innerHTML = `<option value="">Сейвы .fm не найдены</option>`;
    return;
  }
  for (const s of saves) {
    const opt = document.createElement("option");
    opt.value = s.path;
    opt.textContent = `${s.name} (${s.size_mb} MB · ${s.mtime_str})`;
    sel.appendChild(opt);
  }
}

function rebuildTacticsCatalog(preferActive = false) {
  const saveTactics = (state.saveState && state.saveState.tactics) || [];
  const presets = (state.meta && state.meta.presets) || [];
  const custom = (state.meta && state.meta.custom_tactics) || [];

  state.tacticsCatalog = [...saveTactics, ...custom, ...presets];

  const activeId = state.saveState?.active_tactic_id || null;
  const prevId = state.currentTactic ? state.currentTactic.id : null;
  const chosen =
    (preferActive && activeId ? state.tacticsCatalog.find((t) => t.id === activeId) : null) ||
    state.tacticsCatalog.find((t) => t.id === prevId) ||
    (activeId ? state.tacticsCatalog.find((t) => t.id === activeId) : null) ||
    state.tacticsCatalog[0] ||
    null;

  if (chosen) {
    state.currentTactic = structuredClone(chosen);
  }
  renderTacticSwitcher();
  if (state.meta) renderRoleExplorerList(true);
}

function renderTacticSwitcher() {
  const saveTactics = (state.saveState && state.saveState.tactics) || [];
  const presets = (state.meta && state.meta.presets) || [];
  const custom = (state.meta && state.meta.custom_tactics) || [];
  const curId = state.currentTactic?.id;
  const activeId = state.saveState?.active_tactic_id;

  const sel = $("tacticSelect");
  sel.innerHTML = "";
  const addGroup = (label, items) => {
    if (!items.length) return;
    const og = document.createElement("optgroup");
    og.label = label;
    for (const t of items) {
      const opt = document.createElement("option");
      opt.value = t.id;
      const star = t.id === activeId ? "★ " : "";
      opt.textContent = `${star}${t.name} (${t.formation_ip})`;
      if (curId === t.id) opt.selected = true;
      og.appendChild(opt);
    }
    sel.appendChild(og);
  };
  addGroup(isEn() ? "From Current Save (.fm)" : "Из текущего сейва (.fm)", saveTactics);
  addGroup(isEn() ? "My Saved Tactics" : "Мои сохранённые", custom);
  addGroup(isEn() ? "Built-in Presets" : "Встроенные пресеты", presets);

  updateFormationBadge();
}

window.selectTacticById = function (id) {
  const found = state.tacticsCatalog.find((t) => t.id === id);
  if (!found) return;
  state.currentTactic = structuredClone(found);
  state.lastScoutResponse = null;
  state.lastPriorityRecs = null;
  renderTacticSwitcher();
  renderRoleExplorerList(true);
  runAnalyzeTactic();
};

function updateFormationBadge() {
  const t = state.currentTactic;
  if (!t) return;
  $("formationBadge").innerHTML = isEn()
    ? `IP: <strong>${t.formation_ip}</strong> · OOP: <strong>${t.formation_oop}</strong>`
    : `С мячом: <strong>${t.formation_ip}</strong> · Без мяча: <strong>${t.formation_oop}</strong>`;
  $("activeTacticStatus").innerHTML = `
    <span class="club-pill">${isEn() ? "Active Tactic" : "Активная тактика"}: <strong>${t.name}</strong> (${t.formation_ip} → ${t.formation_oop})</span>
  `;
}

async function loadSelectedSave() {
  const path = $("saveSelect").value;
  if (!path) return;
  const btn = $("btnLoadSave");
  btn.disabled = true;
  btn.innerHTML = `<span class="loader"></span> ${isEn() ? "Loading..." : "Чтение..."}`;
  setBanner(isEn() ? "Reading FM27 save database (~5–7s)..." : "Читаю базу сейва FM27 (~5–7 сек)...");
  try {
    const summary = await api("/api/load-save", {
      method: "POST",
      body: JSON.stringify({ path }),
    });
    applySaveState(summary);
    setBanner("", false);
  } catch (e) {
    setBanner(`${isEn() ? "Error loading save" : "Ошибка загрузки сейва"}: ${e.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = T("btnLoadSave");
  }
}

function renderClubInfoBar(summary) {
  const mc = summary.managed_club;
  const info = summary.save_info;
  const lp = summary.league_profile;
  const bar = $("clubInfoBar");
  if (!bar) return;

  if (mc) {
    bar.innerHTML = isEn()
      ? `
        <span class="club-pill">Club: <strong>${mc.club_name}</strong> ${mc.reputation ? `(Rep ${mc.reputation})` : ""}</span>
        ${lp ? `<span class="club-pill" title="${lp.short_rules}">League: <strong>${lp.name}</strong></span>` : ""}
        <span class="club-pill">Date: <strong>${info.game_date || "-"}</strong></span>
        <span class="club-pill">Budget: <strong>${fmtMoney(mc.transfer_budget_remaining)}</strong></span>
        <span class="club-pill">Free Wage: <strong>${mc.free_wage_weekly !== null ? fmtWage(mc.free_wage_weekly) + "/wk" : "-"}</strong></span>
      `
      : `
        <span class="club-pill">Клуб: <strong>${mc.club_name}</strong> ${mc.reputation ? `(Реп. ${mc.reputation})` : ""}</span>
        ${lp ? `<span class="club-pill" title="${lp.short_rules}">Лига: <strong>${lp.name}</strong></span>` : ""}
        <span class="club-pill">Дата: <strong>${info.game_date || "-"}</strong></span>
        <span class="club-pill">Бюджет: <strong>${fmtMoney(mc.transfer_budget_remaining)}</strong></span>
        <span class="club-pill">З/П своб.: <strong>${mc.free_wage_weekly !== null ? fmtWage(mc.free_wage_weekly) + "/нед" : "-"}</strong></span>
      `;
  } else {
    bar.innerHTML = `<span class="club-pill">${isEn() ? `Save loaded (${summary.player_count} players)` : `Сейв загружен (${summary.player_count} игроков)`}</span>`;
  }
}

function applySaveState(summary) {
  state.saveState = summary;
  renderClubInfoBar(summary);

  state.lastScoutResponse = null;
  state.lastPriorityRecs = null;
  state.jobMarket = null;
  rebuildTacticsCatalog(true);
  runAnalyzeTactic();
  loadShortlist();
  const curTab = document.querySelector(".tab-btn.active")?.dataset?.tab;
  if (curTab === "jobs") loadJobMarket(false);
}

async function runAnalyzeTactic(keepOverrides = false) {
  if (!state.saveState || !state.currentTactic) return;
  if (!keepOverrides) {
    state.squadOverrides = {};
    state.swapPopoverSlot = null;
  }
  try {
    const res = await api("/api/analyze-tactic", {
      method: "POST",
      body: JSON.stringify({
        tactic: state.currentTactic,
        use_hidden: state.useHidden,
        include_youth: state.includeYouth,
        weight_model: state.weightModel,
        lang: isEn() ? "en" : "ru",
      }),
    });
    state.analysis = res;
    renderTab1Pitch();
    renderSelectedSlot();
    renderTacticStyle();
    renderTeamKeySkills();
    renderSquadTab();
    renderScoutSlotStrip();

    if (!state.lastScoutResponse && res.upgrade_priorities.length) {
      state.scoutSlot = res.upgrade_priorities[0].slot_number;
      renderScoutSlotStrip();
    }
    const activeTab = document.querySelector(".tab-btn.active")?.dataset?.tab;
    if (!keepOverrides && activeTab === "scout") {
      if (state.scoutSubtab === "recs") runPriorityRecs();
      else runScout();
    }
  } catch (e) {
    setBanner(`${isEn() ? "Analysis error" : "Ошибка анализа"}: ${e.message}`);
  }
}

// Client-side band-aware pitch layout so 3/4/5-man lines never overlap on any tactic
function computePitchLayout(items, phase) {
  const isOOP = phase === "oop";
  const coords = {};
  const outfield = [];
  for (const item of items) {
    const s = item.slot;
    const x = Number(isOOP ? s.oop_x : s.ip_x);
    const y = Number(isOOP ? s.oop_y : s.ip_y);
    const pos = isOOP ? s.oop_pos : s.ip_pos;
    coords[s.number] = { x, y, bandCount: 1 };
    if (pos !== "GK") {
      outfield.push({ num: s.number, x, y });
    }
  }
  outfield.sort((a, b) => a.y - b.y || a.x - b.x || a.num - b.num);
  const bands = [];
  for (const o of outfield) {
    if (bands.length && Math.abs(o.y - bands[bands.length - 1][0].y) <= 7.5) {
      bands[bands.length - 1].push(o);
    } else {
      bands.push([o]);
    }
  }
  for (const b of bands) {
    b.sort((a, c) => a.x - c.x || a.num - c.num);
    const n = b.length;
    const avgY = b.reduce((acc, m) => acc + m.y, 0) / n;
    for (const m of b) coords[m.num].bandCount = n;
    if (n === 2) {
      const [m0, m1] = b;
      if (m0.x <= 20 && m1.x >= 80) {
        coords[m0.num].x = 14;
        coords[m1.num].x = 86;
      } else if (Math.abs(m1.x - m0.x) < 30) {
        const mid = (m0.x + m1.x) / 2;
        if (Math.abs(mid - 50) <= 12) {
          coords[m0.num].x = 32;
          coords[m1.num].x = 68;
        } else {
          coords[m0.num].x = Math.max(14, mid - 16);
          coords[m1.num].x = Math.min(86, mid + 16);
        }
      }
    } else if (n === 3) {
      const xs = [17.5, 50, 82.5];
      b.forEach((m, i) => {
        coords[m.num].x = xs[i];
        coords[m.num].y = Number(avgY.toFixed(1));
      });
    } else if (n === 4) {
      const xs = [12.5, 37.5, 62.5, 87.5];
      const ys = [avgY - 3.8, avgY + 2.5, avgY + 2.5, avgY - 3.8];
      b.forEach((m, i) => {
        coords[m.num].x = xs[i];
        coords[m.num].y = Number(Math.max(10, Math.min(84, ys[i])).toFixed(1));
      });
    } else if (n === 5) {
      const xs = [12, 22, 50, 78, 88];
      const ys = [avgY - 6.2, avgY + 3.0, avgY + 3.0, avgY + 3.0, avgY - 6.2];
      b.forEach((m, i) => {
        coords[m.num].x = xs[i];
        coords[m.num].y = Number(Math.max(10, Math.min(84, ys[i])).toFixed(1));
      });
    } else if (n > 5) {
      const step = 76 / (n - 1);
      b.forEach((m, i) => {
        coords[m.num].x = Number((12 + i * step).toFixed(1));
        coords[m.num].y = Number((avgY + (i % 2 === 0 ? -3.2 : 3.2)).toFixed(1));
      });
    }
  }
  return coords;
}

// Generic 2D Pitch Renderer supporting IP, OOP, and Combined (IP <-> OOP) + live custom swap overrides
function renderPitchGeneric({
  nodesId,
  arrowsId,
  markerId,
  phase,
  mode,
  selectedSlot,
  showBackup,
  allowSwap = false,
  effectiveItems = null,
  onNodeClick,
}) {
  const wrap = $(nodesId);
  const arrowsG = $(arrowsId);
  if (!wrap || !arrowsG) return;
  wrap.innerHTML = "";
  arrowsG.innerHTML = "";
  if (!state.analysis) return;

  const baseList =
    mode === "retrain" ? state.analysis.best_xi_retrain : state.analysis.best_xi;
  const list = effectiveItems || baseList;
  const weakSet = new Set(state.analysis.upgrade_priorities.slice(0, 3).map((u) => u.slot_number));
  const strictBySlot = Object.fromEntries(
    state.analysis.best_xi.map((x) => [x.slot.number, x.best_player])
  );
  const isOOP = phase === "oop";
  const isCombined = phase === "combined";
  const ipLayout = computePitchLayout(list, "ip");
  const oopLayout = computePitchLayout(list, "oop");

  for (const item of list) {
    const s = item.slot;
    const p = effectiveItems
      ? item.active_player
      : mode === "current"
        ? (item.current_starter || item.best_player)
        : item.best_player;
    const bk = effectiveItems ? item.effective_backup : item.backup_player;
    const isSwapped = Boolean(effectiveItems && item.is_swapped);
    const hasSwapCandidates = Boolean(allowSwap && item.candidates && item.candidates.length > 1);

    const ipC = ipLayout[s.number] || { x: s.ip_x, y: s.ip_y, bandCount: 1 };
    const oopC = oopLayout[s.number] || { x: s.oop_x, y: s.oop_y, bandCount: 1 };
    const curC = isOOP ? oopC : ipC;
    const x = curC.x;
    const y = curC.y;

    // Combined IP <-> OOP arrow & ghost destination
    if (isCombined) {
      const dx = oopC.x - ipC.x;
      const dy = oopC.y - ipC.y;
      const moved = Math.hypot(dx, dy) > 4.0 || s.oop_pos !== s.ip_pos;
      if (moved) {
        const x1 = (ipC.x / 100) * 300;
        const y1 = (ipC.y / 100) * 400;
        const x2 = (oopC.x / 100) * 300;
        const y2 = (oopC.y / 100) * 400;
        const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
        line.setAttribute("x1", x1.toFixed(1));
        line.setAttribute("y1", y1.toFixed(1));
        line.setAttribute("x2", x2.toFixed(1));
        line.setAttribute("y2", y2.toFixed(1));
        line.setAttribute("stroke", "rgba(251, 191, 36, 0.78)");
        line.setAttribute("stroke-width", "1.8");
        line.setAttribute("stroke-dasharray", "4,3");
        line.setAttribute("marker-end", `url(#${markerId})`);
        arrowsG.appendChild(line);

        const ghost = document.createElement("div");
        ghost.className = "oop-ghost";
        ghost.style.left = `${oopC.x}%`;
        ghost.style.top = `${oopC.y}%`;
        ghost.textContent = fmtPosRu(s.oop_pos);
        wrap.appendChild(ghost);
      }
    }

    const isRetrained = p && p.familiarity === "Retrain";
    const isOutOfPos = p && p.familiarity === "Out of Pos";
    const isWeak = weakSet.has(s.number);
    const strictP = strictBySlot[s.number];
    const differsFromStrict =
      mode === "retrain" && p && strictP && p.uid !== strictP.uid;

    const node = document.createElement("div");
    const isCompact = curC.bandCount >= 4;
    node.className = `pitch-node ${isCompact ? "compact" : ""} ${selectedSlot === s.number ? "selected" : ""} ${isSwapped ? "swapped" : ""} ${allowSwap ? "has-swap" : ""}`;
    node.style.left = `${x}%`;
    node.style.top = `${y}%`;

    if (isSwapped) {
      node.style.borderColor = "#d2549a";
      node.style.boxShadow = "0 0 0 2px rgba(210, 84, 154, 0.35)";
    } else if (isRetrained) {
      node.style.borderColor = "#a855f7";
      node.style.boxShadow = "0 0 0 2px rgba(168, 85, 247, 0.35)";
    } else if (isOutOfPos || (isWeak && showBackup)) {
      node.style.borderColor = "rgba(233, 84, 32, 0.85)";
    } else if (differsFromStrict) {
      node.style.borderColor = "rgba(32, 145, 246, 0.85)";
    }

    const ipRu = fmtPosRu(s.ip_pos);
    const oopRu = fmtPosRu(s.oop_pos);
    const posTag = isCombined
      ? s.oop_pos !== s.ip_pos
        ? `${ipRu}→${oopRu}`
        : ipRu
      : isOOP
        ? oopRu
        : ipRu;

    const shortName = p ? p.name.split(" ").slice(-1)[0] : "-";
    const r = p ? p.rating : 0;

    const retrainToRu = fmtPosRu(p?.retrain_to || s.ip_pos);
    const retrainHtml = isRetrained
      ? `<div class="retrain-badge">🎓 ${isEn() ? "train" : "доуч."} ${retrainToRu}</div>`
      : isOutOfPos
        ? `<div class="retrain-badge" style="background:var(--red-soft);color:#fca5a5;">! ${isEn() ? "Out of Pos" : "Не на поз."}</div>`
        : "";

    const swapBtnHtml = hasSwapCandidates
      ? `<button type="button" class="pitch-swap-btn" onclick="openPitchSwapPopover(event, ${s.number})" title="${isEn() ? "Swap player at" : "Заменить игрока на позиции"} ${fmtSlotLabelRu(s.slot_label)}">
           <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg>
         </button>`
      : "";

    const deltaGdSwap = isSwapped && item.base_player && p
      ? Number((p.gd - item.base_player.gd).toFixed(2))
      : 0;
    const swapDeltaHtml = isSwapped && deltaGdSwap !== 0
      ? `<div class="pitch-swap-delta ${deltaGdSwap > 0 ? "pos" : "neg"}">${deltaGdSwap > 0 ? "+" : ""}${deltaGdSwap} GD</div>`
      : "";

    const tipParts = [
      `${fmtRoleCleanRu(s.role_profile)} (${fmtSlotLabelRu(s.slot_label)})`,
      p ? `${p.name} (${p.age} ${T("ageUnit")}) - ${isEn() ? "Rat" : "Рейт"} ${p.rating}, ${p.gd >= 0 ? "+" : ""}${p.gd} GD [${fmtFamRu(p.familiarity)}]` : (isEn() ? "Empty" : "Пусто"),
      isSwapped && item.base_player ? `${isEn() ? "Manual swap for" : "Ручная замена вместо"} ${item.base_player.name} (${item.base_player.rating})` : null,
      isRetrained ? `${isEn() ? "Needs retraining" : "Требует обучения"}: ${fmtPosRu(p.retrain_from)} → ${retrainToRu}` : null,
      bk ? `${isEn() ? "Backup" : "Запас"}: ${bk.name} (${bk.rating})` : null,
      s.oop_pos !== s.ip_pos ? `${isEn() ? "Phases" : "Фазы"}: ${ipRu} (IP) → ${oopRu} (OOP)` : null,
    ].filter(Boolean);
    node.title = tipParts.join("\n");

    node.innerHTML = `
      ${swapBtnHtml}
      <div class="role-tag">${fmtRoleShortRu(s.role_profile)} · ${posTag}</div>
      <div class="p-name">${shortName}</div>
      <div class="p-score ${ratingClass(r)}">${r.toFixed(1)} (${p ? (p.gd >= 0 ? "+" : "") + p.gd : "-"})</div>
      ${swapDeltaHtml}
      ${retrainHtml}
      ${showBackup && bk ? `<div class="muted" style="font-size:9.5px; margin-top:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">↺ ${bk.name.split(" ").slice(-1)[0]} (${bk.rating})</div>` : ""}
    `;
    node.onclick = () => onNodeClick(s.number);
    wrap.appendChild(node);
  }
}

function renderTab1Pitch() {
  renderPitchGeneric({
    nodesId: "pitchNodes",
    arrowsId: "pitchArrows",
    markerId: "arrowHead1",
    phase: state.phase,
    mode: "current",
    selectedSlot: state.selectedSlot,
    showBackup: false,
    onNodeClick: (slotNum) => {
      state.selectedSlot = slotNum;
      renderTab1Pitch();
      renderSelectedSlot();
    },
  });

  // Show actual save starting XI average rating & total GD right in Tab 1 header
  const sumEl = $("tab1LineupSummary");
  if (sumEl && state.analysis) {
    const items = state.analysis.best_xi || [];
    const starters = items.map((x) => x.current_starter || x.best_player).filter(Boolean);
    const hasSaveSel = items.some((x) => Boolean(x.current_starter));
    if (starters.length) {
      const avgR = (starters.reduce((a, p) => a + p.rating, 0) / starters.length).toFixed(1);
      const totGd = starters.reduce((a, p) => a + p.gd, 0).toFixed(2);
      const sign = Number(totGd) >= 0 ? "+" : "";
      sumEl.innerHTML = `${hasSaveSel ? (isEn() ? "Save XI" : "Старт сейва") : (isEn() ? "Lineup" : "Состав")}: <strong>${avgR}</strong> (${sign}${totGd} GD)`;
    }
  }
}

// Compute effective Tab 2 Starting XI taking manual swaps into account
function getEffectiveSquadData() {
  if (!state.analysis) return null;
  const mode = state.squadPitchMode;
  const baseList = mode === "retrain" ? state.analysis.best_xi_retrain : state.analysis.best_xi;

  const basePlayers = {};
  const activePlayers = {};
  for (const item of baseList) {
    const sn = item.slot.number;
    const baseP = mode === "current" ? (item.current_starter || item.best_player) : item.best_player;
    basePlayers[sn] = baseP;
    const ovUid = state.squadOverrides[sn];
    let actP = baseP;
    if (ovUid !== undefined) {
      const found =
        (item.candidates || []).find((c) => c.uid === ovUid) ||
        (item.current_starter && item.current_starter.uid === ovUid ? item.current_starter : null) ||
        (item.best_player && item.best_player.uid === ovUid ? item.best_player : null) ||
        (item.backup_player && item.backup_player.uid === ovUid ? item.backup_player : null);
      if (found) actP = found;
    }
    activePlayers[sn] = actP;
  }

  const activeUidSet = new Set(
    Object.values(activePlayers).filter(Boolean).map((p) => p.uid)
  );

  const items = baseList.map((item) => {
    const sn = item.slot.number;
    const baseP = basePlayers[sn];
    const actP = activePlayers[sn];
    const isSwapped = Boolean(actP && baseP && actP.uid !== baseP.uid);
    const effBackup =
      (item.candidates || []).find((c) => !activeUidSet.has(c.uid)) || item.backup_player;
    return {
      ...item,
      base_player: baseP,
      active_player: actP,
      effective_backup: effBackup,
      is_swapped: isSwapped,
    };
  });

  const validBase = Object.values(basePlayers).filter(Boolean);
  const validAct = Object.values(activePlayers).filter(Boolean);
  const baseAvgRating = validBase.length
    ? Number((validBase.reduce((a, p) => a + p.rating, 0) / validBase.length).toFixed(1))
    : 0;
  const baseTotalGd = Number(validBase.reduce((a, p) => a + p.gd, 0).toFixed(2));
  const effAvgRating = validAct.length
    ? Number((validAct.reduce((a, p) => a + p.rating, 0) / validAct.length).toFixed(1))
    : 0;
  const effTotalGd = Number(validAct.reduce((a, p) => a + p.gd, 0).toFixed(2));
  const overrideCount = items.filter((x) => x.is_swapped).length;

  return {
    items,
    baseAvgRating,
    baseTotalGd,
    effAvgRating,
    effTotalGd,
    deltaRating: Number((effAvgRating - baseAvgRating).toFixed(1)),
    deltaGd: Number((effTotalGd - baseTotalGd).toFixed(2)),
    overrideCount,
    hasOverrides: overrideCount > 0,
  };
}

window.closePitchSwapPopover = function () {
  state.swapPopoverSlot = null;
  const pop = $("pitchSwapPopover");
  if (pop) pop.classList.add("hidden");
};

window.resetSquadSwaps = function () {
  state.squadOverrides = {};
  closePitchSwapPopover();
  renderSquadTab();
};

window.applyPitchSwap = function (slotNum, newUid) {
  const eff = getEffectiveSquadData();
  if (!eff) return;
  const targetItem = eff.items.find((x) => x.slot.number === slotNum);
  if (!targetItem) return;

  const oldUid = targetItem.active_player?.uid;
  if (oldUid === newUid) {
    closePitchSwapPopover();
    return;
  }

  // Check if newUid is already starting in another slot on the pitch
  const otherItem = eff.items.find(
    (x) => x.slot.number !== slotNum && x.active_player?.uid === newUid
  );

  // Materialize current active lineup as overrides before updating
  const nextOv = { ...state.squadOverrides };
  nextOv[slotNum] = newUid;

  if (otherItem) {
    const otherSn = otherItem.slot.number;
    // Try direct 2-way swap if oldUid can play otherSn
    const canDirectSwap =
      oldUid !== undefined &&
      (otherItem.candidates || []).some((c) => c.uid === oldUid);
    if (canDirectSwap) {
      nextOv[otherSn] = oldUid;
    } else {
      // Otherwise pick best available bench candidate for the vacated slot (not already on pitch)
      const usedAfter = new Set(
        eff.items
          .filter((x) => x.slot.number !== otherSn)
          .map((x) => (x.slot.number === slotNum ? newUid : x.active_player?.uid))
          .filter(Boolean)
      );
      const replacement = (otherItem.candidates || []).find((c) => !usedAfter.has(c.uid));
      if (replacement) {
        nextOv[otherSn] = replacement.uid;
      }
    }
  }

  // Prune any override that matches the slot's default base player
  for (const item of eff.items) {
    const sn = item.slot.number;
    if (nextOv[sn] !== undefined && item.base_player && nextOv[sn] === item.base_player.uid) {
      delete nextOv[sn];
    }
  }

  state.squadOverrides = nextOv;
  closePitchSwapPopover();
  renderSquadTab();
};

window.openPitchSwapPopover = function (evt, slotNum) {
  if (evt) evt.stopPropagation();
  const pop = $("pitchSwapPopover");
  const eff = getEffectiveSquadData();
  if (!pop || !eff) return;

  if (state.swapPopoverSlot === slotNum && !pop.classList.contains("hidden")) {
    closePitchSwapPopover();
    return;
  }
  state.swapPopoverSlot = slotNum;

  const item = eff.items.find((x) => x.slot.number === slotNum);
  if (!item) return;
  const s = item.slot;
  const curP = item.active_player;
  const cands = item.candidates || [];

  // Map uid -> slot label for players currently on the pitch in other slots
  const onPitchSlotByUid = {};
  for (const it of eff.items) {
    if (it.active_player && it.slot.number !== slotNum) {
      onPitchSlotByUid[it.active_player.uid] = fmtSlotLabelRu(it.slot.slot_label);
    }
  }

  const rowsHtml = cands
    .map((c) => {
      const isHere = curP && c.uid === curP.uid;
      const otherSlotLbl = onPitchSlotByUid[c.uid];
      const dGd = curP ? Number((c.gd - curP.gd).toFixed(2)) : 0;
      const dCls = dGd > 0.01 ? "delta-pos" : dGd < -0.01 ? "delta-neg" : "muted";
      const dTxt = isHere
        ? `<span class="tag tag-info">${T("jobHereWord")}</span>`
        : `<span class="${dCls}" style="font-size:11px; font-weight:700;">${dGd > 0 ? "+" : ""}${dGd.toFixed(2)} GD</span>`;
      const locBadge = otherSlotLbl
        ? `<span class="tag tag-deal" style="font-size:10px;">${T("jobOnPitchWord")}: ${otherSlotLbl}</span>`
        : !isHere
          ? `<span class="muted" style="font-size:10.5px;">${T("jobBenchWord")}</span>`
          : "";
      const youthTag = c.team_slot ? ` <span class="muted" style="font-size:10px;">(U/Res)</span>` : "";
      return `
        <button type="button" class="swap-cand-row ${isHere ? "current" : ""}" onclick="applyPitchSwap(${slotNum}, ${c.uid})">
          <div class="swap-cand-main">
            <div>
              <strong>${c.name}</strong>${youthTag}
              <span class="muted" style="font-size:11px;">(${c.age ?? "-"} ${T("ageUnit")})</span>
            </div>
            <div style="display:flex; gap:5px; align-items:center; margin-top:2px;">
              <span class="fam-${c.familiarity}" style="font-size:11px;">${fmtFamRu(c.familiarity)}</span>
              ${locBadge}
            </div>
          </div>
          <div class="swap-cand-scores">
            <span class="p-score ${ratingClass(c.rating)}">${c.rating.toFixed(1)}</span>
            <span class="muted" style="font-size:11px;">(${c.gd >= 0 ? "+" : ""}${c.gd})</span>
            ${dTxt}
          </div>
        </button>`;
    })
    .join("");

  pop.innerHTML = `
    <div class="swap-pop-head">
      <div>
        <div style="font-size:12.5px; font-weight:700; color:#fff;">${T("swapHead")}: ${fmtRoleShortRu(s.role_profile)} · ${fmtSlotLabelRu(s.slot_label)}</div>
        <div class="muted" style="font-size:11px;">${T("swapSub")} (${cands.length})</div>
      </div>
      <button type="button" class="btn btn-sm" onclick="closePitchSwapPopover()" style="padding:2px 7px;">✕</button>
    </div>
    <div class="swap-pop-list">${rowsHtml || `<div class="muted" style="padding:10px;">${T("swapNoCands")}</div>`}</div>
  `;
  pop.classList.remove("hidden");
};

function openSquadPitchPlayerCard(slotNum) {
  const eff = getEffectiveSquadData();
  if (!eff) return;
  const item = eff.items.find((x) => x.slot.number === slotNum);
  if (!item) return;
  const s = item.slot;
  const p = item.active_player;
  if (!p) {
    jumpToScout(slotNum);
    return;
  }
  const peerUids = [item.effective_backup?.uid, item.best_player?.uid, item.current_starter?.uid].filter(
    (u) => u && u !== p.uid
  );
  openPlayerModal(p.uid, s.role_profile, s.ip_pos, s.oop_pos, p.gd, peerUids, "profile", slotNum);
}

function renderSquadPitch() {
  const eff = getEffectiveSquadData();
  renderPitchGeneric({
    nodesId: "squadPitchNodes",
    arrowsId: "squadPitchArrows",
    markerId: "arrowHead2",
    phase: state.squadPhase,
    mode: state.squadPitchMode,
    selectedSlot: null,
    showBackup: true,
    allowSwap: true,
    effectiveItems: eff ? eff.items : null,
    onNodeClick: (slotNum) => openSquadPitchPlayerCard(slotNum),
  });

  // Update reset button & live weight comparison bar above the pitch
  const resetBtn = $("btnResetSquadSwaps");
  if (resetBtn) resetBtn.classList.toggle("hidden", !eff || !eff.hasOverrides);

  const bar = $("squadLineupBar");
  if (bar && eff) {
    const modeLabel =
      state.squadPitchMode === "retrain"
        ? (isEn() ? "Best XI (Retrain)" : "Best XI (переуч.)")
        : state.squadPitchMode === "current"
          ? (isEn() ? "Save XI" : "Старт сейва")
          : "Best XI";
    const signGd = eff.effTotalGd >= 0 ? "+" : "";
    let deltaHtml = "";
    if (eff.hasOverrides) {
      const rCls = eff.deltaRating > 0 ? "delta-pos" : eff.deltaRating < 0 ? "delta-neg" : "muted";
      const gCls = eff.deltaGd > 0 ? "delta-pos" : eff.deltaGd < 0 ? "delta-neg" : "muted";
      deltaHtml = `
        <span class="tag tag-deal">${isEn() ? "Swaps" : "Замен"}: ${eff.overrideCount}</span>
        <span class="${rCls}" style="font-size:11.5px; font-weight:700;">${eff.deltaRating >= 0 ? "+" : ""}${eff.deltaRating.toFixed(1)} ${isEn() ? "rat" : "рейт"}</span>
        <span class="${gCls}" style="font-size:11.5px; font-weight:700;">${eff.deltaGd >= 0 ? "+" : ""}${eff.deltaGd.toFixed(2)} GD</span>
      `;
    }
    bar.innerHTML = `
      <span class="muted" style="font-size:11.5px;">${modeLabel}:</span>
      <strong>${eff.effAvgRating.toFixed(1)}</strong>
      <span class="muted" style="font-size:11.5px;">(${signGd}${eff.effTotalGd.toFixed(2)} GD)</span>
      ${deltaHtml}
    `;
  }

  // Retrain suggestions callout under Squad Pitch
  const box = $("retrainNotesBox");
  if (!state.analysis) return;
  const sugs = state.analysis.retrain_suggestions || [];
  if (sugs.length) {
    box.innerHTML = `
      <div class="notice" style="margin:0; font-size:12px;">
        <strong>🎓 ${isEn() ? "Adjacent Retraining Options (realistic):" : "Варианты смежного переучивания (не радикальные):"}</strong><br/>
        ${sugs
          .map(
            (x) =>
              `• <strong>${x.player_name}</strong>: ${fmtPosRu(x.from_pos)} → ${fmtPosRu(x.to_pos)} (${fmtRoleShortRu(x.role_profile)}, ${isEn() ? "rat" : "рейт"} ${x.retrain_rating}, <span class="delta-pos">${x.gain_vs_strict_gd >= 0 ? "+" : ""}${x.gain_vs_strict_gd} GD</span> ${isEn() ? "vs current" : "к текущему варианту"})`
          )
          .join("<br/>")}
      </div>`;
  } else {
    box.innerHTML = `<div class="muted" style="font-size:11.5px;">${isEn() ? "Click a player to open their card, or click ⇄ in the corner to swap in another squad player and see weights update live." : "Клик по игроку открывает карточку, а кнопка ⇄ в углу карточки игрока позволяет заменить его на другого из состава и сразу увидеть изменение весов."}</div>`;
  }
}

function renderSelectedSlot() {
  if (!state.analysis) return;
  const bd =
    state.analysis.key_skills.slot_breakdowns.find((x) => x.slot_number === state.selectedSlot) ||
    state.analysis.key_skills.slot_breakdowns[0];
  const xi = state.analysis.best_xi.find((x) => x.slot.number === bd.slot_number);
  const xiR = state.analysis.best_xi_retrain.find((x) => x.slot.number === bd.slot_number);

  $("slotDetailTitle").textContent = `${fmtSlotLabelRu(bd.slot_label)} - ${fmtRoleCleanRu(bd.role_profile, bd.role_name_ru)}`;
  $("btnSlotScoutJump").onclick = () => jumpToScout(bd.slot_number);

  const best = xi?.best_player;
  const bestR = xiR?.best_player;
  const cur = xi?.current_starter;

  const topHtml = bd.top_attributes
    .map(
      (a) => `
      <div class="attr-bar-row">
        <div><strong>${fmtAttrLbl(a.attr) || a.label}</strong></div>
        <div class="bar-track"><div class="bar-fill ${a.curve_type === "explosive" ? "explosive" : ""}" style="width:${Math.min(100, (a.weight / 0.65) * 100)}%"></div></div>
        <div><strong>+${a.weight.toFixed(2)}</strong></div>
        <div class="curve-col"><span class="curve-badge curve-${a.curve_type}">${a.curve_note.split("(")[0].trim()}</span></div>
      </div>`
    )
    .join("");

  const minEntries = Object.entries(bd.min_thresholds || {}).map(
    ([a, v]) => `<span class="tag tag-info">${fmtAttrLbl(a)} ≥ ${v}</span>`
  );
  const maxEntries = Object.entries(bd.max_thresholds || {}).map(
    ([a, v]) => `<span class="tag tag-warn">${fmtAttrLbl(a)} ≤ ${v}</span>`
  );
  const thrHtml =
    minEntries.length || maxEntries.length
      ? `<div style="margin-top:8px; font-size:12px;" class="muted">${isEn() ? "Mandatory role criteria:" : "Обязательные критерии роли:"} ${[...minEntries, ...maxEntries].join(" ")}</div>`
      : "";

  const showRetrainPill =
    bestR && best && bestR.uid !== best.uid && bestR.familiarity === "Retrain";

  $("slotDetailBody").innerHTML = `
    ${!isEn() && bd.description ? `<div class="muted" style="margin-bottom:10px; font-size:12.5px;">${bd.description}</div>` : ""}
    <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:12px;">
      ${cur ? `<div class="club-pill" style="border-color:var(--ui-blue);">${isEn() ? "Save XI:" : "Старт в сейве:"} <strong>${cur.name} (${cur.rating} · ${cur.gd >= 0 ? "+" : ""}${cur.gd} GD)</strong></div>` : ""}
      <div class="club-pill">${isEn() ? "Best XI (strict):" : "Best XI (тек. поз.):"} <strong>${best ? `${best.name} (${best.rating} · ${fmtFamRu(best.familiarity)})` : "-"}</strong></div>
      ${showRetrainPill ? `<div class="club-pill" style="border-color:var(--ui-pink);">🎓 ${isEn() ? "Retrain:" : "Переучить:"} <strong>${bestR.name} (${fmtPosRu(bestR.retrain_from)} → ${fmtPosRu(bestR.retrain_to || xi.slot.ip_pos)}, ${bestR.rating})</strong></div>` : ""}
    </div>
    <div class="attr-bars">${topHtml}</div>
    ${thrHtml}
  `;
}

function renderTacticStyle() {
  const body = $("tacticStyleBody");
  const badge = $("tacticStyleFormBadge");
  if (!body || !state.analysis) return;
  const st = state.analysis.tactic_style;
  if (!st) {
    body.innerHTML = "";
    return;
  }
  if (badge) {
    badge.innerHTML =
      st.formation_ip !== st.formation_oop
        ? `${st.formation_ip} → ${st.formation_oop}`
        : st.formation_ip;
  }
  const m = st.metrics || {};
  const orientColor =
    m.orientation?.level === "high"
      ? "#f97316"
      : m.orientation?.level === "mid-high"
        ? "#22c55e"
        : m.orientation?.level === "mid"
          ? "#38bdf8"
          : "#94a3b8";
  const possColor =
    m.possession?.level === "high"
      ? "#22c55e"
      : m.possession?.level === "mid"
        ? "#38bdf8"
        : "#a855f7";
  const roughColor =
    m.aggression?.level === "high"
      ? "#ef4444"
      : m.aggression?.level === "mid-high"
        ? "#f59e0b"
        : m.aggression?.level === "mid"
          ? "#38bdf8"
          : "#22c55e";

  const metricsHtml = m.orientation
    ? `
      <div class="tactic-metrics-grid">
        <div class="tm-card">
          <div class="tm-head">
            <span class="tm-lbl">${isEn() ? "Mentality" : "Направленность"}</span>
            <span class="tm-val" style="color:${orientColor};">${m.orientation.label}</span>
          </div>
          <div class="tm-bar"><div class="tm-fill" style="width:${m.orientation.score}%; background:${orientColor};"></div></div>
          <div class="tm-note">${m.orientation.note}</div>
        </div>
        <div class="tm-card">
          <div class="tm-head">
            <span class="tm-lbl">${isEn() ? "Est. Possession" : "Прим. владение"}</span>
            <span class="tm-val" style="color:${possColor};">${m.possession.range}</span>
          </div>
          <div class="tm-bar"><div class="tm-fill" style="width:${Math.min(100, Math.round((m.possession.mid / 70) * 100))}%; background:${possColor};"></div></div>
          <div class="tm-note"><strong>${m.possession.label}:</strong> ${m.possession.note}</div>
        </div>
        <div class="tm-card">
          <div class="tm-head">
            <span class="tm-lbl">${isEn() ? "Aggression / Fouls" : "Жёсткость / фолы"}</span>
            <span class="tm-val" style="color:${roughColor};">${m.aggression.label}</span>
          </div>
          <div class="tm-bar"><div class="tm-fill" style="width:${m.aggression.score}%; background:${roughColor};"></div></div>
          <div class="tm-note">${m.aggression.note}</div>
        </div>
      </div>`
    : "";

  body.innerHTML = `
    <div class="tactic-style-title">${st.title}</div>
    <div class="tactic-style-badges">
      ${(st.badges || []).map((b) => `<span class="tag tag-info">${b}</span>`).join("")}
    </div>
    ${metricsHtml}
    <div class="tactic-style-summary">${st.summary}</div>
    <div class="tactic-style-phases">
      <div class="tactic-phase-box">
        <strong>${isEn() ? "In Possession (Build-Up & Attack)" : "С мячом (атака и билд-ап)"}</strong>
        ${st.in_possession}
      </div>
      <div class="tactic-phase-box">
        <strong>${isEn() ? "Out of Possession (Press & Shape)" : "Без мяча (оборона и переходы)"}</strong>
        ${st.out_of_possession}
      </div>
    </div>
    <div style="margin-bottom:4px; font-size:11.5px; font-weight:700; text-transform:uppercase; letter-spacing:0.35px; color:#93c5fd;">
      ${isEn() ? "Unit & Role Interactions" : "Взаимодействие игроков между собой"}
    </div>
    <ul class="tactic-interactions-list">
      ${(st.interactions || []).map((line) => `<li>${line}</li>`).join("")}
    </ul>
    ${(st.risks || []).length
      ? `<div class="tactic-risk-box"><strong>${isEn() ? "Watch Out For:" : "На что обратить внимание:"}</strong> ${st.risks.join(" ")}</div>`
      : ""}
  `;
}

function renderTeamKeySkills() {
  const wrap = $("teamKeySkills");
  if (!state.analysis) return;
  const rows = state.analysis.key_skills.team_ranking.slice(0, 18);
  const maxAbs = Math.max(...rows.map((r) => Math.abs(r.team_avg_gd)), 0.5);

  wrap.innerHTML = rows
    .map((r) => {
      const pct = Math.min(100, (Math.abs(r.team_avg_gd) / maxAbs) * 100);
      const isNeg = r.team_avg_gd < 0;
      const cls = isNeg ? "neg" : r.curve_type === "explosive" ? "explosive" : "";
      const sign = r.team_avg_gd >= 0 ? "+" : "";
      return `
        <div class="attr-bar-row">
          <div>${r.label}</div>
          <div class="bar-track"><div class="bar-fill ${cls}" style="width:${pct}%"></div></div>
          <div style="font-weight:700; color:${isNeg ? "#f87171" : "#e6edf7"}">${sign}${r.team_avg_gd.toFixed(2)}</div>
          <div class="curve-col"><span class="curve-badge curve-${r.curve_type}" title="${r.curve_note}">${r.curve_note}</span></div>
        </div>
      `;
    })
    .join("");
}

function renderSquadTab() {
  if (!state.analysis) return;
  const eff = getEffectiveSquadData();
  renderSquadPitch();
  const ts = state.analysis.team_summary;
  const mc = state.saveState?.managed_club;
  const lc = state.analysis.league_compliance;

  const customKpiHtml = eff && eff.hasOverrides
    ? `<div class="kpi" style="border-color:var(--ui-pink);">
         <div class="kpi-label" style="color:#f08cc4;">${isEn() ? `Your Lineup (swaps: ${eff.overrideCount})` : `Твой вариант (замен: ${eff.overrideCount})`}</div>
         <div class="kpi-val">${eff.effAvgRating.toFixed(1)} <span class="${eff.deltaGd >= 0 ? "delta-pos" : "delta-neg"}" style="font-size:13px;">(${eff.effTotalGd >= 0 ? "+" : ""}${eff.effTotalGd.toFixed(2)} GD · ${eff.deltaGd >= 0 ? "+" : ""}${eff.deltaGd.toFixed(2)})</span></div>
       </div>`
    : `<div class="kpi">
         <div class="kpi-label">${isEn() ? "Best XI (with Retraining 🎓)" : "Best XI (с переучиванием 🎓)"}</div>
         <div class="kpi-val" style="color:#f08cc4;">${ts.avg_retrain_rating} <span class="muted" style="font-size:13px;">(${ts.total_retrain_gd >= 0 ? "+" : ""}${ts.total_retrain_gd} GD)</span></div>
       </div>`;

  $("squadKpis").innerHTML = `
    <div class="kpi">
      <div class="kpi-label">${isEn() ? "Best XI (Current Pos.)" : "Best XI (текущие поз.)"}</div>
      <div class="kpi-val">${ts.avg_rating} <span class="muted" style="font-size:13px;">(${ts.total_best_gd >= 0 ? "+" : ""}${ts.total_best_gd} GD)</span></div>
    </div>
    ${customKpiHtml}
    <div class="kpi">
      <div class="kpi-label">${isEn() ? "Live Save Starting XI" : "Текущий старт в сейве"}</div>
      <div class="kpi-val">${ts.avg_current_rating ? `${ts.avg_current_rating} ` : ""}<span class="muted" style="font-size:13px;">${ts.total_current_gd !== null ? "(" + (ts.total_current_gd >= 0 ? "+" : "") + ts.total_current_gd + " GD)" : "-"}</span></div>
    </div>
    <div class="kpi">
      <div class="kpi-label">${isEn() ? "Budget / Free Wage" : "Бюджет / Своб. З/П"}</div>
      <div class="kpi-val" style="font-size:18px;">${fmtMoney(mc?.transfer_budget_remaining)} <span class="muted">/ ${fmtWage(mc?.free_wage_weekly)}</span></div>
    </div>
  `;

  if (lc) {
    const sc = lc.squad_counts;
    const ofWord = isEn() ? "of" : "из";
    const hgcPart = lc.league.hgc_min
      ? `${isEn() ? "Club HG" : "Воспитанники клуба"}: <strong>${sc.hgc} ${ofWord} ${lc.league.hgc_min}</strong>`
      : `${isEn() ? "Club HG" : "Воспитанники клуба"}: <strong>${sc.hgc}</strong>`;
    const hgnPart = lc.league.hgn_min
      ? `${isEn() ? "Nation HG" : "Воспитанники страны"}: <strong>${sc.hgn} ${ofWord} ${lc.league.hgn_min}</strong>`
      : `${isEn() ? "Nation HG" : "Воспитанники страны"}: <strong>${sc.hgn}</strong>`;
    $("leagueComplianceSquad").innerHTML = `
      <div class="club-pill" style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
        <span><strong>${lc.league.name}:</strong> ${hgcPart} · ${hgnPart} · ${isEn() ? "Non-EU" : "Легионеры не из ЕС"}: <strong>${sc.non_eu}</strong> · ${isEn() ? `U${lc.league.u_exempt_age} Exempt` : `Молодёжь до ${lc.league.u_exempt_age} л.`}: <strong>${sc.u_exempt}</strong></span>
        ${lc.warnings.map((w) => `<span class="tag tag-warn">${w}</span>`).join("")}
      </div>`;
  }

  // Live priority table reflecting active mode & manual swaps!
  const sortedEff = [...(eff ? eff.items : [])].sort(
    (a, b) => (a.active_player?.rating || 0) - (b.active_player?.rating || 0)
  );
  $("priorityTableBody").innerHTML = sortedEff
    .map((it) => {
      const s = it.slot;
      const p = it.active_player;
      const bk = it.effective_backup;
      const rating = p ? p.rating : 0;
      const gd = p ? p.gd : 0;
      const swapTag = it.is_swapped
        ? ` <span class="tag tag-deal" style="font-size:10px;">${T("jobSwapWord")}</span>`
        : "";
      return `
        <tr class="clickable" onclick="openSquadPitchPlayerCard(${s.number})">
          <td><strong>${fmtSlotLabelRu(s.slot_label)}</strong></td>
          <td title="${fmtRoleCleanRu(s.role_profile, it.role_name_ru)}">${fmtRoleShortRu(s.role_profile)}</td>
          <td><strong>${p ? p.name : "-"}</strong>${swapTag}</td>
          <td>${p?.age ?? "-"}</td>
          <td><span class="fam-${p?.familiarity || ""}">${fmtFamRu(p?.familiarity || "-")}</span></td>
          <td>${renderThresholds(p?.thresholds)}</td>
          <td><span class="p-score ${ratingClass(rating)}">${rating.toFixed(1)}</span></td>
          <td>${gd >= 0 ? "+" : ""}${gd}</td>
          <td class="muted">${bk ? `${bk.name} (${bk.rating})` : "-"}</td>
          <td onclick="event.stopPropagation()"><button class="btn btn-sm btn-green" onclick="jumpToScout(${s.number})">${isEn() ? "Scout →" : "Искать →"}</button></td>
        </tr>
      `;
    })
    .join("");

  const healthBox = $("squadHealthSummary");
  if (healthBox && eff) {
    const xi = eff.items;
    const players = xi.map((x) => x.active_player).filter(Boolean);
    const ages = players.map((p) => p.age).filter((a) => typeof a === "number");
    const avgAge = ages.length ? (ages.reduce((a, b) => a + b, 0) / ages.length).toFixed(1) : "-";
    const youngCnt = ages.filter((a) => a <= 23).length;
    const vetCnt = ages.filter((a) => a >= 30).length;
    const critOk = players.filter((p) => p.thresholds?.passed).length;
    const critSevere = players.filter((p) => p.thresholds && !p.thresholds.passed && p.thresholds.severity === "severe").length;
    const needLearn = xi.filter((x) => x.active_player && (x.active_player.familiarity === "Retrain" || x.active_player.familiarity === "Out of Pos"));
    const goodBackups = xi.filter((x) => x.effective_backup && x.effective_backup.rating >= 62).length;
    const retrainGain = (ts.total_retrain_gd - ts.total_best_gd).toFixed(2);

    healthBox.innerHTML = isEn()
      ? `
        <div class="sh-card">
          <div class="sh-lbl">Starting XI Age</div>
          <div class="sh-val">${avgAge} y.o.</div>
          <div class="sh-sub">U23: ${youngCnt} · 30+: ${vetCnt}</div>
        </div>
        <div class="sh-card">
          <div class="sh-lbl">Role Criteria</div>
          <div class="sh-val">${critOk} / ${players.length}</div>
          <div class="sh-sub">${critSevere ? `<span class="thr-severe">Critical gaps: ${critSevere}</span>` : `<span class="thr-ok">No critical gaps</span>`}</div>
        </div>
        <div class="sh-card">
          <div class="sh-lbl">Positional Fit</div>
          <div class="sh-val" style="color:${needLearn.length ? "#facc15" : "#4ade80"};">${xi.length - needLearn.length} / ${xi.length}</div>
          <div class="sh-sub">${needLearn.length ? `Needs training: ${needLearn.map((x) => fmtSlotLabelRu(x.slot.slot_label)).join(", ")}` : "All players Natural / Accomplished"}</div>
        </div>
        <div class="sh-card">
          <div class="sh-lbl">Bench & Retrain Upside</div>
          <div class="sh-val">${goodBackups} / ${xi.length} backups</div>
          <div class="sh-sub">Retraining gain: <strong class="${Number(retrainGain) > 0 ? "delta-pos" : "muted"}">${Number(retrainGain) >= 0 ? "+" : ""}${retrainGain} GD</strong></div>
        </div>`
      : `
        <div class="sh-card">
          <div class="sh-lbl">Возраст основы</div>
          <div class="sh-val">${avgAge} л.</div>
          <div class="sh-sub">До 23 л.: ${youngCnt} · Старше 30: ${vetCnt}</div>
        </div>
        <div class="sh-card">
          <div class="sh-lbl">Критерии ролей</div>
          <div class="sh-val">${critOk} из ${players.length}</div>
          <div class="sh-sub">${critSevere ? `<span class="thr-severe">Критич. провалов: ${critSevere}</span>` : `<span class="thr-ok">Без критичных провалов</span>`}</div>
        </div>
        <div class="sh-card">
          <div class="sh-lbl">Позиционная готовность</div>
          <div class="sh-val" style="color:${needLearn.length ? "#facc15" : "#4ade80"};">${xi.length - needLearn.length} из ${xi.length}</div>
          <div class="sh-sub">${needLearn.length ? `Требуют обучения: ${needLearn.map((x) => fmtSlotLabelRu(x.slot.slot_label)).join(", ")}` : "Все игроки на родных/освоенных"}</div>
        </div>
        <div class="sh-card">
          <div class="sh-lbl">Скамейка и резерв роста</div>
          <div class="sh-val">${goodBackups} / ${xi.length} дублёров</div>
          <div class="sh-sub">Обучение позициям: <strong class="${Number(retrainGain) > 0 ? "delta-pos" : "muted"}">${Number(retrainGain) >= 0 ? "+" : ""}${retrainGain} GD</strong></div>
        </div>`;
  }

  document.querySelectorAll(".col-hidden").forEach((el) => {
    el.classList.toggle("hidden", !state.showHidden);
  });

  const slotLabels = Object.fromEntries(
    state.analysis.tactic.slots.map((s) => [s.number, `${fmtRoleShortRu(s.role_profile)} (${fmtSlotLabelRu(s.slot_label)})`])
  );
  $("squadMatrixBody").innerHTML = state.analysis.squad_matrix
    .map(
      (p) => `
      <tr class="clickable" onclick="openSquadPlayerCard(${p.uid}, ${p.best_slot})">
        <td><strong>${p.name}</strong>${p.team_slot ? ` <span class="muted">(U/Res)</span>` : ""}</td>
        <td class="muted" style="font-size:11.5px;">${p.unique_id ?? "-"}</td>
        <td>${p.age ?? "-"}</td>
        <td class="muted">${fmtPositionsRu(p.natural_positions)}</td>
        <td>${slotLabels[p.best_slot] || p.best_slot}</td>
        <td><span class="p-score ${ratingClass(p.best_rating)}">${p.best_rating.toFixed(1)}</span></td>
        <td>${p.best_gd >= 0 ? "+" : ""}${p.best_gd}</td>
        <td>${attrCell(p.pace)}</td>
        <td>${attrCell(p.acceleration)}</td>
        <td>${attrCell(p.stamina)}</td>
        <td>${attrCell(p.jumping_reach)}</td>
        <td>${attrCell(p.anticipation)}</td>
        <td class="col-hidden ${state.showHidden ? "" : "hidden"}">${state.showHidden ? `${p.ca} / ${p.pa ?? "?"}` : ""}</td>
        <td>${fmtMoney(p.transfer_value)}</td>
        <td>${fmtWage(p.wage)}</td>
        <td class="muted">${p.contract_end || "-"}</td>
      </tr>
    `
    )
    .join("");
}

function renderScoutSlotStrip() {
  const wrap = $("scoutPitchNodes");
  const arrowsG = $("scoutPitchArrows");
  if (!wrap || !arrowsG || !state.analysis) return;
  wrap.innerHTML = "";
  arrowsG.innerHTML = "";

  const weakSet = new Set(state.analysis.upgrade_priorities.slice(0, 3).map((u) => u.slot_number));
  const isOOP = state.scoutPhase === "oop";
  const isCombined = state.scoutPhase === "combined";
  const ipLayout = computePitchLayout(state.analysis.best_xi, "ip");
  const oopLayout = computePitchLayout(state.analysis.best_xi, "oop");

  for (const item of state.analysis.best_xi) {
    const s = item.slot;
    const p = item.best_player;
    const ipC = ipLayout[s.number] || { x: s.ip_x, y: s.ip_y, bandCount: 1 };
    const oopC = oopLayout[s.number] || { x: s.oop_x, y: s.oop_y, bandCount: 1 };
    const curC = isOOP ? oopC : ipC;
    const x = curC.x;
    const y = curC.y;

    if (isCombined) {
      const dx = oopC.x - ipC.x;
      const dy = oopC.y - ipC.y;
      const moved = Math.hypot(dx, dy) > 4.0 || s.oop_pos !== s.ip_pos;
      if (moved) {
        const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
        line.setAttribute("x1", ((ipC.x / 100) * 300).toFixed(1));
        line.setAttribute("y1", ((ipC.y / 100) * 400).toFixed(1));
        line.setAttribute("x2", ((oopC.x / 100) * 300).toFixed(1));
        line.setAttribute("y2", ((oopC.y / 100) * 400).toFixed(1));
        line.setAttribute("stroke", "rgba(251, 191, 36, 0.72)");
        line.setAttribute("stroke-width", "1.6");
        line.setAttribute("stroke-dasharray", "4,3");
        line.setAttribute("marker-end", "url(#arrowHeadScout)");
        arrowsG.appendChild(line);

        const ghost = document.createElement("div");
        ghost.className = "oop-ghost";
        ghost.style.left = `${oopC.x}%`;
        ghost.style.top = `${oopC.y}%`;
        ghost.textContent = fmtPosRu(s.oop_pos);
        wrap.appendChild(ghost);
      }
    }

    const isActive = state.scoutSlot === s.number;
    const isWeak = weakSet.has(s.number);
    const ipRu = fmtPosRu(s.ip_pos);
    const oopRu = fmtPosRu(s.oop_pos);
    const posTag = isCombined
      ? s.oop_pos !== s.ip_pos
        ? `${ipRu}→${oopRu}`
        : ipRu
      : isOOP
        ? oopRu
        : ipRu;

    const node = document.createElement("div");
    node.className = `pitch-node pitch-node-scout ${curC.bandCount >= 4 ? "compact" : ""} ${isActive ? "selected" : ""}`;
    node.style.left = `${x}%`;
    node.style.top = `${y}%`;
    if (isWeak && !isActive) {
      node.style.borderColor = "rgba(239, 68, 68, 0.85)";
    }
    node.title = `${fmtSlotLabelRu(s.slot_label)} - ${fmtRoleCleanRu(s.role_profile)}\n${isEn() ? "Current starter:" : "Сейчас в основе:"} ${p ? `${p.name} (${isEn() ? "rat" : "рейт"} ${p.rating})` : (isEn() ? "none" : "нет")}`;
    node.innerHTML = `
      <div class="scout-pos-line">${posTag}${isWeak ? " 🔥" : ""}</div>
      <div class="scout-role-line">${fmtRolePitchRu(s.role_profile)}</div>
      <div class="scout-rate-line">${p ? `${isEn() ? "Rat" : "Рейт"} ${p.rating.toFixed(1)}` : (isEn() ? "Empty" : "Пусто")}</div>
    `;
    node.onclick = () => selectScoutSlot(s.number);
    wrap.appendChild(node);
  }
}

window.setScoutSubtab = function (mode, autoRun = true) {
  state.scoutSubtab = mode === "recs" ? "recs" : "all";
  document.querySelectorAll("#scoutSubtabs button").forEach((b) => {
    b.classList.toggle("active", b.dataset.smode === state.scoutSubtab);
  });
  if ($("scoutSubAllPane")) $("scoutSubAllPane").classList.toggle("hidden", state.scoutSubtab !== "all");
  if ($("scoutSubRecsPane")) $("scoutSubRecsPane").classList.toggle("hidden", state.scoutSubtab !== "recs");
  if (autoRun && state.analysis) {
    if (state.scoutSubtab === "recs") {
      if (!state.lastPriorityRecs || state.lastPriorityRecs.focus_slot !== state.scoutSlot) {
        runPriorityRecs();
      }
    } else if (state.scoutSubtab === "all") {
      if (!state.lastScoutResponse || state.lastScoutResponse.slot?.number !== state.scoutSlot) {
        runScout();
      }
    }
  }
};

window.selectScoutSlot = function (slotNum) {
  state.scoutSlot = slotNum;
  state.compareSelection.clear();
  updateCompareBtn();
  renderScoutSlotStrip();
  if (state.scoutSubtab === "recs") {
    state.lastScoutResponse = null;
    // Update benchmark & role summary immediately for the clicked slot
    const xi = state.analysis?.best_xi?.find((x) => x.slot.number === slotNum);
    if (xi) renderScoutRoleSummary(xi.slot, xi.slot.role_profile);
    runPriorityRecs();
  } else {
    state.lastPriorityRecs = null;
    runScout();
  }
};

window.jumpToScout = function (slotNum) {
  state.scoutSlot = slotNum;
  state.compareSelection.clear();
  updateCompareBtn();
  switchTab("scout");
  setScoutSubtab("all", false);
  renderScoutSlotStrip();
  if (!$("fMaxPrice").value && state.saveState?.managed_club?.transfer_budget_remaining) {
    $("fMaxPrice").value = (
      state.saveState.managed_club.transfer_budget_remaining / 1_000_000
    ).toFixed(1);
  }
  runScout();
};

function buildScoutPayload() {
  const maxPriceVal = $("fMaxPrice").value ? Math.round(Number($("fMaxPrice").value) * 1_000_000) : null;
  const maxWageVal = $("fMaxWage").value ? Math.round(Number($("fMaxWage").value) * 1_000) : null;
  const contractSel = $("fContract").value;

  return {
    tactic: state.currentTactic,
    slot_number: state.scoutSlot,
    use_hidden: state.useHidden,
    weight_model: state.weightModel,
    query: $("fQuery").value.trim() || null,
    max_price: maxPriceVal,
    max_wage: maxWageVal,
    min_age: $("fMinAge").value ? Number($("fMinAge").value) : null,
    max_age: $("fMaxAge").value ? Number($("fMaxAge").value) : null,
    min_pace: $("fMinPace").value ? Number($("fMinPace").value) : null,
    min_jumping: $("fMinJmp").value ? Number($("fMinJmp").value) : null,
    contract_max_months: contractSel === "6" ? 6 : contractSel === "12" ? 12 : null,
    free_agents_only: contractSel === "free",
    free_transfer_only: $("fFreeTransfer").checked,
    include_retrain: $("fRetrain").checked,
    exclude_on_loan: $("fNoLoan").checked,
    exclude_future_transfer: $("fNoLoan").checked,
    only_upgrades: $("fOnlyUpgrades").checked,
    only_realistic: $("fRealistic").checked,
    only_affordable: $("fAffordable").checked,
    strict_thresholds: $("fStrictThresholds").checked,
    respect_league_rules: $("fRespectLeague").checked,
    only_homegrown: $("fOnlyHG").checked,
    sort_by: $("fSort").value,
    limit: 80,
  };
}

async function runScout() {
  if (!state.saveState || !state.currentTactic) return;
  const btn = $("btnRunScout");
  btn.disabled = true;
  btn.innerHTML = `<span class="loader"></span> ${isEn() ? "Searching..." : "Поиск..."}`;
  state.compareSelection.clear();
  updateCompareBtn();

  try {
    const res = await api("/api/recommend", {
      method: "POST",
      body: JSON.stringify(buildScoutPayload()),
    });
    state.lastScoutResponse = res;
    renderScoutTable(res);
  } catch (e) {
    setBanner(`${isEn() ? "Scouting error" : "Ошибка скаутинга"}: ${e.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = T("btnRunScout");
  }
}

function updateCompareBtn() {
  const btn = $("btnCompareSelected");
  const n = state.compareSelection.size;
  btn.textContent = isEn() ? `Compare Selected (${n})` : `Сравнить выбранных (${n})`;
  btn.classList.toggle("hidden", n < 2);
}

window.toggleCompareSelect = function (ev, uid) {
  ev.stopPropagation();
  if (ev.target.checked) {
    if (state.compareSelection.size >= 4) {
      ev.target.checked = false;
      return;
    }
    state.compareSelection.add(uid);
  } else {
    state.compareSelection.delete(uid);
  }
  updateCompareBtn();
};

async function toggleShortlistPlayer(p, roleProfile, slot) {
  const key = p.shortlist_key;
  if (state.shortlistKeys.has(key)) {
    const out = await api(`/api/shortlist/${encodeURIComponent(key)}`, { method: "DELETE" });
    state.shortlistKeys = new Set(out.keys);
    state.shortlistItems = out.items;
  } else {
    const out = await api("/api/shortlist/add", {
      method: "POST",
      body: JSON.stringify({
        unique_id: p.unique_id,
        uid: p.uid,
        name: p.name,
        club_name: p.club_name,
        target_role: roleProfile,
        target_slot_label: slot.slot_label,
        target_ip_pos: slot.ip_pos,
        target_oop_pos: slot.oop_pos,
        note: "",
      }),
    });
    state.shortlistKeys = new Set(out.keys);
    state.shortlistItems = out.items;
  }
  updateShortlistBadge();
  updateModalShortlistBtn();
  if (state.lastScoutResponse) renderScoutTable(state.lastScoutResponse);
  if (state.lastPriorityRecs) renderPriorityRecs(state.lastPriorityRecs);
  renderShortlistTable();
}

window.toggleShortlist = async function (ev, idx) {
  ev.stopPropagation();
  const res = state.lastScoutResponse;
  if (!res) return;
  const list = state.scoutDisplayedResults.length ? state.scoutDisplayedResults : res.results;
  const target = list[idx];
  if (!target) return;
  await toggleShortlistPlayer(target, res.role_profile, res.slot);
};

function getScoutSortValue(p, key) {
  if (key.startsWith("attr:")) {
    const k = key.slice(5);
    const v = p.key_attrs?.[k];
    return v === null || v === undefined ? null : Number(v);
  }
  switch (key) {
    case "name": return (p.name || "").toLowerCase();
    case "club": return (p.club_name || "").toLowerCase();
    case "age": return p.age ?? null;
    case "score": return p.transfer_score ? p.transfer_score.total : null;
    case "rating": return p.rating ?? null;
    case "delta_gd": return p.delta_gd ?? null;
    case "interest": return p.interest ? p.interest.score : null;
    case "affordability": return p.affordability ? p.affordability.score : null;
    case "thresholds": return p.thresholds ? p.thresholds.passed_count * 100 - (p.thresholds.total_count - p.thresholds.passed_count) * 10 : null;
    case "ca": return p.ca ?? null;
    case "pa": return p.pa ?? null;
    case "price": {
      if (p.club_uid === null) return 0;
      const rc = p.release_clause;
      const tv = p.transfer_value;
      if (rc && (!tv || rc < tv)) return rc;
      return tv ?? null;
    }
    case "wage": return p.wage ?? null;
    case "contract": return p.contract_end || null;
    default: return null;
  }
}

window.sortScoutBy = function (key) {
  if (!state.lastScoutResponse) return;
  const ascDefault = new Set(["age", "price", "wage", "contract", "name", "club", "attr:drt"]);
  if (state.scoutTableSort.key === key) {
    state.scoutTableSort.dir = state.scoutTableSort.dir === "desc" ? "asc" : "desc";
  } else {
    state.scoutTableSort.key = key;
    state.scoutTableSort.dir = ascDefault.has(key) ? "asc" : "desc";
  }
  renderScoutTable(state.lastScoutResponse);
};

window.toggleShortlistFromRecs = async function (ev, gIdx, pIdx) {
  ev.stopPropagation();
  const recs = state.lastPriorityRecs;
  if (!recs) return;
  const g = recs.groups[gIdx];
  await toggleShortlistPlayer(g.recommendations[pIdx], g.slot.role_profile, g.slot);
};

function renderScoutTable(res) {
  $("scoutStats").textContent = isEn()
    ? `Matched: ${res.total_matched.toLocaleString("en-US")} (showing top ${res.results.length})`
    : `Найдено: ${res.total_matched.toLocaleString("ru-RU")} (показано топ ${res.results.length})`;
  if ($("scoutSubAllCnt")) {
    $("scoutSubAllCnt").textContent = String(res.total_matched);
  }

  const bm = res.benchmark_player;
  const posRoleTitle = `${fmtSlotLabelRu(res.slot.slot_label)} - ${fmtRoleCleanRu(res.role_profile)}`;
  $("benchmarkBox").innerHTML = bm
    ? `
      <div>
        <span class="muted">${isEn() ? "Current starter at" : "Текущий игрок на позиции"} · <strong style="color:var(--accent);">${posRoleTitle}</strong>:</span>
        <strong style="margin-left:6px;">${bm.name}</strong> (${bm.age} ${T("ageUnit")}, ${fmtFamRu(bm.familiarity)}) -
        ${isEn() ? "Rating" : "Рейтинг"} <span class="p-score ${ratingClass(bm.rating)}">${bm.rating.toFixed(1)}</span>
        · <strong>${bm.gd >= 0 ? "+" : ""}${bm.gd} GD</strong>
        · ${isEn() ? "Criteria" : "Критерии роли"}: ${renderThresholdsDetailed(bm.thresholds)}
      </div>
      <div>${renderTags(bm.tags)}</div>
    `
    : `<div class="muted">${isEn() ? "Current starter at" : "Текущий игрок на позиции"} · <strong>${posRoleTitle}</strong>: ${isEn() ? "no natural fit in squad" : "в составе нет подходящего игрока"}</div>`;

  renderScoutRoleSummary(res.slot, res.role_profile);
  const roleProf = state.meta?.role_profiles?.[res.role_profile];
  const isGK = roleProf?.category === "GK";
  const attrCols = isEn()
    ? isGK
      ? [
          ["agi", "Agi", false, "Agility"],
          ["ref", "Ref", false, "Reflexes"],
          ["aer", "Aer", false, "Aerial Reach"],
          ["cnt", "Cnt", false, "Concentration"],
          ["han", "Han", false, "Handling"],
          ["1v1", "1v1", false, "One on Ones"],
          ...(state.showHidden ? [["con", "Con", false, "Consistency"]] : []),
        ]
      : [
          ["pac", "Pac", false, "Pace"],
          ["acc", "Acc", false, "Acceleration"],
          ["sta", "Sta", false, "Stamina"],
          ["jmp", "Jmp", false, "Jumping Reach"],
          ["ant", "Ant", false, "Anticipation"],
          ["str", "Str", false, "Strength"],
          ...(state.showHidden
            ? [
                ["prs", "Prs", false, "Pressure"],
                ["drt", "Drt", true, "Dirtiness"],
              ]
            : [["wrk", "Wrk", false, "Work Rate"]]),
        ]
    : isGK
      ? [
          ["agi", "Ловк", false, "Ловкость"],
          ["ref", "Реак", false, "Реакция"],
          ["aer", "Вых", false, "Игра на выходах"],
          ["cnt", "Конц", false, "Концентрация"],
          ["han", "Руки", false, "Игра руками"],
          ["1v1", "1в1", false, "Выходы 1-на-1"],
          ...(state.showHidden ? [["con", "Стаб", false, "Стабильность"]] : []),
        ]
      : [
          ["pac", "Скор", false, "Скорость"],
          ["acc", "Уск", false, "Ускорение"],
          ["sta", "Вын", false, "Выносливость"],
          ["jmp", "Прыж", false, "Высота прыжка"],
          ["ant", "Инт", false, "Интуиция"],
          ["str", "Сила", false, "Сила"],
          ...(state.showHidden
            ? [
                ["prs", "Давл", false, "Устойчивость к давлению"],
                ["drt", "Гряз", true, "Грязная игра"],
              ]
            : [["wrk", "Раб", false, "Работоспособность"]]),
        ];

  const thSort = (key, label, extraCls = "", tip = "") => {
    const isAct = state.scoutTableSort.key === key;
    const arrow = isAct ? `<span class="sort-arrow">${state.scoutTableSort.dir === "asc" ? "▲" : "▼"}</span>` : "";
    const titleAttr = tip ? `${tip} · ${isEn() ? "Click to sort" : "Нажмите для сортировки"}` : (isEn() ? "Click to sort" : "Нажмите для сортировки");
    return `<th class="th-sort ${extraCls} ${isAct ? "active" : ""}" onclick="sortScoutBy('${key}')" title="${titleAttr}">${label}${arrow}</th>`;
  };

  $("scoutTableHead").innerHTML = `
    <tr>
      <th class="col-icon" title="${isEn() ? "Select up to 4 players to compare" : "Выбрать до 4 игроков для сравнения"}">⇄</th>
      <th class="col-icon" title="Shortlist">★</th>
      ${thSort("name", T("thPlayer"))}
      ${thSort("club", T("thClub"))}
      ${thSort("age", T("thAgeShort"))}
      <th>${T("thPos")}</th>
      <th>${T("thLeague")}</th>
      ${thSort("score", "Score", "", isEn() ? "Tactics 46% + Finance 20% + Interest 19% + Upside/Criteria 15%" : "Тактика 46% + Финансы 20% + Интерес 19% + Потенциал/Критерии роли 15%")}
      ${thSort("rating", isEn() ? "Rat" : "Рейт")}
      ${thSort("delta_gd", "+GD")}
      ${thSort("interest", T("thInterest"))}
      ${thSort("affordability", isEn() ? "Budget" : "Доступн.")}
      ${thSort("thresholds", T("thCrit"))}
      ${attrCols.map((c) => thSort(`attr:${c[0]}`, c[1], "col-attr", c[3] || c[1])).join("")}
      ${state.showHidden ? `${thSort("ca", "CA", "col-attr", "Current Ability (1–200)")}${thSort("pa", "PA", "col-attr", "Potential Ability (1–200)")}` : ""}
      ${thSort("price", T("thPrice"))}
      ${thSort("wage", T("thWage"))}
      ${thSort("contract", isEn() ? "Exp." : "Контр.")}
      <th>${isEn() ? "Tags" : "Теги"}</th>
    </tr>
  `;

  // Apply interactive column sort if user clicked a column header
  const rowsList = [...res.results];
  if (state.scoutTableSort.key) {
    const { key, dir } = state.scoutTableSort;
    const mul = dir === "asc" ? 1 : -1;
    rowsList.sort((a, b) => {
      const va = getScoutSortValue(a, key);
      const vb = getScoutSortValue(b, key);
      if (va === null && vb === null) return 0;
      if (va === null) return 1;
      if (vb === null) return -1;
      if (typeof va === "string" || typeof vb === "string") {
        return String(va).localeCompare(String(vb), "ru") * mul;
      }
      return (va - vb) * mul;
    });
  }
  state.scoutDisplayedResults = rowsList;

  $("scoutTableBody").innerHTML = rowsList
    .map((p, idx) => {
      const d = p.delta_gd;
      const dHtml =
        d === null
          ? "-"
          : `<span class="${d >= 0 ? "delta-pos" : "delta-neg"}">${d >= 0 ? "+" : ""}${d.toFixed(2)}</span>`;
      const priceHtml =
        p.release_clause && (!p.transfer_value || p.release_clause < p.transfer_value)
          ? `<span title="Отступные меньше оценки!">${fmtMoney(p.release_clause)}*</span>`
          : fmtMoney(p.transfer_value);
      const ts = p.transfer_score;
      const tsTip = ts
        ? `Тактика ${ts.tactical} · Финансы ${ts.finance} · Интерес ${ts.interest} · Потенциал ${ts.upside}`
        : "";
      const starred = state.shortlistKeys.has(p.shortlist_key);
      const checked = state.compareSelection.has(p.uid);

      return `
        <tr class="clickable" onclick="openCompareSingle(${idx})">
          <td class="col-icon" onclick="event.stopPropagation()"><input type="checkbox" ${checked ? "checked" : ""} onchange="toggleCompareSelect(event, ${p.uid})" /></td>
          <td class="col-icon" onclick="event.stopPropagation()"><button class="star-btn ${starred ? "active" : ""}" onclick="toggleShortlist(event, ${idx})" title="В Shortlist">★</button></td>
          <td class="col-player" title="${p.name} (Unique ID: ${p.unique_id ?? "-"})"><strong>${p.name}</strong></td>
          <td class="col-club muted" title="${p.club_name}">${p.club_name}</td>
          <td>${p.age ?? "-"}</td>
          <td>${fmtPositionsRu(p.natural_positions.slice(0, 2))} <span class="fam-${p.familiarity}" title="${fmtFamRu(p.familiarity)}">(${p.familiarity === "Retrain" ? "🎓" : fmtFamRu(p.familiarity)[0]})</span></td>
          <td>${renderLeagueRule(p.league_rule)}</td>
          <td><span class="tscore-badge ${ratingClass(ts ? ts.total : 0)}" title="${tsTip}">${ts ? ts.total.toFixed(1) : "-"}</span></td>
          <td><span class="p-score ${ratingClass(p.rating)}">${p.rating.toFixed(1)}</span></td>
          <td>${dHtml}</td>
          <td>${renderInterestCompact(p.interest)}</td>
          <td>${renderAffordabilityCompact(p.affordability)}</td>
          <td>${renderThresholds(p.thresholds)}</td>
          ${attrCols.map((c) => `<td class="col-attr">${attrCell(p.key_attrs[c[0]], Boolean(c[2]))}</td>`).join("")}
          ${state.showHidden ? `<td class="col-attr muted">${p.ca ?? "-"}</td><td class="col-attr muted">${p.pa ?? "-"}</td>` : ""}
          <td><strong>${priceHtml}</strong></td>
          <td class="muted">${fmtWage(p.wage)}</td>
          <td class="muted" title="${p.contract_end || "-"}">${fmtContractShort(p.contract_end)}</td>
          <td>${renderTags(p.tags)}</td>
        </tr>
      `;
    })
    .join("");
}

function renderScoutRoleSummary(slot, roleKey) {
  const box = $("scoutRoleSummaryBox");
  if (!box || !state.meta) return;
  const prof = state.meta.role_profiles?.[roleKey];
  if (!prof) {
    box.innerHTML = "";
    return;
  }
  const labels = state.meta.attr_labels || {};
  const topAttrs = Object.entries(prof.weights || {})
    .filter(([k, w]) => w >= 0.08 && (state.showHidden || !HIDDEN_ATTR_SET.has(k)))
    .sort((a, b) => b[1] - a[1])
    .slice(0, 6);
  const minReqs = Object.entries(prof.min_thresholds || {})
    .filter(([k]) => state.showHidden || !HIDDEN_ATTR_SET.has(k))
    .map(([k, v]) => `<span class="tag tag-pro">${fmtAttrLbl(k)} ≥ ${v}</span>`);
  const maxReqs = Object.entries(prof.max_thresholds || {})
    .filter(([k]) => state.showHidden || !HIDDEN_ATTR_SET.has(k))
    .map(([k, v]) => `<span class="tag tag-warn">${fmtAttrLbl(k)} ≤ ${v}</span>`);
  const allReqs = [...minReqs, ...maxReqs];

  box.innerHTML = `
    <div class="scout-role-summary-head">
      <div>
        <strong style="color:var(--accent);">${fmtSlotLabelRu(slot?.slot_label || "")}</strong>
        <span style="margin-left:6px; font-weight:700;">${fmtRoleCleanRu(roleKey, prof.name_ru)}</span>
      </div>
      ${!isEn() && prof.description ? `<span class="muted" style="font-size:11.5px;">${prof.description}</span>` : ""}
    </div>
    ${!isEn() && prof.how_plays ? `<div class="muted" style="font-size:11.5px; line-height:1.4;">${prof.how_plays}</div>` : ""}
    <div class="scout-role-summary-row">
      <span class="muted" style="font-size:11.5px; font-weight:600;">${isEn() ? "Key Attributes:" : "Ключевые статы:"}</span>
      ${topAttrs.map(([k, w]) => `<span class="tag tag-info">${fmtAttrLbl(k)} (+${w.toFixed(2)})</span>`).join("")}
    </div>
    ${allReqs.length
      ? `<div class="scout-role-summary-row">
           <span class="muted" style="font-size:11.5px; font-weight:600;">${isEn() ? "Mandatory Criteria:" : "Обязательные критерии:"}</span>
           ${allReqs.join("")}
         </div>`
      : ""}
  `;
}

// --- TAB 4: DIRECT PRIORITY RECOMMENDATIONS ---
async function runPriorityRecs() {
  if (!state.saveState || !state.currentTactic) return;
  const btn = $("btnRunPriorityRecs");
  btn.disabled = true;
  btn.innerHTML = `<span class="loader"></span> ${isEn() ? "Finding..." : "Подбираю..."}`;

  try {
    const res = await api("/api/priority-recommendations", {
      method: "POST",
      body: JSON.stringify({
        tactic: state.currentTactic,
        use_hidden: state.useHidden,
        weight_model: state.weightModel,
        num_slots: 1,
        per_slot: Number($("recPerSlot")?.value || 7),
        max_age: Number($("recMaxAge").value) || 28,
        respect_league_rules: $("recRespectLeague").checked,
        only_realistic: $("recRealistic").checked,
        include_retrain: $("recRetrain").checked,
        focus_slot: state.scoutSlot,
      }),
    });
    state.lastPriorityRecs = res;
    renderPriorityRecs(res);
  } catch (e) {
    setBanner(`${isEn() ? "Recommendations error" : "Ошибка подбора рекомендаций"}: ${e.message}`);
  } finally {
    btn.disabled = false;
    btn.textContent = T("btnRunRecs");
  }
}

function renderPriorityRecs(res) {
  const focusGrp = (res.groups || []).find((g) => g.is_focused || g.slot?.number === res.focus_slot) || (res.groups || [])[0];
  if (focusGrp) {
    const bm = focusGrp.benchmark_player;
    const posRoleTitle = `${fmtSlotLabelRu(focusGrp.slot.slot_label)} - ${fmtRoleCleanRu(focusGrp.slot.role_profile)}`;
    if ($("recsSectionTitle")) {
      $("recsSectionTitle").textContent = isEn()
        ? `Top Upgrades · ${posRoleTitle}`
        : `Топ усиления · ${posRoleTitle}`;
    }
    if ($("benchmarkBox")) {
      $("benchmarkBox").innerHTML = bm
        ? `
          <div>
            <span class="muted">${isEn() ? "Current starter at" : "Текущий игрок на позиции"} · <strong style="color:var(--accent);">${posRoleTitle}</strong>:</span>
            <strong style="margin-left:6px;">${bm.name}</strong> (${bm.age} ${T("ageUnit")}, ${fmtFamRu(bm.familiarity)}) -
            ${isEn() ? "Rating" : "Рейтинг"} <span class="p-score ${ratingClass(bm.rating)}">${bm.rating.toFixed(1)}</span>
            · <strong>${bm.gd >= 0 ? "+" : ""}${bm.gd} GD</strong>
            · ${isEn() ? "Criteria" : "Критерии роли"}: ${renderThresholdsDetailed(bm.thresholds)}
          </div>
          <div>${renderTags(bm.tags)}</div>
        `
        : `<div class="muted">${isEn() ? "Current starter at" : "Текущий игрок на позиции"} · <strong>${posRoleTitle}</strong>: ${isEn() ? "no natural fit in squad" : "в составе нет подходящего игрока"}</div>`;
    }
    renderScoutRoleSummary(focusGrp.slot, focusGrp.slot.role_profile);
  }

  const lc = res.league_compliance;
  if (lc) {
    const sc = lc.squad_counts;
    const ofWord = isEn() ? "of" : "из";
    const hgcStr = lc.league.hgc_min ? `${sc.hgc} ${ofWord} ${lc.league.hgc_min}` : `${sc.hgc}`;
    const hgnStr = lc.league.hgn_min ? `${sc.hgn} ${ofWord} ${lc.league.hgn_min}` : `${sc.hgn}`;
    $("recLeagueBanner").innerHTML = `
      <div style="margin-bottom:5px;">
        <strong>${isEn() ? "Registration Rules" : "Правила регистрации"} · ${lc.league.name}:</strong> ${lc.league.short_rules}
      </div>
      <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center; font-size:12px;">
        <span>${isEn() ? "Current squad:" : "Сейчас в основе:"}</span>
        <span class="club-pill">${isEn() ? "Club HG" : "Воспитанники клуба"}: <strong>${hgcStr}</strong></span>
        <span class="club-pill">${isEn() ? "Nation HG" : "Воспитанники страны"}: <strong>${hgnStr}</strong></span>
        <span class="club-pill">${isEn() ? "Non-EU" : "Легионеры не из ЕС"}: <strong>${sc.non_eu}</strong></span>
        <span class="club-pill">${isEn() ? `U${lc.league.u_exempt_age} Exempt` : `Молодёжь до ${lc.league.u_exempt_age} л.`}: <strong>${sc.u_exempt}</strong></span>
        ${lc.warnings.map((w) => `<span class="tag tag-warn">${w}</span>`).join(" ")}
      </div>
    `;
  }

  // Hide multi-slot transfer window summary when showing a single focused position
  const wp = res.window_plan;
  if ((res.groups || []).length <= 1) {
    $("windowPlanBox").innerHTML = "";
  } else if (wp && wp.picks.length) {
    $("windowPlanBox").innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <h3 style="margin:0; font-size:14px;">${isEn() ? `Budget Transfer Window Plan (${wp.picks.length} signings)` : `План трансферного окна в рамках бюджета (${wp.picks.length} покупок)`}</h3>
        <div style="display:flex; gap:10px; flex-wrap:wrap; font-size:12.5px;">
          <span>${isEn() ? "Spend" : "Затраты"}: <strong>${fmtMoney(wp.total_spend)}</strong></span>
          <span>${isEn() ? "Wage Add" : "Нагрузка З/П"}: <strong>+${fmtWage(wp.total_wage_add)}${T("wageUnit")}</strong></span>
          <span>${isEn() ? "Total Gain" : "Суммарный прирост"}: <strong class="delta-pos">+${wp.total_gd_gain} GD/${isEn() ? "season" : "сезон"}</strong></span>
          ${wp.remaining_budget !== null ? `<span class="muted">${isEn() ? "Left" : "Остаток"}: ${fmtMoney(wp.remaining_budget)}</span>` : ""}
        </div>
      </div>
      <div class="window-plan-grid">
        ${wp.picks
          .map(
            (pk) => `
          <div class="plan-card">
            <div style="font-size:11px; color:var(--accent); font-weight:700;">${fmtRoleShortRu(pk.role_profile)} · ${fmtSlotLabelRu(pk.slot_label)} · ${isEn() ? "replacing" : "вместо"} ${pk.replaces}</div>
            <div style="font-size:14px; font-weight:800; margin:3px 0;">${pk.player.name} <span class="muted">(${pk.player.age} ${T("ageUnit")})</span></div>
            <div class="muted" style="font-size:12px;">${pk.player.club_name}</div>
            <div style="margin-top:6px; display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
              <span class="tscore-badge ${ratingClass(pk.player.transfer_score?.total || 0)}">${pk.player.transfer_score?.total}</span>
              <span class="delta-pos">+${pk.player.delta_gd} GD</span>
              <strong>${fmtMoney(pk.effective_fee)}</strong>
              ${renderLeagueRule(pk.player.league_rule)}
            </div>
          </div>`
          )
          .join("")}
      </div>
    `;
  } else {
    $("windowPlanBox").innerHTML = `<div class="muted">${isEn() ? "Could not assemble a full window package within current budget - try relaxing some filters." : "Не удалось собрать пакет в рамках текущего бюджета - попробуйте снять часть ограничений."}</div>`;
  }

  // Problematic slots cards
  const wrap = $("recGroupsContainer");
  wrap.innerHTML = res.groups
    .map((g, gIdx) => {
      const u = g.priority;
      const rows = g.recommendations
        .map((p, pIdx) => {
          const ts = p.transfer_score;
          const starred = state.shortlistKeys.has(p.shortlist_key);
          const priceHtml =
            p.release_clause && (!p.transfer_value || p.release_clause < p.transfer_value)
              ? `${fmtMoney(p.release_clause)}*`
              : fmtMoney(p.transfer_value);
          return `
            <tr class="clickable" onclick="openCompareFromRecs(${gIdx}, ${pIdx})">
              <td class="col-icon" onclick="event.stopPropagation()"><button class="star-btn ${starred ? "active" : ""}" onclick="toggleShortlistFromRecs(event, ${gIdx}, ${pIdx})">★</button></td>
              <td class="col-player" title="${p.name}"><strong>${p.name}</strong></td>
              <td class="col-club muted" title="${p.club_name}">${p.club_name}</td>
              <td>${p.age ?? "-"}</td>
              <td>${renderLeagueRule(p.league_rule)}</td>
              <td><span class="tscore-badge ${ratingClass(ts ? ts.total : 0)}">${ts ? ts.total.toFixed(1) : "-"}</span></td>
              <td><span class="p-score ${ratingClass(p.rating)}">${p.rating.toFixed(1)}</span></td>
              <td class="delta-pos">${p.delta_gd >= 0 ? "+" : ""}${p.delta_gd} GD</td>
              <td>${renderInterestCompact(p.interest)}</td>
              <td>${renderAffordabilityCompact(p.affordability)}</td>
              <td>${renderThresholds(p.thresholds)}</td>
              ${state.showHidden ? `<td class="muted">${p.ca}/${p.pa ?? "?"}</td>` : ""}
              <td><strong>${priceHtml}</strong></td>
              <td class="muted">${fmtWage(p.wage)}</td>
              <td class="muted" title="${p.contract_end || "-"}">${fmtContractShort(p.contract_end)}</td>
              <td>${renderTags(p.tags)}</td>
            </tr>`;
        })
        .join("");

      const isFocused = Boolean(g.is_focused || (res.focus_slot && g.slot.number === res.focus_slot));
      const focusBadge = isFocused
        ? `<span class="tag tag-info" style="margin-right:6px;">${isEn() ? "Selected on Pitch" : "Выбрана на схеме"}</span>`
        : "";
      return `
        <div class="rec-group-card ${isFocused ? "rec-group-focused" : ""}">
          <div class="panel-header">
            <div>
              <h3 class="panel-title">
                ${focusBadge}${fmtSlotLabelRu(g.slot.slot_label)} - ${fmtRoleCleanRu(g.slot.role_profile)} · ${isEn() ? "now" : "сейчас"}: ${u.player_name} (${u.age ?? "?"} ${T("ageUnit")}, ${isEn() ? "rat" : "рейт"} <span class="p-score ${ratingClass(u.rating)}">${u.rating}</span>, ${fmtFamRu(u.familiarity)})
              </h3>
              <div style="margin-top:4px; display:flex; gap:6px; flex-wrap:wrap;">
                ${g.reasons.map((r) => `<span class="tag tag-warn">${r}</span>`).join("")}
              </div>
            </div>
            <button class="btn btn-sm btn-green" onclick="jumpToScout(${g.slot.number})">${isEn() ? "All Candidates" : "Все кандидаты"} (${g.total_matched}) →</button>
          </div>
          <div class="table-wrap">
            <table class="scout-table">
              <thead>
                <tr>
                  <th class="col-icon" title="Shortlist">★</th>
                  <th>${T("thPlayer")}</th>
                  <th>${T("thClub")}</th>
                  <th>${T("thAgeShort")}</th>
                  <th>${T("thLeague")}</th>
                  <th>Score</th>
                  <th>${isEn() ? "Rat" : "Рейт"}</th>
                  <th>${isEn() ? "Upgrade" : "Усиление"}</th>
                  <th>${T("thInterest")}</th>
                  <th>${isEn() ? "Budget" : "Доступн."}</th>
                  <th>${T("thCrit")}</th>
                  ${state.showHidden ? `<th>CA/PA</th>` : ""}
                  <th>${T("thPrice")}</th>
                  <th>${T("thWage")}</th>
                  <th>${isEn() ? "Exp." : "Контр."}</th>
                  <th>${isEn() ? "Tags" : "Теги"}</th>
                </tr>
              </thead>
              <tbody>${rows || `<tr><td colspan="${state.showHidden ? 16 : 15}" class="muted">${isEn() ? "No candidates match strict filters" : "Нет кандидатов под строгие фильтры"}</td></tr>`}</tbody>
            </table>
          </div>
        </div>
      `;
    })
    .join("");
}

// =========================================================================
// FM27-STYLE PLAYER PROFILE CARD & COMPETITOR COMPARISON MODAL
// =========================================================================

const FM_GROUPS_OUTFIELD = {
  col1: [
    {
      title: "Технические",
      attrs: [
        ["long_shots", "Дальние удары"],
        ["dribbling", "Дриблинг"],
        ["finishing", "Завершение атаки"],
        ["heading", "Игра головой"],
        ["crossing", "Навесы"],
        ["marking", "Опека"],
        ["tackling", "Отбор"],
        ["passing", "Пас"],
        ["first_touch", "Первое касание"],
        ["technique", "Техника"],
      ],
    },
    {
      title: "Стандарты",
      attrs: [
        ["long_throws", "Вброс из-за боковой"],
        ["free_kick_taking", "Исполнение штрафных"],
        ["penalty_taking", "Пенальти"],
        ["corners", "Угловые"],
      ],
    },
  ],
  col2: [
    {
      title: "Психологические",
      attrs: [
        ["aggression", "Агрессивность"],
        ["vision", "Видение поля"],
        ["positioning", "Выбор позиции"],
        ["off_the_ball", "Игра без мяча"],
        ["flair", "Импровизация"],
        ["anticipation", "Интуиция"],
        ["teamwork", "Командная игра"],
        ["concentration", "Концентрация"],
        ["leadership", "Лидерство"],
        ["decisions", "Принятие решений"],
        ["work_rate", "Работоспособность"],
        ["determination", "Решительность"],
        ["composure", "Самообладание"],
        ["bravery", "Храбрость"],
      ],
    },
  ],
  col3: [
    {
      title: "Физическая форма",
      attrs: [
        ["stamina", "Выносливость"],
        ["jumping_reach", "Высота прыжка"],
        ["balance", "Координация"],
        ["agility", "Ловкость"],
        ["natural_fitness", "Природные данные"],
        ["strength", "Сила"],
        ["pace", "Скорость"],
        ["acceleration", "Ускорение"],
      ],
    },
  ],
};

const FM_GROUPS_GK = {
  col1: [
    {
      title: "Вратарские",
      attrs: [
        ["throwing", "Ввод руками"],
        ["kicking", "Вынос мяча"],
        ["one_on_ones", "Выходы 1-на-1"],
        ["punching", "Игра кулаками"],
        ["aerial_reach", "Игра на выходах"],
        ["handling", "Игра руками"],
        ["command_of_area", "Контроль штрафной"],
        ["communication", "Общение"],
        ["reflexes", "Реакция"],
        ["rushing_out", "Склонность к выходам"],
        ["eccentricity", "Эксцентричность"],
      ],
    },
  ],
  col2: FM_GROUPS_OUTFIELD.col2,
  col3: FM_GROUPS_OUTFIELD.col3,
};

const FM_HIDDEN_GROUP = {
  title: "Скрытые атрибуты",
  attrs: [
    ["pressure", "Устойчивость к давлению"],
    ["important_matches", "Важные матчи"],
    ["consistency", "Стабильность"],
    ["professionalism", "Профессионализм"],
    ["ambition", "Амбиции"],
    ["dirtiness", "Грязная игра"],
    ["injury_proneness", "Склонность к травмам"],
  ],
};

const MINI_PITCH_POS = [
  ["gk", 50, 90],
  ["dl", 16, 72],
  ["dc", 50, 74],
  ["dr", 84, 72],
  ["wbl", 16, 58],
  ["dm", 50, 60],
  ["wbr", 84, 58],
  ["ml", 16, 44],
  ["mc", 50, 44],
  ["mr", 84, 44],
  ["aml", 18, 28],
  ["amc", 50, 29],
  ["amr", 82, 28],
  ["stc", 50, 14],
];

function renderMiniPitch(positions) {
  if (!positions) return "";
  const dots = MINI_PITCH_POS.map(([k, x, y]) => {
    const v = positions[k] || 1;
    let bg = "rgba(100,116,139,0.22)";
    if (v >= 18) bg = "#22c55e";
    else if (v >= 15) bg = "#84cc16";
    else if (v >= 12) bg = "#eab308";
    else if (v >= 9) bg = "#f97316";
    return `<div class="mp-dot" style="left:${x}%;top:${y}%;background:${bg};" title="${fmtPosRu(k)}: ${v}/20"></div>`;
  }).join("");
  return `
    <div class="mini-pitch">
      <svg style="position:absolute;inset:0;width:100%;height:100%;" viewBox="0 0 100 130" preserveAspectRatio="none">
        <line x1="0" y1="65" x2="100" y2="65" stroke="rgba(255,255,255,0.18)" stroke-width="1"/>
        <circle cx="50" cy="65" r="14" fill="none" stroke="rgba(255,255,255,0.18)" stroke-width="1"/>
        <rect x="22" y="0" width="56" height="18" fill="none" stroke="rgba(255,255,255,0.18)" stroke-width="1"/>
        <rect x="22" y="112" width="56" height="18" fill="none" stroke="rgba(255,255,255,0.18)" stroke-width="1"/>
      </svg>
      ${dots}
    </div>`;
}

function footLabel(v) {
  if (isEn()) {
    if (v >= 18) return { text: "Very Strong", segs: 6, cls: "on-high" };
    if (v >= 15) return { text: "Strong", segs: 5, cls: "on-high" };
    if (v >= 12) return { text: "Fairly Strong", segs: 4, cls: "on-high" };
    if (v >= 9) return { text: "Reasonable", segs: 3, cls: "on-mid" };
    if (v >= 6) return { text: "Weak", segs: 2, cls: "on-mid" };
    return { text: "Very Weak", segs: 1, cls: "on-low" };
  }
  if (v >= 18) return { text: "Очень сильная", segs: 6, cls: "on-high" };
  if (v >= 15) return { text: "Сильная", segs: 5, cls: "on-high" };
  if (v >= 12) return { text: "Хорошая", segs: 4, cls: "on-high" };
  if (v >= 9) return { text: "Приемлемая", segs: 3, cls: "on-mid" };
  if (v >= 6) return { text: "Слабая", segs: 2, cls: "on-mid" };
  return { text: "Очень слабая", segs: 1, cls: "on-low" };
}

function renderFeetBox(left, right) {
  const mk = (title, v) => {
    const f = footLabel(v || 10);
    const bars = Array.from({ length: 6 }, (_, i) => `<div class="foot-seg ${i < f.segs ? f.cls : ""}"></div>`).join("");
    return `<div><div class="muted" style="font-size:11px;">${title}</div><div style="font-size:12.5px;font-weight:700;">${f.text}</div><div class="foot-bars">${bars}</div></div>`;
  };
  return `<div class="feet-box">${mk(T("leftFoot"), left)}${mk(T("rightFoot"), right)}</div>`;
}

function fmValClass(v) {
  if (v >= 15) return "fm-val-elite";
  if (v >= 11) return "fm-val-good";
  if (v >= 7) return "fm-val-avg";
  return "fm-val-low";
}

function renderOctagonRadar(p1, p2) {
  const axes1 = p1.radar || [];
  const axes2 = p2 ? p2.radar || [] : [];
  const n = axes1.length;
  if (!n) return "";

  const cx = 230, cy = 165, R = 115;
  const pt = (i, r) => {
    const ang = -Math.PI / 2 + (2 * Math.PI * i) / n;
    return [cx + r * Math.cos(ang), cy + r * Math.sin(ang)];
  };

  const rings = [5, 10, 15, 20].map((lv) => {
    const pts = Array.from({ length: n }, (_, i) => pt(i, (lv / 20) * R).map((c) => c.toFixed(1)).join(",")).join(" ");
    return `<polygon points="${pts}" fill="none" stroke="rgba(148,163,184,0.22)" stroke-width="1"/>`;
  }).join("");

  const spokes = Array.from({ length: n }, (_, i) => {
    const [x, y] = pt(i, R);
    return `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="rgba(148,163,184,0.18)" stroke-width="1"/>`;
  }).join("");

  const poly = (axes, stroke, fill) => {
    const pts = axes.map((a, i) => pt(i, (Math.max(1, Math.min(20, a.value)) / 20) * R).map((c) => c.toFixed(1)).join(",")).join(" ");
    const dots = axes.map((a, i) => {
      const [x, y] = pt(i, (Math.max(1, Math.min(20, a.value)) / 20) * R);
      return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.2" fill="${stroke}"/>`;
    }).join("");
    return `<polygon points="${pts}" fill="${fill}" stroke="${stroke}" stroke-width="2"/>${dots}`;
  };

  const labels = axes1.map((a, i) => {
    const [x, y] = pt(i, R + 24);
    const anchor = Math.abs(x - cx) < 12 ? "middle" : x > cx ? "start" : "end";
    const v1 = Math.round(a.value);
    const v2 = axes2[i] ? Math.round(axes2[i].value) : null;
    const valLine = v2 !== null
      ? `<tspan fill="#2dd4bf" font-weight="800">${v1}</tspan> <tspan fill="#64748b">/</tspan> <tspan fill="#fbbf24" font-weight="800">${v2}</tspan>`
      : `<tspan fill="#2dd4bf" font-weight="800">${v1}</tspan>`;
    const radLbl = window.FM_I18N ? window.FM_I18N.fmtRadarLabel(a.label) : a.label;
    return `
      <text x="${x.toFixed(1)}" y="${(y - 3).toFixed(1)}" text-anchor="${anchor}" fill="#cbd5e1" font-size="11.5" font-weight="600">${radLbl}</text>
      <text x="${x.toFixed(1)}" y="${(y + 11).toFixed(1)}" text-anchor="${anchor}" font-size="11.5">${valLine}</text>
    `;
  }).join("");

  return `
    <div class="radar-wrap">
      <svg viewBox="0 0 460 335" style="width:100%; max-width:520px; height:auto;">
        ${rings}
        ${spokes}
        ${axes2.length ? poly(axes2, "#f59e0b", "rgba(245, 158, 11, 0.22)") : ""}
        ${poly(axes1, "#2dd4bf", "rgba(45, 212, 191, 0.26)")}
        ${labels}
      </svg>
    </div>`;
}

const HIDDEN_ATTR_SET = new Set([
  "pressure",
  "important_matches",
  "consistency",
  "professionalism",
  "ambition",
  "dirtiness",
  "injury_proneness",
  "versatility",
]);

function buildTacticalFitAssessment(data, overrideAttrs = null) {
  const p = data.player;
  const attrs = overrideAttrs || p.all_attrs || {};
  const hl = data.role_highlights || {};
  const prof = state.meta?.role_profiles?.[data.role_key] || {};
  const weights = prof.weights || {};
  const minThr = prof.min_thresholds || {};
  const maxThr = prof.max_thresholds || {};
  const labels = state.meta?.attr_labels || {};

  const strengths = [];
  const weaknesses = [];
  const weakKeySet = new Set();

  // Check explicit role thresholds first
  for (const [k, req] of Object.entries(minThr)) {
    if (!state.showHidden && HIDDEN_ATTR_SET.has(k)) continue;
    const v = attrs[k];
    if (v === undefined) continue;
    if (v < req) {
      weakKeySet.add(k);
      weaknesses.push({
        k,
        score: (req - v) * 2 + (weights[k] || 0.2) * 10,
        text: `${fmtAttrLbl(k)} ${v} (< ${req})`,
      });
    }
  }
  for (const [k, req] of Object.entries(maxThr)) {
    if (!state.showHidden && HIDDEN_ATTR_SET.has(k)) continue;
    const v = attrs[k];
    if (v === undefined) continue;
    if (v > req) {
      weakKeySet.add(k);
      weaknesses.push({
        k,
        score: (v - req) * 2 + 5,
        text: `${fmtAttrLbl(k)} ${v} (> ${req})`,
      });
    }
  }

  // Evaluate role-weighted attributes
  for (const [k, w] of Object.entries(weights)) {
    if (!state.showHidden && HIDDEN_ATTR_SET.has(k)) continue;
    const v = attrs[k];
    if (v === undefined) continue;
    const lbl = fmtAttrLbl(k);
    if (w >= 0.08) {
      if (v >= 14) {
        strengths.push({ k, score: w * v, text: `${lbl} ${v}` });
      } else if ((hl[k] === "key" || w >= 0.14) && v <= 11 && !weakKeySet.has(k)) {
        weakKeySet.add(k);
        weaknesses.push({ k, score: w * (14 - v) * 2, text: `${lbl} ${v}` });
      }
    } else if (w <= -0.03) {
      if (v >= 15 && !weakKeySet.has(k)) {
        weakKeySet.add(k);
        weaknesses.push({ k, score: Math.abs(w) * v * 2, text: `${lbl} ${v}` });
      } else if (v <= 8) {
        strengths.push({ k, score: Math.abs(w) * (12 - v), text: isEn() ? `Low ${lbl} (${v})` : `Низк. ${lbl.toLowerCase()} (${v})` });
      }
    }
  }

  strengths.sort((a, b) => b.score - a.score);
  weaknesses.sort((a, b) => b.score - a.score);

  return {
    strengths: strengths.slice(0, 6),
    weaknesses: weaknesses.slice(0, 6),
    weakKeySet,
  };
}

window.toggleCardCriteriaFocus = function () {
  state.playerModal.criteriaExpanded = !state.playerModal.criteriaExpanded;
  if (state.playerModal.profileData && state.playerModal.mode === "profile") {
    $("compareBody").innerHTML = renderPlayerCardContent(state.playerModal.profileData);
  }
};

window.toggleCardCareerMode = function () {
  state.playerModal.careerMode = state.playerModal.careerMode === "stints" ? "seasons" : "stints";
  if (state.playerModal.profileData && state.playerModal.mode === "profile") {
    $("compareBody").innerHTML = renderPlayerCardContent(state.playerModal.profileData);
  }
};

window.toggleCardPeakMode = function (checked) {
  state.playerModal.peakMode = Boolean(checked);
  if (state.playerModal.profileData && state.playerModal.mode === "profile") {
    $("compareBody").innerHTML = renderPlayerCardContent(state.playerModal.profileData);
  }
};

function renderAvgRatingPill(r) {
  if (r === null || r === undefined) return `<span class="muted">-</span>`;
  let cls = "avg-low";
  if (r >= 7.15) cls = "avg-elite";
  else if (r >= 6.8) cls = "avg-good";
  else if (r >= 6.5) cls = "avg-mid";
  return `<span class="avg-pill ${cls}">${Number(r).toFixed(2)}</span>`;
}

function renderCareerSection(career, isGk) {
  if (!career) return "";
  const mode = state.playerModal.careerMode || "stints";
  const rows = mode === "seasons" ? career.seasons || [] : career.stints || [];
  const tot = career.totals || {};
  const hasPre = Boolean(career.has_presave);

  if (!rows.length) {
    return `
      <div class="career-section">
        <div class="career-header">
          <div>
            <strong>${T("careerTitle")}</strong>
            <span class="muted" style="font-size:11.5px; margin-left:6px;">(${isEn() ? "official matches" : "официальные матчи"})</span>
          </div>
        </div>
        <div class="muted" style="font-size:12px;">${isEn() ? "No recorded appearances in the FM27 database or current save seasons." : "Нет записанных матчей в базе FM27 и за сезоны текущего сейва."}</div>
      </div>`;
  }

  const headCols = isGk
    ? `<th>${T("periodLbl")}</th><th>${T("thClub")}</th><th>${T("statusLbl")}</th><th>${T("appsLbl")}</th><th>${T("csLbl")}</th><th>${T("gaConcLbl")}</th><th>${T("potmLbl")}</th><th>${T("avgRatingLbl")}</th>`
    : `<th>${T("periodLbl")}</th><th>${T("thClub")}</th><th>${T("statusLbl")}</th><th>${T("appsLbl")}</th><th>${T("goalsLbl")}</th><th>${T("assistsLbl")}</th><th>${T("gaLbl")}</th><th>${T("potmLbl")}</th><th>${T("avgRatingLbl")}</th>`;

  const fmtOpt = (v, suffix = "", tip = "") => {
    if (v === null || v === undefined) return `<span class="muted">-</span>`;
    return tip ? `<span title="${tip}">${v}${suffix}</span>` : `${v}${suffix}`;
  };

  const bodyRows = rows
    .map((r) => {
      const periodLbl = mode === "seasons" ? r.season_label : r.period;
      const isPreOnly = Boolean(r.is_presave);
      const isMixed = Boolean(r.has_presave && r.has_in_save);
      const isSub = Boolean(r.is_sub_row);
      const rowCls = [
        r.is_loan
          ? "career-loan"
          : r.is_reserve
            ? "career-reserve"
            : r.is_current
              ? "career-current"
              : isPreOnly
                ? "career-presave"
                : "",
        isSub ? "career-subrow" : "",
      ]
        .filter(Boolean)
        .join(" ");

      const statusParts = [];
      if (r.is_current) statusParts.push(`<span class="tag tag-info">${T("stCurrent")}</span>`);
      if (r.is_loan) {
        statusParts.push(
          `<span class="tag tag-deal" title="${r.loan_from ? `${isEn() ? "On loan from" : "В аренде из"} ${r.loan_from}` : T("stLoan")}">${T("stLoan")}${r.loan_from ? ` (${r.loan_from})` : ""}</span>`
        );
      } else if (r.is_reserve) {
        statusParts.push(
          `<span class="tag career-tag-reserve" title="${r.parent_club_name ? `${isEn() ? "2nd / reserve team of" : "Вторая / резервная команда"} ${r.parent_club_name}` : T("stReserve")}">${T("stReserve")}</span>`
        );
      } else if (r.is_youth && !r.is_current) {
        statusParts.push(
          `<span class="tag" style="background:rgba(148,163,184,0.12); color:#94a3b8; border-color:rgba(148,163,184,0.25);">${T("stYouth")}</span>`
        );
      }
      const statusHtml = statusParts.length ? statusParts.join(" ") : `<span class="muted">-</span>`;
      const clubCellHtml = isSub
        ? `<span class="career-sub-indent">↳</span> <strong>${r.club_name}</strong>`
        : `<strong>${r.club_name}</strong>`;

      const lgApps = r.league_apps ?? r.apps ?? 0;
      const cupExtra = !isPreOnly && r.apps > lgApps ? r.apps - lgApps : 0;
      const appsTip = isPreOnly
        ? `${isEn() ? "Pre-save FM27 league apps" : "Предсейвовая статистика FM27 · Матчи в лиге"}: ${lgApps}`
        : `${isEn() ? "League" : "В лиге"}: ${lgApps} · ${isEn() ? "All comps" : "Всего с кубками"}: ${r.apps} (${isEn() ? "starts" : "основа"} ${r.starts}, ${isEn() ? "subs" : "замены"} ${r.subs})` +
          (!isGk && (r.xg || r.xa) ? ` · xG ${r.xg} / xA ${r.xa}` : "");
      const appsCell =
        cupExtra > 0
          ? `<span title="${appsTip}"><strong>${lgApps}</strong> <span class="muted" style="font-size:11px;">(+${cupExtra} ${T("cupShort")})</span></span>`
          : `<span title="${appsTip}"><strong>${lgApps}</strong></span>`;

      const mixTip = isMixed
        ? (isEn() ? `Counts in-save seasons only (since ${career.first_save_season})` : `Показатель учитывает только сезоны в сейве (с ${career.first_save_season})`)
        : "";
      const mixStar = isMixed ? `<span class="muted" style="font-size:10px;">*</span>` : "";

      if (isGk) {
        const csVal = r.league_clean_sheets;
        const gaVal = r.league_goals_allowed;
        const potmVal = r.league_potm;
        return `
          <tr class="${rowCls}">
            <td><strong>${periodLbl}</strong></td>
            <td>${clubCellHtml}</td>
            <td>${statusHtml}</td>
            <td>${appsCell}</td>
            <td class="${csVal !== null && csVal !== undefined ? "delta-pos" : "muted"}">${fmtOpt(csVal, mixStar, mixTip)}</td>
            <td>${fmtOpt(gaVal, mixStar, mixTip)}</td>
            <td class="muted">${potmVal ? `${potmVal}${mixStar}` : "-"}</td>
            <td>${renderAvgRatingPill(r.avg_rating)}</td>
          </tr>`;
      }

      const lgGoals = r.league_goals ?? r.goals ?? 0;
      const lgAst = r.league_assists;
      const lgPotm = r.league_potm;
      const gaCell = isPreOnly
        ? `<span class="muted">-</span>`
        : `<strong style="color:#4ade80;" title="${mixTip}">${r.ga}${mixStar}</strong>`;

      return `
        <tr class="${rowCls}">
          <td><strong>${periodLbl}</strong></td>
          <td>${clubCellHtml}</td>
          <td>${statusHtml}</td>
          <td>${appsCell}</td>
          <td><strong>${lgApps === 0 && lgGoals === 0 && r.is_youth ? `<span class="muted">0</span>` : lgGoals}</strong></td>
          <td>${fmtOpt(lgAst, mixStar, mixTip)}</td>
          <td>${gaCell}</td>
          <td class="muted">${lgPotm ? `${lgPotm}${mixStar}` : "-"}</td>
          <td>${renderAvgRatingPill(r.avg_rating)}</td>
        </tr>`;
    })
    .join("");

  const totLgApps = tot.league_apps ?? tot.apps ?? 0;
  const totCupExtra = tot.apps > totLgApps ? tot.apps - totLgApps : 0;
  const totalAppsCell =
    totCupExtra > 0
      ? `${totLgApps} <span class="muted" style="font-size:11px; font-weight:500;">(+${totCupExtra} ${T("cupShort")})</span>`
      : `${totLgApps}`;
  const totalLbl = hasPre ? T("careerTotalPre") : T("careerTotalSave");
  const totStar = hasPre && tot.has_in_save ? `<span class="muted" style="font-size:10px;">*</span>` : "";

  const totalRow = isGk
    ? `<tr class="career-total">
         <td colspan="3">${totalLbl}</td>
         <td>${totalAppsCell}</td>
         <td class="${tot.clean_sheets !== null && tot.clean_sheets !== undefined ? "delta-pos" : "muted"}">${fmtOpt(tot.clean_sheets, totStar)}</td>
         <td>${fmtOpt(tot.goals_allowed, totStar)}</td>
         <td>${tot.potm ? `${tot.potm}${totStar}` : "-"}</td>
         <td>${renderAvgRatingPill(tot.avg_rating)}</td>
       </tr>`
    : `<tr class="career-total">
         <td colspan="3">${totalLbl}</td>
         <td>${totalAppsCell}</td>
         <td>${tot.league_goals ?? tot.goals ?? 0}</td>
         <td>${fmtOpt(tot.assists, totStar)}</td>
         <td style="color:#4ade80;">${tot.has_in_save ? `${tot.ga}${totStar}` : "-"}</td>
         <td>${tot.potm ? `${tot.potm}${totStar}` : "-"}</td>
         <td>${renderAvgRatingPill(tot.avg_rating)}</td>
       </tr>`;

  const subtitle =
    mode === "stints"
      ? hasPre
        ? T("careerStintsPre")
        : T("careerStintsSave")
      : hasPre
        ? T("careerSeasonsPre")
        : T("careerSeasonsSave");

  return `
    <div class="career-section">
      <div class="career-header">
        <div>
          <strong style="font-size:14px;">${T("careerTitle")}</strong>
          <span class="muted" style="font-size:11.5px; margin-left:6px;">${subtitle}</span>
        </div>
        <button type="button" class="btn btn-sm ${mode === "seasons" ? "btn-primary" : ""}" onclick="toggleCardCareerMode()">
          ${mode === "stints" ? T("btnBySeasons") : T("btnByClubs")}
        </button>
      </div>
      <div class="table-wrap">
        <table class="career-table">
          <thead><tr>${headCols}</tr></thead>
          <tbody>
            ${bodyRows}
            ${totalRow}
          </tbody>
        </table>
      </div>
      ${hasPre
        ? `<div class="muted" style="font-size:11px; margin-top:6px;">
             ${isEn()
               ? `* Pre-save FM27 history (before ${career.first_save_season}) stores league apps, goals and loan status; assists, PoM, clean sheets and average rating are tracked from ${career.first_save_season}.`
               : `* До старта сейва (ранее ${career.first_save_season}) в базе FM27 хранятся матчи, голы и статус аренды в лиге; ассисты, ИМ, сухие матчи и средняя оценка считаются с ${career.first_save_season}.`}
           </div>`
        : ""}
    </div>`;
}

function renderPlayerCardContent(data) {
  const p = data.player;
  const hl = data.role_highlights || {};
  const peak = data.peak_projection || null;
  const peakMode = Boolean(state.playerModal.peakMode && peak);
  const attrs = (peakMode ? peak.all_attrs : p.all_attrs) || {};
  const baseAttrs = p.all_attrs || {};
  const peakDeltas = peakMode ? (peak.deltas || {}) : {};
  const effRating = peakMode ? peak.rating : p.rating;
  const effGd = peakMode ? peak.gd : p.gd;
  const effDeltaGd = peakMode ? peak.delta_gd : p.delta_gd;
  const effThresholds = peakMode ? peak.thresholds : p.thresholds;
  const effPlayerForHero = peakMode
    ? { ...p, ca: peak.ca, pa: peak.pa, ea_ovr: peak.ea_ovr, ea_pot: peak.ea_pot }
    : p;

  const groups = getFmGroups(data.is_gk);
  const fit = buildTacticalFitAssessment(data, attrs);
  const prof = state.meta?.role_profiles?.[data.role_key] || {};
  const criteriaMode = Boolean(state.playerModal.criteriaExpanded);

  // Build detailed criteria checklist with severity gradations (ok / minor -1 / moderate -2 / severe -3+)
  const sevForDiff = (d) => (d <= 0 ? "ok" : d === 1 ? "minor" : d === 2 ? "moderate" : "severe");
  const sevText = (d, dir) => {
    if (d <= 0) return isEn() ? "✓ Pass" : "✓ Подходит";
    if (d === 1) return isEn() ? `~ ${dir} by 1 (minor)` : `~ ${dir} на 1 (незнач.)`;
    if (d === 2) return isEn() ? `⚠ ${dir} by 2 (notable)` : `⚠ ${dir} на 2 (заметно)`;
    return isEn() ? `✕ ${dir} by ${d} (critical)` : `✕ ${dir} на ${d} (критично)`;
  };
  const criteriaChecks = [];
  const criteriaStatusMap = {};
  for (const [k, req] of Object.entries(prof.min_thresholds || {})) {
    if (!state.showHidden && HIDDEN_ATTR_SET.has(k)) continue;
    const v = attrs[k];
    if (v === undefined) continue;
    const deficit = Math.max(0, req - v);
    const sev = sevForDiff(deficit);
    criteriaStatusMap[k] = sev;
    criteriaChecks.push({
      k,
      label: fmtAttrLbl(k),
      val: v,
      reqText: `≥ ${req}`,
      sev,
      diffText: sevText(deficit, isEn() ? "Below" : "Ниже нормы"),
    });
  }
  for (const [k, limit] of Object.entries(prof.max_thresholds || {})) {
    if (!state.showHidden && HIDDEN_ATTR_SET.has(k)) continue;
    const v = attrs[k];
    if (v === undefined) continue;
    const deficit = Math.max(0, v - limit);
    const sev = sevForDiff(deficit);
    criteriaStatusMap[k] = sev;
    criteriaChecks.push({
      k,
      label: fmtAttrLbl(k),
      val: v,
      reqText: `≤ ${limit}`,
      sev,
      diffText: sevText(deficit, isEn() ? "Above" : "Выше нормы"),
    });
  }

  const keyRoleAttrs = Object.entries(prof.weights || {})
    .filter(([k, w]) => w >= 0.14 && (state.showHidden || !HIDDEN_ATTR_SET.has(k)))
    .sort((a, b) => b[1] - a[1]);

  const renderSection = (sec) => {
    const rows = sec.attrs
      .map(([k, lbl]) => {
        const v = attrs[k];
        if (v === undefined) return "";
        const isWeak = fit.weakKeySet.has(k);
        let h = isWeak ? "hl-weak" : hl[k] ? `hl-${hl[k]}` : "";
        if (criteriaMode) {
          const cs = criteriaStatusMap[k];
          if (cs === "ok") h = "criteria-focus-ok";
          else if (cs === "minor") h = "criteria-focus-minor";
          else if (cs === "moderate") h = "criteria-focus-moderate";
          else if (cs === "severe") h = "criteria-focus-severe";
          else if (hl[k] === "key") h = "criteria-focus-key";
        }
        const warnMark = isWeak ? `<span class="fm-weak-mark" title="${isEn() ? "Weak attribute for role" : "Слабый показатель для роли"} ${fmtRoleShortRu(data.role_key)}">⚠</span>` : "";
        const dVal = peakDeltas[k] || 0;
        const deltaHtml = dVal > 0
          ? `<span class="fm-peak-delta" title="${isEn() ? "Now" : "Сейчас"}: ${baseAttrs[k]} → ${isEn() ? "Peak" : "На пике"}: ${v} (+${dVal})">+${dVal}</span>`
          : "";
        return `
          <div class="fm-attr-row ${h} ${dVal > 0 ? "peak-boosted" : ""}">
            <span>${lbl}${warnMark}</span>
            <span class="fm-val-wrap">${deltaHtml}<span class="fm-val ${fmValClass(v)}">${v}</span></span>
          </div>`;
      })
      .join("");
    return `<div class="fm-attr-section">${sec.title}</div>${rows}`;
  };

  const col1Html = groups.col1.map(renderSection).join("");
  const col2Html = groups.col2.map(renderSection).join("");
  const col3Html =
    groups.col3.map(renderSection).join("") +
    renderFeetBox(p.left_foot, p.right_foot) +
    (state.showHidden ? renderSection(getFmHiddenGroup()) : "");

  const ts = p.transfer_score;
  const condRcHtml = (p.conditional_release_clauses || []).length
    ? ` <span class="muted">(${p.conditional_release_clauses.map((c) => `${c.label.toLowerCase()}: ${fmtMoney(c.value)}`).join(", ")})</span>`
    : "";
  const priceHtml =
    (p.release_clause && (!p.transfer_value || p.release_clause < p.transfer_value)
      ? `${fmtMoney(p.release_clause)} <span class="muted">(${isEn() ? "release clause, value" : "отступные, оценка"} ${fmtMoney(p.transfer_value)})</span>`
      : fmtMoney(p.transfer_value)) + condRcHtml;

  const criteriaDetailHtml = criteriaMode
    ? `
      <div class="criteria-detail-panel">
        <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
          <div>
            <strong>${isEn() ? `Role Criteria «${fmtRoleCleanRu(data.role_key, data.role_name_ru)}»` : `Критерии роли «${fmtRoleCleanRu(data.role_key, data.role_name_ru)}»`}</strong>
            <span class="muted" style="margin-left:6px;">- ${isEn() ? "mandatory min/max guardrails & key attributes highlighted below" : "обязательные минимумы/лимиты и ключевые характеристики, подсвеченные ниже в таблице"}</span>
          </div>
          <button class="btn btn-sm" onclick="toggleCardCriteriaFocus()">${isEn() ? "Collapse ▴" : "Свернуть ▴"}</button>
        </div>
        <div class="criteria-check-grid">
          ${criteriaChecks.length
            ? criteriaChecks
                .map(
                  (c) => `
                <div class="criteria-check-item ${c.sev}">
                  <div>
                    <strong>${c.label}</strong>
                    <div class="muted" style="font-size:11px;">${isEn() ? "Need" : "Нужно"} ${c.reqText} · ${isEn() ? "player" : "у игрока"} <strong>${c.val}</strong></div>
                  </div>
                  <span class="thr-${c.sev}" style="font-size:11.5px;">${c.diffText}</span>
                </div>`
                )
                .join("")
            : `<div class="muted">${isEn() ? "No hard minimums set for this role - scored purely by attribute weights." : "Для этой роли жёсткие минимумы не заданы - оценка строится по ключевым весам."}</div>`}
        </div>
        ${keyRoleAttrs.length
          ? `<div style="margin-top:8px; display:flex; gap:5px; flex-wrap:wrap; align-items:center;">
               <span class="muted" style="font-size:11.5px; font-weight:600;">${isEn() ? "Key role attributes (highlighted below):" : "Главные ключевые навыки роли (подсвечены голубым/зелёным):"}</span>
               ${keyRoleAttrs.map(([k, w]) => `<span class="tag tag-info">${fmtAttrLbl(k)}: ${attrs[k] ?? "-"} (+${w.toFixed(2)})</span>`).join("")}
             </div>`
          : ""}
      </div>`
    : "";

  const fitBoxHtml = `
    <div class="tactical-fit-box">
      <div>
        <div class="tf-col-title" style="color:#4ade80;">✓ ${isEn() ? "Strengths for Role" : "Сильные стороны для роли"} (${fmtRoleShortRu(data.role_key)})</div>
        <div class="tf-chips">
          ${fit.strengths.length
            ? fit.strengths.map((x) => `<span class="tag tag-pro">${x.text}</span>`).join("")
            : `<span class="muted" style="font-size:12px;">${isEn() ? "No standout key attributes (≥ 14)" : "Нет ярко выраженных ключевых (≥ 14)"}</span>`}
        </div>
      </div>
      <div>
        <div class="tf-col-title" style="color:#f87171;">⚠ ${isEn() ? "Tactical Weaknesses" : "Слабые места относительно тактики"}</div>
        <div class="tf-chips">
          ${fit.weaknesses.length
            ? fit.weaknesses.map((x) => `<span class="tag tag-warn">${x.text}</span>`).join("")
            : `<span class="tag tag-info">${isEn() ? "No gaps in key attributes or role criteria" : "Провалов по ключевым статам и критериям роли нет"}</span>`}
        </div>
      </div>
    </div>`;

  const peakToggleHtml = peak
    ? `
      <label class="peak-toggle ${peakMode ? "active" : ""}" title="${T("peakActiveTitle")}">
        <input type="checkbox" ${peakMode ? "checked" : ""} onchange="toggleCardPeakMode(this.checked)" />
        <span>✨ ${T("peakLabel")}</span>
      </label>`
    : "";

  const peakBannerHtml = peakMode
    ? peak.at_peak
      ? `<div class="peak-banner peak-banner-flat">
           <strong>${T("peakLabel")}:</strong> ${T("peakFlatTitle")}.
         </div>`
      : `<div class="peak-banner">
           <div>
             <strong>✨ ${isEn() ? "Projected at Peak Development:" : "Прогноз при полном развитии:"}</strong>
             <span>+${peak.total_attr_gain} ${isEn() ? "attr pts" : "к атрибутам"}</span>
             · ${isEn() ? "Rating" : "Рейтинг"} <strong>${p.rating} → ${peak.rating}</strong> <span class="delta-pos">(+${peak.rating_gain})</span>
             · <strong>${peak.gd >= 0 ? "+" : ""}${peak.gd} GD</strong> <span class="delta-pos">(+${peak.gd_gain})</span>
             ${state.showHidden ? ` · CA <strong>${p.ca} → ${peak.pa}</strong>` : ""}
           </div>
           <span class="muted" style="font-size:11px;">${isEn() ? "Estimated by position, role & age profile (excluding fixed traits like Aggression/Determination)" : "Оценка по профилю позиции, роли и возрасту (без роста фиксированных черт вроде агрессии/решительности)"}</span>
         </div>`
    : "";

  return `
    <div class="bio-header">
      ${renderMiniPitch(p.positions)}
      <div class="bio-main">
        <div class="bio-top-row">
          <div>
            <div style="font-size:19px; font-weight:800;">${p.name} <span class="muted" style="font-size:14px;">(${p.age} ${T("ageUnit")} · ${p.height_cm || "?"} ${isEn() ? "cm" : "см"})</span></div>
            <div class="muted" style="font-size:12.5px; margin-top:2px;">
              <strong>${p.club_name}</strong> · ${isEn() ? "Positions" : "Позиции"}: <strong>${fmtPositionsRu(p.natural_positions)}</strong>
              ${p.accomplished_positions?.length ? ` (${fmtPositionsRu(p.accomplished_positions)})` : ""}
              · Unique ID: ${p.unique_id ?? "-"}
              ${state.showHidden ? ` · CA/PA: <strong>${peakMode ? `${p.ca}→${peak.pa}` : p.ca}/${p.pa ?? "?"}</strong>` : ""}
            </div>
          </div>
          <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
            ${ts ? `<span class="tscore-badge ${ratingClass(ts.total)}">Score ${ts.total}</span>` : ""}
            <span class="p-score ${ratingClass(effRating)}">${peakMode ? (isEn() ? "Peak " : "Пик ") : (isEn() ? "Rating " : "Рейтинг ")}${effRating}</span>
            <strong>${effGd >= 0 ? "+" : ""}${effGd} GD</strong>
            ${effDeltaGd !== null ? `<span class="${effDeltaGd >= 0 ? "delta-pos" : "delta-neg"}">(${effDeltaGd >= 0 ? "+" : ""}${effDeltaGd} ${isEn() ? "vs starter" : "к основе"})</span>` : ""}
          </div>
        </div>
        <div class="bio-bottom-row">
          <div class="bio-meta-left">
            <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
              ${renderLeagueRule(p.league_rule)}
              ${renderInterestCard(p.interest)}
              ${renderAffordability(p.affordability)}
              <span class="muted" style="font-size:12px;">${isEn() ? "Value" : "Цена"}: <strong style="color:var(--text);">${priceHtml}</strong> · ${isEn() ? "Wage" : "З/П"}: <strong style="color:var(--text);">${fmtWage(p.wage)}${T("wageUnit")}</strong> · ${isEn() ? "Expires" : "Контракт до"} ${p.contract_end || "-"}</span>
            </div>
            <div style="margin-top:6px; display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
              <button type="button" class="criteria-trigger ${criteriaMode ? "active" : ""}" onclick="toggleCardCriteriaFocus()">
                <span class="muted">${isEn() ? "Role Criteria:" : "Критерии роли:"}</span>
                ${renderThresholdsDetailed(effThresholds)}
                <span class="muted" style="font-size:10.5px;">${criteriaMode ? "▴" : "▾"}</span>
              </button>
              ${peakToggleHtml}
            </div>
            <div style="margin-top:6px;">${renderTags(p.tags)}</div>
          </div>
          ${renderEaFcHero(effPlayerForHero)}
        </div>
      </div>
    </div>

    ${peakBannerHtml}
    ${criteriaDetailHtml}
    ${fitBoxHtml}

    <div class="fm-attr-grid ${criteriaMode ? "criteria-mode" : ""}">
      <div class="fm-attr-col">${col1Html}</div>
      <div class="fm-attr-col">${col2Html}</div>
      <div class="fm-attr-col">${col3Html}</div>
    </div>

    <div class="muted" style="font-size:11.5px; margin-top:10px; display:flex; gap:14px; flex-wrap:wrap;">
      <span><span style="display:inline-block;width:10px;height:10px;background:#22c55e;border-radius:2px;margin-right:4px;"></span>${isEn() ? "Key / passing criteria" : "Ключевые / выполненные критерии"} (${fmtRoleShortRu(data.role_key)})</span>
      <span><span style="display:inline-block;width:10px;height:10px;background:#38bdf8;border-radius:2px;margin-right:4px;"></span>${isEn() ? "Preferable for role" : "Важные для роли"}</span>
      <span><span style="display:inline-block;width:10px;height:10px;background:#ef4444;border-radius:2px;margin-right:4px;"></span>${isEn() ? "Weak / below threshold (⚠)" : "Слабые под роль / ниже нормы (⚠)"}</span>
    </div>

    ${renderCareerSection(data.career, data.is_gk)}
  `;
}

function renderComparisonContent(p1, p2, roleKey, roleHighlights, competitors, isGk) {
  const hl = roleHighlights || {};
  const groups = getFmGroups(isGk);

  // Build competitor selector options grouped by Your Club / Candidates
  const byGroup = {};
  for (const c of competitors || []) {
    (byGroup[c.group] ||= []).push(c);
  }
  const selectHtml = Object.entries(byGroup)
    .map(
      ([grp, list]) =>
        `<optgroup label="${grp}">${list
          .map((c) => `<option value="${c.uid}" ${p2 && c.uid === p2.uid ? "selected" : ""}>${c.label}</option>`)
          .join("")}</optgroup>`
    )
    .join("");

  const renderSideCard = (pl, sideCls, accentColor) => {
    if (!pl) return `<div class="cmp-side ${sideCls} muted">${isEn() ? "Select a player to compare on the right" : "Выберите конкурента справа"}</div>`;
    return `
      <div class="cmp-side ${sideCls}">
        <div style="display:flex; gap:10px; align-items:center;">
          ${renderMiniPitch(pl.positions)}
          <div style="flex:1; min-width:0;">
            <div style="font-size:15px; font-weight:800; color:${accentColor};">${pl.name} <span class="muted" style="font-size:12px;">(${pl.age} ${T("ageUnit")} · ${pl.height_cm || "?"} ${isEn() ? "cm" : "см"})</span></div>
            <div class="muted" style="font-size:12px;">${pl.club_name} · ${fmtPositionsRu(pl.natural_positions)}</div>
            <div style="margin:6px 0; display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
              ${renderEaFcBadge(pl, true)}
              ${pl.transfer_score ? `<span class="tscore-badge ${ratingClass(pl.transfer_score.total)}">Score ${pl.transfer_score.total}</span>` : ""}
              <span class="p-score ${ratingClass(pl.rating)}">${isEn() ? "Rat" : "Рейт"} ${pl.rating}</span>
              <strong>${pl.gd >= 0 ? "+" : ""}${pl.gd} GD</strong>
              ${state.showHidden ? `<span class="muted" style="font-size:11.5px;">CA/PA ${pl.ca}/${pl.pa ?? "?"}</span>` : ""}
            </div>
            <div style="display:flex; gap:4px; flex-wrap:wrap; margin-bottom:4px;">
              ${renderLeagueRule(pl.league_rule)}
              ${renderInterestCard(pl.interest)}
              ${renderAffordability(pl.affordability)}
            </div>
            <div class="muted" style="font-size:11.5px;">${fmtMoney(pl.transfer_value)} · ${fmtWage(pl.wage)}${T("wageUnit")} · ${isEn() ? "exp" : "до"} ${pl.contract_end || "-"}</div>
          </div>
        </div>
      </div>`;
  };

  const a1 = p1.all_attrs || {};
  const a2 = p2 ? p2.all_attrs || {} : {};

  const renderCmpSection = (sec) => {
    const rows = sec.attrs
      .map(([k, lbl]) => {
        const v1 = a1[k];
        const v2 = a2[k];
        if (v1 === undefined) return "";
        const h = hl[k] ? `hl-${hl[k]}` : "";
        const inv = k === "dirtiness" || k === "aggression" || k === "injury_proneness";
        const diff = v2 !== undefined ? v1 - v2 : null;
        let dCls = "muted";
        if (diff !== null && diff !== 0) {
          dCls = (inv ? diff < 0 : diff > 0) ? "delta-pos" : "delta-neg";
        }
        return `
          <div class="cmp-attr-row ${h}">
            <span>${lbl}</span>
            <span class="cmp-p1-num">${v1}</span>
            <span class="cmp-p2-num">${v2 !== undefined ? v2 : "-"}</span>
            <span class="cmp-diff ${dCls}">${diff !== null ? (diff > 0 ? "+" + diff : diff) : ""}</span>
          </div>`;
      })
      .join("");
    return `<div class="fm-attr-section">${sec.title}</div>${rows}`;
  };

  const col1 = groups.col1.map(renderCmpSection).join("");
  const col2 = groups.col2.map(renderCmpSection).join("");
  const col3 = groups.col3.map(renderCmpSection).join("") + (state.showHidden ? renderCmpSection(getFmHiddenGroup()) : "");

  const gdDiff = p2 ? (p1.gd - p2.gd).toFixed(2) : null;

  return `
    <div class="cmp-topbar">
      <div style="display:flex; align-items:center; gap:8px;">
        <span style="width:12px;height:12px;border-radius:3px;background:#2dd4bf;display:inline-block;"></span>
        <strong style="font-size:14px;">${p1.name}</strong>
        <span class="muted">(${p1.club_name})</span>
      </div>
      <div style="font-weight:800; font-size:13px;" class="${gdDiff !== null && Number(gdDiff) >= 0 ? "delta-pos" : "delta-neg"}">
        ${gdDiff !== null ? `${Number(gdDiff) >= 0 ? "+" : ""}${gdDiff} GD` : "VS"}
      </div>
      <div style="display:flex; align-items:center; gap:8px; justify-content:flex-end;">
        <span style="width:12px;height:12px;border-radius:3px;background:#f59e0b;display:inline-block;"></span>
        <select id="cmpRightSelect" style="min-width:250px; max-width:340px;" onchange="switchCompareCompetitor(this.value)">
          ${selectHtml || `<option value="">Нет доступных конкурентов</option>`}
        </select>
      </div>
    </div>

    <div class="compare-grid" style="margin-bottom:14px;">
      ${renderSideCard(p1, "cmp-side-p1", "#2dd4bf")}
      ${renderSideCard(p2, "cmp-side-p2", "#fbbf24")}
    </div>

    ${renderOctagonRadar(p1, p2)}

    <div class="fm-attr-grid">
      <div class="fm-attr-col">${col1}</div>
      <div class="fm-attr-col">${col2}</div>
      <div class="fm-attr-col">${col3}</div>
    </div>
  `;
}

function updateModalShortlistBtn() {
  const btn = $("btnModalShortlist");
  const prof = state.playerModal.profileData;
  if (!btn || !prof || state.playerModal.mode === "multi") {
    if (btn) btn.classList.add("hidden");
    return;
  }
  const key = prof.player.shortlist_key;
  const inList = state.shortlistKeys.has(key);
  btn.classList.remove("hidden");
  if (inList) {
    btn.className = "btn btn-sm";
    btn.style.borderColor = "#fbbf24";
    btn.style.color = "#fbbf24";
    btn.textContent = T("btnModalShortlistIn");
    btn.title = isEn() ? "Click to remove from Shortlist" : "Нажмите, чтобы убрать из Shortlist";
  } else {
    btn.className = "btn btn-sm btn-green";
    btn.style.borderColor = "";
    btn.style.color = "";
    btn.textContent = T("btnModalShortlistAdd");
    btn.title = isEn() ? "Save player to Shortlist (synced by Unique ID)" : "Сохранить игрока в Shortlist (привязка по Unique ID)";
  }
}

function updateModalReplaceBtn() {
  const btn = $("btnModalFindReplacement");
  const ctx = state.playerModal.context;
  if (!btn) return;
  if (!ctx || ctx.slotNumber === null || ctx.slotNumber === undefined || state.playerModal.mode === "multi") {
    btn.classList.add("hidden");
    return;
  }
  const posLbl = fmtPosRu(ctx.ipPos);
  btn.classList.remove("hidden");
  btn.textContent = isEn() ? `Find Replacement (${posLbl}) →` : `Найти замену (${posLbl}) →`;
  btn.title = isEn() ? `Jump to Scouting for ${posLbl}` : `Перейти в скаутинг и подобрать замену на позицию ${posLbl}`;
}

async function openPlayerModal(uid, roleKey, ipPos, oopPos, starterGd, peerUids = [], initialMode = "profile", slotNumber = null) {
  state.playerModal.context = { uid, roleKey, ipPos, oopPos, starterGd, peerUids, slotNumber };
  state.playerModal.mode = initialMode;
  state.playerModal.criteriaExpanded = false;
  state.playerModal.careerMode = "stints";
  state.playerModal.peakMode = false;
  if ($("chkModalHidden")) $("chkModalHidden").checked = state.showHidden;
  $("playerModalTabs").classList.remove("hidden");
  $("btnModalShortlist").classList.add("hidden");
  updateModalReplaceBtn();
  $("compareModal").classList.add("open");
  $("compareBody").innerHTML = `<div class="muted" style="padding:30px; text-align:center;"><span class="loader"></span> ${isEn() ? "Loading profile..." : "Загрузка профиля..."}</div>`;

  const prof = await api("/api/player-profile", {
    method: "POST",
    body: JSON.stringify({
      uid,
      role_key: roleKey,
      ip_pos: ipPos,
      oop_pos: oopPos,
      use_hidden: state.useHidden,
      weight_model: state.weightModel,
      starter_gd: starterGd,
      peer_uids: peerUids,
    }),
  });
  state.playerModal.profileData = prof;
  state.playerModal.compareRightUid = prof.competitors.length ? prof.competitors[0].uid : null;
  state.playerModal.compareRightPlayer = null;

  $("compareTitle").textContent = prof.player.name;
  $("modalRoleBadge").innerHTML = `${isEn() ? "Role" : "Роль"}: <strong>${fmtRoleCleanRu(prof.role_key, prof.role_name_ru)}</strong> (${fmtPosRu(prof.ip_pos)})`;
  updateModalShortlistBtn();

  await renderActivePlayerModalTab();
}

async function renderActivePlayerModalTab(skipFetch = false) {
  const pm = state.playerModal;
  const prof = pm.profileData;
  if (!prof) return;

  $("btnModalTabProfile").classList.toggle("active", pm.mode === "profile");
  $("btnModalTabCompare").classList.toggle("active", pm.mode === "compare");

  if (pm.mode === "profile") {
    $("compareBody").innerHTML = renderPlayerCardContent(prof);
    return;
  }

  // Compare tab: load right-side competitor if needed (or reuse cached for instant toggle)
  const rightUid = pm.compareRightUid;
  let p2 = pm.compareRightPlayer;
  if (rightUid && (!skipFetch || !p2 || p2.uid !== rightUid)) {
    const cmp = await api("/api/compare", {
      method: "POST",
      body: JSON.stringify({
        uids: [rightUid],
        role_key: prof.role_key,
        ip_pos: prof.ip_pos,
        oop_pos: prof.oop_pos,
        use_hidden: state.useHidden,
        weight_model: state.weightModel,
        starter_gd: pm.context.starterGd,
      }),
    });
    p2 = cmp.players?.[0] || null;
    pm.compareRightPlayer = p2;
  } else if (!rightUid) {
    p2 = null;
    pm.compareRightPlayer = null;
  }
  $("compareBody").innerHTML = renderComparisonContent(
    prof.player,
    p2,
    prof.role_key,
    prof.role_highlights,
    prof.competitors,
    prof.is_gk
  );
}

window.switchCompareCompetitor = async function (newUid) {
  state.playerModal.compareRightUid = newUid ? Number(newUid) : null;
  state.playerModal.compareRightPlayer = null;
  await renderActivePlayerModalTab();
};

async function openMultiCompareModal(uids, roleKey, ipPos, oopPos, starterGd) {
  state.playerModal.mode = "multi";
  $("playerModalTabs").classList.add("hidden");
  $("btnModalShortlist").classList.add("hidden");
  if ($("btnModalFindReplacement")) $("btnModalFindReplacement").classList.add("hidden");
  $("compareModal").classList.add("open");
  $("compareBody").innerHTML = `<div class="muted" style="padding:30px; text-align:center;"><span class="loader"></span> Загрузка сравнения...</div>`;

  const data = await api("/api/compare", {
    method: "POST",
    body: JSON.stringify({
      uids,
      role_key: roleKey,
      ip_pos: ipPos,
      oop_pos: oopPos,
      use_hidden: state.useHidden,
      weight_model: state.weightModel,
      starter_gd: starterGd,
    }),
  });
  state.playerModal.multiData = data;
  renderMultiCompareBody(data);
}

function renderMultiCompareBody(data) {
  const players = data.players || [];
  if (!players.length) return;

  $("compareTitle").textContent = isEn() ? `Comparison (${players.length} players)` : `Сравнение (${players.length} игроков)`;
  $("modalRoleBadge").innerHTML = `${isEn() ? "Role" : "Роль"}: <strong>${fmtRoleCleanRu(data.role_key || "", data.role_name_ru)}</strong>`;

  const hl = data.role_highlights || {};
  const isGk = players[0].is_gk;
  const groups = getFmGroups(isGk);
  const allSecs = [
    ...groups.col1,
    ...groups.col2,
    ...groups.col3,
    ...(state.showHidden ? [getFmHiddenGroup()] : []),
  ];

  const headerCards = players
    .map(
      (p) => `
      <div class="panel" style="padding:10px 12px;">
        <div style="font-size:14px; font-weight:800;">${p.name} <span class="muted">(${p.age} ${T("ageUnit")})</span></div>
        <div class="muted" style="font-size:12px;">${p.club_name} · ${fmtPositionsRu(p.natural_positions)}</div>
        <div style="margin:6px 0; display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
          ${renderEaFcBadge(p, true)}
          <span class="tscore-badge ${ratingClass(p.transfer_score?.total || 0)}">Score ${p.transfer_score?.total ?? "-"}</span>
          <span class="p-score ${ratingClass(p.rating)}">${isEn() ? "Rat" : "Рейт"} ${p.rating}</span>
          <strong>${p.gd >= 0 ? "+" : ""}${p.gd} GD</strong>
        </div>
        <div style="display:flex; gap:4px; flex-wrap:wrap; margin-bottom:4px;">
          ${renderLeagueRule(p.league_rule)}
          ${renderInterest(p.interest)}
          ${renderAffordability(p.affordability)}
        </div>
        <div class="muted" style="font-size:11.5px;">${fmtMoney(p.transfer_value)} · ${fmtWage(p.wage)}${T("wageUnit")}</div>
      </div>`
    )
    .join("");

  const rowsHtml = allSecs
    .map((sec) => {
      const secHead = `<tr><td colspan="${players.length + 1}" style="background:#141f31;font-weight:700;font-size:11.5px;text-transform:uppercase;color:var(--text-muted);">${sec.title}</td></tr>`;
      const secRows = sec.attrs
        .map(([k, lbl]) => {
          const vals = players.map((p) => p.all_attrs?.[k]);
          if (vals.every((v) => v === undefined)) return "";
          const inv = k === "dirtiness" || k === "aggression" || k === "injury_proneness";
          const nums = vals.filter((v) => v !== undefined);
          const bestVal = inv ? Math.min(...nums) : Math.max(...nums);
          const hlStyle =
            hl[k] === "key"
              ? "border-left:3px solid #22c55e;background:rgba(34,197,94,0.09);"
              : hl[k] === "pref"
                ? "border-left:3px solid #38bdf8;background:rgba(56,189,248,0.08);"
                : "";
          return `
            <tr style="${hlStyle}">
              <td style="font-weight:600;">${lbl}</td>
              ${players
                .map((p) => {
                  const v = p.all_attrs?.[k];
                  const isBest = v === bestVal && players.length > 1;
                  return `<td style="${isBest ? "background:rgba(34,197,94,0.16);" : ""}">${attrCell(v, inv)}</td>`;
                })
                .join("")}
            </tr>`;
        })
        .join("");
      return secHead + secRows;
    })
    .join("");

  $("compareBody").innerHTML = `
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(210px, 1fr)); gap:10px; margin-bottom:14px;">
      ${headerCards}
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>${isEn() ? "Attribute" : "Характеристика"}</th>${players.map((p) => `<th>${p.name}</th>`).join("")}</tr></thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    </div>
  `;
}

window.openCompareFromRecs = function (gIdx, pIdx) {
  const g = state.lastPriorityRecs?.groups?.[gIdx];
  if (!g) return;
  const cand = g.recommendations[pIdx];
  const peerUids = g.recommendations.map((x) => x.uid);
  openPlayerModal(
    cand.uid,
    g.slot.role_profile,
    g.slot.ip_pos,
    g.slot.oop_pos,
    g.benchmark_player ? g.benchmark_player.gd : null,
    peerUids,
    "profile",
    g.slot.number
  );
};

window.openCompareSingle = function (idx) {
  const res = state.lastScoutResponse;
  if (!res) return;
  const list = state.scoutDisplayedResults.length ? state.scoutDisplayedResults : res.results;
  const cand = list[idx];
  if (!cand) return;
  const peerUids = list.slice(0, 12).map((x) => x.uid);
  openPlayerModal(
    cand.uid,
    res.role_profile,
    res.slot.ip_pos,
    res.slot.oop_pos,
    res.benchmark_player ? res.benchmark_player.gd : null,
    peerUids,
    "profile",
    res.slot.number
  );
};

window.openSquadPlayerCard = function (uid, slotNumber) {
  if (!state.analysis) return;
  const s =
    state.analysis.tactic.slots.find((x) => x.number === slotNumber) ||
    state.analysis.tactic.slots[0];
  openPlayerModal(uid, s.role_profile, s.ip_pos, s.oop_pos, null, [], "profile", s.number);
};

async function exportScoutCsv() {
  if (!state.saveState || !state.currentTactic) return;
  const res = await fetch("/api/recommend/export-csv", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(buildScoutPayload()),
  });
  if (!res.ok) return;
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `fm27_scout_slot${state.scoutSlot}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

// --- ROLE EXPLORER ---
function populateRoleAttrSelects() {
  if (!state.meta) return;
  const locale = isEn() ? "en" : "ru";
  const attrOpts = Object.keys(state.meta.attr_labels)
    .map((k) => [k, fmtAttrLbl(k)])
    .sort((a, b) => a[1].localeCompare(b[1], locale))
    .map(([k, lbl]) => `<option value="${k}">${lbl}</option>`)
    .join("");
  if ($("reAddWeightAttr")) $("reAddWeightAttr").innerHTML = attrOpts;
  if ($("reAddThrAttr")) $("reAddThrAttr").innerHTML = attrOpts;
}

function initRoleExplorer() {
  if (!state.meta) return;
  populateRoleAttrSelects();
  if ($("chkRolesInTactic")) $("chkRolesInTactic").checked = state.rolesOnlyInTactic;
  renderRoleExplorerList(true);
}

function renderRoleExplorerList(autoSelect = false) {
  const wrap = $("roleExplorerList");
  if (!wrap || !state.meta) return;
  const allRoles = Object.values(state.meta.role_profiles || {});
  const inTacticSet = new Set((state.currentTactic?.slots || []).map((s) => s.role_profile));
  const onlyTactic = state.rolesOnlyInTactic && inTacticSet.size > 0;
  const cat = state.roleCatFilter || "ALL";

  const roles = allRoles.filter((r) => {
    if (onlyTactic && !inTacticSet.has(r.key)) return false;
    if (cat !== "ALL" && r.category !== cat) return false;
    return true;
  });

  const order = { GK: 1, DEF: 2, WIDE: 3, MID: 4, ATT: 5 };
  roles.sort((a, b) => (order[a.category] || 9) - (order[b.category] || 9) || a.key.localeCompare(b.key));

  if ($("reRoleCount")) {
    $("reRoleCount").textContent =
      onlyTactic || cat !== "ALL" ? `${roles.length} / ${allRoles.length}` : String(roles.length);
  }

  // If current selected role is not in the visible filtered list, auto-select the first visible one
  if (autoSelect && roles.length > 0 && !roles.some((r) => r.key === state.activeRoleKey)) {
    const first = roles[0];
    state.activeRoleKey = first.key;
    state.editRoleDraft = structuredClone(first);
    $("filterCardBox").classList.add("hidden");
    renderRoleEditorForm();
  } else if (!state.editRoleDraft && roles.length > 0) {
    const picked = roles.find((r) => r.key === state.activeRoleKey) || roles[0];
    state.activeRoleKey = picked.key;
    state.editRoleDraft = structuredClone(picked);
    renderRoleEditorForm();
  }

  if (!roles.length) {
    wrap.innerHTML = `<div class="muted" style="padding:12px; font-size:12.5px;">${isEn() ? "No roles in this category for the current tactic. Uncheck «Only roles in current tactic» or choose «All»." : "Нет ролей в этой категории для текущей тактики. Снимите галочку «Только роли текущей тактики» или выберите «Все»."}</div>`;
    return;
  }

  wrap.innerHTML = roles
    .map(
      (r) => `
      <button class="role-item ${state.activeRoleKey === r.key ? "active" : ""}" onclick="selectRoleInExplorer('${r.key}')">
        <div>
          <strong>${fmtRoleShortRu(r.key)}</strong> · ${fmtCat(r.category)}
          ${inTacticSet.has(r.key) ? `<span class="tag tag-pro">${isEn() ? "In Tactic" : "В тактике"}</span>` : ""}
          ${r.custom ? `<span class="tag tag-deal">${isEn() ? "Custom" : "Свой"}</span>` : r.override ? `<span class="tag tag-info">${isEn() ? "Edited" : "Изм."}</span>` : ""}
        </div>
        <small>${fmtRoleCleanRu(r.key, r.name_ru)}</small>
      </button>`
    )
    .join("");
}

window.selectRoleInExplorer = function (key) {
  const prof = state.meta.role_profiles[key];
  if (!prof) return;
  state.activeRoleKey = key;
  state.editRoleDraft = structuredClone(prof);
  $("filterCardBox").classList.add("hidden");
  renderRoleExplorerList();
  renderRoleEditorForm();
};

function renderRoleEditorForm() {
  const d = state.editRoleDraft;
  if (!d) return;
  $("reTitle").textContent = d.custom
    ? `${isEn() ? "Custom Role" : "Свой профиль"}: ${fmtRoleShortRu(d.key)}`
    : `${isEn() ? "Role Profile" : "Профиль роли"}: ${fmtRoleShortRu(d.key)} (${d.key})`;
  $("reKey").value = d.key;
  $("reNameRu").value = isEn() ? (d.name || fmtRoleCleanRu(d.key, d.name_ru)) : (d.name_ru || "");
  $("reCategory").value = d.category || "MID";
  $("reDesc").value = d.description || "";
  $("reHowPlays").value = d.how_plays || "";
  $("reExamples").value = (d.real_examples || []).join(", ");
  $("reLegends").value = (d.legend_examples || []).join(", ");

  const guideBox = $("reRoleGuideBox");
  const curList = d.real_examples || [];
  const legList = d.legend_examples || [];
  const hasGuide = Boolean(d.how_plays || curList.length || legList.length);
  guideBox.classList.toggle("hidden", !hasGuide);
  $("reHowPlaysView").textContent = d.how_plays || "-";
  $("reExamplesView").innerHTML = [
    ...curList.map(
      (ex) => `<span class="club-pill" style="background:#0f1d33; border-color:#38bdf8; color:#e0f2fe;" title="${isEn() ? "Current example" : "Современный пример"}">⚽ ${ex}</span>`
    ),
    ...legList.map(
      (ex) => `<span class="club-pill" style="background:rgba(245,158,11,0.14); border-color:#f59e0b; color:#fde68a;" title="${isEn() ? "Football legend" : "Легенда футбола"}">🏆 ${ex}</span>`
    ),
  ].join("");

  $("btnDeleteRole").classList.toggle("hidden", !(d.custom || d.override));
  $("btnDeleteRole").textContent = d.custom
    ? (isEn() ? "Delete Profile" : "Удалить профиль")
    : (isEn() ? "Reset to Default" : "Сбросить к стандарту");

  const weightsArr = Object.entries(d.weights || {}).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]));
  $("reWeightsBody").innerHTML = weightsArr
    .map(
      ([attr, w]) => `
      <tr>
        <td>${fmtAttrLbl(attr)}</td>
        <td><input type="number" step="0.01" value="${w}" style="width:82px;" onchange="updateDraftWeight('${attr}', this.value)" /></td>
        <td><button class="btn btn-sm" onclick="removeDraftWeight('${attr}')">✕</button></td>
      </tr>`
    )
    .join("");

  const thrRows = [];
  for (const [attr, v] of Object.entries(d.min_thresholds || {})) thrRows.push({ attr, op: "min", val: v });
  for (const [attr, v] of Object.entries(d.max_thresholds || {})) thrRows.push({ attr, op: "max", val: v });
  $("reThresholdsBody").innerHTML = thrRows.length
    ? thrRows
        .map(
          (t) => `
        <tr>
          <td>${fmtAttrLbl(t.attr)}</td>
          <td>${t.op === "min" ? T("optMin") : T("optMax")}</td>
          <td><input type="number" min="1" max="20" value="${t.val}" style="width:68px;" onchange="updateDraftThr('${t.op}', '${t.attr}', this.value)" /></td>
          <td><button class="btn btn-sm" onclick="removeDraftThr('${t.op}', '${t.attr}')">✕</button></td>
        </tr>`
        )
        .join("")
    : `<tr><td colspan="4" class="muted">${isEn() ? "No mandatory criteria set" : "Обязательные критерии не заданы"}</td></tr>`;
}

window.updateDraftWeight = (attr, val) => { state.editRoleDraft.weights[attr] = Number(val); };
window.removeDraftWeight = (attr) => { delete state.editRoleDraft.weights[attr]; renderRoleEditorForm(); };
window.updateDraftThr = (op, attr, val) => {
  const map = op === "min" ? state.editRoleDraft.min_thresholds : state.editRoleDraft.max_thresholds;
  map[attr] = Number(val);
};
window.removeDraftThr = (op, attr) => {
  const map = op === "min" ? state.editRoleDraft.min_thresholds : state.editRoleDraft.max_thresholds;
  delete map[attr];
  renderRoleEditorForm();
};

async function saveRoleProfile() {
  const d = state.editRoleDraft;
  const key = $("reKey").value.trim().toUpperCase();
  if (!key) return;
  const res = await api("/api/roles/save", {
    method: "POST",
    body: JSON.stringify({
      role_key: key,
      name: $("reNameRu").value.trim() || key,
      name_ru: $("reNameRu").value.trim() || key,
      category: $("reCategory").value,
      description: $("reDesc").value.trim(),
      how_plays: $("reHowPlays").value.trim(),
      real_examples: $("reExamples").value
        .split(",")
        .map((x) => x.trim())
        .filter(Boolean),
      legend_examples: $("reLegends").value
        .split(",")
        .map((x) => x.trim())
        .filter(Boolean),
      weights: d.weights,
      min_thresholds: d.min_thresholds,
      max_thresholds: d.max_thresholds,
    }),
  });
  state.meta.role_profiles = res.role_profiles;
  state.activeRoleKey = res.role_key;
  selectRoleInExplorer(res.role_key);
  setBanner(`Профиль роли «${res.role_key}» сохранён.`);
  setTimeout(() => setBanner("", false), 3000);
  runAnalyzeTactic();
}

async function deleteRoleProfile() {
  const key = state.activeRoleKey;
  const res = await api(`/api/roles/${encodeURIComponent(key)}`, { method: "DELETE" });
  state.meta.role_profiles = res.role_profiles;
  state.activeRoleKey = res.role_profiles[key] ? key : "OCB";
  selectRoleInExplorer(state.activeRoleKey);
  runAnalyzeTactic();
}

async function showFilterCard() {
  const key = state.activeRoleKey;
  const card = await api(
    `/api/roles/${encodeURIComponent(key)}/export-filter?use_hidden=${state.useHidden}&weight_model=${state.weightModel}`
  );
  state.lastFilterCard = card;
  $("filterCardPre").textContent = card.text;
  $("filterCardBox").classList.remove("hidden");
}

// --- SHORTLIST ---
async function loadShortlist() {
  try {
    const res = await api(`/api/shortlist?use_hidden=${state.useHidden}&weight_model=${state.weightModel}`);
    state.shortlistItems = res.items || [];
    state.shortlistKeys = new Set(res.keys || []);
    updateShortlistBadge();
    renderShortlistTable();
  } catch {}
}

function renderShortlistTable() {
  const tbody = $("shortlistTableBody");
  if (!state.shortlistItems.length) {
    tbody.innerHTML = `<tr><td colspan="15" class="muted">${isEn() ? "Shortlist is empty. Click ★ on any player in Scouting or Top Upgrades." : "Шортлист пуст. Нажми ★ на любом игроке во вкладке «Скаутинг» или «Рекомендации»."}</td></tr>`;
    return;
  }
  tbody.innerHTML = state.shortlistItems
    .map((p, idx) => {
      const ts = p.transfer_score;
      return `
        <tr>
          <td><strong>${p.name}</strong></td>
          <td class="muted" style="font-size:11.5px;">${p.unique_id ?? "-"} ${p.matched_by === "unique_id" ? '<span class="thr-ok">✓</span>' : ""}</td>
          <td class="muted">${p.club_name}</td>
          <td>${p.age ?? "-"}</td>
          <td><strong>${fmtRoleShortRu(p.target_role)}</strong> <span class="muted">(${fmtSlotLabelRu(p.target_slot_label)})</span></td>
          <td><span class="tscore-badge ${ratingClass(ts ? ts.total : 0)}">${ts ? ts.total.toFixed(1) : "-"}</span></td>
          <td>${p.rating ? `<span class="p-score ${ratingClass(p.rating)}">${p.rating.toFixed(1)}</span>` : "-"}</td>
          <td>${renderLeagueRule(p.league_rule)}</td>
          <td>${renderInterest(p.interest)}</td>
          <td>${renderAffordability(p.affordability)}</td>
          <td><strong>${fmtMoney(p.transfer_value)}</strong></td>
          <td class="muted">${fmtWage(p.wage)}</td>
          <td class="muted">${p.contract_end || "-"}</td>
          <td><input type="text" value="${(p.note || "").replace(/"/g, "&quot;")}" placeholder="${isEn() ? "Note..." : "Заметка..."}" style="width:140px;" onchange="saveShortlistNote(${idx}, this.value)" /></td>
          <td style="display:flex; gap:4px;">
            ${p.found_in_save ? `<button class="btn btn-sm" onclick="compareShortlistItem(${idx})">${isEn() ? "View" : "Сравн."}</button>` : ""}
            <button class="btn btn-sm" onclick="removeShortlistItem('${p.key}')">✕</button>
          </td>
        </tr>`;
    })
    .join("");
}

window.saveShortlistNote = async function (idx, note) {
  const p = state.shortlistItems[idx];
  if (!p) return;
  await api("/api/shortlist/add", {
    method: "POST",
    body: JSON.stringify({
      unique_id: p.unique_id,
      uid: p.uid,
      name: p.name,
      club_name: p.club_name,
      target_role: p.target_role,
      target_slot_label: p.target_slot_label,
      target_ip_pos: p.target_ip_pos,
      target_oop_pos: p.target_oop_pos,
      note,
    }),
  });
};

window.removeShortlistItem = async function (key) {
  const out = await api(`/api/shortlist/${encodeURIComponent(key)}`, { method: "DELETE" });
  state.shortlistKeys = new Set(out.keys);
  state.shortlistItems = out.items;
  updateShortlistBadge();
  renderShortlistTable();
  if (state.lastScoutResponse) renderScoutTable(state.lastScoutResponse);
  if (state.lastPriorityRecs) renderPriorityRecs(state.lastPriorityRecs);
};

window.compareShortlistItem = function (idx) {
  const p = state.shortlistItems[idx];
  if (!p || !p.uid) return;
  openPlayerModal(p.uid, p.target_role, p.target_ip_pos, p.target_oop_pos, null, [], "profile");
};

// --- TACTIC EDITOR ---
function openEditor() {
  if (!state.currentTactic || !state.meta) return;
  $("editTacticName").value = state.currentTactic.name;
  const positions = state.meta.positions;
  const roles = Object.values(state.meta.role_profiles);

  $("editorRows").innerHTML = state.currentTactic.slots
    .map((s, i) => {
      const posOpts = (selVal) =>
        positions.map((p) => `<option value="${p}" ${p === selVal ? "selected" : ""}>${fmtPosRu(p)}</option>`).join("");
      const sideOpts = (isEn() ? [["L", "L"], ["C", "C"], ["R", "R"]] : [["L", "Л"], ["C", "Ц"], ["R", "П"]])
        .map(([sd, lbl]) => `<option value="${sd}" ${(s.ip_side || "C") === sd ? "selected" : ""}>${lbl}</option>`)
        .join("");
      const roleOpts = roles
        .map((r) => `<option value="${r.key}" ${r.key === s.role_profile ? "selected" : ""}>${fmtRoleShortRu(r.key)} - ${fmtRoleCleanRu(r.key, r.name_ru)}</option>`)
        .join("");

      return `
        <tr>
          <td>${s.number}</td>
          <td><select data-i="${i}" data-f="ip_pos">${posOpts(s.ip_pos)}</select></td>
          <td><select data-i="${i}" data-f="ip_side">${sideOpts}</select></td>
          <td><select data-i="${i}" data-f="oop_pos">${posOpts(s.oop_pos)}</select></td>
          <td><select data-i="${i}" data-f="role_profile">${roleOpts}</select></td>
        </tr>`;
    })
    .join("");
  $("editorModal").classList.add("open");
}

async function applyEditor() {
  const edited = structuredClone(state.currentTactic);
  edited.name = $("editTacticName").value.trim() || "Custom Tactic";
  edited.id = `custom_${Date.now()}`;
  edited.source = "custom";

  document.querySelectorAll("#editorRows select").forEach((sel) => {
    const i = Number(sel.dataset.i);
    const f = sel.dataset.f;
    edited.slots[i][f] = sel.value;
  });
  for (const s of edited.slots) {
    const sideSuffix =
      ["DC", "DM", "MC", "AMC", "ST"].includes(s.ip_pos) && s.ip_side !== "C"
        ? ` (${s.ip_side})`
        : "";
    s.slot_label = s.oop_pos !== s.ip_pos ? `${s.ip_pos}${sideSuffix} / ${s.oop_pos}` : `${s.ip_pos}${sideSuffix}`;
    s.oop_side = s.ip_side;
  }

  const saved = await api("/api/save-tactic", {
    method: "POST",
    body: JSON.stringify({ tactic: edited }),
  });
  state.meta.custom_tactics = saved.custom_tactics;
  state.currentTactic = saved.custom_tactics.find((t) => t.id === edited.id) || edited;
  rebuildTacticsCatalog();
  $("editorModal").classList.remove("open");
  runAnalyzeTactic();
}

function setToggleGroup(activeId, groupIds) {
  for (const id of groupIds) {
    $(id).classList.toggle("btn-primary", id === activeId);
  }
}

// --- TAB 7: MANAGER JOB MARKET ---
async function loadJobMarket(forceRefresh = false) {
  if (!state.saveState) return;
  const grid = $("jobMarketGrid");
  const btn = $("btnRefreshJobs");
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = `<span class="loader"></span> ${isEn() ? "Scanning save..." : "Сканирую сейв..."}`;
  }
  if (grid && (!state.jobMarket || forceRefresh)) {
    grid.innerHTML = `<div class="panel muted" style="grid-column:1/-1; text-align:center; padding:30px;"><span class="loader"></span> ${isEn() ? "Scanning vacancies, league tables, trophies and finances from save..." : "Сканирую вакансии, таблицы и финансы клубов из сейва..."}</div>`;
  }
  try {
    const lang = isEn() ? "en" : "ru";
    const data = await api(`/api/job-market?refresh=${forceRefresh ? "true" : "false"}&lang=${lang}`);
    state.jobMarket = data;

    // Populate country filter
    const sel = $("jobCountryFilter");
    if (sel) {
      const prev = state.jobFilters.country;
      const validPrev = data.countries.includes(prev) ? prev : "ALL";
      state.jobFilters.country = validPrev;
      sel.innerHTML = `<option value="ALL">${T("optAllCountries")} (${data.countries.length})</option>` +
        data.countries.map((c) => `<option value="${c}" ${c === validPrev ? "selected" : ""}>${c}</option>`).join("");
    }
    if ($("jmCntVacant")) $("jmCntVacant").textContent = data.vacant_count;
    if ($("jmCntHot")) $("jmCntHot").textContent = data.hotseat_count;
    const badge = $("jobsVacantBadge");
    if (badge) {
      badge.textContent = data.vacant_count;
      badge.classList.toggle("hidden", data.vacant_count === 0);
    }
    if ($("jobMarketSubtitle")) {
      $("jobMarketSubtitle").innerHTML = isEn()
        ? `Generated from save on <strong>${data.game_date || "-"}</strong> · ` +
          `<strong>${data.vacant_count}</strong> open vacancies (trophy history & crises parsed live from save)` +
          (data.managed_club_name ? ` · Current club: <strong>${data.managed_club_name}</strong> (Rep ${data.managed_club_rep})` : "")
        : `Сгенерировано по сейву на <strong>${data.game_date || "-"}</strong> · ` +
          `<strong>${data.vacant_count}</strong> свободных вакансий (история трофеев и кризисы читаются напрямую из сейва)` +
          (data.managed_club_name ? ` · Текущий клуб: <strong>${data.managed_club_name}</strong> (реп. ${data.managed_club_rep})` : "");
    }
    renderJobSpotlights();
    renderJobMarket();
  } catch (e) {
    if (grid) grid.innerHTML = `<div class="panel muted" style="grid-column:1/-1;">${isEn() ? "Error loading Save Ideas" : "Ошибка загрузки биржи работы"}: ${e.message}</div>`;
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = T("btnRefreshJobs");
    }
  }
}

window.openJobStarPlayer = function (uid, firstPos) {
  const pos = firstPos || "MC";
  const roleMap = {
    GK: "BPGK", DC: "BPD", DL: "FB", DR: "FB", WBL: "WB", WBR: "WB",
    DM: "DM", ML: "W_HYBRID", MR: "W_HYBRID", MC: "CM",
    AML: "IF", AMR: "IF", AMC: "AM", ST: "CF", STC: "CF",
  };
  const rk = roleMap[pos] || "CM";
  openPlayerModal(uid, rk, pos === "STC" ? "ST" : pos, pos === "STC" ? "ST" : pos, null, [], "profile", null);
};

function fmtSignedMoney(v) {
  if (v === null || v === undefined) return "-";
  const sign = v < 0 ? "−" : v > 0 ? "+" : "";
  const av = Math.abs(v);
  if (av >= 1_000_000) return `${sign}€${(av / 1_000_000).toFixed(1)}M`;
  if (av >= 1_000) return `${sign}€${Math.round(av / 1_000)}K`;
  return `${sign}€${av}`;
}

function fmtBalanceMoney(v) {
  if (v === null || v === undefined) return "-";
  const sign = v < 0 ? "−" : "";
  const av = Math.abs(v);
  if (av >= 1_000_000) return `${sign}€${(av / 1_000_000).toFixed(1)}M`;
  if (av >= 1_000) return `${sign}€${Math.round(av / 1_000)}K`;
  return `${sign}€${av}`;
}

window.focusJobCard = function (clubUid, isVacant) {
  const mode = isVacant ? "vacant" : "hotseat";
  state.jobFilters.mode = mode;
  state.jobFilters.arch = "ALL";
  state.jobFilters.country = "ALL";
  state.jobFilters.query = "";
  if ($("jobSearch")) $("jobSearch").value = "";
  if ($("jobCountryFilter")) $("jobCountryFilter").value = "ALL";
  document.querySelectorAll("#jobModeBtns button").forEach((b) => b.classList.toggle("active", b.dataset.jmode === mode));
  document.querySelectorAll("#jobArchPills button").forEach((b) => b.classList.toggle("btn-primary", b.dataset.jarch === "ALL"));
  renderJobSpotlights();
  renderJobMarket();
  const card = document.querySelector(`.job-card[data-club-uid="${clubUid}"]`);
  if (card) {
    card.scrollIntoView({ behavior: "smooth", block: "center" });
    card.classList.add("job-card-flash");
    setTimeout(() => card.classList.remove("job-card-flash"), 1600);
  }
};

const JOB_SVG_PATHS = {
  briefcase: `<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>`,
  clock: `<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>`,
  landmark: `<line x1="3" y1="22" x2="21" y2="22"/><line x1="6" y1="18" x2="6" y2="11"/><line x1="10" y1="18" x2="10" y2="11"/><line x1="14" y1="18" x2="14" y2="11"/><line x1="18" y1="18" x2="18" y2="11"/><polygon points="12 2 20 7 4 7"/>`,
  wallet: `<polyline points="23 18 13.5 8.5 8.5 13.5 1 6"/><polyline points="17 18 23 18 23 12"/>`,
  shield: `<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>`,
  trophy: `<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>`,
  youth: `<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><line x1="19" y1="8" x2="19" y2="14"/><line x1="22" y1="11" x2="16" y2="11"/>`,
  academy: `<path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>`,
  users: `<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>`,
  bolt: `<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>`,
  info: `<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>`,
  trend: `<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>`,
  compass: `<circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>`,
};

function jobIconSvg(key, size = 13) {
  const path = JOB_SVG_PATHS[key] || JOB_SVG_PATHS.compass;
  return `<span class="ui-ic" aria-hidden="true"><svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${path}</svg></span>`;
}

function renderJobSpotlights() {
  const wrap = $("jobSpotlightsWrap");
  const row = $("jobSpotlightsRow");
  const titleEl = $("jobSpotlightsTitle");
  const isHot = state.jobFilters.mode === "hotseat";
  const spots = isHot
    ? (state.jobMarket?.spotlights_hotseat || [])
    : (state.jobMarket?.spotlights_vacant || state.jobMarket?.spotlights || []);
  if (!wrap || !row) return;
  if (titleEl) {
    titleEl.innerHTML = isHot
      ? `${jobIconSvg("clock", 15)} ${T("spotTitleHot")}`
      : `${jobIconSvg("briefcase", 15)} ${T("spotTitleVacant")}`;
  }
  if (!spots.length) {
    wrap.classList.add("hidden");
    return;
  }
  wrap.classList.remove("hidden");
  row.innerHTML = spots
    .map(
      (s) => `
      <div class="job-spot-card" onclick="focusJobCard(${s.club_uid}, ${Boolean(s.is_vacant)})">
        <div class="job-spot-top">
          <span class="tag tag-${s.tag_type}">${jobIconSvg(s.icon, 12)} ${s.label}</span>
          <span class="${s.is_vacant ? "job-spot-open" : "job-spot-hot"}" style="font-size:10.5px; font-weight:700;">
            <span class="status-dot ${s.is_vacant ? "status-dot-green" : "status-dot-amber"}"></span>
            ${s.is_vacant ? T("spotStatusOpen") : T("spotStatusHot")}
          </span>
        </div>
        <div class="job-spot-club">${s.club_name} <span class="muted" style="font-size:11.5px; font-weight:500;">(${s.country})</span></div>
        <div class="job-spot-desc">${s.summary}</div>
      </div>`
    )
    .join("");
}

function renderJobMarket() {
  const grid = $("jobMarketGrid");
  const data = state.jobMarket;
  if (!grid || !data) return;

  const f = state.jobFilters;
  const q = (f.query || "").trim().toLowerCase();

  let list = data.entries.filter((e) => {
    if (f.mode === "hotseat") {
      if (e.is_vacant) return false;
    } else {
      if (!e.is_vacant) return false;
    }
    if (f.arch === "sleeping_giant") {
      if (e.archetype.key !== "sleeping_giant" && !e.historic_glory) return false;
    } else if (f.arch !== "ALL" && e.archetype.key !== f.arch) {
      return false;
    }
    if (f.country !== "ALL" && e.country !== f.country) return false;
    if (q) {
      const hay = `${e.club_name} ${e.club_full_name} ${e.country} ${e.archetype.title} ${e.pitch} ${e.historic_glory?.badge || ""} ${e.historic_glory?.summary || ""}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (f.sort === "rep") {
    list.sort((a, b) => b.reputation - a.reputation);
  } else if (f.sort === "debt") {
    list.sort((a, b) => (a.finances.balance ?? 9e12) - (b.finances.balance ?? 9e12));
  } else if (f.sort === "recent") {
    list.sort((a, b) => String(b.vacant_since || "0000").localeCompare(String(a.vacant_since || "0000")) || b.reputation - a.reputation);
  } else if (f.sort === "difficulty") {
    list.sort((a, b) => b.difficulty - a.difficulty || b.story_score - a.story_score);
  } else {
    list.sort((a, b) => b.story_score - a.story_score || b.reputation - a.reputation);
  }

  if (!list.length) {
    const otherTabName = f.mode === "hotseat" ? `«${T("subtabVacant")}»` : `«${T("subtabHotseat")}»`;
    grid.innerHTML = `<div class="panel muted" style="grid-column:1/-1; text-align:center; padding:26px;">${isEn() ? `No matching challenges in this tab. Try resetting the concept filter or switching to ${otherTabName}.` : `По выбранным фильтрам в этой вкладке ничего не найдено. Попробуйте сбросить фильтр концепции или переключиться на вкладку ${otherTabName}.`}</div>`;
    return;
  }

  const formDot = (res) => {
    if (res === "W") return `<span class="form-dot form-w" title="${isEn() ? "Win" : "Победа"}">${T("formW")}</span>`;
    if (res === "D") return `<span class="form-dot form-d" title="${isEn() ? "Draw" : "Ничья"}">${T("formD")}</span>`;
    return `<span class="form-dot form-l" title="${isEn() ? "Loss" : "Поражение"}">${T("formL")}</span>`;
  };

  grid.innerHTML = list
    .map((e) => {
      const t = e.table;
      const fin = e.finances;
      const sq = e.squad;
      const starsStr = "★".repeat(e.difficulty) + "☆".repeat(5 - e.difficulty);
      const statusBadge = e.is_vacant
        ? `<span class="job-status-vacant"><span class="status-dot status-dot-green"></span> ${T("jobVacantBadge")}${e.vacant_since ? ` ${isEn() ? "since" : "с"} ${e.vacant_since}` : ""}</span>`
        : `<span class="job-status-hot"><span class="status-dot status-dot-amber"></span> ${T("jobHotBadge")}${e.current_manager ? ` · ${e.current_manager}` : ""}</span>`;

      const balCls = fin.balance !== null && fin.balance < 0 ? "delta-neg" : fin.balance !== null && fin.balance >= 15_000_000 ? "delta-pos" : "";
      const posDanger = t && t.position >= t.league_size - 2 ? "delta-neg" : t && t.position <= 4 ? "delta-pos" : "";
      const delta12 = fin.balance_delta_12m;
      const delta12Html =
        delta12 !== null && Math.abs(delta12) >= 500_000
          ? `<div class="muted" style="font-size:10.5px;">${T("jobYearDelta")}: <span class="${delta12 < 0 ? "delta-neg" : "delta-pos"}">${fmtSignedMoney(delta12)}</span></div>`
          : "";

      const lastPosTxt =
        t && t.last_position && t.last_position <= t.league_size
          ? (isEn() ? ` · prev: #${t.last_position}` : ` · прошл. сез.: ${t.last_position}-е`)
          : "";
      const tableCell = t
        ? `<div class="jk-val ${posDanger}">${t.position} / ${t.league_size}</div>
           <div class="jk-sub">${t.points} ${isEn() ? "pts" : "очк."} (${t.played} ${isEn() ? "GP" : "игр"}${lastPosTxt})</div>
           ${t.form.length ? `<div class="form-dots">${t.form.map(formDot).join("")}</div>` : ""}`
        : `<div class="jk-val muted">-</div><div class="jk-sub">${isEn() ? "Inactive league" : "Лига вне активного обзора"}</div>`;

      const hooksHtml = (e.hooks || []).length
        ? `<div class="job-hooks">${e.hooks
            .map((h) => `<span class="tag tag-${h.type}">${h.icon ? `${jobIconSvg(h.icon, 12)} ` : ""}${h.text}</span>`)
            .join("")}</div>`
        : "";

      const starsHtml = sq.stars.length
        ? sq.stars
            .map((st) => {
              const posTxt = fmtPositionsRu(st.positions);
              return `<button type="button" class="job-star-chip" onclick="openJobStarPlayer(${st.uid}, '${st.positions[0] || "MC"}')">${st.name} <span class="muted">(${st.age} ${T("ageUnit")} · ${posTxt})</span></button>`;
            })
            .join("")
        : `<span class="muted" style="font-size:11.5px;">${isEn() ? "Squad outside active pool" : "Состав вне активного пула"}</span>`;

      return `
        <div class="job-card ${e.is_vacant ? "vacant" : "hotseat"}" data-club-uid="${e.club_uid}">
          <div class="job-card-top">
            <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
              ${statusBadge}
              <span class="tag tag-${e.archetype.color}">${jobIconSvg(e.archetype.icon, 12)} ${e.archetype.title}</span>
              <span class="tag tag-${e.step_type}">${e.step_label}</span>
            </div>
            <div class="job-diff" title="${isEn() ? "Difficulty" : "Сложность"}: ${e.difficulty}/5 · ${T("jobStory")}: ${e.story_score}/100">
              <span style="color:#e5a93c;">${starsStr}</span>
            </div>
          </div>

          <div class="job-club-row">
            <div>
              <div class="job-club-name">${e.club_name}</div>
              <div class="muted" style="font-size:12px;">${e.country} · ${T("jobRep")} <strong>${e.reputation}</strong>${e.club_full_name && e.club_full_name !== e.club_name ? ` · ${e.club_full_name}` : ""}</div>
            </div>
            <span class="tscore-badge ${ratingClass(e.story_score)}">${T("jobStory")} ${e.story_score}</span>
          </div>

          ${hooksHtml}

          <div class="job-kpi-strip">
            <div class="jk-box">
              <div class="jk-lbl">${T("jobTable")}</div>
              ${tableCell}
            </div>
            <div class="jk-box">
              <div class="jk-lbl">${T("jobBalance")}</div>
              <div class="jk-val ${balCls}">${fmtBalanceMoney(fin.balance)}</div>
              ${delta12Html}
            </div>
            <div class="jk-box">
              <div class="jk-lbl">${T("jobBudgets")}</div>
              <div class="jk-val">${fin.transfer_budget !== null ? fmtBalanceMoney(fin.transfer_budget) : "-"}</div>
              <div class="jk-sub">${T("jobFreeWage")}: ${fin.free_wage !== null ? `${fmtSignedMoney(fin.free_wage)}${T("wageShort")}` : "-"}</div>
            </div>
            <div class="jk-box">
              <div class="jk-lbl">${T("jobSquadBase")}</div>
              <div class="jk-val">${sq.avg_age ? `${sq.avg_age} ${T("ageUnit")}` : "-"} <span class="muted" style="font-size:11px;">(${sq.size} ${isEn() ? "pl." : "игр."})</span></div>
              <div class="jk-sub">${T("jobAcademy")}: ${sq.academy ?? "-"}/20${sq.expiring_6m ? ` · ${sq.expiring_6m} ${isEn() ? "exp." : "ист. контр."}` : sq.u21_prospects ? ` · U21: ${sq.u21_prospects}` : ""}</div>
            </div>
          </div>

          <div class="job-why">
            <div class="job-why-title">${jobIconSvg("info", 13)} ${T("jobWhyTitle")}</div>
            <div class="job-pitch-text">${e.why_interesting}</div>
          </div>

          ${e.historic_glory
            ? `<div class="job-glory">
                 <div class="job-glory-title">${jobIconSvg("trophy", 13)} ${T("jobGloryTitle")} · ${e.historic_glory.badge}</div>
                 <div class="job-pitch-text">${e.historic_glory.summary}</div>
               </div>`
            : ""}

          <div class="job-pitch">
            <div class="job-pitch-title">${T("jobPitchTitle")}</div>
            <div class="job-pitch-text">${e.pitch}</div>
          </div>

          <div class="job-obj">
            <div class="job-pitch-title">${T("jobObjTitle")}</div>
            <ul>${e.objectives.map((o) => `<li>${o}</li>`).join("")}</ul>
          </div>

          <div class="job-stars-row">
            <span class="muted" style="font-size:11px; font-weight:700; text-transform:uppercase;">${T("jobLeaders")}</span>
            <div style="display:flex; gap:5px; flex-wrap:wrap;">${starsHtml}</div>
          </div>
        </div>
      `;
    })
    .join("");
}

function switchTab(tabName) {
  if (tabName === "recs") {
    switchTab("scout");
    setScoutSubtab("recs", true);
    return;
  }
  document.querySelectorAll(".tab-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${tabName}`);
  });
  if (tabName === "scout" && state.analysis) {
    if (state.scoutSubtab === "recs") {
      if (!state.lastPriorityRecs) runPriorityRecs();
    } else if (!state.lastScoutResponse) {
      runScout();
    }
  }
  if (tabName === "shortlist") {
    loadShortlist();
  }
  if (tabName === "jobs" && !state.jobMarket && state.saveState) {
    loadJobMarket(false);
  }
}

// Event bindings
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.onclick = () => switchTab(btn.dataset.tab);
});
document.querySelectorAll("#scoutSubtabs button").forEach((btn) => {
  btn.onclick = () => setScoutSubtab(btn.dataset.smode, true);
});

$("btnLoadSave").onclick = loadSelectedSave;
$("chkHidden").onchange = (e) => {
  setShowHidden(e.target.checked);
};
$("fShowHidden").onchange = (e) => {
  setShowHidden(e.target.checked);
};
$("chkModalHidden").onchange = (e) => {
  setShowHidden(e.target.checked);
};
$("chkRolesInTactic").onchange = (e) => {
  state.rolesOnlyInTactic = e.target.checked;
  renderRoleExplorerList(true);
};
$("modelSelect").onchange = (e) => {
  state.weightModel = e.target.value;
  state.lastScoutResponse = null;
  state.lastPriorityRecs = null;
  runAnalyzeTactic();
  loadShortlist();
};
$("chkIncludeYouth").onchange = (e) => {
  state.includeYouth = e.target.checked;
  runAnalyzeTactic();
};
$("tacticSelect").onchange = (e) => {
  if (e.target.value) selectTacticById(e.target.value);
};

// Tab 1 pitch toggles (Tab 1 always shows live starting XI from save)
const tab1Phases = ["btnPhaseIP", "btnPhaseOOP", "btnPhaseComb"];
$("btnPhaseIP").onclick = () => { state.phase = "ip"; setToggleGroup("btnPhaseIP", tab1Phases); renderTab1Pitch(); };
$("btnPhaseOOP").onclick = () => { state.phase = "oop"; setToggleGroup("btnPhaseOOP", tab1Phases); renderTab1Pitch(); };
$("btnPhaseComb").onclick = () => { state.phase = "combined"; setToggleGroup("btnPhaseComb", tab1Phases); renderTab1Pitch(); };

// Tab 2 pitch toggles (reset manual swaps cleanly when changing base mode)
const squadPhases = ["btnSquadPhaseIP", "btnSquadPhaseOOP", "btnSquadPhaseComb"];
$("btnSquadPhaseIP").onclick = () => { state.squadPhase = "ip"; setToggleGroup("btnSquadPhaseIP", squadPhases); renderSquadPitch(); };
$("btnSquadPhaseOOP").onclick = () => { state.squadPhase = "oop"; setToggleGroup("btnSquadPhaseOOP", squadPhases); renderSquadPitch(); };
$("btnSquadPhaseComb").onclick = () => { state.squadPhase = "combined"; setToggleGroup("btnSquadPhaseComb", squadPhases); renderSquadPitch(); };

const squadModes = ["btnSquadModeStrict", "btnSquadModeRetrain", "btnSquadModeCur"];
$("btnSquadModeStrict").onclick = () => { state.squadPitchMode = "strict"; state.squadOverrides = {}; closePitchSwapPopover(); setToggleGroup("btnSquadModeStrict", squadModes); renderSquadTab(); };
$("btnSquadModeRetrain").onclick = () => { state.squadPitchMode = "retrain"; state.squadOverrides = {}; closePitchSwapPopover(); setToggleGroup("btnSquadModeRetrain", squadModes); renderSquadTab(); };
$("btnSquadModeCur").onclick = () => { state.squadPitchMode = "current"; state.squadOverrides = {}; closePitchSwapPopover(); setToggleGroup("btnSquadModeCur", squadModes); renderSquadTab(); };
if ($("btnResetSquadSwaps")) $("btnResetSquadSwaps").onclick = resetSquadSwaps;
document.addEventListener("click", (e) => {
  const pop = $("pitchSwapPopover");
  if (pop && !pop.classList.contains("hidden") && !pop.contains(e.target)) {
    closePitchSwapPopover();
  }
});

// Tab 3 scout pitch phase toggles
const scoutPhases = ["btnScoutPhaseComb", "btnScoutPhaseIP", "btnScoutPhaseOOP"];
$("btnScoutPhaseComb").onclick = () => { state.scoutPhase = "combined"; setToggleGroup("btnScoutPhaseComb", scoutPhases); renderScoutSlotStrip(); };
$("btnScoutPhaseIP").onclick = () => { state.scoutPhase = "ip"; setToggleGroup("btnScoutPhaseIP", scoutPhases); renderScoutSlotStrip(); };
$("btnScoutPhaseOOP").onclick = () => { state.scoutPhase = "oop"; setToggleGroup("btnScoutPhaseOOP", scoutPhases); renderScoutSlotStrip(); };

// Scout & Priority Recs events (instant auto-refresh on filter checkboxes & selects)
$("btnRunScout").onclick = runScout;
$("fQuery").onkeydown = (e) => { if (e.key === "Enter") runScout(); };
[
  "fRespectLeague",
  "fFreeTransfer",
  "fOnlyHG",
  "fOnlyUpgrades",
  "fRealistic",
  "fAffordable",
  "fStrictThresholds",
  "fRetrain",
  "fNoLoan",
  "fContract",
].forEach((id) => {
  if ($(id)) $(id).onchange = () => runScout();
});
if ($("fSort")) {
  $("fSort").onchange = () => {
    state.scoutTableSort = { key: null, dir: "desc" };
    runScout();
  };
}
[
  "recRespectLeague",
  "recRealistic",
  "recRetrain",
  "recNumSlots",
  "recPerSlot",
].forEach((id) => {
  if ($(id)) $(id).onchange = () => runPriorityRecs();
});
$("btnBudgetFill").onclick = () => {
  const b = state.saveState?.managed_club?.transfer_budget_remaining;
  if (b !== null && b !== undefined) {
    $("fMaxPrice").value = (b / 1_000_000).toFixed(1);
    runScout();
  }
};
$("btnWageFill").onclick = () => {
  const w = state.saveState?.managed_club?.free_wage_weekly;
  if (w !== null && w !== undefined) {
    $("fMaxWage").value = Math.round(w / 1_000);
    runScout();
  }
};
$("btnCompareSelected").onclick = () => {
  const res = state.lastScoutResponse;
  if (!res || state.compareSelection.size < 2) return;
  const uids = [...state.compareSelection];
  if (uids.length === 2) {
    // Open sleek FM27 1-vs-1 radar + cards modal directly on Compare tab!
    openPlayerModal(
      uids[0],
      res.role_profile,
      res.slot.ip_pos,
      res.slot.oop_pos,
      res.benchmark_player ? res.benchmark_player.gd : null,
      [uids[1], ...res.results.slice(0, 8).map((x) => x.uid)],
      "compare"
    ).then(() => {
      state.playerModal.compareRightUid = uids[1];
      renderActivePlayerModalTab();
    });
    return;
  }
  if (res.benchmark_player && !state.compareSelection.has(res.benchmark_player.uid)) {
    uids.push(res.benchmark_player.uid);
  }
  openMultiCompareModal(
    uids,
    res.role_profile,
    res.slot.ip_pos,
    res.slot.oop_pos,
    res.benchmark_player ? res.benchmark_player.gd : null
  );
};

// Player Modal internal tabs, Replacement & Shortlist buttons
$("btnModalTabProfile").onclick = () => {
  state.playerModal.mode = "profile";
  renderActivePlayerModalTab();
};
$("btnModalTabCompare").onclick = () => {
  state.playerModal.mode = "compare";
  renderActivePlayerModalTab();
};
$("btnModalFindReplacement").onclick = () => {
  const slotNum = state.playerModal.context?.slotNumber;
  if (slotNum === null || slotNum === undefined) return;
  $("compareModal").classList.remove("open");
  jumpToScout(slotNum);
};
$("btnModalShortlist").onclick = async () => {
  const prof = state.playerModal.profileData;
  if (!prof) return;
  const slotObj = {
    slot_label: prof.oop_pos !== prof.ip_pos ? `${prof.ip_pos} / ${prof.oop_pos}` : prof.ip_pos,
    ip_pos: prof.ip_pos,
    oop_pos: prof.oop_pos,
  };
  await toggleShortlistPlayer(prof.player, prof.role_key, slotObj);
};
$("btnExportScoutCsv").onclick = exportScoutCsv;
$("btnRunPriorityRecs").onclick = runPriorityRecs;

// Role Explorer category filter pills
document.querySelectorAll("#reCatFilters button").forEach((btn) => {
  btn.onclick = () => {
    state.roleCatFilter = btn.dataset.rcat;
    document.querySelectorAll("#reCatFilters button").forEach((b) => {
      b.classList.toggle("btn-primary", b === btn);
    });
    renderRoleExplorerList(true);
  };
});

// Role Explorer events
$("btnNewRole").onclick = () => {
  const base = state.editRoleDraft || state.meta.role_profiles["CM"];
  state.activeRoleKey = "CUSTOM_ROLE";
  state.editRoleDraft = {
    key: "CUSTOM_ROLE",
    name: "Custom Role",
    name_ru: "Мой профиль роли",
    category: base.category || "MID",
    description: "Пользовательский профиль весов и порогов",
    how_plays: base.how_plays || "",
    real_examples: structuredClone(base.real_examples || []),
    legend_examples: structuredClone(base.legend_examples || []),
    custom: true,
    override: false,
    weights: structuredClone(base.weights),
    min_thresholds: structuredClone(base.min_thresholds || {}),
    max_thresholds: structuredClone(base.max_thresholds || {}),
  };
  renderRoleEditorForm();
};
$("btnAddWeight").onclick = () => {
  const attr = $("reAddWeightAttr").value;
  if (!attr) return;
  state.editRoleDraft.weights[attr] = 0.1;
  renderRoleEditorForm();
};
$("btnAddThr").onclick = () => {
  const attr = $("reAddThrAttr").value;
  const op = $("reAddThrOp").value;
  if (!attr) return;
  if (op === "min") state.editRoleDraft.min_thresholds[attr] = 13;
  else state.editRoleDraft.max_thresholds[attr] = 14;
  renderRoleEditorForm();
};
$("btnSaveRole").onclick = saveRoleProfile;
$("btnDeleteRole").onclick = deleteRoleProfile;
$("btnExportFilterCard").onclick = showFilterCard;
$("btnCopyFilterText").onclick = () => {
  if (state.lastFilterCard) navigator.clipboard.writeText(state.lastFilterCard.text);
};
$("btnDownloadFilterJson").onclick = () => {
  if (!state.lastFilterCard) return;
  const blob = new Blob([JSON.stringify(state.lastFilterCard, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `fm27_filter_${state.lastFilterCard.role_key}.json`;
  a.click();
};

// Shortlist events
$("btnRefreshShortlist").onclick = loadShortlist;
$("btnExportShortlistCsv").onclick = () => {
  window.location.href = `/api/shortlist/export-csv?use_hidden=${state.useHidden}&weight_model=${state.weightModel}`;
};

// Job Market events
if ($("btnRefreshJobs")) $("btnRefreshJobs").onclick = () => loadJobMarket(true);
document.querySelectorAll("#jobModeBtns button").forEach((btn) => {
  btn.onclick = () => {
    state.jobFilters.mode = btn.dataset.jmode;
    document.querySelectorAll("#jobModeBtns button").forEach((b) => b.classList.toggle("active", b === btn));
    renderJobSpotlights();
    renderJobMarket();
  };
});
document.querySelectorAll("#jobArchPills button").forEach((btn) => {
  btn.onclick = () => {
    state.jobFilters.arch = btn.dataset.jarch;
    document.querySelectorAll("#jobArchPills button").forEach((b) => b.classList.toggle("btn-primary", b === btn));
    renderJobMarket();
  };
});
if ($("jobCountryFilter")) {
  $("jobCountryFilter").onchange = (e) => {
    state.jobFilters.country = e.target.value;
    renderJobMarket();
  };
}
if ($("jobSortSelect")) {
  $("jobSortSelect").onchange = (e) => {
    state.jobFilters.sort = e.target.value;
    renderJobMarket();
  };
}
if ($("jobSearch")) {
  $("jobSearch").oninput = (e) => {
    state.jobFilters.query = e.target.value;
    renderJobMarket();
  };
}

// Language Switcher (RU | EN)
document.querySelectorAll("#langSwitch .lang-btn").forEach((btn) => {
  btn.onclick = () => setAppLang(btn.dataset.lang);
});

// Modals
$("btnCloseCompare").onclick = () => $("compareModal").classList.remove("open");
$("compareModal").onclick = (e) => { if (e.target === $("compareModal")) $("compareModal").classList.remove("open"); };
$("btnEditTactic").onclick = openEditor;
$("btnCloseEditor").onclick = () => $("editorModal").classList.remove("open");
$("btnApplyEditor").onclick = applyEditor;

init();
