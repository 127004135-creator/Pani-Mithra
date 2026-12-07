import type { Skill } from "../types";

export interface ParsedVoiceNeed {
  workersRequired?: number;
  workDate?: string;
  skillId?: number;
  rawText: string;
}

const TELUGU_NUMBERS: Record<string, number> = {
  "ఒక": 1,
  "ఒకరు": 1,
  "ఇద్దరు": 2,
  "రెండు": 2,
  "ముగ్గురు": 3,
  "మూడు": 3,
  "నలుగురు": 4,
  "నాలుగు": 4,
  "ఐదుగురు": 5,
  "ఐదు": 5,
  "ఆరుగురు": 6,
  "ఆరు": 6,
  "ఏడుగురు": 7,
  "ఏడు": 7,
  "ఎనిమిది": 8,
  "ఎనిమిది మంది": 8,
  "తొమ్మిది": 9,
  "పది": 10,
  "పదిమంది": 10,
  "పదిహేను": 15,
  "ఇరవై": 20,
  one: 1,
  two: 2,
  three: 3,
  four: 4,
  five: 5,
  six: 6,
  seven: 7,
  eight: 8,
  nine: 9,
  ten: 10,
  fifteen: 15,
  twenty: 20,
};

const SKILL_KEYWORDS: Record<string, string[]> = {
  harvesting: ["harvest", "paddy", "వరి", "కోత", "పంట"],
  weed_removal: ["weed", "కలుపు"],
  plantation: ["plant", "transplant", "నాట్లు", "నాటు"],
  tractor_driving: ["tractor", "ట్రాక్టర్"],
  irrigation: ["irrigation", "water", "నీటి", "పారుదల"],
  spraying: ["spray", "మందు", "పిచికారీ"],
  ploughing: ["plough", "దున్ను"],
  fertilizer: ["fertilizer", "ఎరువు"],
  loading: ["load", "unload", "లోడింగ్"],
  construction: ["construct", "mason", "నిర్మాణ"],
  electrician_plumbing: ["electric", "plumb", "motor", "ఎలక్ట్రీషియన్", "ప్లంబింగ్"],
  general_maintenance: ["maintenance", "clean", "సాధారణ"],
};

function offsetDate(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}

export function parseVoiceWorkNeed(text: string, skills: Skill[]): ParsedVoiceNeed {
  const lower = text.toLowerCase();
  const result: ParsedVoiceNeed = { rawText: text };

  // 1. Parse digits or Telugu/English number words
  const digitMatch = lower.match(/\b(\d{1,2})\b/);
  if (digitMatch) {
    result.workersRequired = Math.max(1, Math.min(50, Number(digitMatch[1])));
  } else {
    for (const [word, num] of Object.entries(TELUGU_NUMBERS)) {
      if (lower.includes(word)) {
        result.workersRequired = num;
        break;
      }
    }
  }

  // 2. Parse date hints ("రేపు" / "tomorrow", "ఎల్లుండి", "ఈరోజు" / "today")
  if (lower.includes("రేపు") || lower.includes("tomorrow")) {
    result.workDate = offsetDate(1);
  } else if (lower.includes("ఎల్లుండి") || lower.includes("day after")) {
    result.workDate = offsetDate(2);
  } else if (lower.includes("ఈరోజు") || lower.includes("today")) {
    result.workDate = offsetDate(0);
  }

  // 3. Match skill category
  for (const [slug, kws] of Object.entries(SKILL_KEYWORDS)) {
    if (kws.some((kw) => lower.includes(kw))) {
      const found = skills.find((s) => s.slug === slug);
      if (found) {
        result.skillId = found.id;
        break;
      }
    }
  }

  return result;
}
