// G11 (builder 1): projects pane. STUB: filled by builder 1.
import { OfficePane } from "./OfficePane";

export function ProjectsPane({ id, onClose, onBack }: { id?: string; onClose: () => void; onBack?: () => void }) {
  return <OfficePane kind="projects" label="Projects" title="Projects" onClose={onClose} onBack={onBack}><p>{id}</p></OfficePane>;
}
