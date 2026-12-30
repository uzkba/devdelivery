import { ChevronRight, Plus } from "lucide-react";
import { useMemo, useState } from "react";
import {
    Botao,
    EstadoVazio,
    Esqueleto,
    Folha,
    Segmentado,
} from "@/shared/components";
import { cn } from "@/shared/lib/cn";
import { mensagemDeErro } from "@/shared/api/http";
import { useAlimentos, useCategorias } from "../hooks/useCardapioAdmin";
import type { Categoria } from "../schemas/categoria";
import {
    AJUDA_SECAO,
    OPCOES_SECAO,
    ROTULO_SECAO,
    categoriasDaSecao,
    contarAlimentosPorCategoria,
    secaoDaCategoria,
    textoItens,
    type SecaoCategoria,
} from "../utils/categorias";
import { FormularioCategoria } from "./FormularioCategoria";

type Modo = { tela: "lista" } | { tela: "nova" } | { tela: "editar"; id: string };

type LinhaProps = {
    categoria: Categoria;
    legenda: string;
    inativa?: boolean;
    aoAbrir: () => void;
};

function LinhaCategoria({ categoria, legenda, inativa, aoAbrir }: LinhaProps) {
    return (
        <li>
            <button
                type="button"
                onClick={aoAbrir}
                className={cn(
                    "flex w-full items-center gap-3 rounded-controle border border-borda bg-superficie px-4 py-3 text-left hover:border-marca",
                    inativa && "opacity-70",
                )}
            >
                <span className="min-w-0 flex-1">
                    <b className="block truncate">{categoria.nome}</b>
                    {legenda && (
                        <small className="block truncate text-[13px] text-texto-suave">{legenda}</small>
                    )}
                </span>
                <ChevronRight className="size-5 shrink-0 text-texto-suave" aria-hidden />
            </button>
        </li>
    );
}

type Props = { aberta: boolean; aoFechar: () => void };

export function GerenciarCategorias({ aberta, aoFechar }: Props) {
    const categorias = useCategorias();
    const alimentos = useAlimentos();
    const [modo, setModo] = useState<Modo>({ tela: "lista" });
    const [secao, setSecao] = useState<SecaoCategoria>("composicao");

    const lista = useMemo(() => categorias.data ?? [], [categorias.data]);
    const contagens = useMemo(
        () => (alimentos.data ? contarAlimentosPorCategoria(alimentos.data) : null),
        [alimentos.data],
    );
    const { ativas, inativas } = useMemo(() => categoriasDaSecao(lista, secao), [lista, secao]);

    const editando = modo.tela === "editar" ? (lista.find((c) => c.id === modo.id) ?? null) : null;

    const tela = modo.tela === "editar" && !editando ? "lista" : modo.tela;

    const voltar = (ondeFicou?: SecaoCategoria) => {
        if (ondeFicou) setSecao(ondeFicou);
        setModo({ tela: "lista" });
    };
    const fechar = () => {
        voltar();
        aoFechar();
    };

    const titulo =
        tela === "nova" ? "Nova categoria" : tela === "editar" ? "Editar categoria" : "Categorias";

    const legendaDe = (c: Categoria) =>
        [contagens ? textoItens(contagens.get(c.id) ?? 0) : null, c.descricao || null]
            .filter(Boolean)
            .join(" · ");
    const linha = (c: Categoria, inativa = false) => (
        <LinhaCategoria
            key={c.id}
            categoria={c}
            legenda={legendaDe(c)}
            inativa={inativa}
            aoAbrir={() => setModo({ tela: "editar", id: c.id })}
        />
    );

    return (
        <Folha
            aberta={aberta}
            aoFechar={fechar}
            titulo={titulo}
            rodape={
                tela === "lista" ? (
                    <Botao
                        larguraTotal
                        icone={<Plus className="size-4.5" aria-hidden />}
                        onClick={() => setModo({ tela: "nova" })}
                    >
                        Nova categoria
                    </Botao>
                ) : undefined
            }
        >
            {tela !== "lista" ? (
                <FormularioCategoria
                    key={editando?.id ?? "nova"}
                    categoria={editando}
                    categorias={lista}
                    secaoInicial={editando ? secaoDaCategoria(editando) : secao}
                    quantidadeItens={editando && contagens ? (contagens.get(editando.id) ?? 0) : null}
                    aoConcluir={voltar}
                    aoCancelar={() => voltar()}
                />
            ) : (
                <div className="flex flex-col gap-4">
                    <Segmentado
                        rotulo="Onde as categorias aparecem"
                        rotuloVisivel={false}
                        opcoes={OPCOES_SECAO}
                        valor={secao}
                        aoMudar={setSecao}
                    />
                    <p className="-mt-2 text-[13px] text-texto-suave">{AJUDA_SECAO[secao]}</p>

                    {categorias.isPending ? (
                        <div className="flex flex-col gap-2">
                            {[0, 1, 2].map((n) => (
                                <Esqueleto key={n} className="h-16 rounded-controle" />
                            ))}
                        </div>
                    ) : categorias.isError ? (
                        <EstadoVazio
                            titulo="Não foi possível carregar as categorias"
                            descricao={mensagemDeErro(categorias.error)}
                            acao={
                                <Botao variante="secundario" onClick={() => void categorias.refetch()}>
                                    Tentar de novo
                                </Botao>
                            }
                        />
                    ) : ativas.length === 0 && inativas.length === 0 ? (
                        <EstadoVazio
                            titulo={`Nenhuma categoria em ${ROTULO_SECAO[secao]}.`}
                            descricao="Toque em “Nova categoria” para criar a primeira."
                        />
                    ) : (
                        <>
                            {ativas.length > 0 ? (
                                <ul className="flex flex-col gap-2">{ativas.map((c) => linha(c))}</ul>
                            ) : (
                                <p className="text-sm text-texto-suave">Nenhuma categoria ativa aqui.</p>
                            )}
                            {inativas.length > 0 && (
                                <section aria-label="Inativas" className="mt-1">
                                    <h3 className="mb-2 text-xs font-bold uppercase tracking-[0.08em] text-texto-suave">
                                        Inativas
                                    </h3>
                                    <ul className="flex flex-col gap-2">{inativas.map((c) => linha(c, true))}</ul>
                                </section>
                            )}
                        </>
                    )}
                </div>
            )}
        </Folha>
    );
}