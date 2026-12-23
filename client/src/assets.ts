/** Address of one of a theme's files; Vite finds and names them at build time. */
export const asset = (theme: string, file: string) => new URL(`../assets/${theme}/${file}`, import.meta.url).href;
