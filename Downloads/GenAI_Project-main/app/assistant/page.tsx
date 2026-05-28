import { AssistantMount } from "@/features/assistant/AssistantMount";
import {
  sampleAssistantSummary,
  sampleCommunicationCard,
  sampleTranslationItem,
} from "@/lib/mock-data";

export default function AssistantPage() {
  return (
    <AssistantMount
      communicationCard={sampleCommunicationCard}
      sessionSummary={sampleAssistantSummary}
      translationItem={sampleTranslationItem}
    />
  );
}
