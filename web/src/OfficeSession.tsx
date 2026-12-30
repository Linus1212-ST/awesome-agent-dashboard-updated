// G1, G6, G7 (builder 2): a session pane and a run pane. STUB: filled by builder 2.
import { OfficePane } from "./OfficePane";

export function SessionPane({ id, onClose, onBack }: { id: string; onClose: () => void; onBack?: () => void }) {
  return <OfficePane kind="session" label="Session" title="Session" onClose={onClose} onBack={onBack}><p>{id}</p></OfficePane>;
}
export function RunPane({ id, onClose, onBack }: { id: string; onClose: () => void; onBack?: () => void }) {
  return <OfficePane kind="run" label="Run" title="Run" onClose={onClose} onBack={onBack}><p>{id}</p></OfficePane>;
}
