export const semAcento = (texto: string): string =>
    texto.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();