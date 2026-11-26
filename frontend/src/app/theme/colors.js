/**
 * Provisional colours, gathered here to be replaced in one place by the
 * application's visual identity. Components never hard-code a colour: they go
 * through the Mantine theme built from this file.
 */

/** Main palette, ten shades from lightest to darkest (Mantine format). */
export const ORCHID_PALETTE = [
  "#fbf0fa",
  "#f3dcf1",
  "#e6b6e2",
  "#d98dd2",
  "#ce6bc5",
  "#c255b8",
  "#a8439f",
  "#8e3787",
  "#762d70",
  "#5e235a",
];

/** Browser and installed-app chrome colour (PWA manifest). */
export const THEME_COLOR = ORCHID_PALETTE[6];

/** Splash screen background of the installed app (PWA manifest). */
export const BACKGROUND_COLOR = "#ffffff";
