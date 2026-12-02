/**
 * Guru Kula Desam — Vidya Kuteeram Canonical Online Vedic School Data & Profile Engine
 * ====================================================================================
 * Exposes:
 *   - window.GKD_ONLINE_SCHOOL : Canonical date-agnostic curriculum, course catalog (GKD-101..112 + Collegiate),
 *                                3 study tracks, 5 age-stage weekly timetable templates, 36-week academic pacing
 *                                template (4 Terms x 9 Weeks = 56 Lessons/Grade), 30-min class session blueprint,
 *                                placement guide, and 4-credit assessment rubric.
 *   - window.GkdSchoolProfile  : Zero-backend localStorage Student Enrollment, Digital ID Card, Neri Progress
 *                                Aggregator, and Portable JSON Backup Export/Import helper (100% compatible with
 *                                existing `gkd_student_name`, `gkd_completed_*`, `gkd_quiz_*`, and `gkd_note_*`).
 *
 * STRICT INVARIANT: 100% Standard Reusable Templates — ZERO specific calendar dates!
 */
(function () {
  'use strict';

  var STORAGE_KEY = 'gkd_school_enrollment_v1';
  var LEGACY_NAME_KEY = 'gkd_student_name';

  var NERIS_OVERVIEW = [
    {
      id: 'illara_neri',
      num: 1,
      termNum: 1,
      icon: '🏠',
      color: '#38bdf8',
      title_ta: 'இல்லற நெறி',
      title_en: 'Illara Neri — Family & Grihastha Dharma',
      credits: 1,
      lessonsPerGrade: 14,
      vedicAnchor_ta: 'கிருஹ்ய சூத்திரம் • தைத்திரீய சிக்ஷாவல்லி • திருக்குறள் இல்லறவியல் • சித்த நல்வாழ்வு',
      subBranches: [
        { sub: 1, code: '1.1', title_ta: 'மழலைப் பண்பு, தாலாட்டு & அன்பு வளர்ப்பு' },
        { sub: 2, code: '1.2', title_ta: 'தாய், தந்தை & குரு வழிபாடு' },
        { sub: 3, code: '1.3', title_ta: 'வாழ்க்கைத் துணை & இல்லற நல்லறம்' },
        { sub: 4, code: '1.4', title_ta: 'விருந்தோம்பல் & பஞ்ச மகா யக்ஞம்' },
        { sub: 5, code: '1.5', title_ta: 'சுற்றந்தழால், நல்நட்பு & சத்சங்கம்' },
        { sub: 6, code: '1.6', title_ta: 'இன்சொல், பொறையுடைமை & அன்புடைமை' },
        { sub: 7, code: '1.7', title_ta: 'சத்துவ உணவு, ஆயுர்வேத & சித்த நல்வாழ்வு' }
      ]
    },
    {
      id: 'dharma_neri',
      num: 2,
      termNum: 2,
      icon: '⚖️',
      color: '#34d399',
      title_ta: 'தர்ம நெறி',
      title_en: 'Dharma Neri — Ethics, Vedangas & Karma Yoga',
      credits: 1,
      lessonsPerGrade: 14,
      vedicAnchor_ta: 'யஜுர்வேத கர்ம காண்டம் • 6 வேதாங்கங்கள் • திருக்குறள் அறம்-பொருள் • கீதை கர்ம யோகம்',
      subBranches: [
        { sub: 1, code: '2.1', title_ta: 'வாய்மை, நேர்மை & உள்ளத்தூய்மை' },
        { sub: 2, code: '2.2', title_ta: 'ஜீவகாருண்யம், அஹிம்சை & இயற்கை அறம்' },
        { sub: 3, code: '2.3', title_ta: 'கல்வி, கேள்வி & ஆறு வேதாங்கக் கலைகள்' },
        { sub: 4, code: '2.4', title_ta: 'ஊக்கம், வினைத்திட்பம் & காலமறிதல்' },
        { sub: 5, code: '2.5', title_ta: 'ஈகை, ஒப்புரவு & சமூக உழவாரத் தொண்டு' },
        { sub: 6, code: '2.6', title_ta: 'அறப் பொருளியல், நீதி ஆட்சி & தற்காப்பு வீரம்' },
        { sub: 7, code: '2.7', title_ta: 'நிஷ்காம கர்ம யோகம் & சுயதர்மம்' }
      ]
    },
    {
      id: 'bhakti_neri',
      num: 3,
      termNum: 3,
      icon: '🪔',
      color: '#fbbf24',
      title_ta: 'பக்தி நெறி',
      title_en: 'Bhakti Neri — Thirumurai, Puranas & Agamas',
      credits: 1,
      lessonsPerGrade: 14,
      vedicAnchor_ta: 'சாமவேத பண்ணிசை • பன்னிரு திருமுறை • திவ்வியப் பிரபந்தம் • 23 புராணங்கள் & 28 ஆகமங்கள்',
      subBranches: [
        { sub: 1, code: '3.1', title_ta: 'முழுமுதற் கணபதி, குரு & நவக்கிரக வணக்கம்' },
        { sub: 2, code: '3.2', title_ta: 'பன்னிரு திருமுறை, சாமவேத பண்ணிசை & சிவ பக்தி' },
        { sub: 3, code: '3.3', title_ta: 'கௌமார நெறி, திருப்புகழ் & கவசப் பாராயணம்' },
        { sub: 4, code: '3.4', title_ta: 'வைணவ சரணாகதி & நாலாயிர திவ்வியப் பிரபந்தம்' },
        { sub: 5, code: '3.5', title_ta: 'சாக்த வழிபாடு, அம்பிகை & முப்பெரும் தேவியர் துதி' },
        { sub: 6, code: '3.6', title_ta: 'இரு இதிகாசங்கள், 18 மகாபுராணங்கள் & அடியார் சரிதம்' },
        { sub: 7, code: '3.7', title_ta: 'ஆகம விஞ்ஞானம், சிற்ப சாத்திரம் & திருக்கோயில் தல வரலாறு' }
      ]
    },
    {
      id: 'gnana_neri',
      num: 4,
      termNum: 4,
      icon: '☸️',
      color: '#c084fc',
      title_ta: 'ஞான நெறி',
      title_en: 'Gnana Neri — Upanishads, Yoga, Siddhanta & Science',
      credits: 1,
      lessonsPerGrade: 14,
      vedicAnchor_ta: '108 உபநிடதங்கள் • பதஞ்சலி-திருமூலர் யோகம் • 14 சித்தாந்த சாத்திரங்கள் • திருவருட்பா & அறிவியல்',
      subBranches: [
        { sub: 1, code: '4.1', title_ta: 'வேத மந்திர விஞ்ஞானம், பிரணவ நாதம் & வாக்குத் தவம்' },
        { sub: 2, code: '4.2', title_ta: 'தியானம், பிராணாயாமம் & அஷ்டாங்க ராஜ யோகம்' },
        { sub: 3, code: '4.3', title_ta: '108 உபநிடத பிரம்மவித்யா & பிரஸ்தானத்ரய வேதாந்தம்' },
        { sub: 4, code: '4.4', title_ta: 'சைவ சித்தாந்த மெய்ப்பொருள் & பதினான்கு சாத்திரங்கள்' },
        { sub: 5, code: '4.5', title_ta: 'அருட்பெருஞ்ஜோதி சுத்த சன்மார்க்கம் & ஆன்மநேய ஒருமைப்பாடு' },
        { sub: 6, code: '4.6', title_ta: 'ஆத்ம விசாரணை, மெய்யுணர்தல் & ஜீவன்முக்தி' },
        { sub: 7, code: '4.7', title_ta: 'வேத-நவீன அறிவியல், அண்டவியல் & உணர்வு ஆராய்ச்சி' }
      ]
    }
  ];

  var SCHOOL_META = {
    name_ta: 'குரு குல தேசம் — வித்யா குடீரம் இணைய வேதப் பள்ளி',
    name_en: 'Guru Kula Desam — Vidya Kuteeram Online Vedic School',
    shortBrand_ta: 'வித்யா குடீரம் இணைய வேதப் பள்ளி',
    totalGrades: 12,
    nerisPerGrade: 4,
    subCategoriesPerNeri: 7,
    totalSubCategories: 28,
    lessonsPerSubCategory: 2,
    lessonsPerNeri: 14,
    lessonsPerGrade: 56,
    stepsPerLesson: 5,
    totalSchoolLessons: 672,
    creditsPerGrade: 4,
    academicTerms: 4,
    weeksPerTerm: 9,
    academicWeeks: 36,
    higherEdPrograms: 11,
    higherEdFellowships: 7,
    feePolicy_ta: '100% கட்டணமில்லா தர்மார்த்த இணையப் பள்ளி (Zero Tuition • Open Global Gurukulam)',
    scheduleMode_ta: 'தரப்படுத்தப்பட்ட வாராந்திர & 36-வாரக் கல்வித் திட்ட வார்ப்புரு (Standardized Template — எந்த நாளிலும் வாரம் 1-லிருந்து தொடங்கலாம்)',
    liveCohortNote_ta: 'சுய-வேக மற்றும் வார்ப்புரு வகுப்புகள் 100% இப்போதே செயல்படுகின்றன. எதிர்கால நேரலை ஆச்சார்ய சத்சங்க வகுப்புகள் தொடங்கும்போது, உங்கள் தற்போதைய மாணவர் அடையாள எண் (Student ID) மற்றும் கற்றல் முன்னேற்றம் எவ்வித மாற்றமுமின்றி நேரலை வகுப்புடன் இணைந்துகொள்ளும்.'
  };

  var STUDY_TRACKS = [
    {
      id: 'track_daily_self',
      code: 'TRK-DAILY-25',
      icon: '💻',
      color: '#38bdf8',
      short_ta: 'தினசரி 25-நிமிட நெறி',
      title_ta: 'சுய-வேக தினசரி நெறி • Self-Paced Daily 25-Min Track',
      rhythm_ta: 'திங்கள் – வெள்ளி தினமும் 25 நிமிடங்கள் • சனி/ஞாயிறு மீள்பார்வை & 3 Ds சாதனா',
      pacing_ta: '1 பாடம் (5 படிகள்) = 2–3 நாட்கள் → வாரம் 2 பாடங்கள் → 28 கற்றல் வாரங்கள் + 8 மீள்பார்வை/செயல்திட்ட வாரங்கள் = 36-வாரக் கல்வியாண்டு',
      lessonsPerWeek: 2,
      weeklyMinutes: 145,
      idealFor_ta: 'வழக்கமான பள்ளி/கல்லூரிப் படிப்புடன் தினமும் மாலை அல்லது இளங்காலை நிதானமாகப் பயிலும் மாணவர்கள்'
    },
    {
      id: 'track_weekend_satsang',
      code: 'TRK-WKND-SAT',
      icon: '👨‍👩‍👧',
      color: '#fbbf24',
      short_ta: 'வார இறுதி சத்சங்கம்',
      title_ta: 'வார இறுதி சத்சங்க வகுப்பு • Weekend Live / Family Cohort Template',
      rhythm_ta: 'சனி 45 நிமிடம் (இல்லற & தர்ம நெறி) + ஞாயிறு 45 நிமிடம் (பக்தி பண்ணிசை & ஞான தியானம்) + வார நாட்களில் தினமும் 5 நிமிட 3 Ds சாதனா',
      pacing_ta: 'வார இறுதி 2 அமர்வுகளில் 2 பாடங்கள் + வார நாட்களில் 3 Ds நற்செயல் பயிற்சி → 36 வாரங்களில் 56 பாடங்கள் நிறைவு',
      lessonsPerWeek: 2,
      weeklyMinutes: 115,
      idealFor_ta: 'சனி-ஞாயிறுகளில் பெற்றோர்-குழந்தைகள் இணைந்து குடும்ப சத்சங்கமாகப் பயிலும் இல்லங்கள் & உலகத் தமிழ்க் குடும்பங்கள்'
    },
    {
      id: 'track_intensive_trimester',
      code: 'TRK-TRIM-12W',
      icon: '🔥',
      color: '#34d399',
      short_ta: '12-வாரத் தீவிர நெறி',
      title_ta: '12-வாரத் தீவிரப் பருவ நெறி • 12-Week Trimester Track',
      rhythm_ta: 'வாரம் 4 அமர்வுகள் × 30 நிமிடம் — ஒரு பருவத்திற்கு 1 வேத நெறி (12 வாரங்களில் 14 பாடங்கள்)',
      pacing_ta: '12 வாரங்களில் 1 நெறி (14 பாடங்கள் + மதிப்பீடு) நிறைவு • 4 பருவங்களில் (4 × 14 = 56 பாடங்கள்) முழுத் தரம் தேர்ச்சி',
      lessonsPerWeek: 2,
      weeklyMinutes: 135,
      idealFor_ta: 'ஒரு நேரத்தில் ஒரு வேத நெறியை ஆழமாக முடிக்க விரும்பும் மூத்த மாணவர்கள் (தரம் 9–12) & விடுமுறைப் பருவக் கற்றல்'
    }
  ];

  var PREFERRED_SLOTS = [
    {
      id: 'slot_brahma_morning',
      label_ta: '🌅 காலை பிரம்ம முகூர்த்தம் / இளங்காலை (06:00 – 06:30)',
      short_ta: 'காலை பிராதಃ ஸ்மரண வேளை'
    },
    {
      id: 'slot_after_school',
      label_ta: '🌇 மாலை கற்றல் வேளை (17:30 – 18:00)',
      short_ta: 'மாலை கற்றல் வேளை'
    },
    {
      id: 'slot_family_evening',
      label_ta: '🪔 இரவு இல்லச் சத்சங்கம் (19:30 – 20:00)',
      short_ta: 'இரவு இல்லச் சத்சங்கம்'
    },
    {
      id: 'slot_weekend_satsang',
      label_ta: '🕉️ சனி & ஞாயிறு காலை சத்சங்கம் (08:30 – 09:15)',
      short_ta: 'வார இறுதி சத்சங்க வேளை'
    }
  ];

  // Date-agnostic Day-of-Week + Time-Slot Templates by Age Stage
  var WEEKLY_TIMETABLE_TEMPLATES = {
    stage_primary: {
      id: 'stage_primary',
      badge_ta: 'தரம் 1–4 • 4–9 வயது',
      title_ta: 'தொடக்கப் பள்ளி வாராந்திர மாதிரி (20 நிமிடம் / அமர்வு)',
      sessionMinutes: 20,
      weeklyTotal_ta: 'வாரம் ~2.5 மணி நேரம்',
      focus_ta: 'இனிய கதை கேட்டல், பெற்றோர் பாத வணக்கம், எளிய பண்ணிசை & நற்பழக்க விதைப்பு',
      days: [
        { dayNum: 1, day_ta: 'திங்கள்', morning_ta: 'பிராதಃ ஸ்மரணம்: தாய்-தந்தை வணக்கம் & 3 ஓம்காரம் (5 நிமி)', session_ta: 'பாடம் 1 — படி 1 & 2: திருவாக்கு உச்சரிப்பு & எளிய பொருள் (20 நிமி)', night_ta: 'ஆத்ம பரிசீலனை: இன்சொல் நினைவு (3 நிமி)' },
        { dayNum: 2, day_ta: 'செவ்வாய்', morning_ta: 'விநாயகர் துதி & ஆழ்ந்த மூச்சுப் பயிற்சி (5 நிமி)', session_ta: 'பாடம் 1 — படி 3 & 4: புராணக் கதை கேட்டல் & பண்ணிசைப் பாடல் (20 நிமி)', night_ta: 'நன்றியுணர்வுப் பிரார்த்தனை (3 நிமி)' },
        { dayNum: 3, day_ta: 'புதன்', morning_ta: 'ஆத்திசூடி / கொன்றைவேந்தன் ஓதுதல் (5 நிமி)', session_ta: 'பாடம் 1 — படி 5: 3 Ds நற்செயல் & சுய-தேர்வு நிறைவு (20 நிமி)', night_ta: 'இன்று செய்த உதவி பகிர்வு (3 நிமி)' },
        { dayNum: 4, day_ta: 'வியாழன்', morning_ta: 'குரு வணக்கம் & திருக்குறள் ஒப்பித்தல் (5 நிமி)', session_ta: 'பாடம் 2 — படி 1, 2 & 3: திருவாக்கு & நீதிக் கதை உரையாடல் (20 நிமி)', night_ta: 'பொறுமை & அன்பு சிந்தனை (3 நிமி)' },
        { dayNum: 5, day_ta: 'வெள்ளி', morning_ta: 'அம்பிகை / கலைமகள் துதி & மலர் வணக்கம் (5 நிமி)', session_ta: 'பாடம் 2 — படி 4 & 5: இசை தரிசனம் & 3 Ds சாதனா நிறைவு (20 நிமி)', night_ta: 'இறை நாம ஸ்மரணம் (3 நிமி)' },
        { dayNum: 6, day_ta: 'சனி', morning_ta: 'பறவை / பசுவுக்கு உணவிடல் — பூத யக்ஞம் (10 நிமி)', session_ta: 'இல்லச் சத்சங்கம்: வாரத்தின் 2 கதைகளைப் பெற்றோரிடம் கூறுதல் (20 நிமி)', night_ta: 'குடும்பக் கூட்டுப் பிரார்த்தனை (5 நிமி)' },
        { dayNum: 7, day_ta: 'ஞாயிறு', morning_ta: 'திருக்கோயில் தரிசனம் / இல்ல தீப வழிபாடு (15 நிமி)', session_ta: 'ஓய்வு & பண்ணிசை மகிழ்வு: பிடித்த திருமுறை/பாடல் கேட்டல் (15 நிமி)', night_ta: 'அடுத்த வாரச் சங்கற்பம் (3 நிமி)' }
      ]
    },
    stage_middle: {
      id: 'stage_middle',
      badge_ta: 'தரம் 5–8 • 10–13 வயது',
      title_ta: 'நடுநிலைப் பள்ளி வாராந்திர மாதிரி (25 நிமிடம் / அமர்வு)',
      sessionMinutes: 25,
      weeklyTotal_ta: 'வாரம் ~3 மணி நேரம்',
      focus_ta: 'பன்னிரு திருமுறைப் பண்ணிசை, ஜீவகாருண்யம், 63 நாயன்மார் சரிதம் & தினசரி சாதனா ஒழுக்கம்',
      days: [
        { dayNum: 1, day_ta: 'திங்கள்', morning_ta: 'பிராதಃ ஸ்மரணம்: காயத்ரி / பஞ்சாக்ஷரம் & பிராணாயாமம் (8 நிமி)', session_ta: 'பாடம் 1 — படி 1 & 2: மூல நூல் சுலோகம், பதவுரை & விரிவுரை (25 நிமி)', night_ta: 'ஆத்ம பரிசீலனை: வாய்மை ஆய்வு (5 நிமி)' },
        { dayNum: 2, day_ta: 'செவ்வாய்', morning_ta: 'தேவாரப் பதிகம் 2 பாடல்கள் பண்ணிசை (8 நிமி)', session_ta: 'பாடம் 1 — படி 3 & 4: புராண வரலாறு & வர்ணனை ஆவணப்படம் (25 நிமி)', night_ta: 'சினம் தவிர்த்தல் குறிப்பு (5 நிமி)' },
        { dayNum: 3, day_ta: 'புதன்', morning_ta: 'திருக்குறள் அதிகார மனனம் (8 நிமி)', session_ta: 'பாடம் 1 — படி 5: 3 Ds கடமை-கட்டுப்பாடு-கண்ணியம் & வினாத்தாள் (25 நிமி)', night_ta: 'கற்றல் குறிப்பேடு எழுதுதல் (5 நிமி)' },
        { dayNum: 4, day_ta: 'வியாழன்', morning_ta: 'தக்ஷிணாமூர்த்தி துதி & 5 நிமிட மௌன தியானம் (8 நிமி)', session_ta: 'பாடம் 2 — படி 1, 2 & 3: சாத்திர விளக்கம் & அடியார் சரிதம் (25 நிமி)', night_ta: 'பெரியோர் சொல் போற்றுதல் (5 நிமி)' },
        { dayNum: 5, day_ta: 'வெள்ளி', morning_ta: 'அபிராமி அந்தாதி / திருப்பாவை பாராயணம் (8 நிமி)', session_ta: 'பாடம் 2 — படி 4 & 5: பண்ணிசைப் பயிற்சி & 3 Ds சாதனா நிறைவு (25 நிமி)', night_ta: 'நன்றியுணர்வு தியானம் (5 நிமி)' },
        { dayNum: 6, day_ta: 'சனி', morning_ta: 'பஞ்ச மகா யக்ஞம் & இல்ல உழவார உதவி (15 நிமி)', session_ta: 'வார இறுதி மீள்பார்வை: 2 பாடங்களின் திருவாக்கு & தர்ம உரையாடல் (25 நிமி)', night_ta: 'சத்சங்கக் கதைப் பகிர்வு (5 நிமி)' },
        { dayNum: 7, day_ta: 'ஞாயிறு', morning_ta: 'ஆலய தரிசனம் / தல வரலாறு அறிதல் (20 நிமி)', session_ta: 'ஜீவகாருண்யச் செயல்: செடி வளர்ப்பு / உயிர்களுக்கு உணவிடல் (20 நிமி)', night_ta: 'வார முன்னேற்றப் பதிவு (5 நிமி)' }
      ]
    },
    stage_high: {
      id: 'stage_high',
      badge_ta: 'தரம் 9–10 • 14–15 வயது',
      title_ta: 'உயர்நிலைப் பள்ளி வாராந்திர மாதிரி (30 நிமிடம் / அமர்வு)',
      sessionMinutes: 30,
      weeklyTotal_ta: 'வாரம் ~3.5 மணி நேரம்',
      focus_ta: 'திருக்குறள் பொருட்பால் தர்க்கம், இதிகாச தர்ம விசாரணை, ஆகம அறிவியல் & வாக்குத் தவம்',
      days: [
        { dayNum: 1, day_ta: 'திங்கள்', morning_ta: 'பிராதಃ ஸ்மரணம்: நாடி சுத்தி பிராணாயாமம் & சங்கற்பம் (10 நிமி)', session_ta: 'பாடம் 1 — படி 1 & 2: மூல சாத்திரப் பதவுரை & தர்க்க விரிவுரை (30 நிமி)', night_ta: 'ஆத்ம பரிசீலனை: வாக்குத் தூய்மை (5 நிமி)' },
        { dayNum: 2, day_ta: 'செவ்வாய்', morning_ta: 'திருப்புகழ் / திருவாசகப் பாராயணம் (10 நிமி)', session_ta: 'பாடம் 1 — படி 3 & 4: இதிகாச தர்ம சிக்கல் ஆய்வு & ஆவணப்படம் (30 நிமி)', night_ta: 'திரை நேரக் கட்டுப்பாடு ஆய்வு (5 நிமி)' },
        { dayNum: 3, day_ta: 'புதன்', morning_ta: 'திருக்குறள் பொருட்பால் சிந்தனை (10 நிமி)', session_ta: 'பாடம் 1 — படி 5: 3 Ds வாழ்வியல் பிரயோகம் & சுய-தேர்வு (30 நிமி)', night_ta: 'சிந்தனைக் குறிப்புப் பதிவு (5 நிமி)' },
        { dayNum: 4, day_ta: 'வியாழன்', morning_ta: 'குரு கீதை / சிவஞானபோத சூத்திர மனனம் (10 நிமி)', session_ta: 'பாடம் 2 — படி 1, 2 & 3: மூல நூல் ஒப்பாய்வு & புராண தத்துவம் (30 நிமி)', night_ta: 'மன அழுத்த நிவர்த்தி மௌனம் (5 நிமி)' },
        { dayNum: 5, day_ta: 'வெள்ளி', morning_ta: 'லலிதா / விஷ்ணு சஹஸ்ரநாம தியானம் (10 நிமி)', session_ta: 'பாடம் 2 — படி 4 & 5: தல விஞ்ஞானக் காட்சி & வார சாதனா நிறைவு (30 நிமி)', night_ta: 'சமூகக் கடமை ஆய்வு (5 நிமி)' },
        { dayNum: 6, day_ta: 'சனி', morning_ta: 'யோகாசனம் & பிராணாயாமப் பயிற்சி (15 நிமி)', session_ta: 'தர்ம விசார சத்சங்கம்: வாரப் பாடங்களின் சமூக-அறிவியல் விவாதம் (30 நிமி)', night_ta: 'இல்லறப் பணி பங்கேற்பு (5 நிமி)' },
        { dayNum: 7, day_ta: 'ஞாயிறு', morning_ta: 'திருக்கோயில் சிற்ப / கல்வெட்டு / தல வரலாறு ஆய்வு (25 நிமி)', session_ta: 'மூல நூல் நூலக வாசிப்பு (moola-nool.html) & மீள்பார்வை (20 நிமி)', night_ta: 'அடுத்த வார இலக்குத் திட்டம் (5 நிமி)' }
      ]
    },
    stage_senior: {
      id: 'stage_senior',
      badge_ta: 'தரம் 11–12 • 16–18 வயது',
      title_ta: 'மேல்நிலைப் பள்ளி வாராந்திர மாதிரி (35 நிமிடம் / அமர்வு)',
      sessionMinutes: 35,
      weeklyTotal_ta: 'வாரம் ~4 மணி நேரம்',
      focus_ta: 'பகவத் கீதை நிஷ்காம கர்ம யோகம், தச உபநிடதம், திருமந்திரம், சன்மார்க்கம் & மன உறுதி',
      days: [
        { dayNum: 1, day_ta: 'திங்கள்', morning_ta: 'பிரம்ம முகூர்த்த தியானம் & பிரணவ ஜபம் (12 நிமி)', session_ta: 'பாடம் 1 — படி 1 & 2: கீதை/உபநிடத மூல சுலோகம் & பாஷ்ய விரிவுரை (35 நிமி)', night_ta: 'ஸ்திதப்பிரக்ஞன் சுய-ஆய்வு (5 நிமி)' },
        { dayNum: 2, day_ta: 'செவ்வாய்', morning_ta: 'திருமந்திரம் / அருட்பெருஞ்ஜோதி அகவல் வாசிப்பு (10 நிமி)', session_ta: 'பாடம் 1 — படி 3 & 4: தத்துவ வரலாறு & அறிவியல் வர்ணனைப் படம் (35 நிமி)', night_ta: 'விவேக-வைராக்கியக் குறிப்பு (5 நிமி)' },
        { dayNum: 3, day_ta: 'புதன்', morning_ta: 'தைத்திரீய சிக்ஷாவல்லி அறக்கட்டளை மனனம் (10 நிமி)', session_ta: 'பாடம் 1 — படி 5: சுயதர்மச் செயல்திட்டம் & தேர்ச்சி வினாத்தாள் (35 நிமி)', night_ta: 'கர்ம யோக மனப்பதிவு (5 நிமி)' },
        { dayNum: 4, day_ta: 'வியாழன்', morning_ta: 'அஷ்டாங்க ராஜ யோக தாரணை-தியானம் (12 நிமி)', session_ta: 'பாடம் 2 — படி 1, 2 & 3: சித்தாந்த-வேதாந்த ஒப்பாய்வு & காவியம் (35 நிமி)', night_ta: 'அகந்தை கரைப்பு மௌனம் (5 நிமி)' },
        { dayNum: 5, day_ta: 'வெள்ளி', morning_ta: 'பன்னிரு திருமுறை / திவ்வியப் பிரபந்த இசை (10 நிமி)', session_ta: 'பாடம் 2 — படி 4 & 5: தியான இசை & வார 3 Ds சாதனா நிறைவு (35 நிமி)', night_ta: 'ஆன்மநேய ஒருமைப்பாட்டுச் சிந்தனை (5 நிமி)' },
        { dayNum: 6, day_ta: 'சனி', morning_ta: 'சூரிய நமஸ்காரம் & பிராணாயாம ஒழுங்கு (15 நிமி)', session_ta: 'வேதாந்த-அறிவியல் கருத்தரங்கு / இளைய மாணவருக்கு வழிகாட்டல் (35 நிமி)', night_ta: 'குடும்ப தர்ம உரையாடல் (5 நிமி)' },
        { dayNum: 7, day_ta: 'ஞாயிறு', morning_ta: 'உழவாரத் தொண்டு / அன்னதான சேவைப் பங்கேற்பு (30 நிமி)', session_ta: 'பருவ ஆய்வேடு & மூல சாத்திரத் தொகுப்பு மீள்பார்வை (25 நிமி)', night_ta: 'வார நிறைவு ஆத்ம சமர்ப்பணம் (5 நிமி)' }
      ]
    },
    stage_college: {
      id: 'stage_college',
      badge_ta: 'உயர்கல்வி 18+ • B.A. / M.A. / Ph.D.',
      title_ta: 'வேதாந்த வித்யாபீட ஆராய்ச்சி மாதிரி (45 நிமிடம் / அமர்வு)',
      sessionMinutes: 45,
      weeklyTotal_ta: 'வாரம் ~5–6 மணி நேரம்',
      focus_ta: 'பிரஸ்தானத்ரய பாஷ்யம், 14 மெய்கண்ட சாத்திரங்கள், இல்லற முக்தி & நவீன அறிவியல் ஒப்பாய்வு',
      days: [
        { dayNum: 1, day_ta: 'திங்கள்', morning_ta: 'பிராதಃ சந்தியா / அஷ்டாங்க தியான சாதனா (15 நிமி)', session_ta: 'மூல சாத்திர பாஷ்ய வாசிப்பு: உபநிடதம் / சிவஞானபோதம் (45 நிமி)', night_ta: 'சாட்சி பாவனை நிதித்யாசனம் (10 நிமி)' },
        { dayNum: 2, day_ta: 'செவ்வாய்', morning_ta: 'பஞ்ச மகா யக்ஞ அனுஷ்டானம் (15 நிமி)', session_ta: 'இல்லற தர்மவியல்: திருக்குறள் பரிமேலழகர் உரை & கிருஹஸ்த நெறி (45 நிமி)', night_ta: 'ஈகோ கரைப்பு ஆத்ம விசாரணை (10 நிமி)' },
        { dayNum: 3, day_ta: 'புதன்', morning_ta: 'பதஞ்சலி யோக சூத்திர பாராயணம் (15 நிமி)', session_ta: 'நியாய-தர்க்கப் பிரமாண ஆய்வு & ஒப்பீட்டு மெய்யியல் (45 நிமி)', night_ta: 'மௌன தியானம் (10 நிமி)' },
        { dayNum: 4, day_ta: 'வியாழன்', morning_ta: 'தக்ஷிணாமூர்த்தி & குரு பரம்பரை தியானம் (15 நிமி)', session_ta: 'வர்ணனை ஆவணப்படக் கருத்தரங்கு: ஆகம & குவாண்டம் உணர்வியல் (45 நிமி)', night_ta: 'ஆய்வுக் குறிப்பேடு தொகுப்பு (10 நிமி)' },
        { dayNum: 5, day_ta: 'வெள்ளி', morning_ta: 'திருவாசகம் / திருவருட்பா அனுபூதி வாசிப்பு (15 நிமி)', session_ta: 'சமூக அறப்பணி & அடுத்த தலைமுறைக்குப் பாடம் கற்பித்தல் பயிற்சி (45 நிமி)', night_ta: 'சமரச சன்மார்க்கச் சிந்தனை (10 நிமி)' },
        { dayNum: 6, day_ta: 'சனி', morning_ta: 'காயகற்ப பிராணாயாமம் & சித்த நல்வாழ்வு (20 நிமி)', session_ta: 'வார இறுதிச் சாத்திர விவாத அரங்கம் (Vakyartha Satsang • 45 நிமி)', night_ta: 'இல்லற நல்லிணக்க உரையாடல் (10 நிமி)' },
        { dayNum: 7, day_ta: 'ஞாயிறு', morning_ta: 'திருக்கோயில் ஆகமக் கள ஆய்வு / சமூக சேவை (40 நிமி)', session_ta: 'பட்டய ஆய்வேடு (Dissertation / Fellowship Portfolio) எழுதுதல் (30 நிமி)', night_ta: 'வாராந்திர சச்சிதானந்த சமர்ப்பணம் (10 நிமி)' }
      ]
    }
  };

  function build36WeekAcademicTemplate() {
    var termsMeta = [
      {
        termNumber: 1,
        id: 'term_1_illara',
        weeksRange_ta: 'வாரம் 1 – 9',
        title_ta: 'பருவம் 1 • இல்லற நெறி (வாரம் 1–9)',
        neriId: 'illara_neri',
        neriIcon: '🏠',
        neriColor: '#38bdf8',
        neriTitle_ta: '1. இல்லற நெறி',
        credits: 1,
        lessonsCount: 14,
        projectWeekTitle_ta: 'குடும்ப பஞ்ச மகா யக்ஞச் செயல்திட்டம் (Family Sadhana Project)',
        projectWeekSadhana_ta: 'பெற்றோர் பாத வணக்கம், விருந்தோம்பல், இன்சொல் மற்றும் இல்லச் சத்சங்கத்தை 7 நாட்கள் தொடர்ந்து நடத்திப் பதிவு செய்தல்.',
        reviewWeekTitle_ta: 'பருவம் 1 சிந்தனை மீள்பார்வை & இல்லற நெறிப் பதக்கம் (Term 1 Review & Badge)',
        reviewWeekSadhana_ta: '1.1 முதல் 1.7 வரையிலான 14 பாடங்களின் சுய-தேர்வு நிறைவு & இல்லறச் சான்றுப் பதக்கம் பெறுதல்.'
      },
      {
        termNumber: 2,
        id: 'term_2_dharma',
        weeksRange_ta: 'வாரம் 10 – 18',
        title_ta: 'பருவம் 2 • தர்ம நெறி (வாரம் 10–18)',
        neriId: 'dharma_neri',
        neriIcon: '⚖️',
        neriColor: '#34d399',
        neriTitle_ta: '2. தர்ம நெறி',
        credits: 1,
        lessonsCount: 14,
        projectWeekTitle_ta: 'ஜீவகாருண்ய & உழவாரத் தொண்டுச் செயல்திட்டம் (Jeevakarunya / Seva Project)',
        projectWeekSadhana_ta: 'பறவை-விலங்குகளுக்கு உணவிடல், மரம் பேணுதல் அல்லது ஒரு பிடி அரிசி ஈகைத் தொண்டினை இல்லத்தில் செயல்படுத்துதல்.',
        reviewWeekTitle_ta: 'பருவம் 2 மீள்பார்வை & தர்ம நெறிப் பதக்கம் (Term 2 Review & Badge)',
        reviewWeekSadhana_ta: '2.1 முதல் 2.7 வரையிலான 14 பாடங்களின் வினாத்தாள் தேர்ச்சி & தர்மச் சான்றுப் பதக்கம் பெறுதல்.'
      },
      {
        termNumber: 3,
        id: 'term_3_bhakti',
        weeksRange_ta: 'வாரம் 19 – 27',
        title_ta: 'பருவம் 3 • பக்தி நெறி (வாரம் 19–27)',
        neriId: 'bhakti_neri',
        neriIcon: '🪔',
        neriColor: '#fbbf24',
        neriTitle_ta: '3. பக்தி நெறி',
        credits: 1,
        lessonsCount: 14,
        projectWeekTitle_ta: 'பன்னிரு திருமுறைப் பண்ணிசை & புராணப் பாராயணம் (Thirumurai & Purana Recital)',
        projectWeekSadhana_ta: 'இல்லத்தினர் முன்பு 2 திருமுறை/திவ்வியப் பிரபந்தப் பாடல்களைப் பண்ணோடு பாடி, ஒரு அடியார் வரலாற்றை எடுத்துரைத்தல்.',
        reviewWeekTitle_ta: 'பருவம் 3 மீள்பார்வை & பக்தி நெறிப் பதக்கம் (Term 3 Review & Badge)',
        reviewWeekSadhana_ta: '3.1 முதல் 3.7 வரையிலான 14 பாடங்களின் நிறைவு & பக்திச் சான்றுப் பதக்கம் பெறுதல்.'
      },
      {
        termNumber: 4,
        id: 'term_4_gnana',
        weeksRange_ta: 'வாரம் 28 – 36',
        title_ta: 'பருவம் 4 • ஞான நெறி (வாரம் 28–36)',
        neriId: 'gnana_neri',
        neriIcon: '☸️',
        neriColor: '#c084fc',
        neriTitle_ta: '4. ஞான நெறி',
        credits: 1,
        lessonsCount: 14,
        projectWeekTitle_ta: 'தியான யோகம் & வேத-அறிவியல் தொகுப்பாய்வு (Meditation & Vedic-Science Synthesis)',
        projectWeekSadhana_ta: 'தினமும் 10 நிமிட பிராணாயாம-மௌன தியானப் பயிற்சி மற்றும் கற்ற வேத-அறிவியல் உண்மையைச் சுருக்கமாக எழுதுதல்.',
        reviewWeekTitle_ta: 'ஆண்டு நிறைவுப் பட்டமளிப்பு & தரத் தேர்ச்சிச் சான்றிதழ் (Annual Graduation & Grade Diploma)',
        reviewWeekSadhana_ta: '4 நெறிகளின் 56 பாடங்களும் (4 Credits) நிறைவடைந்து அடுத்த தரத்திற்கு உயர்தல் & பட்டயச் சான்றிதழ் அச்சிடுதல்!'
      }
    ];

    return termsMeta.map(function (tm, tIdx) {
      var neriObj = NERIS_OVERVIEW[tIdx];
      var startWeek = tIdx * 9 + 1;
      var weeks = [];

      neriObj.subBranches.forEach(function (sb, sIdx) {
        var wkNum = startWeek + sIdx;
        var lessonStart = sIdx * 2 + 1;
        weeks.push({
          week: wkNum,
          termWeek: sIdx + 1,
          type: 'study',
          typeBadge_ta: 'பாட வாரம்',
          subCode: sb.code,
          subNumber: sb.sub,
          lessonsCount: 2,
          lessonsLabel_ta: 'பாடம் ' + lessonStart + ' & ' + (lessonStart + 1) + ' (2 பாடங்கள்)',
          title_ta: sb.code + ' ' + sb.title_ta,
          sadhana_ta: '5-படி வாசிப்பு (திருவாக்கு → விரிவுரை → கதை → இசை → 3 Ds சாதனா)'
        });
      });

      weeks.push({
        week: startWeek + 7,
        termWeek: 8,
        type: 'project',
        typeBadge_ta: 'செயல்திட்ட வாரம்',
        subCode: null,
        subNumber: 1,
        lessonsCount: 0,
        lessonsLabel_ta: 'நடைமுறை சாதனா வாரம்',
        title_ta: tm.projectWeekTitle_ta,
        sadhana_ta: tm.projectWeekSadhana_ta
      });

      weeks.push({
        week: startWeek + 8,
        termWeek: 9,
        type: 'review',
        typeBadge_ta: tIdx === 3 ? 'பட்டமளிப்பு வாரம்' : 'பருவ நிறைவு வாரம்',
        subCode: null,
        subNumber: 7,
        lessonsCount: 0,
        lessonsLabel_ta: tIdx === 3 ? '56 பாடங்கள் நிறைவு • 4 Credits' : '14 பாடங்கள் மீள்பார்வை • 1 Credit',
        title_ta: tm.reviewWeekTitle_ta,
        sadhana_ta: tm.reviewWeekSadhana_ta
      });

      return {
        termNumber: tm.termNumber,
        id: tm.id,
        weeksRange_ta: tm.weeksRange_ta,
        title_ta: tm.title_ta,
        neriId: tm.neriId,
        neriIcon: tm.neriIcon,
        neriColor: tm.neriColor,
        neriTitle_ta: tm.neriTitle_ta,
        credits: tm.credits,
        lessonsCount: tm.lessonsCount,
        weeks: weeks
      };
    });
  }

  var ACADEMIC_YEAR_TEMPLATE_36_WEEKS = build36WeekAcademicTemplate();

  // Standard 30-Minute Online Class Session Conduct Blueprint
  var CLASS_SESSION_TEMPLATE = [
    {
      phase: 1,
      minutes: '00 – 03 நிமி',
      durationMin: 3,
      icon: '🕉️',
      color: '#fbbf24',
      title_ta: 'குரு & பிரணவ வந்தனம் (Opening Sankalpam)',
      sanskritAnchor_ta: 'ஓம் சஹ நாவவது • மும்முறை பிரணவ நாதம் & முதுகுத்தண்டு நேர் அமர்வு',
      lessonPart: null,
      lessonPartLabel_ta: 'வகுப்புத் தொடக்கம்',
      studentRole_ta: 'கண்களை மூடி 3 ஆழ்ந்த மூச்சுகள் எடுத்து, தாய்-தந்தை-குருவை மனதில் வணங்கி ஒருமுகப்படுதல்.',
      acharyaOrParentRole_ta: 'அமைதியான சூழலை உருவாக்கி, சாந்தி மந்திரத்தை நிதானமாகத் தொடங்கி வைத்தல்.'
    },
    {
      phase: 2,
      minutes: '03 – 10 நிமி',
      durationMin: 7,
      icon: '📜',
      color: '#38bdf8',
      title_ta: 'ஸ்ரவணம் — திருவாக்கு & மூல நூல் கேட்டல் (Sravanam)',
      sanskritAnchor_ta: 'பாடப் படி 1: திருவாக்கு உச்சரிப்பு, சொல்-பொருள் பதவுரை & மூல சாத்திர இணைப்பு',
      lessonPart: 1,
      lessonPartLabel_ta: 'பாடப் படி 1',
      studentRole_ta: 'திருவாக்கைத் தெளிவான உச்சரிப்புடன் இருமுறை ஓதி, அதன் நேர்ப் பொருளை உள்வாங்குதல்.',
      acharyaOrParentRole_ta: 'சொற்களைப் பிரித்து இனிய சந்தத்தோடு வாசித்துக் காட்டி, மூல நூல் பின்னணியை அறிமுகப்படுத்துதல்.'
    },
    {
      phase: 3,
      minutes: '10 – 20 நிமி',
      durationMin: 10,
      icon: '📖',
      color: '#34d399',
      title_ta: 'மனனம் — விரிவுரை & புராணக் கதை உரையாடல் (Mananam)',
      sanskritAnchor_ta: 'பாடப் படி 2 & 3: வாழ்வியல் விரிவுரை + புராண-இதிகாசக் கதை & "ஏன்? எவ்வாறு?" சிந்தனை',
      lessonPart: 3,
      lessonPartLabel_ta: 'பாடப் படி 2 & 3',
      studentRole_ta: 'கதையின் அற முடிச்சை ஆராய்ந்து, "நான் அந்த இடத்தில் இருந்தால் என்ன செய்வேன்?" எனச் சிந்தித்தல்.',
      acharyaOrParentRole_ta: 'வர்ணனைக் குறிப்பின் (Oral Narration Guide) வழியே கதையை உணர்வோடு கூறி இரு வினாக்கள் எழுப்புதல்.'
    },
    {
      phase: 4,
      minutes: '20 – 26 நிமி',
      durationMin: 6,
      icon: '🎵',
      color: '#f472b6',
      title_ta: 'பண்ணிசை & காட்சி தரிசனம் (Sacred Chanting & Visual Darshan)',
      sanskritAnchor_ta: 'பாடப் படி 4: திருமுறை / திருப்புகழ் / திருக்குறள் இசைப் படம் & வர்ணனை ஆவணப்படம்',
      lessonPart: 4,
      lessonPartLabel_ta: 'பாடப் படி 4',
      studentRole_ta: 'இசைக் காணொளியைச் செவிமடுத்து வரிகளோடு உடன் பாடுதல் அல்லது தல வரலாற்றைத் தரிசித்தல்.',
      acharyaOrParentRole_ta: 'பாடலின் பண்/தாள நயத்தையும் திருத்தலச் சிறப்பையும் சுருக்கமாகச் சுட்டிக்காட்டுதல்.'
    },
    {
      phase: 5,
      minutes: '26 – 30 நிமி',
      durationMin: 4,
      icon: '🌿',
      color: '#c084fc',
      title_ta: 'நிதித்யாசனம் — 3 Ds சங்கற்பம் & சுய-தேர்வு (Nididhyasanam)',
      sanskritAnchor_ta: 'பாடப் படி 5: கடமை (Duty) • கட்டுப்பாடு (Discipline) • கண்ணியம் (Dignity) வார உறுதிமொழி',
      lessonPart: 5,
      lessonPartLabel_ta: 'பாடப் படி 5',
      studentRole_ta: 'சுய-பரிசோதனை வினாவிற்கு விடையளித்து, அவ்வாரத்திற்கான ஒரு 3 Ds நற்செயலை உறுதிபூணுதல்.',
      acharyaOrParentRole_ta: 'மாணவரின் நற்செயல் உறுதியைப் பாராட்டி, "ஓம் சாந்திಃ சாந்திಃ சாந்திಃ" என வகுப்பை நிறைவு செய்தல்.'
    }
  ];

  var GRADE_COURSES_CATALOG = [
    {
      courseCode: 'GKD-101',
      grade: 1,
      stageId: 'stage_primary',
      stage_ta: 'தொடக்கப் பள்ளி (தரம் 1–4)',
      icon: '🌱',
      title_ta: 'தரம் 1 — வியப்பும் மழலை நற்பண்பும்',
      age_band: '4-9',
      age_label: '4–7 வயது (பாலப் பருவம் நிலை 1)',
      weeklyHours: '2.5 மணி',
      sessionMinutes: 20,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'ஆத்திசூடி, கொன்றைவேந்தன், விநாயகர் துதி & எளிய திருக்குறள்',
      corePuranas_ta: 'விநாயகர், பால கிருஷ்ணன், அனுமன் & சிபி சக்கரவர்த்தி கதைகள்',
      graduationOutcome_ta: 'தாய்-தந்தை பாத வணக்கம், இன்சொல் பேசுதல், பகிர்ந்து உண்ணுதல் & இறை நாம அறிமுகம்',
      classroomHref: 'tharam-1.html',
      readerHref: 'books.html?grade=1'
    },
    {
      courseCode: 'GKD-102',
      grade: 2,
      stageId: 'stage_primary',
      stage_ta: 'தொடக்கப் பள்ளி (தரம் 1–4)',
      icon: '🌿',
      title_ta: 'தரம் 2 — திருவடிவங்களும் அக-புறத் தூய்மையும்',
      age_band: '6-9',
      age_label: '6–8 வயது (பாலப் பருவம் நிலை 2)',
      weeklyHours: '2.5 மணி',
      sessionMinutes: 20,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'ஔவையார் நல்வழி, திருமுறை மழலைப் பாடல்கள் & பிரணவ ஒலி',
      corePuranas_ta: 'முருகப்பெருமான், திருநாவுக்கரசர் & இயற்கை வழிபாட்டுக் கதைகள்',
      graduationOutcome_ta: 'தன் சுத்தம், ஆலய மரியாதை, உண்மை பேசுதல் & சிறியோர்-உயிர்களிடம் அன்பு',
      classroomHref: 'tharam-2.html',
      readerHref: 'books.html?grade=2'
    },
    {
      courseCode: 'GKD-103',
      grade: 3,
      stageId: 'stage_primary',
      stage_ta: 'தொடக்கப் பள்ளி (தரம் 1–4)',
      icon: '⭐',
      title_ta: 'தரம் 3 — கால ஒழுங்கும் நால்வர் பக்தி நெறியும்',
      age_band: '6-9',
      age_label: '7–9 வயது (பாலப் பருவம் நிலை 3)',
      weeklyHours: '2.5 மணி',
      sessionMinutes: 20,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'திருக்குறள் அறத்துப்பால், மூவர் தேவாரம் & வேத காயத்ரி அறிமுகம்',
      corePuranas_ta: 'சமய குரவர் நால்வர், குகன் சகோதரப் பாசம் & தம்மபதக் கதைகள்',
      graduationOutcome_ta: 'காலையில் குறித்த நேரத்தில் எழுதல், இல்லத்தில் சிறு உதவிகள் & பண்ணிசைப் பாராயணம்',
      classroomHref: 'tharam-3.html',
      readerHref: 'books.html?grade=3'
    },
    {
      courseCode: 'GKD-104',
      grade: 4,
      stageId: 'stage_primary',
      stage_ta: 'தொடக்கப் பள்ளி (தரம் 1–4)',
      icon: '🌊',
      title_ta: 'தரம் 4 — பிரபஞ்ச நல்லிணக்கமும் விருந்தோம்பலும்',
      age_band: '6-9',
      age_label: '8–9 வயது (பாலப் பருவம் நிறைவு)',
      weeklyHours: '2.5 மணி',
      sessionMinutes: 20,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'நன்னெறி, திருப்பாவை-திருவெம்பாவை & மஹாமிருத்யுஞ்ஜய மந்திரம்',
      corePuranas_ta: 'பாற்கடல் அமுதம், நீலகண்ட தியாகம் & விதுரர் விருந்தோம்பல்',
      graduationOutcome_ta: 'விருந்தினர் உபசரிப்பு, 5 நிமிட மூச்சு ஒருமைப்பாடு & தொடக்கப் பள்ளி அடிப்படைத் தேர்ச்சி',
      classroomHref: 'tharam-4.html',
      readerHref: 'books.html?grade=4'
    },
    {
      courseCode: 'GKD-105',
      grade: 5,
      stageId: 'stage_middle',
      stage_ta: 'நடுநிலைப் பள்ளி (தரம் 5–8)',
      icon: '🪔',
      title_ta: 'தரம் 5 — உள்ளத்தூய்மையும் பஞ்ச மகா யக்ஞமும்',
      age_band: '10-13',
      age_label: '10–11 வயது (இளம் பருவம் நிலை 1)',
      weeklyHours: '3.0 மணி',
      sessionMinutes: 25,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'திருக்குறள் வாய்மை-அருளுடைமை, பஞ்சாக்ஷரம் & தம்மபதம்',
      corePuranas_ta: 'திருநீலகண்ட நாயனார், மார்க்கண்டேய புராணம் & அடியார் வரலாறு',
      graduationOutcome_ta: 'செயலின் நோக்கத் தூய்மை, தினசரி 5 இல்லற வேள்விகள் & ஜீவகாருண்யப் பழக்கம்',
      classroomHref: 'tharam-5.html',
      readerHref: 'books.html?grade=5'
    },
    {
      courseCode: 'GKD-106',
      grade: 6,
      stageId: 'stage_middle',
      stage_ta: 'நடுநிலைப் பள்ளி (தரம் 5–8)',
      icon: '🏹',
      title_ta: 'தரம் 6 — இராமாயணக் கடமை நெறியும் கல்வித் தவமும்',
      age_band: '10-13',
      age_label: '11–12 வயது (இளம் பருவம் நிலை 2)',
      weeklyHours: '3.0 மணி',
      sessionMinutes: 25,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'குறள் கல்வியியல், 6 வேதாங்க அறிமுகம், கந்த சஷ்டி கவசம் & நாலடியார்',
      corePuranas_ta: 'கம்பராமாயணம் (பால-அயோத்தியா காண்டம்) & பழமுதிர்சோலை முருகன் லீலை',
      graduationOutcome_ta: 'பித்ரு வாக்கியப் பணிவு, கேள்வி ஞானம், நல்நட்புத் தேர்தல் & உச்சரிப்புத் தெளிவு',
      classroomHref: 'tharam-6.html',
      readerHref: 'books.html?grade=6'
    },
    {
      courseCode: 'GKD-107',
      grade: 7,
      stageId: 'stage_middle',
      stage_ta: 'நடுநிலைப் பள்ளி (தரம் 5–8)',
      icon: '⚡',
      title_ta: 'தரம் 7 — மன உறுதியும் வாக்குத் தவமும்',
      age_band: '10-13',
      age_label: '12–13 வயது (இளம் பருவம் நிலை 3)',
      weeklyHours: '3.0 மணி',
      sessionMinutes: 25,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'திருக்குறள் ஊக்கமுடைமை, அபிராமி அந்தாதி & திருமந்திர ஆசன-பிராணாயாமம்',
      corePuranas_ta: 'கிஷ்கிந்தா-சுந்தர காண்டம் (அனுமன் திட்பம்) & ததீசி முனிவர் தியாகம்',
      graduationOutcome_ta: 'சோம்பலின்மை, நாவடக்கம் (இன்சொல்/மௌனம்), உணர்ச்சிச் சமநிலை & உழவாரத் தொண்டு',
      classroomHref: 'tharam-7.html',
      readerHref: 'books.html?grade=7'
    },
    {
      courseCode: 'GKD-108',
      grade: 8,
      stageId: 'stage_middle',
      stage_ta: 'நடுநிலைப் பள்ளி (தரம் 5–8)',
      icon: '🏛️',
      title_ta: 'தரம் 8 — சதுர் ஆசிரம மாண்பும் ஆலய ஆகம அறிமுகமும்',
      age_band: '10-13',
      age_label: '13 வயது (இளம் பருவம் நிறைவு)',
      weeklyHours: '3.0 மணி',
      sessionMinutes: 25,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'திருக்குறள் இல்வாழ்க்கை-விருந்தோம்பல், திருவாசகம் & வள்ளலார் ஜீவகாருண்யம்',
      corePuranas_ta: 'பெரியபுராணம், ஆண்டாள் திருப்பாவை சரிதம் & பாடல் பெற்ற தல வரலாறுகள்',
      graduationOutcome_ta: 'இல்லறத்தின் மேன்மை உணர்தல், ஆலய தத்துவ அறிவு & நடுநிலைப் பள்ளிப் பட்டயத் தகுதி',
      classroomHref: 'tharam-8.html',
      readerHref: 'books.html?grade=8'
    },
    {
      courseCode: 'GKD-109',
      grade: 9,
      stageId: 'stage_high',
      stage_ta: 'உயர்நிலைப் பள்ளி (தரம் 9–10)',
      icon: '⚖️',
      title_ta: 'தரம் 9 — தர்ம விசாரணையும் அறப் பொருளியலும்',
      age_band: '14-15',
      age_label: '14 வயது (உயர்நிலைப் பருவம் நிலை 1)',
      weeklyHours: '3.5 மணி',
      sessionMinutes: 30,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'திருக்குறள் பொருட்பால், விதுர நீதி, தர்க்க சங்கிரஹம் & சிவஞானபோத அடிப்படை',
      corePuranas_ta: 'மகாபாரத சபா-வன பர்வம் (யக்ஷ பிரஸ்னம்) & அம்பரீஷ மகாராஜா பொறுமை',
      graduationOutcome_ta: 'அறச் சிக்கல்களில் பகுத்தறிவுத் தெளிவு, பொறையுடைமை & நேர்மையான உழைப்பு நெறி',
      classroomHref: 'tharam-9.html',
      readerHref: 'books.html?grade=9'
    },
    {
      courseCode: 'GKD-110',
      grade: 10,
      stageId: 'stage_high',
      stage_ta: 'உயர்நிலைப் பள்ளி (தரம் 9–10)',
      icon: '📜',
      title_ta: 'தரம் 10 — சாந்தி தர்மமும் ஆகம-அறிவியல் ஆராய்ச்சியும்',
      age_band: '14-15',
      age_label: '15 வயது (உயர்நிலைப் பருவம் நிறைவு)',
      weeklyHours: '3.5 மணி',
      sessionMinutes: 30,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'குறள் செங்கோன்மை-வினைத்திட்பம், விநாயகர் அகவல், கந்தர் அநுபூதி & மஹாவாக்கியங்கள்',
      corePuranas_ta: 'மகாபாரத சாந்தி பர்வம் (பீஷ்மர் உபதேசம்), வள்ளல் பாரி & 21 தல வரலாறுகள்',
      graduationOutcome_ta: 'குடிமை நேர்மை, திருக்கோயில் கட்டிடக்கலை விஞ்ஞான அறிவு & உயர்நிலைப் பள்ளித் தேர்ச்சி',
      classroomHref: 'tharam-10.html',
      readerHref: 'books.html?grade=10'
    },
    {
      courseCode: 'GKD-111',
      grade: 11,
      stageId: 'stage_senior',
      stage_ta: 'மேல்நிலைப் பள்ளி (தரம் 11–12)',
      icon: '☸️',
      title_ta: 'தரம் 11 — நிஷ்காம கர்ம யோகமும் மன அழுத்த வெற்றியும்',
      age_band: '16-18',
      age_label: '16–17 வயது (மேல்நிலைப் பருவம் நிலை 1)',
      weeklyHours: '4.0 மணி',
      sessionMinutes: 35,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'பகவத் கீதை (அத். 1–9), கடோபநிடதம், பதஞ்சலி யோக சூத்திரம் & திருமந்திரம்',
      corePuranas_ta: 'கீதோபதேச வரலாறு, புண்டரீகன் பெற்றோர் சேவை & நாரத பக்தி சூத்திரம்',
      graduationOutcome_ta: 'தேர்வு/வாழ்க்கை அழுத்தங்களைக் கடக்கும் ஸ்திதப்பிரக்ஞ மனநிலை & பயன் கருதா கடமை யோகம்',
      classroomHref: 'tharam-11.html',
      readerHref: 'books.html?grade=11'
    },
    {
      courseCode: 'GKD-112',
      grade: 12,
      stageId: 'stage_senior',
      stage_ta: 'மேல்நிலைப் பள்ளி (தரம் 11–12)',
      icon: '🪷',
      title_ta: 'தரம் 12 — பூர்ண சான்றாண்மையும் வேதாந்த-அறிவியல் ஒருமையும்',
      age_band: '16-18',
      age_label: '17–18 வயது (பள்ளி இறுதிப் பட்டமளிப்பு)',
      weeklyHours: '4.0 மணி',
      sessionMinutes: 35,
      totalLessons: 56,
      credits: 4,
      coreScriptures_ta: 'பகவத் கீதை (அத். 10–18), தைத்திரீய-மாண்டூக்ய உபநிடதம், சிவஞானபோதம் & அருட்பெருஞ்ஜோதி அகவல்',
      corePuranas_ta: 'லோகசங்கிரஹ சான்றோர் சரிதம், சத்யமேவ ஜயதே மரபு & பிரம்மாண்ட அண்டவியல்',
      graduationOutcome_ta: 'இல்லறத் தலைமைத் தகுதி, ஆத்ம விசாரத் தெளிவு & உயர்கல்வி வித்யாபீட (B.A./B.Sc.) நேரடித் தகுதி',
      classroomHref: 'tharam-12.html',
      readerHref: 'books.html?grade=12'
    }
  ];

  var COLLEGIATE_TIERS_CATALOG = [
    {
      courseCode: 'GKD-UG-201',
      tierKey: 'ug',
      stageId: 'stage_college',
      stage_ta: 'உயர்கல்வி வித்யாபீடம் (18+)',
      icon: '🎓',
      title_ta: 'இளங்கலைப் பட்டப் படிப்புகள் (B.A. / B.Sc. • 5 துறைகள்)',
      age_band: '18+',
      age_label: '18+ வயது • 3 ஆண்டுகள் (6 பருவங்கள்)',
      weeklyHours: '5.0 மணி',
      programsCount: 5,
      credits: 120,
      coreScriptures_ta: 'திருக்குறள் இல்லறவியல், தத்வ போதம், விவேகசூடாமணி, சிவஞானபோதம் & பதஞ்சலி யோகம்',
      graduationOutcome_ta: 'இல்லறத் தலைமைத்துவம், அத்வைத-சைவ சித்தாந்த அடிப்படை & உணர்வுநிலை அறிவியல் தேர்ச்சி',
      classroomHref: 'higher-studies.html#tierUG'
    },
    {
      courseCode: 'GKD-PG-301',
      tierKey: 'pg',
      stageId: 'stage_college',
      stage_ta: 'உயர்கல்வி வித்யாபீடம் (18+)',
      icon: '📜',
      title_ta: 'முதுகலை ஆச்சார்யப் படிப்புகள் (M.A. / Acharya • 4 துறைகள்)',
      age_band: '18+',
      age_label: '21+ வயது • 2 ஆண்டுகள் (4 பருவங்கள்)',
      weeklyHours: '6.0 மணி',
      programsCount: 4,
      credits: 80,
      coreScriptures_ta: 'பிரஸ்தானத்ரய பாஷ்யம் (உபநிடதம், பிரம்ம சூத்திரம், கீதை) & 14 மெய்கண்ட சாத்திரங்கள்',
      graduationOutcome_ta: 'மூல சாத்திர பாஷ்ய ஆய்வுத் திறன் & குருகுல ஆச்சார்ய கற்பித்தல் தகுதி',
      classroomHref: 'higher-studies.html#tierPG'
    },
    {
      courseCode: 'GKD-PHD-401',
      tierKey: 'phd',
      stageId: 'stage_college',
      stage_ta: 'உயர்கல்வி வித்யாபீடம் (18+)',
      icon: '⚛️',
      title_ta: 'முனைவர் ஆராய்ச்சிப் பீடம் (Ph.D. Vidyavaridhi • 3 ஆய்வுக் களங்கள்)',
      age_band: '18+',
      age_label: 'ஆராய்ச்சியாளர்கள் • ஆய்வேடு & களப்பணி',
      weeklyHours: '6.5 மணி',
      programsCount: 3,
      credits: 90,
      coreScriptures_ta: 'இல்லற நிர்வாண தத்துவம், குவாண்டம் வேதாந்த இயற்பியல் & திராவிட ஆகமக் கட்டிடக்கலை',
      graduationOutcome_ta: 'வேத-நவீன அறிவியல் ஒப்பீட்டு ஆய்வேடு & உலகளாவிய சனாதன மெய்யியல் பங்களிப்பு',
      classroomHref: 'higher-studies.html#tierPhD'
    },
    {
      courseCode: 'GKD-DIP-501',
      tierKey: 'fel',
      stageId: 'stage_college',
      stage_ta: 'உயர்கல்வி வித்யாபீடம் (18+)',
      icon: '🏛️',
      title_ta: 'உயர் ஆய்வாளர் சிறப்புப் பட்டயங்கள் (Executive Fellowships • 7 பட்டயங்கள்)',
      age_band: '18+',
      age_label: '18+ இல்லறத்தார் & பணியிலிருப்போருக்கு (36 வாரங்கள்)',
      weeklyHours: '4.0 மணி',
      programsCount: 7,
      credits: 40,
      coreScriptures_ta: 'மாண்புறு இல்லற தர்மம், ஓலைச்சுவடியியல், பதினெண் சித்தர் மருத்துவம் & தியான சாதனா',
      graduationOutcome_ta: 'பணியிலிருந்தவாறே 1 ஆண்டில் ஒரு சிறப்புத் துறையில் முழுமையான செயல்முறைத் தேர்ச்சி',
      classroomHref: 'higher-studies.html#tierFel'
    }
  ];

  var PLACEMENT_GUIDE = [
    {
      id: 'place_4_6',
      ageBadge_ta: '4 – 6 வயது',
      stage_ta: 'மழலை & பாலத் தொடக்கம்',
      recommendedGrade: 1,
      recommendedCode: 'GKD-101',
      recommendedTrack: 'track_weekend_satsang',
      desc_ta: 'பெற்றோர் வாசித்துக் காட்டும் படக் கதைகள், தாலாட்டு, விநாயகர்-கிருஷ்ணன் பாடல்கள் மற்றும் தாய்-தந்தை வணக்கம் வழி தரம் 1-லிருந்து தொடங்கலாம்.',
      href: 'tharam-1.html'
    },
    {
      id: 'place_6_9',
      ageBadge_ta: '6 – 9 வயது',
      stage_ta: 'தொடக்கப் பள்ளி (தரம் 1–4)',
      recommendedGrade: 2,
      recommendedCode: 'GKD-101 .. GKD-104',
      recommendedTrack: 'track_daily_self',
      desc_ta: 'பள்ளி வகுப்பிற்கு ஏற்ப தரம் 1 முதல் தரம் 4 வரை தேர்ந்தெடுக்கலாம். தினமும் 20 நிமிடம் ஆத்திசூடி, புராணக் கதை மற்றும் எளிய 3 Ds நற்பழக்கப் பயிற்சி.',
      href: 'tharam-1.html'
    },
    {
      id: 'place_10_13',
      ageBadge_ta: '10 – 13 வயது',
      stage_ta: 'நடுநிலைப் பள்ளி (தரம் 5–8)',
      recommendedGrade: 5,
      recommendedCode: 'GKD-105 .. GKD-108',
      recommendedTrack: 'track_daily_self',
      desc_ta: 'பன்னிரு திருமுறைப் பண்ணிசை, ஜீவகாருண்யம், இராமாயணக் கடமை நெறி மற்றும் பஞ்ச மகா யக்ஞப் பயிற்சியுடன் தரம் 5–8-ல் இணையலாம்.',
      href: 'tharam-5.html'
    },
    {
      id: 'place_14_15',
      ageBadge_ta: '14 – 15 வயது',
      stage_ta: 'உயர்நிலைப் பள்ளி (தரம் 9–10)',
      recommendedGrade: 9,
      recommendedCode: 'GKD-109 .. GKD-110',
      recommendedTrack: 'track_daily_self',
      desc_ta: 'திருக்குறள் பொருட்பால், மகாபாரத தர்ம விசாரணை, தர்க்க சாத்திரம் மற்றும் ஆகமக் கோயில் விஞ்ஞானத்துடன் தரம் 9–10 பயிலலாம்.',
      href: 'tharam-9.html'
    },
    {
      id: 'place_16_18',
      ageBadge_ta: '16 – 18 வயது',
      stage_ta: 'மேல்நிலைப் பள்ளி (தரம் 11–12)',
      recommendedGrade: 11,
      recommendedCode: 'GKD-111 .. GKD-112',
      recommendedTrack: 'track_intensive_trimester',
      desc_ta: 'பகவத் கீதை கர்ம யோகம், தச உபநிடதம், சிவஞானபோதம் மற்றும் மன அழுத்தத்தை வெல்லும் ராஜ யோக தியானத்துடன் தரம் 11–12 பயிலலாம்.',
      href: 'tharam-11.html'
    },
    {
      id: 'place_18_plus',
      ageBadge_ta: '18+ வயது & பெற்றோர்',
      stage_ta: 'உயர்கல்வி வித்யாபீடம் (B.A. / M.A. / Ph.D. / பட்டயம்)',
      recommendedGrade: 'higher',
      recommendedCode: 'GKD-UG-201 / GKD-DIP-501',
      recommendedTrack: 'track_weekend_satsang',
      desc_ta: 'இளங்கலை இல்லற தர்மம், அத்வைத வேதாந்தம், சைவ சித்தாந்தம், சித்த மருத்துவம் மற்றும் முனைவர் ஆய்வுப் பட்டயங்களில் நேரடியாக இணையலாம்.',
      href: 'higher-studies.html'
    }
  ];

  var ASSESSMENT_RUBRIC = {
    creditsPerGrade: 4,
    lessonsPerCredit: 14,
    lessonsPerGrade: 56,
    summary_ta: 'மனப்பாட அழுத்தமின்றி, அறிவுத் தெளிவும் இல்லற நற்செயலும் இணைந்த 4-மதிப்பீட்டுத் தூண்கள் (1 தரம் = 4 வேத நெறிகள் = 4 Credits = 56 பாடங்கள்):',
    pillars: [
      {
        num: 1,
        weight: '40%',
        icon: '📚',
        color: '#38bdf8',
        title_ta: '5-படிப் பாட வாசிப்பு நிறைவு (5-Step Lesson Mastery)',
        desc_ta: 'ஒவ்வொரு பாடத்திலும் உள்ள திருவாக்கு, விரிவுரை, புராணக் கதை, இசை தரிசனம் மற்றும் சாதனா ஆகிய 5 படிகளையும் நிதானமாகப் பயின்று முடித்தல் (56 பாடங்கள்).'
      },
      {
        num: 2,
        weight: '25%',
        icon: '✅',
        color: '#fbbf24',
        title_ta: 'சுய-பரிசோதனை வினாத்தாள் தேர்ச்சி (Contemplative Self-Check)',
        desc_ta: 'ஒவ்வொரு உட்பிரிவின் முடிவிலும் உள்ள அற-மெய்யியல் சிந்தனை வினாக்களுக்குச் சரியான விடையளித்துப் பொருளுணர்வை உறுதி செய்தல்.'
      },
      {
        num: 3,
        weight: '25%',
        icon: '🌿',
        color: '#34d399',
        title_ta: '3 Ds வாழ்வியல் சாதனா நடைமுறை (Weekly Practical Sadhana)',
        desc_ta: 'கடமை (Duty), கட்டுப்பாடு (Discipline), கண்ணியம் (Dignity) ஆகிய 3 Ds உறுதிமொழியை இல்லத்தில் வாழ்ந்து காட்டிப் பெற்றோர்/வழிகாட்டி ஒப்புதல் பெறுதல்.'
      },
      {
        num: 4,
        weight: '10%',
        icon: '🪔',
        color: '#c084fc',
        title_ta: 'பருவச் செயல்திட்டம் & பண்ணிசை அரங்கேற்றம் (Term Capstone)',
        desc_ta: 'ஒவ்வொரு 9-வாரப் பருவத்தின் 8-ஆம் வாரத்தில் பஞ்ச யக்ஞம் / ஜீவகாருண்ய சேவை / திருமுறைப் பாராயணம் / தியானப் பதிவை நிறைவு செய்தல்.'
      }
    ],
    diplomaLevels: [
      { badge_ta: 'பருவப் பதக்கம் (1 Credit)', req_ta: '1 வேத நெறியின் 14 பாடங்கள் நிறைவு' },
      { badge_ta: 'தரத் தேர்ச்சிச் சான்றிதழ் (4 Credits)', req_ta: '4 வேத நெறிகளின் 56 பாடங்களும் நிறைவு' },
      { badge_ta: 'வித்யா குடீரம் சான்றோன் விருது (48 Credits)', req_ta: 'தரம் 1 முதல் 12 வரை 672 பாடங்கள் முழுமை' }
    ]
  };

  // =========================================================================
  // Student Profile, Enrollment & Portable JSON Backup Helper
  // =========================================================================
  function generateStudentId() {
    var chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    var code = '';
    for (var i = 0; i < 6; i++) {
      code += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    return 'GKD-STU-' + code;
  }

  function recommendGradeForAgeBand(ageBand) {
    var map = {
      '4-6': { grade: 1, courseCode: 'GKD-101', label_ta: 'தரம் 1 (மழலை & பால அடிப்படை)' },
      '6-9': { grade: 1, courseCode: 'GKD-101', label_ta: 'தரம் 1–4 (தொடக்கப் பள்ளி)' },
      '10-13': { grade: 5, courseCode: 'GKD-105', label_ta: 'தரம் 5–8 (நடுநிலைப் பள்ளி)' },
      '14-15': { grade: 9, courseCode: 'GKD-109', label_ta: 'தரம் 9–10 (உயர்நிலைப் பள்ளி)' },
      '16-18': { grade: 11, courseCode: 'GKD-111', label_ta: 'தரம் 11–12 (மேல்நிலைப் பள்ளி)' },
      '18+': { grade: 'higher', courseCode: 'GKD-UG-201', label_ta: 'உயர்கல்வி வித்யாபீடம் (18+)' }
    };
    return map[ageBand] || map['6-9'];
  }

  function getCourseForGrade(gradeOrHigher) {
    if (gradeOrHigher === 'higher' || gradeOrHigher === 'college' || gradeOrHigher === '18+') {
      return COLLEGIATE_TIERS_CATALOG[0];
    }
    var gNum = parseInt(gradeOrHigher, 10);
    if (!isNaN(gNum) && gNum >= 1 && gNum <= 12) {
      return GRADE_COURSES_CATALOG[gNum - 1];
    }
    return GRADE_COURSES_CATALOG[0];
  }

  function getTrackById(trackId) {
    for (var i = 0; i < STUDY_TRACKS.length; i++) {
      if (STUDY_TRACKS[i].id === trackId) return STUDY_TRACKS[i];
    }
    return STUDY_TRACKS[0];
  }

  function getSlotById(slotId) {
    for (var i = 0; i < PREFERRED_SLOTS.length; i++) {
      if (PREFERRED_SLOTS[i].id === slotId) return PREFERRED_SLOTS[i];
    }
    return PREFERRED_SLOTS[1];
  }

  function deterministicStudentIdFromSeed(seedStr) {
    var chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    var h1 = 2166136261;
    var h2 = 16777619;
    var s = String(seedStr || '').toLowerCase().trim();
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      h1 ^= c;
      h1 = Math.imul(h1, 16777619) >>> 0;
      h2 = ((h2 << 5) - h2 + c) >>> 0;
    }
    var code = '';
    for (var j = 0; j < 6; j++) {
      var v = ((j % 2 === 0 ? h1 : h2) >>> (j * 4)) & 31;
      code += chars.charAt(v % chars.length);
    }
    return 'GKD-STU-' + code;
  }

  function normalizeProfile(raw, legacyName) {
    var obj = (raw && typeof raw === 'object') ? raw : {};
    var enrolledGrade = obj.enrolledGrade;
    if (enrolledGrade !== 'higher') {
      var g = parseInt(enrolledGrade, 10);
      enrolledGrade = (!isNaN(g) && g >= 1 && g <= 12) ? g : 1;
    }
    var course = getCourseForGrade(enrolledGrade);
    var cleanName = String(obj.studentName || legacyName || '').trim();
    var cleanEmail = String(obj.email || '').trim().toLowerCase();
    var googleSub = String(obj.googleSub || '').trim();
    var avatarUrl = String(obj.avatarUrl || '').trim();
    var authProvider = obj.authProvider === 'google' || googleSub || cleanEmail ? 'google' : 'local';
    var emailVerified = Boolean(obj.emailVerified);
    var stuId = String(obj.studentId || '');
    if ((googleSub || cleanEmail) && (!stuId || stuId.indexOf('GKD-STU-') !== 0 || obj._autoGeneratedId)) {
      stuId = deterministicStudentIdFromSeed(googleSub || cleanEmail);
    } else if (stuId.indexOf('GKD-STU-') !== 0) {
      stuId = cleanEmail ? deterministicStudentIdFromSeed(cleanEmail) : generateStudentId();
    }
    return {
      version: 2,
      studentId: stuId,
      studentName: cleanName,
      email: cleanEmail,
      emailVerified: emailVerified,
      avatarUrl: avatarUrl,
      authProvider: authProvider,
      googleSub: googleSub,
      lastCloudSyncAt: String(obj.lastCloudSyncAt || ''),
      ageBand: obj.ageBand || (enrolledGrade === 'higher' ? '18+' : course.age_band || '6-9'),
      enrolledGrade: enrolledGrade,
      enrolledCourseCode: obj.enrolledCourseCode || course.courseCode,
      collegiateProgram: String(obj.collegiateProgram || '').trim(),
      studyTrack: getTrackById(obj.studyTrack).id,
      preferredSlot: getSlotById(obj.preferredSlot).id,
      parentOrMentorName: String(obj.parentOrMentorName || '').trim(),
      enrolledStatus: obj.enrolledStatus === 'ACTIVE' ? 'ACTIVE' : ((cleanName || cleanEmail) ? 'ACTIVE' : 'OPEN_GUEST'),
      completedCheckpoints: Array.isArray(obj.completedCheckpoints) ? obj.completedCheckpoints : []
    };
  }

  function getProfile() {
    var raw = null;
    var legacyName = '';
    try {
      legacyName = localStorage.getItem(LEGACY_NAME_KEY) || '';
      var s = localStorage.getItem(STORAGE_KEY);
      if (s) raw = JSON.parse(s);
    } catch (e) {
      raw = null;
    }
    return normalizeProfile(raw, legacyName);
  }

  function isEnrolled() {
    try {
      var s = localStorage.getItem(STORAGE_KEY);
      if (!s) return false;
      var parsed = JSON.parse(s);
      return !!(parsed && parsed.enrolledStatus === 'ACTIVE');
    } catch (e) {
      return false;
    }
  }

  function saveProfile(partial) {
    var current = getProfile();
    var merged = Object.assign({}, current, partial || {});
    if (partial && partial.enrolledGrade !== undefined && !partial.enrolledCourseCode) {
      merged.enrolledCourseCode = getCourseForGrade(partial.enrolledGrade).courseCode;
    }
    var normalized = normalizeProfile(merged, merged.studentName);
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(normalized));
      if (normalized.studentName) {
        localStorage.setItem(LEGACY_NAME_KEY, normalized.studentName);
      }
      if (typeof window.CustomEvent === 'function') {
        window.dispatchEvent(new CustomEvent('gkd:enrollment-updated', { detail: normalized }));
      }
    } catch (e) {
      // Ignore storage quota / private mode restrictions
    }
    return normalized;
  }

  function enrollStudent(formInput) {
    var payload = Object.assign({}, formInput || {}, { enrolledStatus: 'ACTIVE' });
    if (!payload.studentName || !String(payload.studentName).trim()) {
      payload.studentName = 'வித்யா குடீரம் மாணவர்';
    }
    return saveProfile(payload);
  }

  function setEnrolledGrade(gradeOrHigher, optionalCollegiateProgram) {
    var g = (gradeOrHigher === 'higher') ? 'higher' : (parseInt(gradeOrHigher, 10) || 1);
    var course = getCourseForGrade(g);
    var patch = {
      enrolledGrade: g,
      enrolledCourseCode: course.courseCode,
      ageBand: g === 'higher' ? '18+' : course.age_band,
      enrolledStatus: 'ACTIVE'
    };
    if (optionalCollegiateProgram !== undefined) {
      patch.collegiateProgram = String(optionalCollegiateProgram || '').trim();
    }
    return saveProfile(patch);
  }

  function toggleCheckpoint(checkpointId) {
    var prof = getProfile();
    var list = prof.completedCheckpoints.slice();
    var idx = list.indexOf(checkpointId);
    if (idx >= 0) {
      list.splice(idx, 1);
    } else {
      list.push(checkpointId);
    }
    return saveProfile({ completedCheckpoints: list });
  }

  function countSubBranchLessonsDone(g, neriId, c) {
    try {
      var l1 = localStorage.getItem('gkd_completed_' + g + '_' + neriId + '_' + c + '_1') === 'true';
      var l2 = localStorage.getItem('gkd_completed_' + g + '_' + neriId + '_' + c + '_2') === 'true';
      if (l1 || l2) return (l1 ? 1 : 0) + (l2 ? 1 : 0);
      if (localStorage.getItem('gkd_completed_' + g + '_' + neriId + '_' + c) === 'true') return 2;
    } catch (e) {}
    return 0;
  }

  function getProgressSummary(gradeOverride) {
    var prof = getProfile();
    var targetGrade = gradeOverride !== undefined ? gradeOverride : prof.enrolledGrade;
    var gNum = (targetGrade === 'higher') ? 12 : (parseInt(targetGrade, 10) || 1);

    var neriStats = {};
    var gradeLessonsDone = 0;
    var gradeCompletedQuizzes = 0;

    NERIS_OVERVIEW.forEach(function (n) {
      var doneSub = 0;
      var doneLessons = 0;
      var doneQuiz = 0;
      for (var c = 1; c <= 7; c++) {
        var lDone = countSubBranchLessonsDone(gNum, n.id, c);
        doneLessons += lDone;
        if (lDone >= 2) doneSub++;
        try {
          if (
            localStorage.getItem('gkd_quiz_' + gNum + '_' + n.id + '_' + c) === 'true' ||
            localStorage.getItem('gkd_quiz_' + gNum + '_' + n.id + '_' + c + '_1') === 'true' ||
            localStorage.getItem('gkd_quiz_' + gNum + '_' + n.id + '_' + c + '_2') === 'true'
          ) {
            doneQuiz++;
          }
        } catch (e) {}
      }
      gradeLessonsDone += doneLessons;
      gradeCompletedQuizzes += doneQuiz;
      neriStats[n.id] = {
        neriId: n.id,
        title_ta: n.title_ta,
        icon: n.icon,
        color: n.color,
        completedSubBranches: doneSub,
        totalSubBranches: 7,
        completedLessons: doneLessons,
        totalLessons: 14,
        completedQuizzes: doneQuiz,
        percent: Math.round((doneLessons / 14) * 100)
      };
    });

    // Total across all 12 grades (12 x 56 = 672 lessons)
    var schoolLessonsDone = 0;
    for (var g = 1; g <= 12; g++) {
      for (var ni = 0; ni < NERIS_OVERVIEW.length; ni++) {
        var nid = NERIS_OVERVIEW[ni].id;
        for (var ch = 1; ch <= 7; ch++) {
          schoolLessonsDone += countSubBranchLessonsDone(g, nid, ch);
        }
      }
    }

    return {
      grade: gNum,
      isHigherStudies: targetGrade === 'higher',
      gradeLessonsDone: gradeLessonsDone,
      gradeLessonsTotal: 56,
      gradePercent: Math.round((gradeLessonsDone / 56) * 100),
      gradeQuizzesDone: gradeCompletedQuizzes,
      gradeQuizzesTotal: 28,
      schoolLessonsDone: schoolLessonsDone,
      schoolLessonsTotal: 672,
      schoolPercent: Math.round((schoolLessonsDone / 672) * 100),
      checkpointsDone: prof.completedCheckpoints.length,
      byNeri: neriStats
    };
  }

  function buildBackupPayload() {
    var prof = getProfile();
    var storageSnapshot = {};
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (
          k &&
          (k.indexOf('gkd_') === 0 ||
            k.indexOf('gurukula_') === 0 ||
            k === 'GURUKULA_USER_PREFS')
        ) {
          storageSnapshot[k] = localStorage.getItem(k);
        }
      }
    } catch (e) {}
    storageSnapshot[STORAGE_KEY] = JSON.stringify(prof);
    if (prof.studentName) storageSnapshot[LEGACY_NAME_KEY] = prof.studentName;

    return {
      schema: 'gurukuladesam.online_school.backup.v1',
      school: SCHOOL_META.name_ta,
      profile: prof,
      progressSummary: getProgressSummary(prof.enrolledGrade),
      localStorageData: storageSnapshot
    };
  }

  function exportBackupJson() {
    var payload = buildBackupPayload();
    var jsonStr = JSON.stringify(payload, null, 2);
    try {
      var blob = new Blob([jsonStr], { type: 'application/json;charset=utf-8' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      var safeId = (payload.profile.studentId || 'GKD-STU').replace(/[^A-Za-z0-9_-]/g, '');
      a.href = url;
      a.download = safeId + '-gurukuladesam-progress.json';
      document.body.appendChild(a);
      a.click();
      setTimeout(function () {
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      }, 150);
    } catch (e) {}
    return jsonStr;
  }

  function importBackupJson(rawInput) {
    var parsed = typeof rawInput === 'string' ? JSON.parse(rawInput) : rawInput;
    if (!parsed || typeof parsed !== 'object') {
      throw new Error('தவறான காப்புக் கோப்பு (Invalid JSON backup).');
    }
    var restoredCount = 0;
    var map = parsed.localStorageData && typeof parsed.localStorageData === 'object' ? parsed.localStorageData : null;
    if (map) {
      Object.keys(map).forEach(function (k) {
        if (
          k.indexOf('gkd_') === 0 ||
          k.indexOf('gurukula_') === 0 ||
          k === 'GURUKULA_USER_PREFS'
        ) {
          try {
            localStorage.setItem(k, String(map[k]));
            restoredCount++;
          } catch (e) {}
        }
      });
    }
    var savedProfile = parsed.profile
      ? saveProfile(Object.assign({}, parsed.profile, { enrolledStatus: 'ACTIVE' }))
      : getProfile();

    return {
      ok: true,
      restoredKeysCount: restoredCount,
      profile: savedProfile
    };
  }

  var enrollmentHelper = {
    STORAGE_KEY: STORAGE_KEY,
    LEGACY_NAME_KEY: LEGACY_NAME_KEY,
    getProfile: getProfile,
    isEnrolled: isEnrolled,
    saveProfile: saveProfile,
    enrollStudent: enrollStudent,
    setEnrolledGrade: setEnrolledGrade,
    toggleCheckpoint: toggleCheckpoint,
    getProgressSummary: getProgressSummary,
    buildBackupPayload: buildBackupPayload,
    exportBackupJson: exportBackupJson,
    importBackupJson: importBackupJson,
    getCourseForGrade: getCourseForGrade,
    getTrackById: getTrackById,
    getSlotById: getSlotById,
    recommendGradeForAgeBand: recommendGradeForAgeBand,
    deterministicStudentIdFromSeed: deterministicStudentIdFromSeed
  };

  function getWeeklyTimetable(stageId, trackId) {
    var base = WEEKLY_TIMETABLE_TEMPLATES[stageId] || WEEKLY_TIMETABLE_TEMPLATES.stage_primary;
    var track = getTrackById(trackId);
    if (!track || track.id === 'track_daily_self') {
      return Object.assign({}, base, { activeTrack: track });
    }
    var mins = base.sessionMinutes;
    var adaptedDays = base.days.map(function (d) {
      if (track.id === 'track_weekend_satsang') {
        if (d.dayNum <= 5) {
          return {
            dayNum: d.dayNum,
            day_ta: d.day_ta,
            morning_ta: d.morning_ta,
            session_ta: 'வார நாள் 3 Ds சாதனா: ஒரு திருவாக்கு நினைவு & இல்லற நற்செயல் (5 நிமி)',
            night_ta: d.night_ta
          };
        } else if (d.dayNum === 6) {
          return {
            dayNum: 6,
            day_ta: 'சனி',
            morning_ta: d.morning_ta,
            session_ta: 'சத்சங்க வகுப்பு 1 (45 நிமி): பாடம் 1 முழுமை — இல்லற & தர்ம நெறி (திருவாக்கு, கதை & 3 Ds)',
            night_ta: 'குடும்பக் கலந்துரையாடல் (5 நிமி)'
          };
        } else {
          return {
            dayNum: 7,
            day_ta: 'ஞாயிறு',
            morning_ta: d.morning_ta,
            session_ta: 'சத்சங்க வகுப்பு 2 (45 நிமி): பாடம் 2 முழுமை — பக்தி பண்ணிசை, ஆவணப்படம் & ஞான தியானம்',
            night_ta: 'வாரச் சங்கற்ப நிறைவு (5 நிமி)'
          };
        }
      }
      // track_intensive_trimester (4 focused sessions/week: Mon, Tue, Thu, Sat)
      var intensiveMap = {
        1: 'தீவிர அமர்வு 1 (' + Math.max(30, mins) + ' நிமி): நடப்பு நெறியின் பாடம் 1 — திருவாக்கு & விரிவுரை',
        2: 'தீவிர அமர்வு 2 (' + Math.max(30, mins) + ' நிமி): நடப்பு நெறியின் பாடம் 1 — புராணம், இசை & தேர்வு',
        3: 'இடைவெளி மீள்பார்வை (10 நிமி): மூல நூல் சுலோக மனனம் & 3 Ds சாதனா',
        4: 'தீவிர அமர்வு 3 (' + Math.max(30, mins) + ' நிமி): நடப்பு நெறியின் பாடம் 2 — திருவாக்கு & விரிவுரை',
        5: 'சுய-சிந்தனை நாள் (10 நிமி): பண்ணிசை கேட்டல் & குறிப்பேடு எழுதுதல்',
        6: 'தீவிர அமர்வு 4 (' + Math.max(30, mins) + ' நிமி): நடப்பு நெறியின் பாடம் 2 — கதை, தரிசனம் & தேர்வு',
        7: 'பருவத் தொகுப்பு & ஓய்வு (15 நிமி): 12-வார நெறி முன்னேற்றச் சரிபார்ப்பு'
      };
      return {
        dayNum: d.dayNum,
        day_ta: d.day_ta,
        morning_ta: d.morning_ta,
        session_ta: intensiveMap[d.dayNum] || d.session_ta,
        night_ta: d.night_ta
      };
    });

    return Object.assign({}, base, {
      activeTrack: track,
      weeklyTotal_ta: track.id === 'track_weekend_satsang' ? 'சனி 45 நிமி + ஞாயிறு 45 நிமி + வார நாள் 5 நிமி' : 'வாரம் 4 தீவிர அமர்வுகள் (12-வார நெறி)',
      days: adaptedDays
    });
  }

  window.GkdSchoolProfile = enrollmentHelper;

  window.GKD_ONLINE_SCHOOL = {
    version: '1.0.0',
    schoolMeta: SCHOOL_META,
    nerisOverview: NERIS_OVERVIEW,
    studyTracks: STUDY_TRACKS,
    preferredSlots: PREFERRED_SLOTS,
    weeklyTimetableTemplates: WEEKLY_TIMETABLE_TEMPLATES,
    getWeeklyTimetable: getWeeklyTimetable,
    academicYearTemplate36Weeks: ACADEMIC_YEAR_TEMPLATE_36_WEEKS,
    classSessionTemplate: CLASS_SESSION_TEMPLATE,
    gradeCoursesCatalog: GRADE_COURSES_CATALOG,
    collegiateTiersCatalog: COLLEGIATE_TIERS_CATALOG,
    placementGuide: PLACEMENT_GUIDE,
    assessmentRubric: ASSESSMENT_RUBRIC,
    enrollmentHelper: enrollmentHelper
  };
})();
