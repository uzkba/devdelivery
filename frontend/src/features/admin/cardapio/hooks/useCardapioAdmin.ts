import { skipToken, useQuery } from "@tanstack/react-query";
import { listarAlimentos } from "../services/alimentoService";
import { listarCategorias } from "../services/categoriaService";
import { listarCombos } from "../services/comboService";
import { lerDisponibilidade } from "../services/disponibilidadeService";
import { listarMarmitas } from "../services/marmitaService";
import type { Recurso } from "../services/recursos";
import { chavesCardapio } from "./chaves";

export const useCategorias = () =>
    useQuery({
        queryKey: chavesCardapio.categorias,
        queryFn: listarCategorias,
    });

export const useAlimentos = () =>
    useQuery({
        queryKey: chavesCardapio.alimentos,
        queryFn: listarAlimentos,
    });

export const useMarmitas = () =>
    useQuery({
        queryKey: chavesCardapio.marmitas,
        queryFn: listarMarmitas,
    });

export const useCombos = () =>
    useQuery({
        queryKey: chavesCardapio.combos,
        queryFn: listarCombos,
    });

export const useDisponibilidade = (recurso: Recurso, id: string | null) =>
    useQuery({
        queryKey: chavesCardapio.disponibilidade(recurso, id ?? ""),
        queryFn: id ? () => lerDisponibilidade(recurso, id) : skipToken,
    });