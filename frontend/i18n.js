/* =========================================================================
   FM27 Intelligence - Bilingual i18n Layer (RU / EN)
   Includes exact FM27 English attribute ordering & layout matching in-game UI,
   position/role abbreviations, UI chrome, and Help / Weights guide content.
   ========================================================================= */

window.FM_I18N = (() => {
  let currentLang = localStorage.getItem("fm27_lang") === "en" ? "en" : "ru";

  const POS_RU = {
    GK: "ВР", SW: "ЛБ", DC: "ЗЦ", DL: "ЗЛ", DR: "ЗП",
    WBL: "КЗЛ", WBR: "КЗП", DM: "ОП", ML: "ПЛ", MC: "ПЦ",
    MR: "ПП", AML: "АПЛ", AMC: "АПЦ", AMR: "АПП", ST: "НП", STC: "НП",
  };
  const POS_EN = {
    GK: "GK", SW: "SW", DC: "DC", DL: "DL", DR: "DR",
    WBL: "WBL", WBR: "WBR", DM: "DM", ML: "ML", MC: "MC",
    MR: "MR", AML: "AML", AMC: "AMC", AMR: "AMR", ST: "ST", STC: "ST",
  };

  const ROLE_SHORT_RU = {
    GK: "ВР", BPGK: "ВР-П", NNGK: "НВР",
    CB: "ЦЗ", BPD: "СЗ", OCB: "ФЦЗ", ACB: "ПЦЗ", NCB: "НЦЗ",
    FB: "КЗ", WB: "ФЗ", AWB: "АФЗ", PWB: "СФЗ", IWB: "ИФЗ", W_HYBRID: "ГФ",
    DM: "ОП", ANC: "ЯОП", BWM: "ОП-Р", DLP: "ОПЛ",
    CM: "ЦП", BBM: "БТБ", MPM: "МПЛ", WCM: "Мец",
    W_ATT: "КП", IW: "ИКП", IF: "ИНС", WF: "ФФ",
    AM: "АП", AP: "ВПЛ", SS: "ТФ",
    CF: "ЦФ", ChF: "КФ", POA: "ХИЩ", TF: "ТМ", DLF: "ОФ",
  };
  const ROLE_SHORT_EN = {
    GK: "GK", BPGK: "SK", NNGK: "NNGK",
    CB: "CD", BPD: "BPD", OCB: "WCB", ACB: "ACB", NCB: "NCB",
    FB: "FB", WB: "WB", AWB: "CWB", PWB: "PWB", IWB: "IWB", W_HYBRID: "DW",
    DM: "DM", ANC: "A", BWM: "BWM", DLP: "DLP",
    CM: "CM", BBM: "BBM", MPM: "RPM", WCM: "MEZ",
    W_ATT: "W", IW: "IW", IF: "IF", WF: "WM",
    AM: "AM", AP: "AP", SS: "SS",
    CF: "CF", ChF: "PF", POA: "P", TF: "TF", DLF: "DLF",
  };

  const ROLE_PITCH_RU = {
    GK: "Вратарь", BPGK: "Играющий ВР", NNGK: "Надёжный ВР",
    CB: "Центр. защ.", BPD: "Созид. ЦЗ", OCB: "Фланговый ЦЗ", ACB: "Продвиг. ЦЗ", NCB: "Надёжный ЦЗ",
    FB: "Крайний защ.", WB: "Вингбэк", AWB: "Атак. вингбэк", PWB: "Созид. вингбэк", IWB: "Инверт. ФЗ", W_HYBRID: "Гибрид. фланг",
    DM: "Опорник", ANC: "Якорный ОП", BWM: "Разрушитель", DLP: "Оттянутый ПЛ",
    CM: "Центр. полуз.", BBM: "Бокс-ту-бокс", MPM: "Плеймейкер ЦП", WCM: "Меццала",
    W_ATT: "Вингер", IW: "Инверт. вингер", IF: "Инсайд", WF: "Фланговый ФВ",
    AM: "Атак. полуз.", AP: "Выдв. ПЛ", SS: "Теневой ФВ",
    CF: "Центрфорвард", ChF: "Прессинг-ФВ", POA: "Хищник", TF: "Таргетмен", DLF: "Оттянутый ФВ",
  };
  const ROLE_PITCH_EN = {
    GK: "Goalkeeper", BPGK: "Sweeper Keeper", NNGK: "No-Nonsense GK",
    CB: "Central Defender", BPD: "Ball Playing Def.", OCB: "Wide Centre-Back", ACB: "Adv. Centre-Back", NCB: "No-Nonsense CB",
    FB: "Full-Back", WB: "Wing-Back", AWB: "Complete Wing-Back", PWB: "Playmaking WB", IWB: "Inverted Wing-Back", W_HYBRID: "Wide Midfielder",
    DM: "Defensive Mid", ANC: "Anchor", BWM: "Ball Winning Mid", DLP: "Deep-Lying Playmaker",
    CM: "Central Mid", BBM: "Box-to-Box Mid", MPM: "Roaming Playmaker", WCM: "Mezzala",
    W_ATT: "Winger", IW: "Inverted Winger", IF: "Inside Forward", WF: "Wide Forward",
    AM: "Attacking Mid", AP: "Adv. Playmaker", SS: "Shadow Striker",
    CF: "Complete Forward", ChF: "Pressing Forward", POA: "Poacher", TF: "Target Forward", DLF: "Deep-Lying Forward",
  };

  const ATTR_EN = {
    corners: "Corners", crossing: "Crossing", dribbling: "Dribbling", finishing: "Finishing",
    first_touch: "First Touch", free_kick_taking: "Free Kick Taking", heading: "Heading",
    long_shots: "Long Shots", long_throws: "Long Throws", marking: "Marking",
    passing: "Passing", penalty_taking: "Penalty Taking", tackling: "Tackling", technique: "Technique",
    aggression: "Aggression", anticipation: "Anticipation", bravery: "Bravery", composure: "Composure",
    concentration: "Concentration", decisions: "Decisions", determination: "Determination", flair: "Flair",
    leadership: "Leadership", off_the_ball: "Off The Ball", positioning: "Positioning",
    teamwork: "Teamwork", vision: "Vision", work_rate: "Work Rate",
    acceleration: "Acceleration", agility: "Agility", balance: "Balance", jumping_reach: "Jumping Reach",
    natural_fitness: "Natural Fitness", pace: "Pace", stamina: "Stamina", strength: "Strength",
    aerial_reach: "Aerial Reach", command_of_area: "Command of Area", communication: "Communication",
    eccentricity: "Eccentricity", handling: "Handling", kicking: "Kicking", one_on_ones: "One on Ones",
    punching: "Punching", reflexes: "Reflexes", rushing_out: "Rushing Out", throwing: "Throwing",
    pressure: "Pressure", important_matches: "Important Matches", consistency: "Consistency",
    professionalism: "Professionalism", ambition: "Ambition", dirtiness: "Dirtiness",
    injury_proneness: "Injury Proneness",
  };

  // Exact FM27 English Player Card attribute layout (alphabetical per group, matching screenshot!)
  const FM_GROUPS_OUTFIELD_EN = {
    col1: [
      {
        title: "Technical",
        attrs: [
          ["crossing", "Crossing"],
          ["dribbling", "Dribbling"],
          ["finishing", "Finishing"],
          ["first_touch", "First Touch"],
          ["heading", "Heading"],
          ["long_shots", "Long Shots"],
          ["marking", "Marking"],
          ["passing", "Passing"],
          ["tackling", "Tackling"],
          ["technique", "Technique"],
        ],
      },
      {
        title: "Set Pieces",
        attrs: [
          ["corners", "Corners"],
          ["free_kick_taking", "Free Kick Taking"],
          ["long_throws", "Long Throws"],
          ["penalty_taking", "Penalty Taking"],
        ],
      },
    ],
    col2: [
      {
        title: "Mental",
        attrs: [
          ["aggression", "Aggression"],
          ["anticipation", "Anticipation"],
          ["bravery", "Bravery"],
          ["composure", "Composure"],
          ["concentration", "Concentration"],
          ["decisions", "Decisions"],
          ["determination", "Determination"],
          ["flair", "Flair"],
          ["leadership", "Leadership"],
          ["off_the_ball", "Off The Ball"],
          ["positioning", "Positioning"],
          ["teamwork", "Teamwork"],
          ["vision", "Vision"],
          ["work_rate", "Work Rate"],
        ],
      },
    ],
    col3: [
      {
        title: "Physical",
        attrs: [
          ["acceleration", "Acceleration"],
          ["agility", "Agility"],
          ["balance", "Balance"],
          ["jumping_reach", "Jumping Reach"],
          ["natural_fitness", "Natural Fitness"],
          ["pace", "Pace"],
          ["stamina", "Stamina"],
          ["strength", "Strength"],
        ],
      },
    ],
  };

  const FM_GROUPS_GK_EN = {
    col1: [
      {
        title: "Goalkeeping",
        attrs: [
          ["aerial_reach", "Aerial Reach"],
          ["command_of_area", "Command of Area"],
          ["communication", "Communication"],
          ["eccentricity", "Eccentricity"],
          ["handling", "Handling"],
          ["kicking", "Kicking"],
          ["one_on_ones", "One on Ones"],
          ["punching", "Punching"],
          ["reflexes", "Reflexes"],
          ["rushing_out", "Rushing Out"],
          ["throwing", "Throwing"],
        ],
      },
    ],
    col2: FM_GROUPS_OUTFIELD_EN.col2,
    col3: FM_GROUPS_OUTFIELD_EN.col3,
  };

  const FM_HIDDEN_GROUP_EN = {
    title: "Hidden Attributes",
    attrs: [
      ["pressure", "Pressure"],
      ["important_matches", "Important Matches"],
      ["consistency", "Consistency"],
      ["professionalism", "Professionalism"],
      ["ambition", "Ambition"],
      ["dirtiness", "Dirtiness"],
      ["injury_proneness", "Injury Proneness"],
    ],
  };

  const FAM_RU = {
    Natural: "Природная", Accomplished: "Освоенная", Competent: "Компетентная",
    Retrain: "Переучивание", "Out of Pos": "Не на поз.",
  };
  const FAM_EN = {
    Natural: "Natural", Accomplished: "Accomplished", Competent: "Competent",
    Retrain: "Retrain", "Out of Pos": "Out of Pos",
  };

  const RADAR_RU_TO_EN = {
    "Защита": "Defending", "Физика": "Physical", "Скорость": "Speed", "Видение": "Vision",
    "Атака": "Attacking", "Техника": "Technical", "Игра в воздухе": "Aerial", "Менталка": "Mental",
    "Игра руками": "Shot Stopping", "Выходы": "Aerial", "Ввод мяча": "Distribution",
    "Реакция": "Reflexes", "Ментальность": "Mental", "Контроль": "Control",
  };

  const COUNTRY_RU_TO_EN = {
    "Англия": "England", "Испания": "Spain", "Италия": "Italy", "Германия": "Germany",
    "Франция": "France", "Нидерланды": "Netherlands", "Португалия": "Portugal", "Россия": "Russia",
    "Шотландия": "Scotland", "Бельгия": "Belgium", "Турция": "Turkey", "Греция": "Greece",
    "Украина": "Ukraine", "Польша": "Poland", "Австрия": "Austria", "Швейцария": "Switzerland",
    "Хорватия": "Croatia", "Чехия": "Czechia", "Дания": "Denmark", "Швеция": "Sweden",
    "Норвегия": "Norway", "Сербия": "Serbia", "Аргентина": "Argentina", "Бразилия": "Brazil",
    "Мексика": "Mexico", "США": "USA", "Саудовская Аравия": "Saudi Arabia", "Япония": "Japan",
    "Южная Корея": "South Korea", "Другая лига": "Other League",
  };

  const UI_STRINGS = {
    ru: {
      // Sidebar
      secWorkspace: "Рабочая область",
      secTools: "Инструменты",
      navTactic: "Тактика и навыки",
      navSquad: "Состав (Best XI)",
      navScout: "Скаутинг и трансферы",
      navRecs: "Топ усиления",
      navRoles: "Role Explorer",
      navShortlist: "Shortlist",
      navJobs: "Идеи для сейва",
      navHelp: "Справка и веса",
      sidebarFooter: "Локальный сейв · FM27",
      // Topbar
      btnLoadSave: "Загрузить сейв",
      modelHybrid: "Веса: Гибрид (Trinity + harvestgreen22)",
      modelDwrs: "Веса: DWRS FM27 (ElectroHugin: 67% мета + 33% роль)",
      modelHarvest: "Веса: harvestgreen22 #78219 (Универсал.)",
      chkHidden: "CA/PA и скрытые",
      saveNotLoaded: "Сейв не загружен",
      // Tab 1
      tab1PitchTitle: "Схема и старт сейва",
      phaseHybrid: "Гибрид",
      phaseIP: "С мячом",
      phaseOOP: "Без мяча",
      btnEditor: "Редактор",
      tab1LivePill: "Актуальный старт сейва",
      tab1PitchNote: "Чтобы добавить новую <code>.fmf</code>-тактику - активируй её в FM27, сделай Quick Save и нажми «Загрузить сейв».",
      slotSelectPrompt: "Выберите позицию на поле",
      btnFindUpgrade: "Найти усиление →",
      tacticStyleTitle: "Стиль тактики и взаимодействие линий",
      teamKeySkillsTitle: "Ключевые навыки всей тактики (GD / сезон за +1)",
      // Tab 2
      tab2PitchTitle: "Best XI на поле",
      modeStrict: "Текущие позиции",
      modeRetrain: "С переучиванием 🎓",
      modeCurrent: "Старт сейва",
      btnResetSwaps: "↺ Сбросить",
      tab2PrioTitle: "Приоритеты усиления (текущие позиции)",
      chkIncludeYouth: "Включить резерв / U20",
      tab2MatrixTitle: "Весь состав клуба (клик по строке открывает карточку и сравнение)",
      thPos: "Позиция", thRole: "Роль", thStarter: "Основной игрок", thAge: "Возраст",
      thFam: "Знакомость", thCrit: "Критерии", thRating: "Рейтинг", thContrib: "Вклад",
      thBackup: "Запасной", thPlayer: "Игрок", thPositions: "Позиции", thBestPos: "Лучшая позиция",
      thPaceFull: "Скорость", thAccFull: "Ускорение", thStaFull: "Вынослив.", thJumpFull: "Прыжок", thAntFull: "Интуиция",
      thPrice: "Цена", thWage: "З/П", thContract: "Контракт",
      // Tab 3
      tab3PitchTitle: "Выбор позиции и роли",
      tab3PitchHint: "Нажмите на позицию на поле, чтобы подобрать кандидатов на эту роль. 🔥 - самые проблемные зоны.",
      btnRunScout: "Подобрать игроков",
      btnExportCsv: "Экспорт CSV",
      lblSearchName: "Поиск (имя / клуб / ID)",
      phSearchName: "Напр. Kofie или ID...",
      lblMaxPrice: "Макс. цена (млн)",
      lblMaxWage: "Макс. З/П в нед. (тыс.)",
      phAny: "Любая",
      btnBudgetShort: "Бюдж.",
      btnWageShort: "Фонд",
      lblAgeRange: "Возраст (от - до)",
      lblMinPaceJmp: "Мин. Скор / Прыж",
      phPaceShort: "Скор",
      phJumpShort: "Прыж",
      lblContract: "Контракт",
      optAny: "Любой",
      optContractFree: "Свободные агенты",
      optContract6: "Истекает ≤ 6 мес.",
      optContract12: "Истекает ≤ 12 мес.",
      lblSort: "Сортировка",
      optSortComposite: "Итоговый Transfer Score",
      optSortUpgrade: "Макс. усиление (+GD)",
      optSortValue: "Цена / Качество (Moneyball)",
      optSortPotential: "Потенциал / Молодые",
      optSortRaw: "Чистые статы (без поз.)",
      chkLeagueRules: "Соблюдать правила лиги",
      chkFreeOnly: "Бесплатный трансфер",
      chkHgOnly: "Только воспитанники (HGN/HGC)",
      chkUpgradesOnly: "Только усиления (+GD > 0)",
      chkRealistic: "Реалистичный интерес",
      chkAffordable: "В бюджете (цена + З/П)",
      chkStrictCrit: "Только подходящие по критериям роли",
      chkRetrain: "Переучивание",
      chkNoLoan: "Без аренды и догов. переходов",
      chkShowHiddenScout: "Показать CA/PA и скрытые атрибуты",
      btnCompareSel: "Сравнить выбранных (0)",
      scoutSubAll: "Все варианты по позиции",
      scoutSubRecs: "Топ усиления",
      // Tab 4
      tab4Title: "Прямые рекомендации по проблемным позициям",
      lblNumSlots: "Позиций:",
      lblPerSlot: "Игроков на позицию:",
      lblMaxAgeRec: "Макс. возр.:",
      chkRecLeague: "Правила лиги",
      chkRecReal: "Реалистичные",
      chkRecRetrain: "Переучивание",
      btnRunRecs: "Обновить рекомендации",
      // Tab 5
      tab5Catalog: "Каталог ролей",
      btnNewRole: "+ Новый",
      chkRolesInTactic: "Только роли текущей тактики",
      catAll: "Все", catGK: "ВР", catDEF: "ЦЗ", catWIDE: "Фланг", catMID: "Центр", catATT: "Атака",
      catDefFull: "ЦЗ (Защита)", catGkFull: "ВР (Вратарь)",
      reTitle: "Редактор профиля роли",
      btnSaveRole: "Сохранить профиль",
      btnDeleteRole: "Сбросить / Удалить",
      btnExportFilter: "Экспорт фильтра FM27",
      lblRoleCode: "Код роли (ключ)",
      lblRoleName: "Название роли",
      lblRoleCat: "Категория",
      lblRoleDesc: "Краткая суть (акцент по движку FM27)",
      lblHowPlays: "Как действует на поле:",
      lblExamples: "Примеры из реального футбола:",
      lblHowPlaysInput: "Как действует на поле",
      phHowPlays: "Поведение с мячом и без мяча...",
      lblExamplesInput: "Актуальные игроки (через запятую)",
      phExamples: "Напр.: Родри, Витинья",
      lblLegendsInput: "Легенды футбола (через запятую)",
      phLegends: "Напр.: Андреа Пирло, Хаби Алонсо",
      reWeightsTitle: "Веса характеристик (GD / сезон за +1)",
      reThrTitle: "Обязательные критерии роли (мин / макс)",
      optMin: "≥ Мин", optMax: "≤ Макс",
      lblFilterCardTitle: "Карточка поискового фильтра для FM27",
      btnCopyFilter: "Копировать текст",
      btnDownloadJson: "Скачать JSON",
      thAttr: "Атрибут", thWeight: "Вес", thCond: "Условие", thVal: "Знач.",
      // Tab 6
      tab6Title: "Shortlist (синхронизация с сейвом по Unique ID)",
      btnRefreshShortlist: "Обновить из сейва",
      btnExportShortlistCsv: "Скачать CSV",
      thClub: "Клуб", thAgeShort: "Возр.", thTargetRole: "Целевая роль",
      thLeague: "Лига", thInterest: "Интерес", thAvail: "Доступность", thNote: "Заметка",
      // Tab 7
      tab7Title: "Идеи для сейва - интересные вызовы из текущей карьеры",
      tab7SubDefault: "Автоматический отбор самых ярких сценариев для смены клуба на текущую дату сейва (без проходных вакансий).",
      btnRefreshJobs: "Обновить из сейва",
      subtabVacant: "Свободные вакансии",
      subtabHotseat: "Под угрозой увольнения",
      archAll: "Все концепции",
      archFallen: "Крах гранда",
      archDebt: "Долговая яма",
      archRel: "Выживание",
      archGlory: "Былое величие",
      archYouth: "Молодёжный проект",
      phJobSearch: "Поиск клуба или страны...",
      optAllCountries: "Все страны",
      optSortStory: "По интересности сюжета",
      optSortRep: "По репутации клуба",
      optSortDebt: "По глубине долгов",
      optSortRecent: "По свежести вакансии",
      optSortDiff: "По сложности вызова",
      spotAutoHint: "Генерируется автоматически при каждом обновлении сейва",
      // Modals
      modalTitleProfile: "Карточка игрока",
      modalTabProfile: "Карточка игрока",
      modalTabCompare: "Сравнение с конкурентами",
      chkModalHidden: "OVR / CA / скрытые",
      btnModalFindRep: "Найти замену →",
      btnModalShortlistAdd: "☆ Добавить в Shortlist",
      btnModalShortlistIn: "★ В Shortlist",
      editorTitle: "Редактор ролей тактики",
      lblTacticName: "Название:",
      btnApplyEditor: "Применить и сохранить",
      thSide: "Сторона",
      // Dynamic JS phrases
      ageUnit: "л.",
      wageUnit: "/нед",
      wageShort: "/н",
      cupShort: "куб.",
      appsLbl: "Игры (лига)",
      goalsLbl: "Голы",
      assistsLbl: "Асс.",
      gaLbl: "Г+П",
      potmLbl: "ИМ",
      csLbl: "Сух.",
      gaConcLbl: "Проп.",
      avgRatingLbl: "Ср. оц.",
      periodLbl: "Период",
      statusLbl: "Статус",
      careerTitle: "История карьеры",
      careerStintsPre: "Сводка по клубам · полная карьера в лиге (предсейв + сейв)",
      careerStintsSave: "Сводка по клубам (матчи в сейве)",
      careerSeasonsPre: "Разбивка по сезонам · полная карьера в лиге",
      careerSeasonsSave: "Детальная разбивка по сезонам",
      btnBySeasons: "Разбивка по сезонам",
      btnByClubs: "Сводка по клубам",
      careerTotalPre: "Всего за карьеру (лига)",
      careerTotalSave: "Всего за сезоны в сейве",
      stCurrent: "Текущий",
      stLoan: "Аренда",
      stReserve: "2-я команда",
      stYouth: "Молодёжка",
      leftFoot: "Левая нога",
      rightFoot: "Правая нога",
      peakLabel: "На пике развития",
      peakActiveTitle: "Прогноз на пике развития (≈ 25–26 лет)",
      peakFlatTitle: "Игрок уже близок к своему потолку развития",
      formW: "В", formD: "Н", formL: "П",
      spotTitleVacant: "Авто-подборка: лучшие свободные вакансии прямо сейчас",
      spotTitleHot: "Авто-подборка: клубы под угрозой увольнения (работа ещё занята)",
      spotStatusOpen: "Свободна",
      spotStatusHot: "Под угрозой",
      jobWhyTitle: "Почему эта смена работы интересна",
      jobGloryTitle: "Историческая справка",
      jobPitchTitle: "Ситуация в сейве",
      jobObjTitle: "Задачи на старт",
      jobLeaders: "Лидеры:",
      jobStory: "Сюжет",
      jobTable: "Таблица",
      jobBalance: "Баланс",
      jobBudgets: "Бюджеты",
      jobSquadBase: "Состав и база",
      jobFreeWage: "Своб. З/П",
      jobAcademy: "Академия",
      jobYearDelta: "за год",
      jobRep: "Репутация",
      jobVacantBadge: "СВОБОДНА",
      jobHotBadge: "Под угрозой",
      jobSwapWord: "Замена",
      jobBenchWord: "Запас",
      jobHereWord: "Сейчас здесь",
      jobOnPitchWord: "на поле",
      swapHead: "Замена",
      swapSub: "Игроки состава для этой позиции",
      swapNoCands: "Нет других игроков на эту позицию",
    },
    en: {
      // Sidebar
      secWorkspace: "Workspace",
      secTools: "Tools",
      navTactic: "Tactics & Skills",
      navSquad: "Squad (Best XI)",
      navScout: "Scouting & Transfers",
      navRecs: "Top Upgrades",
      navRoles: "Role Explorer",
      navShortlist: "Shortlist",
      navJobs: "Save Ideas",
      navHelp: "Help & Weights",
      sidebarFooter: "Local Save · FM27",
      // Topbar
      btnLoadSave: "Load Save",
      modelHybrid: "Weights: Hybrid (Trinity + harvestgreen22)",
      modelDwrs: "Weights: DWRS FM27 (ElectroHugin: 67% meta + 33% role)",
      modelHarvest: "Weights: harvestgreen22 #78219 (Universal)",
      chkHidden: "CA/PA & Hidden",
      saveNotLoaded: "No save loaded",
      // Tab 1
      tab1PitchTitle: "Formation & Live Save XI",
      phaseHybrid: "Hybrid",
      phaseIP: "In Possession",
      phaseOOP: "Out of Poss.",
      btnEditor: "Editor",
      tab1LivePill: "Live Save Starting XI",
      tab1PitchNote: "To add a new <code>.fmf</code> tactic - activate it in FM27, make a Quick Save and click «Load Save».",
      slotSelectPrompt: "Select a position on the pitch",
      btnFindUpgrade: "Find Upgrade →",
      tacticStyleTitle: "Tactical Style & Unit Interactions",
      teamKeySkillsTitle: "Key Tactic Attributes (GD / season per +1)",
      // Tab 2
      tab2PitchTitle: "Best XI on the Pitch",
      modeStrict: "Current Positions",
      modeRetrain: "With Retraining 🎓",
      modeCurrent: "Save Starting XI",
      btnResetSwaps: "↺ Reset",
      tab2PrioTitle: "Upgrade Priorities (Current Positions)",
      chkIncludeYouth: "Include Reserves / U20",
      tab2MatrixTitle: "Full Club Squad (click a row to open player card & comparison)",
      thPos: "Pos", thRole: "Role", thStarter: "Starter", thAge: "Age",
      thFam: "Familiarity", thCrit: "Criteria", thRating: "Rating", thContrib: "Impact",
      thBackup: "Backup", thPlayer: "Player", thPositions: "Positions", thBestPos: "Best Pos",
      thPaceFull: "Pace", thAccFull: "Acceleration", thStaFull: "Stamina", thJumpFull: "Jumping", thAntFull: "Anticipation",
      thPrice: "Value", thWage: "Wage", thContract: "Contract",
      // Tab 3
      tab3PitchTitle: "Position & Role Selection",
      tab3PitchHint: "Click any position on the pitch to scout candidates for that role. 🔥 - most urgent weak spots.",
      btnRunScout: "Find Players",
      btnExportCsv: "Export CSV",
      lblSearchName: "Search (Name / Club / ID)",
      phSearchName: "e.g. Kofie or ID...",
      lblMaxPrice: "Max Fee (€M)",
      lblMaxWage: "Max Wage/wk (€K)",
      phAny: "Any",
      btnBudgetShort: "Budg.",
      btnWageShort: "Wage",
      lblAgeRange: "Age (min - max)",
      lblMinPaceJmp: "Min Pace / Jump",
      phPaceShort: "Pace",
      phJumpShort: "Jump",
      lblContract: "Contract",
      optAny: "Any",
      optContractFree: "Free Agents",
      optContract6: "Expires ≤ 6 mo",
      optContract12: "Expires ≤ 12 mo",
      lblSort: "Sort By",
      optSortComposite: "Overall Transfer Score",
      optSortUpgrade: "Max Upgrade (+GD)",
      optSortValue: "Value for Money (Moneyball)",
      optSortPotential: "Potential / Wonderkids",
      optSortRaw: "Raw Attributes (Ignore Pos)",
      chkLeagueRules: "Respect League Rules",
      chkFreeOnly: "Free Transfer Only",
      chkHgOnly: "Homegrown Only (HGN/HGC)",
      chkUpgradesOnly: "Upgrades Only (+GD > 0)",
      chkRealistic: "Realistic Interest",
      chkAffordable: "Within Budget (Fee + Wage)",
      chkStrictCrit: "Strict Role Criteria Only",
      chkRetrain: "Allow Retraining",
      chkNoLoan: "Exclude Loans & Pre-Agreed",
      chkShowHiddenScout: "Show CA/PA & Hidden Attributes",
      btnCompareSel: "Compare Selected (0)",
      scoutSubAll: "All Candidates by Position",
      scoutSubRecs: "Top Upgrades",
      // Tab 4
      tab4Title: "Priority Transfer Recommendations by Weakest Slots",
      lblNumSlots: "Positions:",
      lblPerSlot: "Players per slot:",
      lblMaxAgeRec: "Max Age:",
      chkRecLeague: "League Rules",
      chkRecReal: "Realistic",
      chkRecRetrain: "Retraining",
      btnRunRecs: "Refresh Recommendations",
      // Tab 5
      tab5Catalog: "Role Catalog",
      btnNewRole: "+ New",
      chkRolesInTactic: "Only roles in current tactic",
      catAll: "All", catGK: "GK", catDEF: "CB", catWIDE: "Wide", catMID: "Mid", catATT: "Att",
      catDefFull: "CB (Defence)", catGkFull: "GK (Goalkeeper)",
      reTitle: "Role Profile Editor",
      btnSaveRole: "Save Profile",
      btnDeleteRole: "Reset / Delete",
      btnExportFilter: "Export FM27 Filter",
      lblRoleCode: "Role Code (key)",
      lblRoleName: "Role Name",
      lblRoleCat: "Category",
      lblRoleDesc: "Summary (FM27 Match Engine focus)",
      lblHowPlays: "How they play on the pitch:",
      lblExamples: "Real-world examples:",
      lblHowPlaysInput: "How they play on the pitch",
      phHowPlays: "In-possession & out-of-possession movement...",
      lblExamplesInput: "Current players (comma-separated)",
      phExamples: "e.g. Rodri, Vitinha",
      lblLegendsInput: "Football legends (comma-separated)",
      phLegends: "e.g. Andrea Pirlo, Xabi Alonso",
      reWeightsTitle: "Attribute Weights (GD / season per +1)",
      reThrTitle: "Mandatory Role Criteria (min / max)",
      optMin: "≥ Min", optMax: "≤ Max",
      lblFilterCardTitle: "FM27 Search Filter Card",
      btnCopyFilter: "Copy Text",
      btnDownloadJson: "Download JSON",
      thAttr: "Attribute", thWeight: "Weight", thCond: "Condition", thVal: "Val",
      // Tab 6
      tab6Title: "Shortlist (synced with save via Unique ID)",
      btnRefreshShortlist: "Refresh from Save",
      btnExportShortlistCsv: "Download CSV",
      thClub: "Club", thAgeShort: "Age", thTargetRole: "Target Role",
      thLeague: "League", thInterest: "Interest", thAvail: "Affordability", thNote: "Note",
      // Tab 7
      tab7Title: "Save Ideas - Compelling Challenges from Your Live Career",
      tab7SubDefault: "Auto-curated standout club-switch storylines from the current save date (no generic filler).",
      btnRefreshJobs: "Refresh from Save",
      subtabVacant: "Open Vacancies",
      subtabHotseat: "Under Pressure (Hot Seat)",
      archAll: "All Concepts",
      archFallen: "Fallen Giant",
      archDebt: "Debt Crisis",
      archRel: "Relegation Rescue",
      archGlory: "Sleeping Giant",
      archYouth: "Youth Project",
      phJobSearch: "Search club or country...",
      optAllCountries: "All Countries",
      optSortStory: "By Storyline Score",
      optSortRep: "By Club Reputation",
      optSortDebt: "By Deepest Debt",
      optSortRecent: "By Vacancy Date",
      optSortDiff: "By Difficulty",
      spotAutoHint: "Auto-generated on every save reload",
      // Modals
      modalTitleProfile: "Player Profile",
      modalTabProfile: "Player Profile",
      modalTabCompare: "Compare with Peers",
      chkModalHidden: "OVR / CA / Hidden",
      btnModalFindRep: "Find Replacement →",
      btnModalShortlistAdd: "☆ Add to Shortlist",
      btnModalShortlistIn: "★ In Shortlist",
      editorTitle: "Tactic Role Editor",
      lblTacticName: "Name:",
      btnApplyEditor: "Apply & Save",
      thSide: "Side",
      // Dynamic JS phrases
      ageUnit: "y.o.",
      wageUnit: "/wk",
      wageShort: "/w",
      cupShort: "cup",
      appsLbl: "Apps (League)",
      goalsLbl: "Goals",
      assistsLbl: "Ast",
      gaLbl: "G+A",
      potmLbl: "PoM",
      csLbl: "CS",
      gaConcLbl: "Conc.",
      avgRatingLbl: "Av Rat",
      periodLbl: "Period",
      statusLbl: "Status",
      careerTitle: "Career History",
      careerStintsPre: "Club summary · full league career (pre-save + save)",
      careerStintsSave: "Club summary (in-save matches)",
      careerSeasonsPre: "Season-by-season · full league career",
      careerSeasonsSave: "Detailed season breakdown",
      btnBySeasons: "By Seasons",
      btnByClubs: "By Clubs",
      careerTotalPre: "Career Total (League)",
      careerTotalSave: "In-Save Total",
      stCurrent: "Current",
      stLoan: "Loan",
      stReserve: "2nd Team",
      stYouth: "Youth",
      leftFoot: "Left Foot",
      rightFoot: "Right Foot",
      peakLabel: "At Peak Development",
      peakActiveTitle: "Projected Peak Attributes (≈ age 25–26)",
      peakFlatTitle: "Player is already near their development ceiling",
      formW: "W", formD: "D", formL: "L",
      spotTitleVacant: "Auto-Picks: Best Open Vacancies Right Now",
      spotTitleHot: "Auto-Picks: Clubs Under Pressure (Manager Still In Charge)",
      spotStatusOpen: "Vacant",
      spotStatusHot: "Hot Seat",
      jobWhyTitle: "Why This Move Is Interesting",
      jobGloryTitle: "Club History & Honours",
      jobPitchTitle: "Current Save Situation",
      jobObjTitle: "Starting Objectives",
      jobLeaders: "Key Players:",
      jobStory: "Story",
      jobTable: "Table",
      jobBalance: "Balance",
      jobBudgets: "Budgets",
      jobSquadBase: "Squad & Youth",
      jobFreeWage: "Free Wage",
      jobAcademy: "Academy",
      jobYearDelta: "12m",
      jobRep: "Reputation",
      jobVacantBadge: "VACANT",
      jobHotBadge: "Hot Seat",
      jobSwapWord: "Swapped",
      jobBenchWord: "Bench",
      jobHereWord: "Selected",
      jobOnPitchWord: "on pitch",
      swapHead: "Swap",
      swapSub: "Eligible squad players for this position",
      swapNoCands: "No other eligible players in squad",
    },
  };

  function getLang() {
    return currentLang;
  }

  function setLang(lang) {
    currentLang = lang === "en" ? "en" : "ru";
    localStorage.setItem("fm27_lang", currentLang);
    document.documentElement.lang = currentLang;
  }

  function t(key) {
    return (UI_STRINGS[currentLang] && UI_STRINGS[currentLang][key]) || UI_STRINGS.ru[key] || key;
  }

  function fmtPos(code) {
    const map = currentLang === "en" ? POS_EN : POS_RU;
    return map[code] || code || "-";
  }

  function fmtRoleShort(rk) {
    const map = currentLang === "en" ? ROLE_SHORT_EN : ROLE_SHORT_RU;
    return map[rk] || rk || "-";
  }

  function fmtRolePitch(rk) {
    const map = currentLang === "en" ? ROLE_PITCH_EN : ROLE_PITCH_RU;
    return map[rk] || fmtRoleShort(rk);
  }

  function fmtFam(fam) {
    const map = currentLang === "en" ? FAM_EN : FAM_RU;
    return map[fam] || fam || "-";
  }

  function fmtAttr(attrKey, ruLabelsMap) {
    if (currentLang === "en") {
      return ATTR_EN[attrKey] || attrKey.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
    }
    return (ruLabelsMap && ruLabelsMap[attrKey]) || ATTR_EN[attrKey] || attrKey;
  }

  function fmtCountry(c) {
    if (currentLang === "en") return COUNTRY_RU_TO_EN[c] || c;
    return c;
  }

  function fmtRadarLabel(lbl) {
    if (currentLang === "en") return RADAR_RU_TO_EN[lbl] || lbl;
    return lbl;
  }

  // Translate common Russian backend labels cleanly when EN is active
  const TAG_RU_TO_EN = {
    "Усиление основы": "First-Team Upgrade",
    "Топ-игрок": "Star Player",
    "Вундеркинд": "Wonderkid",
    "Молодой талант": "Young Prospect",
    "Свободный агент": "Free Agent",
    "Босман (≤6м)": "Bosman (≤6m)",
    "Контракт ≤12м": "Contract ≤12m",
    "Выгодная цена": "Bargain Fee",
    "Аренда": "On Loan",
    "Воспитанник клуба": "Club Homegrown",
    "Воспитанник страны": "Nation Homegrown",
    "Non-EU (квота)": "Non-EU (Quota)",
    "ЕС / свой": "EU / Domestic",
    "Доступен": "Affordable",
    "Реалистичен": "Realistic",
    "Маловероятен": "Unlikely",
    "Высокий": "High",
    "Средний": "Medium",
    "Низкий": "Low",
    "Легко": "Easy",
    "В бюджете": "In Budget",
    "Впритык": "Tight",
    "Дорого": "Over Budget",
    "Без ограничений": "No Restrictions",
    "Разрешён": "Allowed",
    "Заблокирован": "Blocked",
    "Нужна квота": "Quota Needed",
  };

  function trTag(txt) {
    if (currentLang !== "en" || !txt) return txt;
    if (TAG_RU_TO_EN[txt]) return TAG_RU_TO_EN[txt];
    let out = String(txt);
    out = out.replace(/^Отступные\s*/i, "Release Clause ");
    out = out.replace(/^Переход →\s*/i, "Joining → ");
    out = out.replace(/^Переуч\.:\s*/i, "Retrain: ");
    out = out.replace(/Без критичных провалов/g, "No critical failures");
    out = out.replace(/Критич\. провалов:/g, "Critical failures:");
    return out;
  }

  function renderHelpHtml() {
    if (currentLang === "en") {
      return `
        <div class="help-grid">
          <div class="panel">
            <div class="panel-header"><h2 class="panel-title">What are +GD and -GD?</h2></div>
            <p class="help-p">
              <strong>GD (Goal Difference)</strong> is a player's estimated impact on your team's <strong>season goal difference</strong> relative to an average player in that role, derived from large-scale Football Manager 27 match engine tests.
            </p>
            <div class="help-examples">
              <div class="help-ex-card">
                <div class="help-ex-val delta-pos">+10.5 GD</div>
                <div class="help-ex-desc">A strong starter in this role adds roughly <strong>+10.5 goal difference</strong> over a full league season (typically worth ~7 to 10 extra league points).</div>
              </div>
              <div class="help-ex-card">
                <div class="help-ex-val" style="color:#6bb8ff;">+0.60 / +1</div>
                <div class="help-ex-desc">An attribute weight of <strong>+0.60 GD/season per +1</strong> means raising that attribute by 1 point (e.g. Pace 14 → 15) adds about +0.60 GD over a season.</div>
              </div>
              <div class="help-ex-card">
                <div class="help-ex-val delta-neg">-2.4 GD</div>
                <div class="help-ex-desc">A <strong>negative GD</strong> means either the player is below baseline for the role (or out of position), or an attribute with a negative weight slightly hurts that specific role when excessive.</div>
              </div>
            </div>
            <p class="help-p" style="margin-top:10px;">
              When comparing two players or swapping someone on the <strong>Best XI</strong> pitch, the delta (e.g. <span class="delta-pos">+3.15 GD</span> or <span class="delta-neg">-1.40 GD</span>) shows the exact projected team swing from that change.
            </p>
          </div>

          <div class="panel">
            <div class="panel-header"><h2 class="panel-title">How Non-Linear Weights (1→20) Work</h2></div>
            <p class="help-p">
              In the FM27 match engine, <strong>+1 attribute point is not worth the same at every level</strong>. Jumping from 14 to 17 Pace has a much larger match impact than jumping from 6 to 9. Every attribute uses its empirical response curve:
            </p>
            <ul class="help-list">
              <li><span class="curve-badge curve-explosive">Huge boost 14–20</span> <strong>Elite payoff</strong> (e.g. Jumping Reach) - biggest impact jumps happen at top levels (14–20).</li>
              <li><span class="curve-badge curve-floor">Need 13+</span> <strong>Must-have minimum</strong> (Pace, Acceleration, Work Rate) - dropping below the baseline hurts much more than pushing past 17.</li>
              <li><span class="curve-badge curve-ceiling">13–15 is enough</span> <strong>Soft cap</strong> (Stamina, Strength, Pressure) - great value up to 13–15, smaller extra gains above that.</li>
              <li><span class="curve-badge curve-linear">Steady impact</span> <strong>Even scaling</strong> - consistent, proportional value across the whole 1–20 scale.</li>
            </ul>
            <p class="help-p" style="margin-top:10px;">
              <strong>Three selectable weight models (top bar):</strong><br/>
              • <strong>Hybrid (Trinity + harvestgreen22)</strong> - blends FM27 match-engine curves with detailed role weights (and hidden stats when enabled).<br/>
              • <strong>DWRS FM27 (ElectroHugin)</strong> - exact Dynamic Weighted Role Score: <strong>67%</strong> harvestgreen22 visible isotonic curves (1/6/12/18, plateau 18–20, ×1.5 Key / ×1.2 Pref) + <strong>33%</strong> role attributes; for Goalkeepers - <strong>80%</strong> empirical FM27 goals-prevented weights (Reflexes, Anticipation, Handling, Positioning top-4) + <strong>20%</strong> role differentiators (Punching/Eccentricity/Rushing Out = 0%).<br/>
              • <strong>harvestgreen22 #78219 (Universal)</strong> - pure empirical FM27 match-engine weights emphasizing physical & core mental dominance across all roles.
            </p>
          </div>

          <div class="panel">
            <div class="panel-header"><h2 class="panel-title">Ratings, Transfer Score & Criteria</h2></div>
            <ul class="help-list">
              <li><strong>Role Rating (0–100)</strong> - normalized 0–100 score computed directly from a player's weighted GD in that exact role and position (including positional familiarity).</li>
              <li><strong>Transfer Score (0–100)</strong> - composite recruitment index combining role upgrade (<code>+GD</code>), age & development upside, transfer fee vs club budget, player interest, league registration rules, and role criteria compliance.</li>
              <li><strong>Role Criteria (Min / Max)</strong> - tactical guardrails for each role (e.g. minimum Jumping Reach for CBs or Pace for wingers). Clicking the criteria badge on a Player Card highlights passing and failing attributes.</li>
              <li><strong>At Peak Development (age ≤ 24)</strong> - checkbox inside the Player Card projecting expected attribute growth by peak age (~25–26) without spoiling raw hidden CA/PA numbers.</li>
            </ul>
          </div>

          <div class="panel">
            <div class="panel-header"><h2 class="panel-title">Interactive Pitch Tools & Save Sync</h2></div>
            <ul class="help-list">
              <li><strong>Tab 1 (Tactics & Skills)</strong> - displays your <strong>actual starting XI from the save</strong>, tactical unit interactions, and top team-wide attributes.</li>
              <li><strong>Tab 2 (Best XI)</strong> - finds the mathematically optimal XI (strict positions or with adjacent retraining). Click the <strong>⇄</strong> button in the corner of any player card on the pitch to swap in another squad player and immediately see how team Rating and total <code>+GD</code> change.</li>
              <li><strong>Save Ideas</strong> - dynamically scans your live save for real open manager vacancies, threatened managers (in a separate sub-tab), financial crises, collapses, and real club trophy history directly from the save file.</li>
            </ul>
          </div>

          <div class="panel help-sources-panel">
            <div class="panel-header"><h2 class="panel-title">Research Sources & Credits</h2></div>
            <p class="help-p">
              The attribute weights, non-linear <code>1→20</code> curves, and <code>+GD</code> impact model used in this tool are based on community match-engine testing:
            </p>
            <div class="help-source-grid">
              <a class="help-source-card" href="https://sortitoutsi.net/content/78219/fm27-attribute-test-tactical-understanding-training-system-preset-tactics-ai-reverse-engineering-engine-for-test" target="_blank" rel="noopener noreferrer">
                <div class="help-source-badge">Sortitoutsi · Article #78219</div>
                <div class="help-source-title">FM27 Attribute Test, Tactical Understanding & Training System (harvestgreen22)</div>
                <div class="help-source-desc">Full empirical study of FM27 attribute impact on match engine performance, universal attribute weights, Natural Fitness, and GK calibration.</div>
                <div class="help-source-url">sortitoutsi.net/content/78219/... ↗</div>
              </a>
              <a class="help-source-card" href="https://www.youtube.com/watch?v=BipeHsvOw2M" target="_blank" rel="noopener noreferrer">
                <div class="help-source-badge help-source-badge-yt">YouTube · Video Breakdown</div>
                <div class="help-source-title">FM Attribute Weights & Match Engine Test Analysis</div>
                <div class="help-source-desc">Detailed video explanation of how attribute weights work in the Football Manager match engine and why certain attributes dominate.</div>
                <div class="help-source-url">youtube.com/watch?v=BipeHsvOw2M ↗</div>
              </a>
              <a class="help-source-card" href="https://github.com/ElectroHugin/FM-Player-Analyzer/tree/main#-how-the-rating-works-dwrs" target="_blank" rel="noopener noreferrer">
                <div class="help-source-badge help-source-badge-gh">GitHub · DWRS FM27</div>
                <div class="help-source-title">ElectroHugin / FM-Player-Analyzer (DWRS Rating System)</div>
                <div class="help-source-desc">Isotonic 1/6/12/18 curves, 67% meta + 33% role share (validated on 37,600 players), and empirical FM27 goalkeeper weights (goals prevented per shot on target).</div>
                <div class="help-source-url">github.com/ElectroHugin/FM-Player-Analyzer ↗</div>
              </a>
              <a class="help-source-card" href="https://www.reddit.com/r/footballmanagergames/comments/16fuksi/a_not_so_short_guide_to_meta_player_attributes/" target="_blank" rel="noopener noreferrer">
                <div class="help-source-badge help-source-badge-rd">Reddit · Meta Guide</div>
                <div class="help-source-title">u/florin133 - A Not So Short Guide to Meta Player Attributes</div>
                <div class="help-source-desc">Foundational community meta-attribute research that inspired tier-based role weighting and DWRS Classic.</div>
                <div class="help-source-url">reddit.com/r/footballmanagergames/... ↗</div>
              </a>
            </div>
          </div>
        </div>
      `;
    }

    return `
      <div class="help-grid">
        <div class="panel">
          <div class="panel-header"><h2 class="panel-title">Что такое +GD и -GD?</h2></div>
          <p class="help-p">
            <strong>GD (Goal Difference)</strong> - это ожидаемый вклад игрока в <strong>разницу забитых и пропущенных мячей команды за сезон</strong> относительно среднего игрока на этой роли. Расчёт основан на массовых симуляциях движка FM27.
          </p>
          <div class="help-examples">
            <div class="help-ex-card">
              <div class="help-ex-val delta-pos">+10.5 GD</div>
              <div class="help-ex-desc">Сильный игрок основы на этой роли в среднем приносит команде около <strong>+10.5 к разнице мячей за сезон</strong> (обычно это +7..10 дополнительных очков в таблице).</div>
            </div>
            <div class="help-ex-card">
              <div class="help-ex-val" style="color:#6bb8ff;">+0.60 / +1</div>
              <div class="help-ex-desc">Вес навыка <strong>+0.60 GD/сезон за +1</strong> означает: если поднять этот атрибут на 1 пункт (например, Скорость 14 → 15), ожидаемая разница мячей вырастет на +0.60 за сезон.</div>
            </div>
            <div class="help-ex-card">
              <div class="help-ex-val delta-neg">-2.4 GD</div>
              <div class="help-ex-desc"><strong>Отрицательный GD</strong> означает, что игрок слабее базового уровня (или стоит не на своей позиции), либо сам навык с отрицательным весом при переборе слегка мешает этой роли.</div>
            </div>
          </div>
          <p class="help-p" style="margin-top:10px;">
            При сравнении кандидатов или ручной замене игрока на поле в <strong>Best XI</strong> дельта (например, <span class="delta-pos">+3.15 GD</span> или <span class="delta-neg">-1.40 GD</span>) сразу показывает, сколько разницы мячей за сезон команда выиграет или потеряет от такой перестановки.
          </p>
        </div>

        <div class="panel">
          <div class="panel-header"><h2 class="panel-title">Как работают веса и нелинейная кривая 1→20</h2></div>
          <p class="help-p">
            В движке FM27 <strong>прирост +1 к навыку даёт разный эффект на разных уровнях</strong>. Переход Скорости с 14 до 17 влияет на матчи гораздо сильнее, чем с 6 до 9. Поэтому у каждого атрибута своя кривая отдачи:
          </p>
          <ul class="help-list">
            <li><span class="curve-badge curve-explosive">Топ-эффект 14–20</span> <strong>Максимум на высоких значениях</strong> (Прыгучесть) - самый сильный скачок эффективности происходит в диапазоне 14–20.</li>
            <li><span class="curve-badge curve-floor">Нужно от 13+</span> <strong>Критичный минимум</strong> (Скорость, Ускорение, Работоспособность) - просадка ниже базового уровня вредит намного сильнее, чем нехватка 18–20.</li>
            <li><span class="curve-badge curve-ceiling">Хватает 13–15</span> <strong>Мягкий предел</strong> (Выносливость, Сила, Давление) - главное добрать 13–15, выше прибавка становится заметно меньше.</li>
            <li><span class="curve-badge curve-linear">Равномерно</span> <strong>Ровная отдача</strong> - каждый дополнительный пункт от 1 до 20 даёт стабильный вклад.</li>
          </ul>
          <p class="help-p" style="margin-top:10px;">
            <strong>Три модели весов (выбираются в верхней панели):</strong><br/>
            • <strong>Гибрид (Trinity + harvestgreen22)</strong> - сочетает FM27-кривые движка с детальными весами каждой роли и скрытыми характеристиками.<br/>
            • <strong>DWRS FM27 (ElectroHugin)</strong> - точная формула Dynamic Weighted Role Score: <strong>67%</strong> видимые изотонические кривые harvestgreen22 (1/6/12/18, плато 18–20, ×1.5 Key / ×1.2 Pref) + <strong>33%</strong> ролевые статы (проверено на 37 600 игроках); для вратарей - <strong>80%</strong> реальная статистика FM27 (предотвращённые голы: Реакция, Интуиция, Игра руками, Выбор позиции в топ-4) + <strong>20%</strong> отличия ролей (Кулаки/Эксцентричность/Выходы = 0%).<br/>
            • <strong>harvestgreen22 #78219 (Универсал.)</strong> - чистые универсальные веса движка FM27 с сильным акцентом на физику и ключевые ментальные навыки.
          </p>
        </div>

        <div class="panel">
          <div class="panel-header"><h2 class="panel-title">Рейтинг роли, Transfer Score и критерии</h2></div>
          <ul class="help-list">
            <li><strong>Рейтинг роли (0–100)</strong> - удобная шкала силы игрока именно под выбранную роль и позицию (пересчитана из взвешенного GD с учётом знакомости с позицией).</li>
            <li><strong>Transfer Score (0–100)</strong> - итоговый индекс выгодности трансфера: объединяет усиление основы (<code>+GD</code>), возраст и потенциал, цену относительно бюджета, интерес игрока, правила лиги и выполнение критериев роли.</li>
            <li><strong>Критерии роли (мин / макс)</strong> - обязательные требования для роли (например, минимум Прыгучести у ЦЗ или Скорости на фланге). Клик по плашке критериев в карточке игрока подсвечивает выполненные и проваленные навыки.</li>
            <li><strong>Прогноз «На пике развития» (≤ 24 лет)</strong> - галочка в карточке молодого игрока, показывающая ожидаемые характеристики на пике (~25–26 лет) без спойлера скрытых чисел CA/PA.</li>
          </ul>
        </div>

        <div class="panel">
          <div class="panel-header"><h2 class="panel-title">Инструменты состава и синхронизация с сейвом</h2></div>
          <ul class="help-list">
            <li><strong>Тактика и навыки (вкладка 1)</strong> - показывает <strong>актуальный стартовый состав прямо из сейва</strong>, разбор стиля и ключевые навыки всей схемы.</li>
            <li><strong>Состав Best XI (вкладка 2)</strong> - подбирает математически сильнейшее сочетание (по текущим позициям или с переучиванием). Нажмите <strong>⇄</strong> в углу карточки игрока на поле, чтобы поменять его на другого игрока вашего состава и сразу увидеть пересчёт рейтинга и <code>+GD</code>.</li>
            <li><strong>Идеи для сейва</strong> - автоматически читает из сейва реальные открытые вакансии, клубы с тренерами под давлением (отдельная подвкладка), финансовые кризисы, обвалы в таблице и реальную историю трофеев клубов.</li>
          </ul>
        </div>

        <div class="panel help-sources-panel">
          <div class="panel-header"><h2 class="panel-title">Источники и авторы исследований</h2></div>
          <p class="help-p">
            Веса характеристик, нелинейные кривые <code>1→20</code> и расчёт вклада <code>+GD</code> основаны на открытых исследованиях движка Football Manager:
          </p>
          <div class="help-source-grid">
            <a class="help-source-card" href="https://sortitoutsi.net/content/78219/fm27-attribute-test-tactical-understanding-training-system-preset-tactics-ai-reverse-engineering-engine-for-test" target="_blank" rel="noopener noreferrer">
              <div class="help-source-badge">Sortitoutsi · Статья #78219</div>
              <div class="help-source-title">FM27 Attribute Test, Tactical Understanding & Training System (harvestgreen22)</div>
              <div class="help-source-desc">Оригинальное исследование весов характеристик FM27, влияния физических и ментальных атрибутов, системы тренировок и калибровки вратарей.</div>
              <div class="help-source-url">sortitoutsi.net/content/78219/... ↗</div>
            </a>
            <a class="help-source-card" href="https://www.youtube.com/watch?v=BipeHsvOw2M" target="_blank" rel="noopener noreferrer">
              <div class="help-source-badge help-source-badge-yt">YouTube · Видео-разбор</div>
              <div class="help-source-title">Разбор весов характеристик и тестов движка FM</div>
              <div class="help-source-desc">Наглядный видео-разбор результатов тестирования атрибутов и того, какие характеристики реально решают исход матчей.</div>
              <div class="help-source-url">youtube.com/watch?v=BipeHsvOw2M ↗</div>
            </a>
            <a class="help-source-card" href="https://github.com/ElectroHugin/FM-Player-Analyzer/tree/main#-how-the-rating-works-dwrs" target="_blank" rel="noopener noreferrer">
              <div class="help-source-badge help-source-badge-gh">GitHub · DWRS FM27</div>
              <div class="help-source-title">ElectroHugin / FM-Player-Analyzer (система рейтинга DWRS)</div>
              <div class="help-source-desc">Изотонические кривые 1/6/12/18, формула 67% мета + 33% роль (проверено на 37 600 игроках) и собственное исследование вратарей FM27 по предотвращённым голам.</div>
              <div class="help-source-url">github.com/ElectroHugin/FM-Player-Analyzer ↗</div>
            </a>
            <a class="help-source-card" href="https://www.reddit.com/r/footballmanagergames/comments/16fuksi/a_not_so_short_guide_to_meta_player_attributes/" target="_blank" rel="noopener noreferrer">
              <div class="help-source-badge help-source-badge-rd">Reddit · Мета-гайд</div>
              <div class="help-source-title">u/florin133 - A Not So Short Guide to Meta Player Attributes</div>
              <div class="help-source-desc">Классическое исследование мета-атрибутов Football Manager, ставшее основой для тировых весов и DWRS Classic.</div>
              <div class="help-source-url">reddit.com/r/footballmanagergames/... ↗</div>
            </a>
          </div>
        </div>
      </div>
    `;
  }

  return {
    getLang,
    setLang,
    t,
    fmtPos,
    fmtRoleShort,
    fmtRolePitch,
    fmtFam,
    fmtAttr,
    fmtCountry,
    fmtRadarLabel,
    trTag,
    renderHelpHtml,
    FM_GROUPS_OUTFIELD_EN,
    FM_GROUPS_GK_EN,
    FM_HIDDEN_GROUP_EN,
    ATTR_EN,
  };
})();
