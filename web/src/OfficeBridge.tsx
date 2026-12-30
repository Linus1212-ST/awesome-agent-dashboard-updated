// G14 (builder 2): bridge health chip and pane. STUB: filled by builder 2.
import { OfficePane } from "./OfficePane";

/** a chip over the scene, shown only when a bridge needs the owner (down, new code); a press opens the bridge pane */
export function BridgeChip({ onOpen }: { onOpen: () => void }) { void onOpen; return null; }
export function BridgePane({ onClose, onBack }: { onClose: () => void; onBack?: () => void }) {
  return <OfficePane kind="bridge" label="Bridges" title="Bridges" onClose={onClose} onBack={onBack}><p>bridges</p></OfficePane>;
}
