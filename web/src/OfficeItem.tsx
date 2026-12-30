// G1 to G4 (builder 1): one inbox card in the Office, whole, with every answer control of the Inbox: multi-pick, written
// answer, Ask back, option drawings, Temp, Hold (G2); Allow / Deny, Accept / Decline (G3); Missed, generated approve, held
// and delivery controls (G4). STUB: filled by builder 1.
import { OfficePane } from "./OfficePane";

export function ItemPane({ id, onClose, onBack }: { id: string; onClose: () => void; onBack?: () => void }) {
  return <OfficePane kind="item" label="Card" title="Card" onClose={onClose} onBack={onBack}><p>{id}</p></OfficePane>;
}
