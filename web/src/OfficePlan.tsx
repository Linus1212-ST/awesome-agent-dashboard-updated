// G8 to G10 (builder 3): a plan pane. STUB: filled by builder 3.
import { OfficePane } from "./OfficePane";

export function PlanPane({ id, tab, onClose, onBack }: { id: string; tab?: string; onClose: () => void; onBack?: () => void }) {
  return <OfficePane kind="plan" label="Plan" title="Plan" onClose={onClose} onBack={onBack} wide><p>{id} {tab}</p></OfficePane>;
}
