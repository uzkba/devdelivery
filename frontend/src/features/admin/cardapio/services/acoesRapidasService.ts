import {
    mapearComboParaEntrada,
    mapearMarmitaParaEntrada,
} from "../mappers/paraEntrada";
import {
    definirAlimentoAtivo,
    definirAlimentoDestaque,
} from "./alimentoService";
import {
    atualizarCombo,
    buscarCombo,
    definirComboAtivo,
} from "./comboService";
import {
    atualizarMarmita,
    buscarMarmita,
    definirMarmitaAtiva,
} from "./marmitaService";
import type { Recurso } from "./recursos";

export async function definirAtivo(
    recurso: Recurso,
    id: string,
    ativo: boolean,
): Promise<void> {
    if (recurso === "marmitas") await definirMarmitaAtiva(id, ativo);
    else if (recurso === "combos") await definirComboAtivo(id, ativo);
    else await definirAlimentoAtivo(id, ativo);
}

export async function definirDestaque(
    recurso: Recurso,
    id: string,
    destaque: boolean,
): Promise<void> {
    if (recurso === "marmitas") {
        const atual = await buscarMarmita(id);
        await atualizarMarmita(id, mapearMarmitaParaEntrada(atual, { destaque }));
    } else if (recurso === "combos") {
        const atual = await buscarCombo(id);
        await atualizarCombo(id, mapearComboParaEntrada(atual, { destaque }));
    } else {
        await definirAlimentoDestaque(id, destaque);
    }
}