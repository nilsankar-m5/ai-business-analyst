export const motionDurations = {
  page: 0.9,
  sidebar: 0.9,
  connection: 0.9,
  dialog: 0.3,
  dropdown: 0.2,
  disclosure: 0.18,
  notification: 0.18,
};

export const slideEase = [0.22, 1, 0.36, 1];

export function motionTransition(name, reducedMotion) {
  return { duration: reducedMotion ? 0 : motionDurations[name], ease: slideEase };
}
