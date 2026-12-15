// Ctrl+Enter in a message box sends the message (the owner's words, 2026-12-08: "I need the hotkey Ctrl + enter to
// send directly the message"). Cmd+Enter on a Mac. A plain Enter stays a new line; a key press that is part of typing
// a Vietnamese or other composed letter never sends.
// The key is read from the shortcut map (keyMap.ts); Ctrl + Enter is its default.
import { hit, keyName } from "./keyMap";

type Key = { key: string; code?: string; ctrlKey: boolean; metaKey: boolean; altKey?: boolean; shiftKey?: boolean; target?: EventTarget | null; nativeEvent?: { isComposing?: boolean }; preventDefault: () => void };

// the handler sits on a message box, so the press is inside a text box whatever its target says
const INSIDE = { tagName: "TEXTAREA" } as unknown as EventTarget;
export const isSendKey = (e: Key) => !e.nativeEvent?.isComposing && !!hit({ ...e, altKey: !!e.altKey, target: INSIDE }, "send");

export const onSendKey = (send: () => void, off = false) => (e: Key) => {
  if (!isSendKey(e)) return;
  e.preventDefault();
  if (!off) send();
};

// the hint in placeholders, read when drawn (a changed key shows on the next draw)
export const sendKeyHint = () => `${keyName("send")} sends`;
