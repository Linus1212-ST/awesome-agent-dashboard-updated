import { switchChord, VIEW_LABEL, isPersonal, type View } from "./views";

// s3 (the owner's pick "A: header switch", dec:732): Personal | Agent governor in the header, folded top too
export function ViewSwitch({ view, onView }: { view: View; onView: (v: View) => void }) {
  return (
    <div className="view-switch" role="group" aria-label={`View (${switchChord()} switches)`} title={`${switchChord()} switches the view`}>
      {(["personal", "agent"] as const).map((v) => (
        <button key={v} className={view === v ? "on" : ""} aria-pressed={view === v} onClick={() => onView(v)}>{VIEW_LABEL[v]}</button>
      ))}
    </div>
  );
}

// "all, personal tagged green" (dec:740): the tag on a plan, session or run that started from Personal
export const PersonalTag = ({ x }: { x: object }) => (isPersonal(x) ? <span className="personal-tag">Personal</span> : null);
