// G12 (builder 1): records pane. STUB: filled by builder 1.
import { OfficePane } from "./OfficePane";

export function RecordsPane({ q, onClose, onBack }: { q?: string; onClose: () => void; onBack?: () => void }) {
  return <OfficePane kind="records" label="Records" title="Records" onClose={onClose} onBack={onBack}><p>{q}</p></OfficePane>;
}
