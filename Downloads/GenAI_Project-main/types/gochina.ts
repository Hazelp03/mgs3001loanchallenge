export type ShellStatus = "available" | "saved" | "guide";

export interface TripPreference {
  city: string;
  startDate: string;
  endDate: string;
  budget: "low" | "mid" | "high";
  pace: "slow" | "moderate" | "fast";
  interests: string[];
  dietaryNeeds?: string[];
  allergies?: string[];
  hotelLocation?: string;
  mustSeePlaces?: string[];
}

export type ItineraryItemType = "poi" | "meal" | "transport" | "free";

export interface ItineraryItem {
  id: string;
  timeBlock: string;
  title: string;
  type: ItineraryItemType;
  note: string;
  duration?: number;
  transitMinutes?: number;
  transitMode?: string;
  chineseName?: string;
  pinyin?: string;
  chineseAddress?: string;
}

export interface ItineraryDay {
  id: string;
  dayNumber: number;
  dateLabel: string;
  items: ItineraryItem[];
}

export type AssistantScenario =
  | "restaurant"
  | "daily-sign"
  | "taxi"
  | "hotel"
  | "payment"
  | "emergency"
  | "custom";

export type AssistantInputType = "image" | "voice" | "text";

export interface TranslationItem {
  id: string;
  inputType: AssistantInputType;
  originalText: string;
  englishText: string;
  explanation: string;
}

export interface SelectedElement {
  id: string;
  label: string;
  sourceText: string;
}

export interface CommunicationCard {
  id: string;
  scenario: AssistantScenario;
  chineseText: string;
  englishText: string;
  pinyin: string;
  usageTip: string;
  saved: boolean;
}

export interface AssistantSessionSummary {
  id: string;
  scenario: AssistantScenario;
  inputType: AssistantInputType;
  status: ShellStatus;
  cardId?: string;
}

export interface ToolkitArticle {
  id: string;
  category: string;
  title: string;
  summary: string;
}
