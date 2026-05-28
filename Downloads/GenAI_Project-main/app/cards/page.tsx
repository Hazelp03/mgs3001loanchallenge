import { CardsMount } from "@/features/cards/CardsMount";
import { sampleSavedCard } from "@/lib/mock-data";

export default function CardsPage() {
  return <CardsMount card={sampleSavedCard} />;
}
