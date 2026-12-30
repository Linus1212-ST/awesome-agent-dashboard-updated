// G13 (builder 2): cost pane and the menu line. STUB: filled by builder 2.
import { OfficePane } from "./OfficePane";

/** one short line for the ≡ menu: today's cost */
export function useCostLine(): string { return ""; }
export function CostPane({ onClose, onBack }: { onClose: () => void; onBack?: () => void }) {
  return <OfficePane kind="cost" label="Cost" title="Cost" onClose={onClose} onBack={onBack}><p>cost</p></OfficePane>;
}
