import { useState, type FormEvent } from "react";
import { mensagemDeErro } from "@/shared/api/http";
import { Botao, Campo, Segmentado, Selo, useToast } from "@/shared/components";
import {
    useAtualizarCategoria,
    useCriarCategoria,
    useDesativarCategoria,
} from "../hooks/useCategoriasMutacoes";
import {
    categoriaCriarSchema,
    categoriaFormularioSchema,
    type Categoria,
    type CategoriaAtualizada,
    type CategoriaAtualizar,
} from "../schemas/categoria";
import { errosPorCampo } from "../schemas/erros";
import {
    AJUDA_SECAO,
    OPCOES_SECAO,
    ROTULO_SECAO,
    acharNomeEmUso,
    mensagemDeNomeEmUso,
    proximaOrdem,
    secaoDaCategoria,
    textoItens,
    tipoEGrupoDaSecao,
    type SecaoCategoria,
} from "../utils/categorias";

const OPCOES_VENDA = OPCOES_SECAO.filter((o) => o.valor !== "composicao");

function avisoDeAtualizacao(
    resposta: CategoriaAtualizada,
    alteracoes: CategoriaAtualizar,
): string {
    const n = resposta.itens_movidos;
    if (alteracoes.grupo && n > 0)
        return `${textoItens(n)} ${n === 1 ? "agora está" : "agora estão"} em ${ROTULO_SECAO[alteracoes.grupo]}`;
    return "Categoria atualizada";
}

type Props = {
    categoria: Categoria | null;
    categorias: readonly Categoria[];
    secaoInicial: SecaoCategoria;
    quantidadeItens: number | null;
    aoConcluir: (secao?: SecaoCategoria) => void;
    aoCancelar: () => void;
};

export function FormularioCategoria({
    categoria,
    categorias,
    secaoInicial,
    quantidadeItens,
    aoConcluir,
    aoCancelar,
}: Props) {
    const toast = useToast();
    const criar = useCriarCategoria();
    const atualizar = useAtualizarCategoria();
    const desativar = useDesativarCategoria();

    const secaoOriginal = categoria ? secaoDaCategoria(categoria) : secaoInicial;
    const [nome, setNome] = useState(categoria?.nome ?? "");
    const [descricao, setDescricao] = useState(categoria?.descricao ?? "");
    const [secao, setSecao] = useState<SecaoCategoria>(secaoOriginal);
    const [ordem, setOrdem] = useState(() => {
        if (categoria) return String(categoria.ordem_exibicao);
        const { tipo, grupo } = tipoEGrupoDaSecao(secaoInicial);
        return String(proximaOrdem(categorias, tipo, grupo));
    });
    const [ordemMexida, setOrdemMexida] = useState(false);
    const [erros, setErros] = useState<Record<string, string>>({});
    const [erroApi, setErroApi] = useState<string | null>(null);
    const [confirmandoDesativacao, setConfirmandoDesativacao] = useState(false);

    const ocupado = criar.isPending || atualizar.isPending || desativar.isPending;
    const ehVenda = secao !== "composicao";
    const trocouSecao = categoria?.tipo === "venda" && secao !== secaoOriginal;
    const inativa = categoria !== null && !categoria.ativo;

    const mudarSecao = (nova: SecaoCategoria) => {
        setSecao(nova);
        if (categoria || ordemMexida) return;
        const { tipo, grupo } = tipoEGrupoDaSecao(nova);
        setOrdem(String(proximaOrdem(categorias, tipo, grupo)));
    };

    const falhou = (erro: unknown) => setErroApi(mensagemDeErro(erro));

    function enviar(evento: FormEvent) {
        evento.preventDefault();
        setErroApi(null);
        const posicao = ordem.trim() === "" ? Number.NaN : Number(ordem);

        if (!categoria) {
            const { tipo, grupo } = tipoEGrupoDaSecao(secao);
            const resultado = categoriaCriarSchema.safeParse({
                nome,
                descricao,
                ordem_exibicao: posicao,
                tipo,
                grupo,
            });
            if (!resultado.success) return setErros(errosPorCampo(resultado.error));
            const repetida = acharNomeEmUso(categorias, resultado.data.nome);
            if (repetida) return setErros({ nome: mensagemDeNomeEmUso(repetida) });
            setErros({});
            criar.mutate(resultado.data, {
                onSuccess: () => {
                    toast(`Categoria “${resultado.data.nome}” criada`);
                    aoConcluir(secao);
                },
                onError: falhou,
            });
            return;
        }

        const resultado = categoriaFormularioSchema.safeParse({
            nome,
            descricao,
            ordem_exibicao: posicao,
        });
        if (!resultado.success) return setErros(errosPorCampo(resultado.error));
        if (resultado.data.nome !== categoria.nome) {
            const repetida = acharNomeEmUso(categorias, resultado.data.nome, categoria.id);
            if (repetida) return setErros({ nome: mensagemDeNomeEmUso(repetida) });
        }
        setErros({});

        const alteracoes: CategoriaAtualizar = {};
        if (resultado.data.nome !== categoria.nome) alteracoes.nome = resultado.data.nome;
        if (resultado.data.descricao !== (categoria.descricao ?? ""))
            alteracoes.descricao = resultado.data.descricao;
        if (resultado.data.ordem_exibicao !== categoria.ordem_exibicao)
            alteracoes.ordem_exibicao = resultado.data.ordem_exibicao;
        if (trocouSecao && secao !== "composicao") alteracoes.grupo = secao;
        if (Object.keys(alteracoes).length === 0) return aoConcluir();

        atualizar.mutate(
            { id: categoria.id, alteracoes },
            {
                onSuccess: (resposta) => {
                    toast(avisoDeAtualizacao(resposta, alteracoes));
                    aoConcluir(alteracoes.grupo);
                },
                onError: falhou,
            },
        );
    }

    function desativarCategoria() {
        if (!categoria) return;
        setErroApi(null);
        desativar.mutate(categoria.id, {
            onSuccess: () => {
                toast(`Categoria “${categoria.nome}” desativada`);
                aoConcluir();
            },
            onError: (erro) => {
                setConfirmandoDesativacao(false);
                falhou(erro);
            },
        });
    }

    function reativar() {
        if (!categoria) return;
        setErroApi(null);
        atualizar.mutate(
            { id: categoria.id, alteracoes: { ativo: true } },
            {
                onSuccess: () => {
                    toast(`Categoria “${categoria.nome}” reativada`);
                    aoConcluir();
                },
                onError: falhou,
            },
        );
    }

    return (
        <form onSubmit={enviar} noValidate className="flex flex-col gap-4">
            {erroApi && (
                <p role="alert" className="rounded-controle bg-erro-suave px-3.5 py-2.5 text-sm text-erro">
                    {erroApi}
                </p>
            )}
            {inativa && (
                <p role="note" className="rounded-controle bg-borda/50 px-3.5 py-2.5 text-sm text-texto-suave">
                    Esta categoria está inativa. Reative para voltar a usá-la.
                </p>
            )}

            <Campo
                rotulo="Nome"
                value={nome}
                onChange={(e) => setNome(e.target.value)}
                erro={erros.nome}
                placeholder="Ex.: Molhos"
                autoFocus
            />
            <Campo
                rotulo="Descrição (opcional)"
                value={descricao}
                onChange={(e) => setDescricao(e.target.value)}
                erro={erros.descricao}
            />

            {!categoria ? (
                <div className="flex flex-col gap-1.5">
                    <Segmentado
                        rotulo="Onde ela aparece?"
                        opcoes={OPCOES_SECAO}
                        valor={secao}
                        aoMudar={mudarSecao}
                    />
                    <p className="text-xs text-texto-suave">{AJUDA_SECAO[secao]}</p>
                </div>
            ) : ehVenda ? (
                <div className="flex flex-col gap-2">
                    <Segmentado
                        rotulo="Seção no cardápio"
                        opcoes={OPCOES_VENDA}
                        valor={secao}
                        aoMudar={mudarSecao}
                    />
                    {trocouSecao && (
                        <p role="note" className="rounded-controle bg-alerta-suave px-3.5 py-2.5 text-sm text-alerta">
                            {quantidadeItens === 0
                                ? "Nenhum item usa esta categoria ainda, então nada muda nos itens."
                                : `${quantidadeItens === null ? "Os itens desta categoria" : textoItens(quantidadeItens)} ${quantidadeItens === 1 ? "passa" : "passam"} para ${ROTULO_SECAO[secao]}.`}
                            {secao === "bebida" &&
                                quantidadeItens !== 0 &&
                                " Serve, preparo, nutrição e “O que vem” desses itens são apagados."}
                        </p>
                    )}
                </div>
            ) : (
                <div className="flex flex-col gap-1">
                    <div className="flex items-center gap-2 text-sm">
                        <span className="font-medium">Aparece em</span>
                        <Selo>{ROTULO_SECAO.composicao}</Selo>
                    </div>
                    <p className="text-xs text-texto-suave">Isso não muda depois de criada.</p>
                </div>
            )}

            <Campo
                rotulo="Posição na lista"
                type="number"
                inputMode="numeric"
                min={0}
                value={ordem}
                onChange={(e) => {
                    setOrdem(e.target.value);
                    setOrdemMexida(true);
                }}
                erro={erros.ordem_exibicao}
                ajuda="0 aparece primeiro."
            />

            <div className="flex gap-2">
                <Botao variante="secundario" className="flex-1" disabled={ocupado} onClick={aoCancelar}>
                    Cancelar
                </Botao>
                <Botao
                    type="submit"
                    className="flex-1"
                    carregando={criar.isPending || atualizar.isPending}
                    disabled={ocupado}
                >
                    Salvar
                </Botao>
            </div>

            {categoria &&
                (inativa ? (
                    <Botao variante="secundario" disabled={ocupado} onClick={reativar}>
                        Reativar categoria
                    </Botao>
                ) : confirmandoDesativacao ? (
                    <div role="alertdialog" aria-label="Confirmar desativação" className="flex flex-col gap-3 rounded-[18px] border border-erro p-4">
                        <p className="text-sm">
                            Desativar “{categoria.nome}”? Você pode reativar depois. Se ainda houver
                            alimentos ativos nela, o sistema pede para movê-los ou desativá-los antes.
                        </p>
                        <div className="flex gap-2">
                            <Botao variante="secundario" tamanho="sm" className="flex-1" disabled={ocupado} onClick={() => setConfirmandoDesativacao(false)}>
                                Manter
                            </Botao>
                            <Botao variante="perigo" tamanho="sm" className="flex-1" carregando={desativar.isPending} onClick={desativarCategoria}>
                                Desativar
                            </Botao>
                        </div>
                    </div>
                ) : (
                    <Botao variante="perigo" tamanho="sm" disabled={ocupado} onClick={() => setConfirmandoDesativacao(true)}>
                        Desativar categoria
                    </Botao>
                ))}
        </form>
    );
}