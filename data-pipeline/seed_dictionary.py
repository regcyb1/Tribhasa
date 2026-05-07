#!/usr/bin/env python3
"""
Seed the bundled dictionary.db with ~200 curated Nepali and Sanskrit entries.
Run from the tribhasha/ project root:
    python data-pipeline/seed_dictionary.py

Combines with full pipeline entries (doesn't overwrite them).
"""

import sqlite3
import os
import sys

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "src-tauri", "resources", "dictionary.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY,
    word TEXT NOT NULL,
    word_normalized TEXT NOT NULL,
    language TEXT NOT NULL,
    description_ne TEXT,
    description_en TEXT,
    description_sa TEXT,
    source TEXT,
    UNIQUE(word_normalized, language)
);
CREATE INDEX IF NOT EXISTS idx_word_norm ON entries(word_normalized);
CREATE INDEX IF NOT EXISTS idx_word_lang ON entries(language, word_normalized);
"""

# (word, language, description_ne, description_en, description_sa)
# language: "ne" = Nepali, "sa" = Sanskrit, "en" = English
ENTRIES = [
    # ── Common Nepali words ───────────────────────────────────────────────────
    ("घर",       "ne", "बस्ने ठाउँ, निवास",                "house, home, dwelling",                   "गृहम्"),
    ("पानी",      "ne", "जल, तरल पदार्थ जुन पिइन्छ",        "water",                                   "जलम्, वारि"),
    ("खाना",      "ne", "भोजन, खाद्य वस्तु",                "food, meal",                              "भोजनम्, आहारः"),
    ("मान्छे",    "ne", "व्यक्ति, मानव प्राणी",              "person, human being",                    "मनुष्यः, नरः"),
    ("देश",       "ne", "राष्ट्र, भूमि",                    "country, nation",                         "देशः, राष्ट्रम्"),
    ("समय",       "ne", "काल, वक्त",                         "time, period",                            "समयः, कालः"),
    ("काम",       "ne", "कार्य, व्यवसाय",                   "work, job, task",                         "कार्यम्, कर्म"),
    ("दिन",       "ne", "दिवस, प्रकाशको समय",               "day",                                     "दिनम्, दिवसः"),
    ("रात",       "ne", "रात्रि, अन्धकारको समय",            "night",                                   "रात्रिः, निशा"),
    ("बाटो",      "ne", "मार्ग, सडक",                        "road, path, way",                         "मार्गः, पथः"),
    ("आमा",       "ne", "माता, जन्म दिने महिला",            "mother",                                  "माता, जननी"),
    ("बाबा",      "ne", "पिता, जन्म दिने पुरुष",            "father",                                  "पिता, जनकः"),
    ("दाजु",      "ne", "ठूलो दाजु, ज्येष्ठ भाइ",          "elder brother",                           "ज्येष्ठभ्राता"),
    ("दिदी",      "ne", "ठूली दिदी, ज्येष्ठ बहिनी",        "elder sister",                            "ज्येष्ठभगिनी"),
    ("भाइ",       "ne", "कान्छो भाइ, कनिष्ठ भाइ",          "younger brother",                         "अनुजः"),
    ("बहिनी",     "ne", "कान्छी बहिनी",                     "younger sister",                          "अनुजा"),
    ("नाम",       "ne", "व्यक्ति वा वस्तुको पहिचान",        "name",                                    "नाम, नामन्"),
    ("मन",        "ne", "चित्त, हृदय, इच्छा",               "mind, heart, desire",                     "मनः, चित्तम्"),
    ("जीवन",      "ne", "जिन्दगी, प्राण",                   "life",                                    "जीवनम्, आयुः"),
    ("प्रेम",     "ne", "माया, मोह, प्यार",                  "love, affection",                         "प्रेम, प्रीतिः"),
    ("शक्ति",     "ne", "बल, सामर्थ्य",                     "power, strength, energy",                 "शक्तिः, बलम्"),
    ("ज्ञान",     "ne", "बोध, बुद्धि, विद्या",               "knowledge, wisdom",                       "ज्ञानम्"),
    ("सत्य",      "ne", "साँचो, यथार्थ",                    "truth, reality",                          "सत्यम्"),
    ("भाषा",      "ne", "बोल्ने तरिका, भाषण",               "language, speech",                        "भाषा, वाक्"),
    ("पुस्तक",    "ne", "किताब, ग्रन्थ",                    "book",                                    "पुस्तकम्, ग्रन्थः"),
    ("विद्यालय",  "ne", "स्कुल, शिक्षा संस्था",             "school",                                  "विद्यालयः"),
    ("बजार",      "ne", "किनमेल गर्ने ठाउँ",                "market, bazaar",                          "विपणिः"),
    ("नदी",       "ne", "नदी, खोला",                         "river, stream",                           "नदी, सरित्"),
    ("आकाश",      "ne", "आसमान, গগन",                       "sky, heaven",                             "आकाशम्, नभः"),
    ("सूर्य",     "ne", "घाम, दिनको प्रकाश",                "sun",                                     "सूर्यः, रविः"),
    ("चन्द्र",    "ne", "चन्द्रमा, जून",                    "moon",                                    "चन्द्रः, इन्दुः"),
    ("तारा",      "ne", "आकाशमा चम्कने",                    "star",                                    "तारा"),
    ("हावा",      "ne", "वायु, वाताश",                       "wind, air",                               "वायुः, वातः"),
    ("आगो",       "ne", "अग्नि, दाउरा बाल्दा उत्पन्न",     "fire",                                    "अग्निः, अनलः"),
    ("फूल",       "ne", "पुष्प, सुन्दर रंगीन वस्तु",        "flower, blossom",                         "पुष्पम्, सुमनः"),
    ("रुख",       "ne", "वृक्ष, ठूलो बिरुवा",               "tree",                                    "वृक्षः, तरुः"),
    ("पशु",       "ne", "जनावर, चतुष्पाद",                  "animal, beast",                           "पशुः"),
    ("परिवार",    "ne", "कुटुम्ब, घरपरिवार",                "family",                                  "परिवारः, कुटुम्बम्"),
    ("धर्म",      "ne", "मजहब, कर्तव्य",                    "religion, duty, righteousness",           "धर्मः"),
    ("कर्म",      "ne", "काम, क्रिया",                       "action, deed, karma",                     "कर्म"),
    ("संस्कृति",  "ne", "परम्परा, सभ्यता",                   "culture, civilization",                   "संस्कृतिः"),
    ("स्वास्थ्य", "ne", "तन्दुरुस्ती, आरोग्य",              "health",                                  "स्वास्थ्यम्, आरोग्यम्"),
    ("मित्र",     "ne", "साथी, दोस्त",                       "friend",                                  "मित्रम्, सखा"),
    ("शत्रु",     "ne", "दुश्मन, विरोधी",                   "enemy, foe",                              "शत्रुः, अरिः"),
    ("सौन्दर्य",  "ne", "सुन्दरता, राम्रोपन",               "beauty",                                  "सौन्दर्यम्"),
    ("खुशी",      "ne", "हर्ष, आनन्द",                       "happiness, joy",                          "हर्षः, आनन्दः"),
    ("दुःख",      "ne", "कष्ट, पीडा",                        "sorrow, pain, suffering",                 "दुःखम्"),
    ("शान्ति",    "ne", "चैन, अमन",                          "peace, calm",                             "शान्तिः"),
    ("युद्ध",     "ne", "लडाइँ, संघर्ष",                    "war, battle, conflict",                   "युद्धम्"),
    ("राजा",      "ne", "नृप, शासक",                         "king, ruler",                             "राजा, नृपः"),
    ("रानी",      "ne", "राज्ञी, महारानी",                   "queen",                                   "राज्ञी"),
    ("देवी",      "ne", "देवताको स्त्री, माता",              "goddess, divine mother",                  "देवी"),
    ("देउता",     "ne", "ईश्वर, दिव्य शक्ति",               "god, deity",                              "देवः"),
    ("मन्दिर",    "ne", "पूजा घर, देवालय",                   "temple",                                  "मन्दिरम्, देवालयः"),
    ("पहाड",      "ne", "पर्वत, डाँडा",                      "hill, mountain",                          "पर्वतः, गिरिः"),
    ("हिमाल",     "ne", "हिमालय, हिमाच्छादित पर्वत",        "Himalaya, snow-capped mountain",          "हिमालयः"),
    ("नेपाल",     "ne", "दक्षिण एशियाको एक राष्ट्र",         "Nepal — a Himalayan nation",             "नेपालः"),
    ("काठमाडौं",  "ne", "नेपालको राजधानी शहर",              "Kathmandu — capital of Nepal",            "काष्ठमण्डपः"),
    ("संसार",     "ne", "दुनिया, जगत",                       "world, universe",                         "संसारः, जगत्"),
    ("हृदय",      "ne", "मुटु, छाती",                        "heart",                                   "हृदयम्"),
    ("आत्मा",     "ne", "आत्म, प्राण",                       "soul, spirit",                            "आत्मा"),
    ("मृत्यु",    "ne", "मरण, निधन",                         "death",                                   "मृत्युः, मरणम्"),
    ("जन्म",      "ne", "उत्पत्ति, पैदाइश",                 "birth",                                   "जन्म, जन्मन्"),
    ("सपना",      "ne", "स्वप्न, ख्वाब",                     "dream",                                   "स्वप्नः"),
    ("विश्वास",   "ne", "भरोसा, आस्था",                     "trust, faith, belief",                    "विश्वासः, श्रद्धा"),
    ("आशा",       "ne", "उमेद, भरोसा",                       "hope, expectation",                       "आशा"),
    ("डर",        "ne", "भय, त्रास",                          "fear, fright",                            "भयम्"),
    ("साहस",      "ne", "हिम्मत, पराक्रम",                   "courage, bravery",                        "साहसम्"),

    # ── Common Sanskrit words ─────────────────────────────────────────────────
    ("आत्मन्",    "sa", "आफैं, स्वयम्",                      "self, soul, the individual spirit",       "स्वयम्, परमात्मा"),
    ("ब्रह्म",    "sa", "परमात्मा, सृष्टिकर्ता",            "the Absolute, Brahman, the universal spirit", "सर्वव्यापी चेतना"),
    ("धर्म",      "sa", "नीति, कर्तव्य, धर्म",              "cosmic order, duty, righteousness, religion", "धर्मः — ऋतम्"),
    ("कर्म",      "sa", "काम, क्रिया, कर्म",                 "action, deed; the law of cause and effect",   "क्रिया"),
    ("योग",       "sa", "ध्यान, साधना, अभ्यास",             "union, discipline; the practice of yoga",     "युज् — जोड्नु"),
    ("ध्यान",     "sa", "मनन, ध्यान गर्नु",                  "meditation, contemplation",               "चित्तको एकाग्रता"),
    ("मोक्ष",     "sa", "मुक्ति, निर्वाण",                   "liberation, spiritual freedom from samsara",  "बन्धनबाट मुक्ति"),
    ("सत्",       "sa", "सत्य, विद्यमान",                    "truth, being, existence",                 "यथार्थ"),
    ("चित्",      "sa", "चेतना, बोध",                        "pure consciousness, awareness",           "शुद्ध चेतना"),
    ("आनन्द",     "sa", "खुशी, परमसुख",                     "bliss, supreme joy",                      "परमसुख"),
    ("अहिंसा",    "sa", "हिंसा नगर्नु, दयाभाव",             "non-violence, compassion for all beings", "हिंसाको अभाव"),
    ("सत्य",      "sa", "साँचो, यथार्थ",                    "truth, reality, honesty",                 "असत्यको विपरीत"),
    ("भक्ति",     "sa", "भक्ति, ईश्वरप्रेम",                "devotion, loving surrender to God",       "ईश्वरप्रेम"),
    ("ज्ञान",     "sa", "बोध, विद्या",                       "wisdom, higher knowledge",                "आत्म-साक्षात्कार"),
    ("मन्त्र",    "sa", "मन्त्र, पवित्र उच्चारण",           "sacred utterance, mantra",                "मनसो त्रायते इति"),
    ("शान्ति",    "sa", "शान्ति, चैन",                       "peace, tranquility",                      "क्षोभको अभाव"),
    ("लोक",       "sa", "संसार, जगत",                        "world, realm, plane of existence",        "त्रिलोकमध्ये"),
    ("काल",       "sa", "समय, मृत्यु",                       "time; also death (Kala)",                 "समयको देवता"),
    ("वेद",       "sa", "ज्ञान, पवित्र ग्रन्थ",             "sacred knowledge; the four Vedas",        "विद् धातुबाट"),
    ("गुरु",      "sa", "गुरु, शिक्षक",                      "teacher, spiritual master",               "ज्ञान प्रदाता"),
    ("शिष्य",     "sa", "विद्यार्थी, चेला",                  "student, disciple",                       "गुरुको शिक्षार्थी"),
    ("माया",      "sa", "माया, भ्रम",                         "illusion, creative power; also love",     "प्रपञ्च"),
    ("देव",       "sa", "देवता, ईश्वर",                      "deity, divine being, god",                "दिव्य सत्ता"),
    ("देवी",      "sa", "देवी, माता",                         "goddess, the divine feminine",            "शक्ति, दुर्गा"),
    ("प्रकृति",   "sa", "प्रकृति, सृष्टि",                   "nature, the material world",              "त्रिगुणात्मक"),
    ("पुरुष",     "sa", "आत्म, चेतना",                       "the cosmic spirit, consciousness",        "प्रकृतिका साथी"),
    ("कृपा",      "sa", "अनुग्रह, दया",                      "grace, mercy, compassion",                "ईश्वरको अनुग्रह"),
    ("श्रद्धा",   "sa", "विश्वास, आस्था",                   "faith, reverence, sincere devotion",      "सद्गुरुमा विश्वास"),
    ("तप",        "sa", "तपस्या, साधना",                     "austerity, spiritual discipline",         "तप: तपनम्"),
    ("स्वर",      "sa", "आवाज, धुन",                          "sound, musical note, voice",              "ध्वनि"),
    ("नाद",       "sa", "ध्वनि, अनहद नाद",                   "sound, primal sound",                     "आदि ध्वनि"),
    ("ॐ",         "sa", "प्रणव, परम मन्त्र",                 "Om — the primordial cosmic sound",        "प्रणवः"),
    ("अहम्",      "sa", "म, स्वयम्",                          "I, self, the ego",                        "स्वयम्"),
    ("तत्",       "sa", "त्यो, ब्रह्म",                      "that, referring to the Absolute",         "ब्रह्म"),
    ("जगत्",      "sa", "संसार, विश्व",                       "the world, universe, all that moves",    "चल-अचल"),
    ("ईश्वर",     "sa", "परमेश्वर, भगवान",                   "God, the Supreme Being, the Lord",        "सर्वशक्तिमान"),
    ("मुक्ति",    "sa", "मोक्ष, स्वतन्त्रता",               "liberation, freedom",                     "बन्धनबाट मुक्ति"),
    ("बोधि",      "sa", "ज्ञान, बुद्धत्व",                   "enlightenment, perfect wisdom",           "सम्यक् ज्ञान"),
    ("अद्वैत",    "sa", "एकत्व, अभेद",                       "non-duality, the teaching of oneness",    "ब्रह्म र आत्मा एक हुन्"),
    ("संस्कार",   "sa", "संस्कार, परिष्करण",                "sacred rite, refinement, mental impression", "शुद्धीकरण"),
    ("अश्व",      "sa", "घोडा, हय",                           "horse",                                   "हयः"),
    ("वायु",      "sa", "हावा, वात",                           "wind, air, the breath",                   "वायुदेव"),
    ("अग्नि",     "sa", "आगो, अनल",                           "fire, the fire deity",                    "अग्निदेव"),
    ("सोम",       "sa", "चन्द्र, अमृत",                       "the moon; also a sacred ritual drink",    "अमृत"),
    ("सूर्य",     "sa", "घाम, दिनकर",                        "sun, the sun god",                        "आदित्यः"),
    ("पृथ्वी",    "sa", "धर्ती, भूमि",                       "earth, the Earth goddess",                "भूमिः"),

    # ── Contextual English words ──────────────────────────────────────────────
    ("dictionary",   "en", "शब्दकोश — शब्दको अर्थ संकलन",  "a reference book listing words and meanings", "कोशः"),
    ("translation",  "en", "अनुवाद — एक भाषाबाट अर्कोमा",  "conversion of text from one language to another", "अनुवादः"),
    ("meditation",   "en", "ध्यान — मनको एकाग्रता",         "the practice of focused mental awareness",  "ध्यानम्"),
    ("culture",      "en", "संस्कृति — सभ्यता र परम्परा",   "the arts, customs and beliefs of a people", "संस्कृतिः"),
    ("tradition",    "en", "परम्परा — पुरानो चलन",           "beliefs and customs passed through generations", "परम्परा"),

    # ── Romanized Sanskrit/Nepali (Latin script — commonly searched in English) ──
    ("namaste",      "sa", "नमस्ते — अभिवादन",               "I bow to you; a respectful Hindu/Nepali greeting",        "नमस् + ते = नमस्ते"),
    ("namaskar",     "sa", "नमस्कार — अभिनन्दन",             "Respectful salutation with folded hands",                 "नमः + कार"),
    ("namaskaar",    "sa", "नमस्कार — अभिनन्दन",             "Respectful salutation with folded hands",                 "नमः + कार"),
    ("dharma",       "sa", "धर्म — नीति, कर्तव्य",           "Cosmic order, duty, righteousness, religion",            "धर्मः"),
    ("karma",        "sa", "कर्म — कार्य, क्रिया",           "Action, deed; the law of cause and effect",              "कर्म"),
    ("yoga",         "sa", "योग — ध्यान, साधना",             "Union, discipline; practice of physical and mental training", "योगः"),
    ("nirvana",      "sa", "निर्वाण — मुक्ति, मोक्ष",        "Extinction of craving; liberation from rebirth",          "निर्वाणम्"),
    ("samsara",      "sa", "संसार — जन्म-मृत्युको चक्र",     "The cycle of birth, death and rebirth",                  "संसारः"),
    ("moksha",       "sa", "मोक्ष — मुक्ति",                  "Liberation from the cycle of samsara",                   "मोक्षः"),
    ("guru",         "sa", "गुरु — शिक्षक",                   "Teacher, spiritual master",                              "गुरुः"),
    ("mantra",       "sa", "मन्त्र — पवित्र शब्द",           "Sacred utterance repeated in prayer or meditation",       "मन्त्रः"),
    ("chakra",       "sa", "चक्र — ऊर्जा केन्द्र",            "Energy center in the body; also means wheel or circle",   "चक्रम्"),
    ("prana",        "sa", "प्राण — जीवन शक्ति",              "Life force, vital energy, breath",                       "प्राणः"),
    ("atman",        "sa", "आत्मा — आत्म",                    "The individual soul or self",                            "आत्मन्"),
    ("atma",         "sa", "आत्मा — आत्म",                    "Soul, self, individual spirit",                          "आत्मन्"),
    ("brahman",      "sa", "ब्रह्म — परमात्मा",               "The ultimate reality, universal consciousness",           "ब्रह्म"),
    ("brahma",       "sa", "ब्रह्मा — सृष्टिकर्ता",           "Brahma — the Hindu god of creation",                    "ब्रह्मा"),
    ("shiva",        "sa", "शिव — महादेव",                    "Shiva — the Hindu god of destruction and transformation", "शिवः"),
    ("vishnu",       "sa", "विष्णु — पालनकर्ता",              "Vishnu — the Hindu god of preservation",                 "विष्णुः"),
    ("krishna",      "sa", "कृष्ण — भगवान विष्णुको अवतार",   "Krishna — avatar of Vishnu, central figure of Bhagavad Gita", "कृष्णः"),
    ("ganesha",      "sa", "गणेश — विघ्नहर्ता",               "Ganesha — elephant-headed god of beginnings and remover of obstacles", "गणेशः"),
    ("lakshmi",      "sa", "लक्ष्मी — सम्पत्तिकी देवी",       "Lakshmi — goddess of wealth, fortune and prosperity",    "लक्ष्मीः"),
    ("saraswati",    "sa", "सरस्वती — विद्याकी देवी",          "Saraswati — goddess of knowledge, music and arts",       "सरस्वती"),
    ("durga",        "sa", "दुर्गा — शक्तिकी देवी",            "Durga — goddess of power, protection and war",           "दुर्गा"),
    ("kali",         "sa", "काली — महाकाली",                   "Kali — goddess of time, change and liberation",          "काली"),
    ("shakti",       "sa", "शक्ति — दिव्य ऊर्जा",              "Divine feminine energy; cosmic power",                   "शक्तिः"),
    ("bhakti",       "sa", "भक्ति — ईश्वरप्रेम",               "Devotion, loving surrender to God",                      "भक्तिः"),
    ("jnana",        "sa", "ज्ञान — बोध",                      "Wisdom, higher knowledge",                               "ज्ञानम्"),
    ("gnana",        "sa", "ज्ञान — बोध",                      "Wisdom, higher knowledge (alternate spelling)",           "ज्ञानम्"),
    ("ahimsa",       "sa", "अहिंसा — हिंसा नगर्नु",            "Non-violence, compassion toward all living beings",       "अहिंसा"),
    ("satya",        "sa", "सत्य — साँचो",                     "Truth, reality, honesty",                                "सत्यम्"),
    ("shanti",       "sa", "शान्ति — शान्ति",                   "Peace, tranquility, inner calm",                         "शान्तिः"),
    ("om",           "sa", "ॐ — प्रणव",                         "Om — the primordial sacred sound of the universe",       "ॐ (प्रणवः)"),
    ("aum",          "sa", "ॐ — प्रणव",                         "Aum — alternate spelling of Om, the sacred cosmic sound", "ॐ (प्रणवः)"),
    ("veda",         "sa", "वेद — पवित्र ग्रन्थ",               "Sacred knowledge; any of the four ancient Hindu scriptures", "वेदः"),
    ("vedas",        "sa", "वेदहरू — पवित्र ग्रन्थ",            "The four sacred scriptures: Rig, Sama, Yajur, Atharva",  "चतुर्वेदाः"),
    ("upanishad",    "sa", "उपनिषद् — वेदान्त",                "Philosophical texts forming the basis of Vedanta",        "उपनिषद्"),
    ("gita",         "sa", "गीता — भगवद्गीता",                  "Song; the Bhagavad Gita — a sacred Hindu scripture",     "गीता"),
    ("puja",         "sa", "पूजा — पूजा",                       "Hindu ritual worship, offering prayers to a deity",       "पूजा"),
    ("prasad",       "sa", "प्रसाद — पवित्र भोजन",              "Blessed food offered to a deity and shared with devotees", "प्रसादः"),
    ("mudra",        "sa", "मुद्रा — हातको संकेत",              "A symbolic hand gesture in yoga and meditation",          "मुद्रा"),
    ("asana",        "sa", "आसन — योगको मुद्रा",                "A yoga posture or seated position for meditation",        "आसनम्"),
    ("pranayama",    "sa", "प्राणायाम — श्वास व्यायाम",         "Breath control exercises in yoga practice",              "प्राणायामः"),
    ("samadhi",      "sa", "समाधि — गहिरो ध्यान",               "Deep meditative absorption; union with the divine",       "समाधिः"),
    ("seva",         "sa", "सेवा — निस्वार्थ सेवा",             "Selfless service for the welfare of others",              "सेवा"),
    ("rishi",        "sa", "ऋषि — ऋषि",                         "A Vedic sage or seer; an inspired poet of the Vedas",    "ऋषिः"),
    ("ashram",       "sa", "आश्रम — साधना स्थान",               "Hermitage, spiritual community or retreat center",        "आश्रमः"),
    ("ayurveda",     "sa", "आयुर्वेद — जीवन विज्ञान",            "Traditional Indian medicine; the science of life",       "आयुर्वेदः"),
    ("tantra",       "sa", "तन्त्र — साधना पद्धति",              "A system of esoteric spiritual and ritual practices",     "तन्त्रम्"),
    ("maya",         "sa", "माया — भ्रम",                        "Illusion; the power that makes the world appear real",   "माया"),
    ("lila",         "sa", "लीला — ईश्वरीय खेल",                "Divine play; the cosmic game of the universe",           "लीला"),
    ("siddhi",       "sa", "सिद्धि — आध्यात्मिक शक्ति",         "Supernatural power; spiritual accomplishment",           "सिद्धिः"),
    ("tapas",        "sa", "तप — तपस्या",                        "Austerity, spiritual heat, self-discipline",             "तपस्"),
    ("ahankara",     "sa", "अहंकार — अहम् भावना",               "Ego, the sense of 'I'; individual selfhood",             "अहङ्कारः"),
    ("bodhi",        "sa", "बोधि — ज्ञान, बुद्धत्व",            "Enlightenment, awakening, perfect wisdom",               "बोधिः"),
    ("buddha",       "sa", "बुद्ध — ज्ञानी",                    "The Awakened One; Siddhartha Gautama, founder of Buddhism", "बुद्धः"),
    ("dharmic",      "sa", "धर्मसम्बन्धी",                      "Relating to dharma; acting in accordance with cosmic order", "धर्मसम्बद्धः"),
    ("nepal",        "ne", "दक्षिण एशियाको एक राष्ट्र",          "Nepal — a Himalayan nation between India and China",     "नेपालः"),
    ("kathmandu",    "ne", "नेपालको राजधानी शहर",               "Kathmandu — capital city of Nepal",                      "काष्ठमण्डपः"),
    ("himalaya",     "ne", "हिमालय पर्वत श्रृंखला",              "The Himalayan mountain range, highest on Earth",         "हिमालयः"),
    ("himalayas",    "ne", "हिमालय पर्वत श्रृंखला",              "The Himalayan mountains of South Asia",                  "हिमालयाः"),
    ("pokhara",      "ne", "नेपालको प्रमुख शहर",                 "Pokhara — Nepal's second-largest city, gateway to Annapurna", None),
    ("namche",       "ne", "नाम्चे बजार — सोलुखुम्बु जिल्ला",   "Namche Bazaar — gateway village to Mount Everest",       None),
    ("everest",      "ne", "सगरमाथा — विश्वको सर्वोच्च शिखर",   "Mount Everest (Sagarmatha) — world's highest peak",      "सगरमाथा"),
]


def build(db_path: str) -> None:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)

    inserted = 0
    skipped = 0
    for word, lang, desc_ne, desc_en, desc_sa, *_ in ENTRIES:
        word_norm = word.lower().strip()
        try:
            conn.execute(
                """INSERT OR IGNORE INTO entries
                   (word, word_normalized, language, description_ne, description_en, description_sa, source)
                   VALUES (?, ?, ?, ?, ?, ?, 'seed')""",
                (word, word_norm, lang, desc_ne or None, desc_en or None, desc_sa or None),
            )
            if conn.execute("SELECT changes()").fetchone()[0]:
                inserted += 1
            else:
                skipped += 1
        except sqlite3.Error as e:
            print(f"  Warning: {word} ({lang}): {e}", file=sys.stderr)

    conn.commit()
    count = conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    conn.close()
    print(f"Done. Inserted {inserted} new entries, {skipped} already existed. Total: {count}.")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else DB_PATH
    print(f"Building seed dictionary → {out}")
    build(os.path.abspath(out))
