#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hand-Crafted Top-20 Flagship Editorials + Deep Structured Description Synthesizer for @karmicgenie
==================================================================================================
Produces dignified, standalone, zero-CTA, zero-emoji English Community Posts grounded 100% in each
video's actual opening narrative, sacred text anchor, sung mantra translations, and chapter arc.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

# Hand-crafted flagship Launch-20 showcase (published immediately to ignite @KarmicGenie's Posts tab)
CURATED_LAUNCH_20: dict[str, dict[str, Any]] = {
    "rETNaFlxUZw": {
        "card_headline": "Krishna's 60-Second Manual Override for Panic",
        "teaser_hook": "When anxiety hijacks the mind, logic fails - Gita 5.27 pulls a physical lever instead",
        "essay_p1": (
            "When sudden panic hits, trying to argue calmly with a racing mind almost always fails. "
            "Ancient Yogic science noticed what modern neuroscience later confirmed: a hijacked nervous system "
            "does not listen to thoughts, it listens directly to the rhythm of the breath."
        ),
        "essay_p2": (
            "In Bhagavad Gita 5.27, Krishna gives a stark physiological directive - pranapanau samau kritva - "
            "making the incoming and outgoing breaths perfectly equal. Five slow five-second inhales matched to "
            "five-second exhales pull the body's manual brake before fear can harden into bad decisions."
        ),
        "takeaways": [
            "Gasping, shallow breathing feeds panic directly; steady equal breath interrupts the loop within 60 seconds.",
            "Pull the physiological lever first (5s inhale, 5s exhale) before trying to solve the mental problem.",
            "Stillness is not the absence of pressure - it is reclaiming sovereignty over your inner cadence inside chaos.",
        ],
        "source_anchor": "Bhagavad Gita 4.29 & 5.27 | Hatha Pradipika",
        "reflection_question": "What happens to your hardest decision today if you take five equal breaths before answering?",
        "hashtags": ["#KarmicGenie", "#BhagavadGita", "#InnerCalm", "#VedicWisdom"],
    },
    "5i2IFciPUP8": {
        "card_headline": "DA-DA-DA: One Thunderclap, Three Human Flaws",
        "teaser_hook": "Three listeners heard the exact same syllable - and walked away with three different cures",
        "essay_p1": (
            "At the end of their training, three distinct groups approached Prajapati and asked for one final "
            "teaching to live by. He answered them all with a single rolling syllable of thunder: DA. Yet each "
            "group heard a completely different command echoing back from their own conscience."
        ),
        "essay_p2": (
            "Those ruled by appetite heard Damyata - practice self-restraint. Those clinging to accumulation heard "
            "Datta - practice generosity. Those intoxicated by power heard Dayadhvam - practice compassion. The "
            "Brihadaranyaka Upanishad reveals that all three temperaments live inside every single human heart."
        ),
        "takeaways": [
            "Damyata (Self-Restraint): Master your impulses before pleasure quietly becomes your master.",
            "Datta (Generosity): Give freely while you still hold strength, loosening greed's invisible grip.",
            "Dayadhvam (Compassion): Real strength refuses cruelty, especially toward those who cannot fight back.",
        ],
        "source_anchor": "Brihadaranyaka Upanishad 5.2",
        "reflection_question": "If the thunder spoke one syllable to you today, would it ask for restraint, generosity, or mercy?",
        "hashtags": ["#KarmicGenie", "#Upanishads", "#SelfMastery", "#VedicPhilosophy"],
    },
    "Qdsb2alHCDk": {
        "card_headline": "Poison Upfront, Nectar Forever: Krishna's Law of Joy",
        "teaser_hook": "Why counterfeit pleasure feels effortless at first - and quietly collects interest later",
        "essay_p1": (
            "Most regrets in life begin as shortcuts that felt wonderful on day one. Distraction, indulgence, "
            "avoiding a hard conversation, or chasing instant approval all share the same signature: sweet in "
            "the first five minutes, exhausting by the fifth month."
        ),
        "essay_p2": (
            "In Bhagavad Gita 18.37-38, Krishna flips our compass. Counterfeit joy tastes like nectar at the "
            "start and turns to poison in the end. Authentic Sattvic joy tastes like poison at first - demanding "
            "discipline, honesty, and friction - yet ripens into unshakeable nectar that outlasts every storm."
        ),
        "takeaways": [
            "Test every habit by its trajectory: does it feel easy now and heavy later, or hard now and liberating later?",
            "Initial friction is rarely a warning sign; in meaningful work and character, friction is the admission fee.",
            "Real freedom compounds quietly from the difficult choices no one applauds in the moment.",
        ],
        "source_anchor": "Bhagavad Gita 18.37-38",
        "reflection_question": "Which 'sweet now, bitter later' habit are you ready to trade for one honest daily discipline?",
        "hashtags": ["#KarmicGenie", "#BhagavadGita", "#Discipline", "#Dharma"],
    },
    "8pMcYa-yHvA": {
        "card_headline": "'Come Back Tomorrow' Loses to Time",
        "teaser_hook": "Why Bhima rang the victory drum when Yudhishthira told a beggar to wait until morning",
        "essay_p1": (
            "When a destitute traveler arrived at the palace gate asking for help, King Yudhishthira - tired "
            "after a long day - gently asked him to return tomorrow. Moments later, Bhima marched into the "
            "courtyard and began beating the royal war drum of absolute triumph."
        ),
        "essay_p2": (
            "Startled, Yudhishthira asked what war they had won. Bhima smiled and replied: 'Brother, you must "
            "have conquered Time and Death itself - otherwise how could you guarantee that you, the palace, "
            "and this traveler will all still be here tomorrow?' Yudhishthira understood at once and gave immediately."
        ),
        "takeaways": [
            "Postponed kindness quietly assumes we own tomorrow - a contract no human being has ever signed.",
            "Good intentions kept on a future to-do list help no one while the real moment slips past.",
            "Act on small mercies immediately; duty fulfilled today leaves zero weight on the conscience.",
        ],
        "source_anchor": "Mahabharata | Yudhishthira's Law of Dharma",
        "reflection_question": "What small kindness or phone call have you postponed to 'tomorrow' that could happen today?",
        "hashtags": ["#KarmicGenie", "#Mahabharata", "#Kindness", "#VedicWisdom"],
    },
    "J9z2vGygtsU": {
        "card_headline": "Kamika Agama: The Cosmic Blueprint of Temples",
        "teaser_hook": "How sacred temple architecture maps the entire human body and cosmos into living stone",
        "essay_p1": (
            "High on the southern summit of Mount Kailasa beneath the eternal banyan tree, the Kamika Agama "
            "opens with a revelation far deeper than stone masonry. It describes how the twenty-eight Shaiva "
            "Agamas streamed forth from Lord Siva's five cosmic faces to preserve harmony between earth and sky."
        ),
        "essay_p2": (
            "In this tradition, a South Indian temple is never merely a monument - it is a living energetic "
            "organism built to the exact proportions of human consciousness. From the sanctum heart to the "
            "outer gopuram, every proportion, mantra, and daily ritual tunes awareness back to cosmic order."
        ),
        "takeaways": [
            "The 28 Shaiva Agamas form an integrated science connecting inner meditation, mantra, and sacred space.",
            "Ancient temple geometry mirrors the human body so entering a sanctum quiets scattered sensory noise.",
            "Living wisdom survives not through abstract theory alone, but through disciplined daily sacred practice.",
        ],
        "source_anchor": "Kamika Agama Ch. 1 | 28 Shaiva Agamas",
        "reflection_question": "How does entering a quiet, purposefully designed space change the quality of your thoughts?",
        "hashtags": ["#KarmicGenie", "#ShaivaAgamas", "#KamikaAgama", "#IndianHeritage"],
    },
    "IKPem5L0t2o": {
        "card_headline": "Why Rama Walked Straight to Sabari's Quiet Hut",
        "teaser_hook": "Decades of sweeping one forest path outshone the grandeur of kings and scholars",
        "essay_p1": (
            "Sabari had no royal lineage, no public following, and no dramatic miracles to display. After her "
            "teacher Matanga departed, she simply kept one promise: every morning for decades, she swept the "
            "forest path and gathered fresh wild berries in quiet faith that Rama would one day arrive."
        ),
        "essay_p2": (
            "When Rama finally entered the forest, he bypassed grandeur and walked straight to her humble "
            "threshold, accepting the berries she had lovingly tasted first so he would never bite a sour one. "
            "The Ramayana proves that unhurried, unperformed devotion carries more weight than loud ambition."
        ),
        "takeaways": [
            "Consistency in unseen daily care builds a spiritual gravity that loud display can never imitate.",
            "True devotion does not perform for an audience; it tends the small path right in front of it.",
            "Patience is not passive waiting - it is keeping your heart clean and ready through ordinary years.",
        ],
        "source_anchor": "Valmiki Ramayana | Aranya Kanda (Sabari)",
        "reflection_question": "What quiet daily craft are you tending faithfully even when nobody is watching?",
        "hashtags": ["#KarmicGenie", "#Ramayana", "#Devotion", "#VedicWisdom"],
    },
    "JMBwcK7atFA": {
        "card_headline": "Real Sweat From an Imaginary Snake",
        "teaser_hook": "Why one beam of clear light ends years of fear without fighting a single monster",
        "essay_p1": (
            "A traveler walks down a dusk-lit lane, sees a coiled silhouette on the ground, and freezes in "
            "terror. His heart pounds, his palms drench in sweat, and his legs lock - even though the snake "
            "does not exist. The fear is 100 percent real, yet its cause is pure misperception."
        ),
        "essay_p2": (
            "Advaita Vedanta uses this rope-and-snake analogy to diagnose human anxiety. You cannot kill an "
            "imaginary snake with a stick; you only end it by turning on a lantern. The instant you see the "
            "coiled rope clearly, the adrenaline vanishes without a battle."
        ),
        "takeaways": [
            "Our body reacts to imagined threats with the exact same stress hormones as real physical danger.",
            "Fighting illusions head-on exhausts you; bringing clear, factual awareness dissolves them effortlessly.",
            "Before reacting to a worst-case story in your head, pause and bring the lantern of direct observation.",
        ],
        "source_anchor": "Advaita Vedanta | Rajju-Sarpa Nyaya",
        "reflection_question": "Which heavy worry on your mind right now might simply be a rope seen in dim light?",
        "hashtags": ["#KarmicGenie", "#AdvaitaVedanta", "#OvercomeFear", "#Philosophy"],
    },
    "zWju3qw3eeg": {
        "card_headline": "83% Memory Collapse & The 10-80-10 Brain Protocol",
        "teaser_hook": "What an MIT EEG study revealed about cognitive offloading - and how to keep your mind sharp",
        "essay_p1": (
            "In a 2025 MIT Media Lab EEG study tracking brain connectivity during writing, participants who "
            "outsourced their first draft completely to AI tools saw steep drops in neural coupling - and "
            "83 percent struggled to accurately quote a single passage from what they had just produced."
        ),
        "essay_p2": (
            "The danger is not the tool itself, but bypassing first-draft friction. Just as muscles atrophy "
            "without load, human insight weakens when we skip initial synthesis. The 10-80-10 Protocol restores "
            "sovereignty: think the first 10 percent yourself, leverage tools for the middle 80, and fiercely "
            "own the final 10 percent."
        ),
        "takeaways": [
            "Fluency Illusion: reading smooth generated prose feels like mastery, but creates almost zero memory trace.",
            "First-Draft Friction: outlining the first 10 percent by hand fires the exact neural circuits that build skill.",
            "Use technology as an amplifier of your own thinking, never as a replacement for original judgment.",
        ],
        "source_anchor": "MIT Media Lab EEG Study (2025) | 10-80-10 Protocol",
        "reflection_question": "In your daily work with AI, where do you protect the first 10 percent of original human thinking?",
        "hashtags": ["#KarmicGenie", "#CognitiveClarity", "#DeepWork", "#MindMastery"],
    },
    "BQbKdoVWwAU": {
        "card_headline": "Know One Thing, Understand Everything",
        "teaser_hook": "The Upanishadic spider secret that separates scattered information from real wisdom",
        "essay_p1": (
            "Modern life drowns us in ten thousand disconnected facts every week, yet leaves us strangely "
            "unanchored. The Mundaka Upanishad opens with a breathtaking question from a householder named "
            "Saunaka: 'What is that one thing which, once known, makes everything else understood?'"
        ),
        "essay_p2": (
            "The sage points to a spider weaving a vast geometric web out of its own substance and drawing it "
            "back in without needing external timber. When you understand the underlying principle - whether "
            "clay behind ten thousand pots or awareness behind ten thousand thoughts - noise turns into clarity."
        ),
        "takeaways": [
            "Information multiplies endlessly at the surface; foundational principles simplify everything at the root.",
            "Study first principles deeply rather than chasing every fleeting headline or trend.",
            "Just as one lump of clay explains every vessel shaped from it, knowing your own mind clarifies the world.",
        ],
        "source_anchor": "Mundaka Upanishad 1.1.3-7",
        "reflection_question": "What single first principle in your life or craft would simplify ten smaller problems at once?",
        "hashtags": ["#KarmicGenie", "#MundakaUpanishad", "#FirstPrinciples", "#VedicWisdom"],
    },
    "4qZkbIpBSmo": {
        "card_headline": "Year 2027: Photonics & The Spatial AI Shift",
        "teaser_hook": "When copper wires hit a thermal wall and flat text models finally learn 3D physics",
        "essay_p1": (
            "Every technological era pivots when old physics runs out of headroom. As AI compute surged past "
            "earlier forecasts, two silent ceilings emerged: copper interconnects choking on heat inside data "
            "centers, and 2D language models that could write poetry yet could not grasp gravity or torque."
        ),
        "essay_p2": (
            "Year 2027 in The Singularity Chronicles traces the twin breakthrough: silicon photonics moving "
            "data at the speed of light with minimal heat, paired with 3D spatial world models that understand "
            "real factories, logistics, and physical space - shifting AI from chatbots into real-world stewardship."
        ),
        "takeaways": [
            "Copper heat limits accelerate the leap to optical photonics - replacing electrical drag with light.",
            "3D world models bridge the gap between abstract text and real physical engineering, robotics, and design.",
            "True industrial progress succeeds when smarter infrastructure frees human energy for deeper purpose.",
        ],
        "source_anchor": "The Singularity Chronicles (2022-2100) | Year 2027",
        "reflection_question": "As physical AI absorbs repetitive complexity, what deeply human work deserves more of your focus?",
        "hashtags": ["#KarmicGenie", "#SingularityChronicles", "#FutureOfTech", "#Philosophy"],
    },
    "bVVz4uD_vXo": {
        "card_headline": "Four Handfuls of Parched Rice: Sudama's Dignity",
        "teaser_hook": "Why poverty could not shrink him - and sudden palace wealth could not corrupt him",
        "essay_p1": (
            "Sudama arrived at Krishna's golden palace wearing torn cloth, clutching a tiny bundle of humble "
            "parched rice his wife had borrowed from neighbors. Embarrassed by how little he had brought, "
            "he tried to hide the bundle behind his back - yet Krishna reached out and ate it with pure delight."
        ),
        "essay_p2": (
            "Remarkably, Sudama never even asked Krishna for money during the entire visit; friendship was "
            "enough. Walking home empty-handed yet radiant with gratitude, he discovered abundance waiting "
            "at his doorstep - and still remained the exact same humble scholar who refused to let wealth own him."
        ),
        "takeaways": [
            "Self-respect is not measured by bank balance; Sudama walked into a royal court without begging.",
            "Sincere generosity given from little carries infinitely more warmth than excess given for status.",
            "True mastery is staying unbowed in scarcity and uncorrupted when abundance finally arrives.",
        ],
        "source_anchor": "Srimad Bhagavatam | Canto 10 (Sudama)",
        "reflection_question": "Does your sense of dignity stay steady regardless of whether this season brings plenty or little?",
        "hashtags": ["#KarmicGenie", "#Bhagavatam", "#Dignity", "#Gratitude"],
    },
    "V65BTuAP9ng": {
        "card_headline": "'Even If Mithila Burns, Nothing Mine Burns'",
        "teaser_hook": "How a sitting king ruled an entire empire while staying freer than a forest monk",
        "essay_p1": (
            "When word raced into the hall that the capital city of Mithila had caught fire, visiting ascetics "
            "leapt up in panic to rescue their single spare loincloths. King Janaka - who owned the palaces, "
            "treasuries, and granaries - remained utterly calm and spoke a sentence that echoed across millennia."
        ),
        "essay_p2": (
            "'Even if all of Mithila burns, nothing that is truly mine burns.' Janaka did not neglect his "
            "citizens - he directed relief swiftly and decisively. His secret was psychological sovereignty: "
            "serving the world fiercely as a trustee while never confusing external possessions with his soul."
        ),
        "takeaways": [
            "Renunciation is not running away from responsibility; it is dropping anxious ownership inside action.",
            "A person can cling desperately to one small object while another stewards an empire with open hands.",
            "Act like a dedicated trustee rather than a frightened possessor - you will think clearer in every crisis.",
        ],
        "source_anchor": "Mahabharata | Shanti Parva (King Janaka)",
        "reflection_question": "What responsibility would you handle with far greater calm if you viewed yourself as its trustee?",
        "hashtags": ["#KarmicGenie", "#KingJanaka", "#StoicDharma", "#InnerFreedom"],
    },
    "tE8WC5nKLAY": {
        "card_headline": "The 28 Shaiva Agamas: Living Temple Science",
        "teaser_hook": "How ancient India united cosmology, architecture, mantra, and daily dharma into one system",
        "essay_p1": (
            "Most people admire South India's towering stone temples for their carvings alone, unaware that "
            "behind every granite pillar stands a vast technical canon: the twenty-eight Shaiva Agamas. "
            "They treat wisdom, yoga, ritual action, and civic harmony as four limbs of a single living tree."
        ),
        "essay_p2": (
            "Divided into Jnana (knowledge), Yoga (inner alignment), Kriya (sacred construction and worship), "
            "and Charya (ethical daily conduct), the Agamas refused to separate spirituality from practical "
            "craft. Every stone proportion and sunrise chant was engineered to elevate ordinary human life."
        ),
        "takeaways": [
            "The four Agamic pillars (Charya, Kriya, Yoga, Jnana) unite everyday ethics with deep inner realization.",
            "Sacred design was never mere decoration - it translated timeless metaphysics into shared community life.",
            "Lasting civilizations align outer craftsmanship with inner discipline rather than sacrificing one for the other.",
        ],
        "source_anchor": "The 28 Indian Vedic Shaiva Agamas",
        "reflection_question": "Which of the four pillars - ethics, craft, inner stillness, or study - needs strengthening in your week?",
        "hashtags": ["#KarmicGenie", "#ShaivaAgamas", "#VedicScience", "#Dharma"],
    },
    "XPX4UGDMEFE": {
        "card_headline": "58 Nights on Iron Arrows: Bhishma's Mastery",
        "teaser_hook": "How completed duty transformed physical agony into sovereign, serene departure",
        "essay_p1": (
            "Lying upon a bed of arrows for fifty-eight winter nights on the field of Kurukshetra, Grandsire "
            "Bhishma did not spend his final days in bitterness or self-pity. Instead, he turned his pain into "
            "a classroom, pouring out the entire treasury of statecraft, ethics, and dharma for the next generation."
        ),
        "essay_p2": (
            "Holding Ichha-Mrityu - sovereignty over his hour of departure - Bhishma waited calmly for the "
            "northern turn of the sun (Uttarayana). His life teaches a piercing truth: unfinished resentments "
            "make us cling in fear, while generously shared wisdom lets us step forward completely free."
        ),
        "takeaways": [
            "Finishing entrusted service cleanly leaves zero restless anchor pulling awareness backward.",
            "Share hard-earned lessons freely without gatekeeping so your wisdom lives beyond your own timeline.",
            "True sovereignty begins long before life's final chapter - it is built by honoring duty every single day.",
        ],
        "source_anchor": "Mahabharata | Anushasana Parva 167-168",
        "reflection_question": "What hard-won lesson could you pass along generously to someone younger or newer this week?",
        "hashtags": ["#KarmicGenie", "#Mahabharata", "#Bhishma", "#PurposefulLiving"],
    },
    "Hudrt5Y_CGE": {
        "card_headline": "Three Lifetimes of Study, Three Handfuls of Dust",
        "teaser_hook": "Indra's humbling mountain metaphor that cured Sage Bharadvaja of endless intellectual hoarding",
        "essay_p1": (
            "Sage Bharadvaja devoted three full lifetimes to memorizing sacred texts, asking for a fourth "
            "life just to keep studying. Indra appeared, pointed toward three colossal mountain ranges towering "
            "against the sky, and scooped up three tiny handfuls of earth from their base."
        ),
        "essay_p2": (
            "'What you have learned in three lifetimes,' Indra said gently, 'are these three handfuls; what "
            "remains are the mountains.' Books are infinite, but life is short. True wisdom is not memorizing "
            "the entire mountain - it is digesting and living the essential truth right in your hands."
        ),
        "takeaways": [
            "Endless consumption of books, courses, and podcasts can quietly become procrastination in disguise.",
            "One lived principle transforms character far more deeply than a thousand unread bookmarks.",
            "Shift your daily ratio from passive information hoarding to calm, direct practice.",
        ],
        "source_anchor": "Taittiriya Brahmana | Sage Bharadvaja",
        "reflection_question": "What truth do you already know well enough to practice today instead of reading one more article?",
        "hashtags": ["#KarmicGenie", "#VedicWisdom", "#AppliedWisdom", "#SelfMastery"],
    },
    "7qJBLIa-96U": {
        "card_headline": "Why Peace Feels Invisible: The Butter & Fire Secret",
        "teaser_hook": "Peace is not missing from your life - it is latent, waiting for steady churning",
        "essay_p1": (
            "When the mind feels noisy, we assume peace must live somewhere else - in another city, a quieter "
            "job, or a distant retirement. The Shvetashvatara Upanishad answers this illusion with two humble "
            "everyday images: oil hidden inside sesame seeds, and butter invisible inside fresh milk."
        ),
        "essay_p2": (
            "You can stare at a bowl of milk for hours and swear there is no butter inside it. Yet gentle, "
            "steady churning brings out what was already present from the very first moment. Inner stillness "
            "works the exact same way - revealed not by running away, but through consistent daily practice."
        ),
        "takeaways": [
            "Stillness is not an external prize you buy later; it is already latent inside ordinary awareness.",
            "Impatient bursts achieve nothing - calm, rhythmic daily practice brings hidden clarity to the surface.",
            "Stop waiting for external circumstances to turn perfect before practicing inner steadiness.",
        ],
        "source_anchor": "Shvetashvatara Upanishad 1.15-16",
        "reflection_question": "What simple 10-minute daily ritual acts as the quiet churning that reveals your calm?",
        "hashtags": ["#KarmicGenie", "#Upanishads", "#InnerPeace", "#Mindfulness"],
    },
    "Rs4GRx_jdGw": {
        "card_headline": "The Crow & The Falling Coconut: Fake Curses",
        "teaser_hook": "How Sage Vasistha dismantled superstition and anxiety with one sharp logical parable",
        "essay_p1": (
            "A crow happens to land on a palm frond at the exact split-second an overripe coconut snaps free "
            "and falls to the ground. Watching from below, the anxious mind immediately invents a dramatic "
            "cause-and-effect story: the crow knocked it down - or worse, the crow is a bad omen."
        ),
        "essay_p2": (
            "In Yoga Vasistha, this is called Kakataliya Nyaya - mistaking mere coincidence for cosmic destiny. "
            "Smart people fall into the exact same trap every day, tying random setbacks to imaginary curses "
            "or self-fulfilling fears. Lucid inquiry (Vicara) breaks the spell by testing correlation against truth."
        ),
        "takeaways": [
            "Your pattern-seeking brain hates randomness and will invent frightening stories to explain coincidence.",
            "Correlation is not destiny: audit old superstitions and fear stories with calm, factual inquiry.",
            "Replacing phantom blame with lucid reason instantly returns power to your own thoughtful choices.",
        ],
        "source_anchor": "Yoga Vasistha | Kakataliya Nyaya",
        "reflection_question": "What old coincidence or setback have you been treating as a permanent rule about yourself?",
        "hashtags": ["#KarmicGenie", "#YogaVasistha", "#CriticalThinking", "#MentalClarity"],
    },
    "bb3Sy7fEXnM": {
        "card_headline": "Year 2050: One Living Planetary Household",
        "teaser_hook": "What if AI was never meant to replace humanity - but to teach us planetary stewardship?",
        "essay_p1": (
            "Most future forecasts swing between blind hype and bleak dystopia. The final chapter of The "
            "Singularity Chronicles asks a far older Vedic question - Vasudhaiva Kutumbakam - what happens "
            "when intelligent technology matures in service of human dignity, families, and living ecosystems?"
        ),
        "essay_p2": (
            "Looking back from January 2050 across twenty-eight transformative years, the real breakthrough "
            "was never faster chips alone. It was shifting from extraction to stewardship - where autonomous "
            "energy, clean water, and open knowledge liberate humanity to focus on duty, devotion, and craft."
        ),
        "takeaways": [
            "Every industry functions like a vital organ in Earth's living body - meant to serve mind and soul.",
            "Technology without dharma accelerates noise; technology guided by dharma dissolves scarcity.",
            "The future we build by 2050 begins with the conscience and values we practice in 2026.",
        ],
        "source_anchor": "The Singularity Chronicles (2022-2100) | Year 2050",
        "reflection_question": "If material scarcity faded over the next two decades, what noble craft would you dedicate your days to?",
        "hashtags": ["#KarmicGenie", "#SingularityChronicles", "#FutureOfHumanity", "#Dharma"],
    },
    "4lKLldCL4yM": {
        "card_headline": "Death Simply Hands You Your Soul's Report Card",
        "teaser_hook": "Titles, salaries, and status fade at the gate - only four quiet measures remain",
        "essay_p1": (
            "We spend decades polishing resumes, chasing impressive job titles, and worrying about how we "
            "look in crowded rooms. Yet every ancient wisdom tradition reminds us of a sobering audit: none "
            "of our external trophies cross the final threshold with us."
        ),
        "essay_p2": (
            "In the 7D Karmic framework, life is not a status contest - it is a soul's classroom. At the end "
            "of the journey, only how sincerely we honored our Duty, earned with Dignity, cared for our loved "
            "ones with Devotion, and stayed true to our Conscience remains on the report card."
        ),
        "takeaways": [
            "A job title is a temporary highway, never your soul's final destination.",
            "Conscience is the simplest compass of duty: notice the quiet tasks that leave guilt when ignored.",
            "Measure each week not just by what you accumulated, but by who felt safer and wiser around you.",
        ],
        "source_anchor": "The Karmic Genie Show | 7D Wisdom Series",
        "reflection_question": "If you graded this past month solely on Duty, Dignity, and Devotion, what would stand out most?",
        "hashtags": ["#KarmicGenie", "#7DWisdom", "#LifePurpose", "#Dharma"],
    },
    "GSslzrrK8NM": {
        "card_headline": "Intelligent Man vs. Wise Man: The Daily Choice",
        "teaser_hook": "Cleverness wins arguments quickly - wisdom builds a life you never have to apologize for",
        "essay_p1": (
            "Our world celebrates sheer intelligence: sharp answers, fast calculations, and winning every "
            "debate. Yet history is full of brilliantly intelligent people who wrecked their peace, health, "
            "and closest relationships because cleverness alone has no steering wheel."
        ),
        "essay_p2": (
            "Intelligence knows how to get out of a mess; wisdom knows which doorway never to walk through "
            "in the first place. Every single day hands us a quiet fork in the road: impress the room in "
            "the short term, or choose the steadier path your future self will thank you for."
        ),
        "takeaways": [
            "Intelligence optimizes speed and tactics; wisdom examines whether the destination is worth reaching.",
            "Winning an argument at the cost of kindness or trust is cleverness defeating itself.",
            "Real wisdom shows up quietly in restraint, timing, and choosing long-term harmony over ego.",
        ],
        "source_anchor": "The Karmic Genie Show | Wisdom Reflections",
        "reflection_question": "Where today does wisdom ask you to stay quiet instead of proving how right you are?",
        "hashtags": ["#KarmicGenie", "#Wisdom", "#SelfAwareness", "#LifeLessons"],
    },
}


REFLECTION_POOL_BY_PILLAR: dict[str, list[str]] = {
    "vedic_stories": [
        "Which moment in your week invites you to choose steady awareness over automatic reaction?",
        "If you applied this ancient insight to one current challenge, what would shift first?",
        "Where in your daily routine could quiet discipline replace unnecessary mental noise?",
        "What small, honest step honors your conscience most clearly today?",
        "How does viewing this situation from a calmer, longer horizon change your next move?",
    ],
    "life_dharma": [
        "What habit or attachment quietly drains more energy than it gives back right now?",
        "Where is life asking for steadier patience rather than faster hustle?",
        "Which neglected duty toward family, health, or inner clarity deserves attention today?",
        "If you removed ego from your hardest decision this week, what choice becomes obvious?",
        "How can you practice calm steadiness in the middle of today's busiest hour?",
    ],
    "singularity": [
        "As technology accelerates around us, which timeless human skill are you deepening intentionally?",
        "How can modern tools serve human dignity and stewardship rather than mere speed?",
        "What lasting value will matter just as deeply twenty years from now as it does today?",
        "Where can intelligent systems remove drudgery so you can focus on higher purpose?",
    ],
    "agama": [
        "How does bringing intentional sacred order into your space calm the quality of your mind?",
        "Which daily practice keeps your outer work aligned with your inner stillness?",
    ],
    "shorts_7d": [
        "Which of the 7 Dimensions - Duty, Dignity, Discipline, Dharma, Devotion, Divine, or Destiny - calls loudest today?",
        "What single shift in perspective turns today's pressure into quiet strength?",
        "Where can you choose depth and purpose over distraction in the next twenty-four hours?",
    ],
}


def _clean_ascii(text: str) -> str:
    s = (text or "")
    s = (
        s.replace("•", "-")
        .replace("·", "|")
        .replace("—", " - ")
        .replace("–", "-")
        .replace("“", '"')
        .replace("”", '"')
        .replace("‘", "'")
        .replace("’", "'")
        .replace("\u2026", "...")
        .replace("→", "->")
    )
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


def _extract_quoted_mantra_insights(raw_desc: str) -> list[str]:
    """Pulls clean English wisdom quotes embedded inside `\"...\"` in Sung Vedic Mantra notes."""
    quotes: list[str] = []
    for m in re.finditer(r'["“]([^"”]{30,175})["”]', raw_desc or ""):
        q = _clean_ascii(m.group(1)).strip().rstrip(".") + "."
        if q and not any(k in q.lower() for k in ("subscribe", "http", "playlist", "channel")):
            quotes.append(q)
    return quotes


def _extract_causal_bullets(raw_desc: str) -> list[str]:
    """Pulls `Causal & Vedic Insight` or research bullets from Singularity / Operating Brief descriptions."""
    out: list[str] = []
    in_block = False
    for line in (raw_desc or "").splitlines():
        s = line.strip()
        if any(h in s.lower() for h in ("causal & vedic insight", "primary research", "key takeaways")):
            in_block = True
            continue
        if in_block:
            if not s:
                in_block = False
                continue
            if s.startswith(("•", "-", "*")) and "http" not in s.lower():
                item = _clean_ascii(s.lstrip("•-* ")).strip()
                item = re.sub(r"^\[\d{2}:\d{2}\]\s*", "", item)
                if 18 <= len(item) <= 130:
                    out.append(item)
    return out


def _extract_clean_opening_paragraphs(raw_desc: str, title: str) -> list[str]:
    """Extracts narrative opening paragraphs before chapter lists/URLs/hashtags."""
    stop_prefixes = (
        "textual anchor", "sacred text anchor", "source scripture", "primary vedic text",
        "series pillar", "chronological chapters", "key chapters", "complete chapter",
        "chapters:", "two sung mantra", "sung vedic mantras", "featured vedic mantra",
        "causal & vedic insight", "watch ", "series episodes", "full ",
        "primary research", "target operating brief", "#",
    )
    paras: list[str] = []
    for block in re.split(r"\n\s*\n", raw_desc or ""):
        b = _clean_ascii(block).replace("\n", " ")
        b = re.sub(r"\s{2,}", " ", b).strip()
        # Strip repetitive Singularity boilerplate question so the vivid narrative leads immediately
        b = re.sub(
            r"^What triggers the sudden global obsession and major industrial breakthroughs of 20\d\d\?\s*",
            "",
            b,
            flags=re.IGNORECASE,
        ).strip()
        low = b.lower()
        if not b or len(b) < 42 or "http" in low:
            continue
        if any(low.startswith(sp) for sp in stop_prefixes):
            continue
        if re.match(r"^\d{1,2}:\d{2}\s", b):
            continue
        if re.sub(r"[^a-z0-9]", "", low) == re.sub(r"[^a-z0-9]", "", title.lower()):
            continue
        paras.append(b)
    return paras


def _extract_source_anchor(raw_desc: str, fallback: str) -> str:
    for pat in (
        r"Primary Vedic Text:\s*([^\n]+)",
        r"Source Scripture:\s*([^\n]+)",
        r"Sacred Text Anchor:\s*([^\n]+)",
        r"Textual Anchor:\s*([^\n]+)",
        r"Series Pillar:[^\n]*Anchor:\s*([^\n]+)",
    ):
        m = re.search(pat, raw_desc or "", flags=re.IGNORECASE)
        if m:
            raw = _clean_ascii(m.group(1))
            raw = re.sub(r"\s*\([^)]*Mortality[^)]*\)", "", raw, flags=re.IGNORECASE).strip()
            parts = [p.strip() for p in raw.split("|") if p.strip()]
            cand = " | ".join(parts[:2]) if len(parts) >= 2 and len(" | ".join(parts[:2])) <= 58 else parts[0]
            if len(cand) > 58:
                cand = cand[:55].rsplit(" ", 1)[0]
            return cand
    return _clean_ascii(fallback)[:58]


def _compact_card_headline(title: str, max_len: int = 62) -> str:
    t = _clean_ascii(title).replace("#Shorts", "").strip()
    if len(t) <= max_len:
        return t
    # Try keeping before colon or dash if still rich
    for sep in (" - ", ": "):
        if sep in t:
            left, right = t.split(sep, 1)
            if 22 <= len(left) <= max_len:
                return left.strip()
            if 22 <= len(right) <= max_len:
                return right.strip()
    return t[: max_len - 3].rsplit(" ", 1)[0].rstrip(",;:-") + "..."


def synthesize_editorial_for_video(item: dict[str, Any]) -> dict[str, Any]:
    """Returns curated Launch-20 editorial if matched, else rich structured synthesis from video metadata."""
    vid = item["video_id"]
    if vid in CURATED_LAUNCH_20:
        return CURATED_LAUNCH_20[vid]

    title = item["title"]
    desc = item.get("raw_description", "")
    pillar = item["pillar"]
    badge = item["series_badge"]
    chapters = item.get("chapters_hint") or []

    source_anchor = _extract_source_anchor(desc, item.get("source_anchor_hint") or badge.title())
    if pillar == "singularity":
        ym = re.search(r"Year\s+(20\d\d)", title)
        source_anchor = f"The Singularity Chronicles (2022-2100) | {ym.group(0) if ym else 'Future Timeline'}"

    open_paras = _extract_clean_opening_paragraphs(desc, title)
    mantra_quotes = _extract_quoted_mantra_insights(desc)
    causal_bullets = _extract_causal_bullets(desc)

    # Opening paragraph 1
    if open_paras:
        p1 = open_paras[0]
        # Clean Singularity intro question if overly long
        if len(p1) > 360:
            sents = re.split(r"(?<=[.!?])\s+", p1)
            p1 = " ".join(sents[:2])[:350]
    else:
        p1 = (
            f"Inside '{title}', timeless philosophy meets an everyday human turning point. "
            f"What looks like an ordinary outer struggle reveals a deeper law governing how clarity, "
            f"character, and peace are built."
        )

    # Second paragraph: either second narrative paragraph, mantra illumination, or chapter arc synthesis
    if len(open_paras) >= 2 and len(open_paras[1]) >= 60:
        p2 = open_paras[1][:340]
    elif mantra_quotes:
        q_join = " ".join(mantra_quotes[:2])
        p2 = f"At the heart of this teaching sits a clear inner realization: {q_join}"
        if len(p2) > 355:
            p2 = f"At the heart of this teaching sits a clear inner realization: {mantra_quotes[0]}"
    elif causal_bullets:
        p2 = (
            "Rather than viewing technological disruption through fear, this chapter maps the deeper "
            "causal architecture turning today's bottlenecks into tomorrow's stewardship: "
            + "; ".join(causal_bullets[:2]) + "."
        )
    elif len(chapters) >= 3:
        p2 = (
            f"The episode moves cleanly from '{chapters[0]}' through '{chapters[1]}' to '{chapters[-1]}' - "
            f"showing how steady awareness transforms impulse into grounded, purposeful action."
        )
    else:
        p2 = (
            "Viewed through the 7D Karmic lens - Duty, Dignity, Discipline, Dharma, Devotion, Divine, "
            "and Destiny - the right choice becomes unmistakable the moment short-term noise quiets down."
        )

    # Teaser hook (Line 2 above mobile fold: clean complete clause, never mid-word or dangling preposition)
    first_sent = re.split(r"(?<=[.!?])\s+", p1)[0].strip()
    if 36 <= len(first_sent) <= 92:
        hook = first_sent.rstrip(".")
    elif mantra_quotes and 36 <= len(mantra_quotes[0]) <= 92:
        hook = mantra_quotes[0].rstrip(".")
    else:
        cand = first_sent[:88].rsplit(" ", 1)[0].rstrip(",;:- ")
        # Strip trailing dangling prepositions/articles
        while cand and cand.split()[-1].lower() in ("the", "a", "an", "of", "on", "in", "to", "for", "and", "or", "with", "by", "from"):
            cand = cand.rsplit(" ", 1)[0].rstrip(",;:- ")
        hook = cand or f"A timeless perspective from {source_anchor.split('|')[0].strip()}"

    # 3 Crisp, Specific Takeaways
    takeaways: list[str] = []
    for cb in causal_bullets[:2]:
        takeaways.append(cb[:112])
    for mq in mantra_quotes[:2]:
        if len(takeaways) < 3:
            takeaways.append(mq[:115])
    # Add clean chapter insights to reach 3 distinct takeaways
    if len(takeaways) < 3 and chapters:
        # Pick beginning, middle, and final actionable chapter
        picks = []
        if len(chapters) >= 3:
            picks = [chapters[0], chapters[len(chapters) // 2], chapters[-1]]
        else:
            picks = chapters[:]
        prefixes = ["Notice the pattern:", "Shift the lens:", "Live the practice:"]
        for i, ch in enumerate(picks):
            if len(takeaways) >= 3:
                break
            ch_clean = _clean_ascii(ch).strip().rstrip(".")
            if len(ch_clean) < 12:
                continue
            cand = f"{prefixes[min(i, 2)]} {ch_clean}."
            if cand not in takeaways:
                takeaways.append(cand[:115])

    fallback_tk = [
        "Pause before reacting: clear observation dissolves half of anxiety before action even begins.",
        "Measure every choice against conscience, dignity, and long-term harmony rather than impulse.",
        "Small daily disciplines compound quietly into unshakeable inner sovereignty.",
    ]
    for ft in fallback_tk:
        if len(takeaways) >= 3:
            break
        takeaways.append(ft)

    # Deterministic varied reflection question per video_id
    pool = REFLECTION_POOL_BY_PILLAR.get(pillar, REFLECTION_POOL_BY_PILLAR["vedic_stories"])
    h_idx = int(hashlib.sha256(vid.encode("utf-8")).hexdigest()[:8], 16) % len(pool)
    reflection = pool[h_idx]

    # Clean hashtags by pillar
    pillar_tags = {
        "vedic_stories": ["#KarmicGenie", "#VedicWisdom", "#Upanishads", "#Philosophy"],
        "life_dharma": ["#KarmicGenie", "#Dharma", "#LifeWisdom", "#SelfMastery"],
        "singularity": ["#KarmicGenie", "#SingularityChronicles", "#FutureTimeline", "#Dharma"],
        "agama": ["#KarmicGenie", "#ShaivaAgamas", "#VedicScience", "#IndianHeritage"],
        "shorts_7d": ["#KarmicGenie", "#7DWisdom", "#PurposefulLiving", "#Dharma"],
    }
    tags = pillar_tags.get(pillar, ["#KarmicGenie", "#VedicWisdom", "#Philosophy"])

    return {
        "card_headline": _compact_card_headline(title),
        "teaser_hook": hook,
        "essay_p1": p1,
        "essay_p2": p2,
        "takeaways": takeaways[:3],
        "source_anchor": source_anchor,
        "reflection_question": reflection,
        "hashtags": tags,
    }
