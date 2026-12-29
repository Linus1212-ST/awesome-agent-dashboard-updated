export type OfficeWhere =
  | { at: "town" }
  | { at: "ship" }
  | { at: "ux" }
  | { at: "building"; project: string }
  | { at: "floor"; project: string; plan: string; view: "list" | "office" };

export const officeBack = (w: OfficeWhere): OfficeWhere | null =>
  w.at === "floor" ? { at: "building", project: w.project } : w.at === "town" ? null : { at: "town" };
