import type {
  AssistantSessionSummary,
  CommunicationCard,
  ItineraryDay,
  ToolkitArticle,
  TranslationItem,
  TripPreference,
} from "@/types/gochina";

export const sampleTripPreference: TripPreference = {
  city: "Shanghai",
  startDate: "2026-06-10",
  endDate: "2026-06-13",
  budget: "mid",
  pace: "moderate",
  interests: ["food", "history"],
  dietaryNeeds: ["vegetarian options"],
  allergies: ["peanuts"],
  hotelLocation: "People's Square",
  mustSeePlaces: ["Yu Garden"],
};

export const sampleItineraryDay: ItineraryDay = {
  id: "sample-day-1",
  dayNumber: 1,
  dateLabel: "Arrival day",
  items: [
    {
      id: "sample-item-1",
      timeBlock: "10:00",
      title: "Neighborhood orientation",
      type: "poi",
      note: "Walk a compact area first, then save energy for the evening.",
    },
    {
      id: "sample-item-2",
      timeBlock: "12:30",
      title: "Lunch area suggestion",
      type: "meal",
      note: "Keep allergy and vegetarian needs visible before ordering.",
    },
  ],
};

export const sampleTranslationItem: TranslationItem = {
  id: "sample-translation-1",
  inputType: "text",
  originalText: "请问这道菜里面有花生吗？",
  englishText: "Does this dish contain peanuts?",
  explanation: "Use this sentence before ordering when allergy details may not be obvious.",
};

export const sampleCommunicationCard: CommunicationCard = {
  id: "sample-card-1",
  scenario: "restaurant",
  chineseText: "我对花生过敏。请问这道菜里面有花生、花生酱或花生油吗？",
  englishText:
    "I am allergic to peanuts. Does this dish contain peanuts, peanut sauce, or peanut oil?",
  pinyin: "Wo dui huasheng guomin. Qingwen zhe dao cai limian you huasheng ma?",
  usageTip: "Show this card to restaurant staff before ordering.",
  saved: false,
};

export const sampleSavedCard: CommunicationCard = {
  ...sampleCommunicationCard,
  id: "sample-saved-card-1",
  saved: true,
};

export const sampleAssistantSummary: AssistantSessionSummary = {
  id: "sample-assistant-summary-1",
  scenario: "restaurant",
  inputType: "text",
  status: "available",
  cardId: sampleCommunicationCard.id,
};

export const sampleToolkitArticles: ToolkitArticle[] = [
  {
    id: "sample-toolkit-1",
    category: "Payment",
    title: "Paying in everyday places",
    summary: "Know when cards, cash, and mobile payments may matter.",
  },
  {
    id: "sample-toolkit-2",
    category: "Transport",
    title: "Getting around the city",
    summary: "Keep transit choices simple when signs or routes feel unfamiliar.",
  },
];
