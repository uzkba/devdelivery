import { Plus, Tags } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { mensagemDeErro } from "@/shared/api/http";
import {
    Botao,
    CampoBusca,
    Chip,
    EstadoVazio,
    Esqueleto,
    Folha,
    IconeBotao,
} from "@/shared/components";
import { AbasCardapio } from "../components/AbasCardapio";
import { CartaoItem } from "../components/CartaoItem";
import { GerenciarCategorias } from "../components/GerenciarCategorias";
import { useAcoesDosItens } from "../hooks/useAcoesDosItens";
import { useListagemCardapio } from "../hooks/useListagemCardapio";
import {
    ABAS,
    FILTROS,
    combinaComBusca,
    contarPorAba,
    passaNoFiltro,
    pertenceAAba,
    resumoDeHoje,
    type AbaCardapio,
    type FiltroCardapio,
} from "../utils/abas";

export function CardapioAdminPage() {
    const { itens, carregando, erro, recarregar } = useListagemCardapio();
    const acoes = useAcoesDosItens();

    const [aba, setAba] = useState<AbaCardapio>("marmitas");
    const [termo, setTermo] = useState("");
    const [filtro, setFiltro] = useState<FiltroCardapio | null>(null);
    // Provisório: o título do que foi aberto. Os editores reais entram nas Partes 4 a 6.
    const [aberto, setAberto] = useState<string | null>(null);
    const [categoriasAbertas, setCategoriasAbertas] = useState(false);

    useEffect(() => {
        if (erro) console.error("Falha ao carregar o cardápio:", erro);
    }, [erro]);

    const contagens = useMemo(() => contarPorAba(itens), [itens]);
    const resumo = useMemo(() => resumoDeHoje(itens), [itens]);
    const visiveis = useMemo(
        () =>
            itens.filter(
                (i) =>
                    pertenceAAba(i, aba) &&
                    passaNoFiltro(i, filtro) &&
                    combinaComBusca(i, termo),
            ),
        [itens, aba, filtro, termo],
    );

    const mudarAba = (nova: AbaCardapio) => {
        setAba(nova);
        setTermo("");
    };

    return (
        <section className="py-5 lg:pt-6">
            <div className="flex items-center justify-between gap-3">
                <h1 className="font-display text-[28px] font-extrabold">Cardápio</h1>
                <div className="flex items-center gap-2">
                    <IconeBotao rotulo="Categorias" onClick={() => setCategoriasAbertas(true)}>
                        <Tags className="size-5.5" />
                    </IconeBotao>
                    <Botao
                        icone={<Plus className="size-4.5" aria-hidden />}
                        onClick={() => setAberto(ABAS[aba].novo)}
                    >
                        {ABAS[aba].novo}
                    </Botao>
                </div>
            </div>
            <p className="mb-3 mt-1 text-[13px] text-texto-suave">
                {carregando
                    ? "Carregando o cardápio…"
                    : `${resumo.visiveis} de ${resumo.total} itens aparecem no cardápio hoje`}
            </p>

            <CampoBusca
                value={termo}
                onChange={(e) => setTermo(e.target.value)}
                placeholder="Buscar item do cardápio"
                aria-label="Buscar itens"
            />
            <AbasCardapio aba={aba} contagens={contagens} aoMudar={mudarAba} />
            <div className="-mx-5 mt-2.5 flex gap-2 overflow-x-auto px-5 py-0.5 scrollbar-none [&::-webkit-scrollbar]:hidden">
                {FILTROS.map((f) => (
                    <Chip
                        key={f.id}
                        ativo={filtro === f.id}
                        onClick={() => setFiltro(filtro === f.id ? null : f.id)}
                    >
                        {f.rotulo}
                    </Chip>
                ))}
            </div>

            <div
                role="tabpanel"
                id="painel-cardapio"
                aria-labelledby={`aba-${aba}`}
                className="mt-3"
            >
                {erro ? (
                    <EstadoVazio
                        titulo="Não foi possível carregar o cardápio"
                        descricao={mensagemDeErro(erro)}
                        acao={
                            <Botao variante="secundario" onClick={recarregar}>
                                Tentar de novo
                            </Botao>
                        }
                    />
                ) : carregando ? (
                    <div className="flex flex-col gap-3 min-[700px]:grid min-[700px]:grid-cols-[repeat(auto-fill,minmax(300px,1fr))]">
                        {[0, 1, 2].map((n) => (
                            <Esqueleto key={n} className="h-33 rounded-[22px]" />
                        ))}
                    </div>
                ) : visiveis.length === 0 ? (
                    <EstadoVazio
                        titulo={
                            termo || filtro
                                ? "Nenhum item com esse filtro."
                                : "Nada aqui ainda."
                        }
                        descricao={
                            termo || filtro ? undefined : `Toque em “${ABAS[aba].novo}”.`
                        }
                    />
                ) : (
                    <ul className="flex flex-col gap-3 min-[700px]:grid min-[700px]:grid-cols-[repeat(auto-fill,minmax(300px,1fr))]">
                        {visiveis.map((item) => (
                            <CartaoItem
                                key={item.chave}
                                item={item}
                                aoAbrir={(i) => setAberto(i.nome)}
                                aoAlternarAtivo={acoes.alternarAtivo}
                                aoAlternarDestaque={acoes.alternarDestaque}
                                aoAlternarEsgotado={acoes.alternarEsgotado}
                            />
                        ))}
                    </ul>
                )}
            </div>

            <Folha
                aberta={aberto !== null}
                aoFechar={() => setAberto(null)}
                titulo={aberto ?? ""}
                rodape={
                    <Botao
                        variante="secundario"
                        larguraTotal
                        onClick={() => setAberto(null)}
                    >
                        Fechar
                    </Botao>
                }
            >
                <p className="text-texto-suave">
                    O formulário de edição chega nas próximas partes da F1.
                </p>
            </Folha>

            <GerenciarCategorias
                aberta={categoriasAbertas}
                aoFechar={() => setCategoriasAbertas(false)}
            />
        </section>
    );
}